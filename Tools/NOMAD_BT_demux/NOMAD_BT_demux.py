#!/usr/bin/env python3
"""
NOMAD BT Demux (v5.1.1) — Simplified Bluetooth Serial MUX -> VARA TCP Demultiplexer.
Presents a Bluetooth-connected NOMAD TNC as a standard VARA TCP modem.
"""

import glob
import socket
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

CH_MGMT = 0x00
CH_CMD  = 0x01
CH_DATA = 0x02
CH_KISS = 0x03

MGMT_HELLO     = 0x01
MGMT_KEEPALIVE = 0x02
MGMT_OFF       = 0x03
MGMT_TCP_CONN  = 0x04
MGMT_TCP_DISC  = 0x05
MGMT_CREDIT    = 0x06
MGMT_PONG      = 0x7F

FLAG_SINGLE = 0x05
FLAG_START  = 0x01
FLAG_MORE   = 0x02
FLAG_END    = 0x04
MUX_MAX_PAY = 240

try:
    import serial
    import serial.tools.list_ports
    HAS_PYSERIAL = True
except ImportError:
    HAS_PYSERIAL = False


def crc8_calc(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if (crc & 0x80) else (crc << 1) & 0xFF
    return crc


def cobs_encode(data: bytes) -> bytes:
    out = bytearray([0])
    code_idx = 0
    code = 1
    for b in data:
        if b == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    return bytes(out)


def cobs_decode(data: bytes):
    out = bytearray()
    idx = 0
    n = len(data)
    while idx < n:
        code = data[idx]
        if code == 0:
            return None
        idx += 1
        for _ in range(1, code):
            if idx >= n:
                return None
            out.append(data[idx])
            idx += 1
        if code < 0xFF and idx < n:
            out.append(0)
    return bytes(out)


def list_serial_ports():
    if HAS_PYSERIAL:
        return [f"{p.device} — {p.description}" for p in sorted(serial.tools.list_ports.comports(), key=lambda x: x.device)]
    return sorted(glob.glob("/dev/rfcomm*") + glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))


class LedWidget(ttk.Frame):
    def __init__(self, parent, text: str):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, width=16, height=16, highlightthickness=0)
        self.canvas.pack(side="left", padx=(0, 4))
        self.oval = self.canvas.create_oval(2, 2, 14, 14, fill="#555", outline="#222")
        ttk.Label(self, text=text).pack(side="left")

    def set_color(self, color: str):
        self.canvas.itemconfig(self.oval, fill=color)


class NomadBtDemuxApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("NOMAD BT Demux (v5.1.1) — VARA Modem Bridge")
        self.root.geometry("760x540")

        self.ser = None
        self.ser_lock = threading.Lock()
        self.running = False
        self.sockets = {}
        self.clients = {}
        self.clients_lock = threading.Lock()
        self.rx_frame = bytearray()
        self.last_mux_rx = 0.0
        self.port_to_ch = {}
        self.cmd_p, self.data_p, self.kiss_p, self.kissv_p = 8300, 8301, 8302, 8100

        self._build_ui()
        self.refresh_ports()
        self.root.after(250, self._update_leds)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        # 1. Bluetooth COM bar
        f_bt = ttk.LabelFrame(self.root, text="Bluetooth Serial Port", padding=8)
        f_bt.pack(fill="x", padx=8, pady=4)
        ttk.Label(f_bt, text="BT COM:").pack(side="left")
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(f_bt, textvariable=self.port_var, width=32, state="readonly")
        self.port_combo.pack(side="left", padx=4)
        self.baud_var = tk.StringVar(value="9600")
        ttk.Combobox(f_bt, textvariable=self.baud_var, values=["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"], width=8, state="readonly").pack(side="left", padx=2)
        self.dtr_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(f_bt, text="DTR", variable=self.dtr_var).pack(side="left", padx=2)
        ttk.Button(f_bt, text="Refresh", command=self.refresh_ports).pack(side="left", padx=3)
        self.btn_conn = ttk.Button(f_bt, text="Connect BT", command=self.toggle_bt)
        self.btn_conn.pack(side="left", padx=4)
        ttk.Button(f_bt, text="Activate BT MUX", command=self.activate_mux).pack(side="right", padx=4)

        # 2. VARA TCP Demux settings
        f_tcp = ttk.LabelFrame(self.root, text="VARA Modem TCP Presentation (for VarAC / Winlink)", padding=8)
        f_tcp.pack(fill="x", padx=8, pady=4)
        ttk.Label(f_tcp, text="Listen IP:").pack(side="left")
        self.ip_var = tk.StringVar(value="127.0.0.1")
        ttk.Entry(f_tcp, textvariable=self.ip_var, width=14).pack(side="left", padx=4)
        self.cmd_var = tk.StringVar(value="8300")
        self.data_var = tk.StringVar(value="8301")
        self.kiss_var = tk.StringVar(value="8302")
        self.kissv_var = tk.StringVar(value="8100")
        for lbl, v in [("CMD:", self.cmd_var), ("DATA:", self.data_var), ("KISS:", self.kiss_var), ("VARA KISS:", self.kissv_var)]:
            ttk.Label(f_tcp, text=lbl).pack(side="left", padx=(6, 2))
            ttk.Entry(f_tcp, textvariable=v, width=6).pack(side="left", padx=2)
        self.btn_demux = ttk.Button(f_tcp, text="Start VARA Demux", command=self.toggle_demux)
        self.btn_demux.pack(side="right", padx=4)

        # 3. Status LEDs
        f_led = ttk.LabelFrame(self.root, text="Status LEDs", padding=8)
        f_led.pack(fill="x", padx=8, pady=4)
        self.led_bt = LedWidget(f_led, "BT COM")
        self.led_mux = LedWidget(f_led, "MUX Link")
        self.led_cmd = LedWidget(f_led, "TCP CMD")
        self.led_data = LedWidget(f_led, "TCP DATA")
        self.led_ptt = LedWidget(f_led, "PTT")
        for led in (self.led_bt, self.led_mux, self.led_cmd, self.led_data, self.led_ptt):
            led.pack(side="left", padx=14)

        # 4. VARA Modem Activity Log
        f_log = ttk.LabelFrame(self.root, text="VARA Modem Activity Log", padding=6)
        f_log.pack(fill="both", expand=True, padx=8, pady=4)
        bar = ttk.Frame(f_log)
        bar.pack(fill="x", pady=(0, 2))
        ttk.Button(bar, text="Clear", command=lambda: self.log_box.delete("1.0", "end")).pack(side="right", padx=(2, 0))
        ttk.Button(bar, text="Copy", command=self.copy_log).pack(side="right", padx=2)
        ttk.Button(bar, text="Select All", command=lambda: (self.log_box.tag_add("sel", "1.0", "end-1c"), self.log_box.focus_set())).pack(side="right", padx=2)
        self.log_box = tk.Text(f_log, bg="#0d1117", fg="#c9d1d9", font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

    def copy_log(self):
        try:
            data = self.log_box.get("sel.first", "sel.last")
        except tk.TclError:
            data = self.log_box.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(data)

    def log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.root.after(0, lambda: (self.log_box.insert("end", f"[{ts}] {msg}\n"), self.log_box.see("end")))

    def refresh_ports(self):
        ports = list_serial_ports()
        self.port_combo["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])

    @property
    def bt_open(self) -> bool:
        return self.ser is not None and getattr(self.ser, "is_open", False)

    def toggle_bt(self):
        if self.bt_open:
            self.stop_demux()
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None
            self.btn_conn.config(text="Connect BT")
            self.log("BT COM disconnected.")
            return
        if not HAS_PYSERIAL:
            messagebox.showerror("Missing pyserial", "Install pyserial: pip install pyserial")
            return
        raw = self.port_var.get().split(" — ", 1)[0].strip()
        if not raw:
            messagebox.showwarning("NOMAD BT Demux", "Select a BT COM port first.")
            return
        try:
            s = serial.Serial()
            s.port = raw
            s.baudrate = int(self.baud_var.get())
            s.timeout = 0.05
            s.write_timeout = 0.5
            s.dtr = self.dtr_var.get()
            s.rts = False
            s.open()
            self.ser = s
            self.btn_conn.config(text="Disconnect BT")
            self.log(f"BT COM connected: {raw} @ {s.baudrate} bps")
        except Exception as exc:
            messagebox.showerror("BT COM Error", str(exc))

    def activate_mux(self):
        if not self.bt_open:
            messagebox.showwarning("NOMAD BT Demux", "Connect BT COM first.")
            return
        with self.ser_lock:
            self.ser.write(b"MODE MUX\n")
            self.ser.flush()
        self.log("Sent 'MODE MUX' to NOMAD (Teensy will reboot into BT MUX mode).")

    def toggle_demux(self):
        if self.running:
            self.stop_demux()
        else:
            self.start_demux()

    def start_demux(self):
        if not self.bt_open:
            messagebox.showwarning("NOMAD BT Demux", "Connect BT COM first.")
            return
        try:
            host = self.ip_var.get().strip()
            self.cmd_p = int(self.cmd_var.get())
            self.data_p = int(self.data_var.get())
            self.kiss_p = int(self.kiss_var.get())
            self.kissv_p = int(self.kissv_var.get())
        except ValueError:
            messagebox.showerror("Invalid Port", "Ports must be valid integers (1..65535).")
            return
        self.port_to_ch = {self.cmd_p: CH_CMD, self.data_p: CH_DATA, self.kiss_p: CH_KISS, self.kissv_p: CH_KISS}
        self.running = True
        self.data_paused = False
        self.rx_frame.clear()
        self.send_mux(CH_MGMT, bytes([MGMT_HELLO]))
        for p in sorted(set(self.port_to_ch.keys())):
            threading.Thread(target=self._accept_loop, args=(host, p), daemon=True).start()
        threading.Thread(target=self._serial_loop, daemon=True).start()
        threading.Thread(target=self._keepalive_loop, daemon=True).start()
        self.btn_demux.config(text="Stop VARA Demux")
        self.log(f"VARA Demux active on {host} (CMD={self.cmd_p}, DATA={self.data_p}, KISS={self.kiss_p}/{self.kissv_p})")

    def stop_demux(self):
        if not self.running:
            return
        self.running = False
        try:
            self.send_mux(CH_MGMT, bytes([MGMT_OFF]))
        except Exception:
            pass
        for srv in list(self.sockets.values()):
            try:
                srv.close()
            except Exception:
                pass
        self.sockets.clear()
        with self.clients_lock:
            for c in list(self.clients.values()):
                try:
                    c.close()
                except Exception:
                    pass
            self.clients.clear()
        self.btn_demux.config(text="Start VARA Demux")
        self.led_ptt.set_color("#555")
        self.log("VARA Demux stopped.")

    def send_mux(self, ch: int, payload: bytes):
        if not self.bt_open:
            return
        if not payload:
            raw = bytes([ch, FLAG_SINGLE])
            pkt = cobs_encode(raw + bytes([crc8_calc(raw)])) + b"\x00"
            with self.ser_lock:
                self.ser.write(pkt)
                self.ser.flush()
            return
        off = 0
        total = len(payload)
        while off < total:
            chunk = payload[off:off + MUX_MAX_PAY]
            first = (off == 0)
            last = (off + len(chunk) >= total)
            flags = FLAG_SINGLE if (first and last) else (FLAG_START if first else (FLAG_END if last else FLAG_MORE))
            raw = bytes([ch, flags]) + chunk
            pkt = cobs_encode(raw + bytes([crc8_calc(raw)])) + b"\x00"
            with self.ser_lock:
                self.ser.write(pkt)
                self.ser.flush()
            off += len(chunk)

    def _accept_loop(self, host: str, port: int):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind((host, port))
            srv.listen(2)
            srv.settimeout(0.5)
            self.sockets[port] = srv
        except OSError as exc:
            self.log(f"ERROR binding {host}:{port} -> {exc}")
            return
        while self.running:
            try:
                cli, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            cli.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            with self.clients_lock:
                old = self.clients.pop(port, None)
                if old:
                    try:
                        old.close()
                    except Exception:
                        pass
                self.clients[port] = cli
            if port == self.data_p:
                self.data_paused = False
            self.send_mux(CH_MGMT, bytes([MGMT_TCP_CONN, port & 0xFF, (port >> 8) & 0xFF]))
            self.log(f"App connected on TCP :{port}")
            threading.Thread(target=self._tcp_rx_loop, args=(port, cli), daemon=True).start()

    def _tcp_rx_loop(self, port: int, cli: socket.socket):
        ch = self.port_to_ch[port]
        cli.settimeout(0.5)
        while self.running:
            if ch == CH_DATA and getattr(self, "data_paused", False):
                time.sleep(0.02)
                continue
            try:
                data = cli.recv(1024)
                if not data:
                    break
                if ch == CH_CMD:
                    txt = data.decode("ascii", errors="replace").strip().replace("\r", " | ")
                    if txt:
                        self.log(f"APP -> VARA: {txt}")
                self.send_mux(ch, data)
            except socket.timeout:
                continue
            except OSError:
                break
        with self.clients_lock:
            if self.clients.get(port) is cli:
                self.clients.pop(port, None)
        try:
            cli.close()
        except Exception:
            pass
        if self.running:
            self.send_mux(CH_MGMT, bytes([MGMT_TCP_DISC, port & 0xFF, (port >> 8) & 0xFF]))
            self.log(f"App disconnected from TCP :{port}")

    def _keepalive_loop(self):
        while self.running:
            time.sleep(2.0)
            if self.running and self.bt_open:
                try:
                    self.send_mux(CH_MGMT, bytes([MGMT_KEEPALIVE]))
                except Exception:
                    pass

    def _serial_loop(self):
        while self.running and self.bt_open:
            try:
                n = self.ser.in_waiting
                data = self.ser.read(n if n > 0 else 1)
            except Exception:
                break
            if not data:
                time.sleep(0.01)
                continue
            for b in data:
                if b == 0:
                    if self.rx_frame:
                        dec = cobs_decode(bytes(self.rx_frame))
                        self.rx_frame.clear()
                        if dec and len(dec) >= 3 and crc8_calc(dec[:-1]) == dec[-1]:
                            self.last_mux_rx = time.monotonic()
                            self._dispatch(dec[0], dec[2:-1])
                else:
                    if len(self.rx_frame) < 512:
                        self.rx_frame.append(b)
                    else:
                        self.rx_frame.clear()

    def _dispatch(self, ch: int, payload: bytes):
        if ch == CH_MGMT:
            if len(payload) >= 3 and payload[0] == MGMT_CREDIT:
                credit = payload[1] | (payload[2] << 8)
                paused = (credit == 0)
                if paused != getattr(self, "data_paused", False):
                    self.data_paused = paused
                    self.log(f"DATA flow {'PAUSED' if paused else 'RESUMED'} (credit={credit})")
            return
        if ch == CH_CMD:
            txt = payload.decode("ascii", errors="replace").strip().replace("\r", " | ")
            if txt:
                self.log(f"VARA -> APP: {txt}")
                if "PTT ON" in txt:
                    self.root.after(0, lambda: self.led_ptt.set_color("#e53935"))
                elif "PTT OFF" in txt:
                    self.root.after(0, lambda: self.led_ptt.set_color("#555"))
        if ch in (CH_CMD, CH_DATA, CH_KISS):
            targets = [self.cmd_p] if ch == CH_CMD else ([self.data_p] if ch == CH_DATA else [self.kiss_p, self.kissv_p])
            with self.clients_lock:
                for p in targets:
                    c = self.clients.get(p)
                    if c:
                        try:
                            c.sendall(payload)
                        except OSError:
                            pass

    def _update_leds(self):
        self.led_bt.set_color("#2ea043" if self.bt_open else "#555")
        mux_ok = self.running and (time.monotonic() - self.last_mux_rx < 6.0)
        self.led_mux.set_color("#2ea043" if mux_ok else ("#d29922" if self.running else "#555"))
        with self.clients_lock:
            self.led_cmd.set_color("#2ea043" if self.cmd_p in self.clients else "#555")
            self.led_data.set_color("#2ea043" if self.data_p in self.clients else "#555")
        self.root.after(250, self._update_leds)

    def _on_close(self):
        self.stop_demux()
        if self.bt_open:
            try:
                self.ser.close()
            except Exception:
                pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    NomadBtDemuxApp(root)
    root.mainloop()
