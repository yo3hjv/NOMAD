#!/usr/bin/env python3
"""
NOMAD Service (v5.1.4) — Full TNC Configuration, Diagnostics & DMUX Bridge.
Requires NOMAD firmware v5.0.13 or newer for RNDIS IP/Ports, PTT timers,
VERSTR, and CWID policy commands.
"""

import glob
import os
import socket
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

CH_MGMT = 0x00
CH_CMD  = 0x01
CH_DATA = 0x02
CH_KISS = 0x03
CH_CLI  = 0x04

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
    ports = []
    for pat in ("/dev/ttyACM*", "/dev/ttyUSB*", "/dev/cu.usb*", "/dev/rfcomm*"):
        ports.extend(sorted(glob.glob(pat)))
    return ports


def extract_port_name(display_str: str) -> str:
    return display_str.split(" — ", 1)[0].strip() if display_str else ""


class SerialLink:
    def __init__(self):
        self.ser = None
        self.lock = threading.Lock()
        self.rx_buf = bytearray()

    @property
    def is_open(self) -> bool:
        return self.ser is not None and getattr(self.ser, "is_open", False)

    def open(self, port: str, baud: int = 115200, dtr: bool = True):
        if not HAS_PYSERIAL:
            raise RuntimeError("pyserial is required (pip install pyserial)")
        self.close()
        s = serial.Serial()
        s.port = port
        s.baudrate = baud
        s.timeout = 0.05
        s.write_timeout = 0.5
        s.dtr = dtr
        s.rts = False
        s.open()
        self.ser = s
        self.rx_buf.clear()

    def close(self):
        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None

    def write(self, data: bytes):
        with self.lock:
            if self.is_open:
                self.ser.write(data)
                self.ser.flush()

    def read_chunk(self) -> bytes:
        if not self.is_open:
            return b""
        try:
            n = self.ser.in_waiting
            return self.ser.read(n if n > 0 else 1)
        except Exception:
            return b""


class MuxBridge:
    def __init__(self, link: SerialLink, log_cb, cli_cb):
        self.link = link
        self.log = log_cb
        self.cli_cb = cli_cb
        self.running = False
        self.sockets = {}
        self.clients = {}
        self.clients_lock = threading.Lock()
        self.rx_frame = bytearray()
        self.port_to_ch = {}
        self.cmd_port = 8300
        self.data_port = 8301
        self.kiss_port = 8302
        self.kiss_vara_port = 8100
        self.data_paused = False

    def start(self, host: str, cmd_p: int, data_p: int, kiss_p: int, kiss_vara_p: int):
        if self.running:
            return
        self.cmd_port, self.data_port, self.kiss_port, self.kiss_vara_port = cmd_p, data_p, kiss_p, kiss_vara_p
        self.port_to_ch = {cmd_p: CH_CMD, data_p: CH_DATA, kiss_p: CH_KISS, kiss_vara_p: CH_KISS}
        self.running = True
        self.data_paused = False
        self.rx_frame.clear()
        self.send_mux(CH_MGMT, bytes([MGMT_HELLO]))
        for p in sorted(set(self.port_to_ch.keys())):
            threading.Thread(target=self._accept_loop, args=(host, p), daemon=True).start()
        threading.Thread(target=self._serial_loop, daemon=True).start()
        threading.Thread(target=self._keepalive_loop, daemon=True).start()
        self.log(f"[MUX] Bridge started on {host} ({cmd_p}/{data_p}/{kiss_p}/{kiss_vara_p})")

    def stop(self):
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
        self.log("[MUX] Bridge stopped")

    def send_mux(self, ch: int, payload: bytes):
        if not self.link.is_open:
            return
        if not payload:
            raw = bytes([ch, FLAG_SINGLE])
            pkt = cobs_encode(raw + bytes([crc8_calc(raw)])) + b"\x00"
            self.link.write(pkt)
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
            self.link.write(pkt)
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
            self.log(f"[MUX] Bind {host}:{port} failed: {exc}")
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
            if port == self.data_port:
                self.data_paused = False
            self.send_mux(CH_MGMT, bytes([MGMT_TCP_CONN, port & 0xFF, (port >> 8) & 0xFF]))
            self.log(f"[MUX] TCP :{port} connected")
            threading.Thread(target=self._tcp_rx_loop, args=(port, cli), daemon=True).start()

    def _tcp_rx_loop(self, port: int, cli: socket.socket):
        ch = self.port_to_ch[port]
        cli.settimeout(0.5)
        while self.running:
            if ch == CH_DATA and self.data_paused:
                time.sleep(0.02)
                continue
            try:
                data = cli.recv(1024)
                if not data:
                    break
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
            self.log(f"[MUX] TCP :{port} disconnected")

    def _keepalive_loop(self):
        while self.running:
            time.sleep(2.0)
            if self.running and self.link.is_open:
                try:
                    self.send_mux(CH_MGMT, bytes([MGMT_KEEPALIVE]))
                except Exception:
                    pass

    def _serial_loop(self):
        while self.running and self.link.is_open:
            data = self.link.read_chunk()
            if not data:
                time.sleep(0.01)
                continue
            for b in data:
                if b == 0:
                    if self.rx_frame:
                        dec = cobs_decode(bytes(self.rx_frame))
                        self.rx_frame.clear()
                        if dec and len(dec) >= 3 and crc8_calc(dec[:-1]) == dec[-1]:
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
                if paused != self.data_paused:
                    self.data_paused = paused
                    self.log(f"[MUX] DATA flow {'PAUSED' if paused else 'RESUMED'} (credit={credit})")
            return
        if ch == CH_CLI:
            self.cli_cb(payload.decode("utf-8", errors="replace"))
        elif ch in (CH_CMD, CH_DATA, CH_KISS):
            targets = [self.cmd_port] if ch == CH_CMD else ([self.data_port] if ch == CH_DATA else [self.kiss_port, self.kiss_vara_port])
            with self.clients_lock:
                for p in targets:
                    c = self.clients.get(p)
                    if c:
                        try:
                            c.sendall(payload)
                        except OSError:
                            pass


class NomadServiceApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("NOMAD Service (v5.1.4)")
        self.root.geometry("980x700")

        self.cdc_link = SerialLink()
        self.dmux_link = SerialLink()
        self.bridge = MuxBridge(self.dmux_link, self.log_dmux, self.log_dmux_raw)
        self.cdc_history = []
        self.cdc_mini_logs = []

        self._build_top_bar()
        self._build_tabs()
        self.refresh_ports()
        self.root.after(40, self._poll_serial)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_top_bar(self):
        top = ttk.Frame(self.root, padding=6)
        top.pack(fill="x")

        # Row 1: Primary COM (USB CDC)
        r1 = ttk.Frame(top)
        r1.pack(fill="x", pady=2)
        ttk.Label(r1, text="Primary COM (USB CDC):", width=24).pack(side="left")
        self.cdc_port_var = tk.StringVar()
        self.cdc_combo = ttk.Combobox(r1, textvariable=self.cdc_port_var, width=40, state="readonly")
        self.cdc_combo.pack(side="left", padx=4)
        self.cdc_baud_var = tk.StringVar(value="115200")
        ttk.Combobox(r1, textvariable=self.cdc_baud_var, values=["115200", "9600", "38400", "57600"], width=8, state="readonly").pack(side="left", padx=2)
        self.btn_cdc_conn = ttk.Button(r1, text="Connect CDC", command=self.toggle_cdc)
        self.btn_cdc_conn.pack(side="left", padx=4)
        ttk.Button(r1, text="Refresh COMs", command=self.refresh_ports).pack(side="left", padx=4)
        self.lbl_cdc_state = ttk.Label(r1, text="Disconnected", foreground="red")
        self.lbl_cdc_state.pack(side="left", padx=8)

        # Row 2: Secondary COM (DMUX / BT)
        r2 = ttk.Frame(top)
        r2.pack(fill="x", pady=2)
        ttk.Label(r2, text="Secondary COM (DMUX/BT):", width=24).pack(side="left")
        self.dmux_port_var = tk.StringVar()
        self.dmux_combo = ttk.Combobox(r2, textvariable=self.dmux_port_var, width=40, state="readonly")
        self.dmux_combo.pack(side="left", padx=4)
        self.dmux_baud_var = tk.StringVar(value="9600")
        ttk.Combobox(r2, textvariable=self.dmux_baud_var, values=["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"], width=8, state="readonly").pack(side="left", padx=2)
        self.dmux_dtr_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(r2, text="DTR", variable=self.dmux_dtr_var).pack(side="left", padx=2)
        self.btn_dmux_conn = ttk.Button(r2, text="Connect DMUX", command=self.toggle_dmux)
        self.btn_dmux_conn.pack(side="left", padx=4)
        self.lbl_dmux_state = ttk.Label(r2, text="Disconnected", foreground="red")
        self.lbl_dmux_state.pack(side="left", padx=8)

    def _build_tabs(self):
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=6, pady=4)
        self.tab_cdc = ttk.Frame(self.nb, padding=8)
        self.tab_dmux = ttk.Frame(self.nb, padding=8)
        self.tab_station = ttk.Frame(self.nb, padding=8)
        self.tab_rndis = ttk.Frame(self.nb, padding=8)
        self.tab_console = ttk.Frame(self.nb, padding=8)
        self.nb.add(self.tab_cdc, text="1. USB CDC")
        self.nb.add(self.tab_dmux, text="2. DMUX COM")
        self.nb.add(self.tab_station, text="3. Station & Settings")
        self.nb.add(self.tab_rndis, text="4. RNDIS Settings")
        self.nb.add(self.tab_console, text="5. Console & Log")

        self._build_tab_cdc()
        self._build_tab_dmux()
        self._build_tab_station()
        self._build_tab_rndis()
        self._build_tab_console()

    def _build_tab_cdc(self):
        f1 = ttk.LabelFrame(self.tab_cdc, text="Modem Mode & Bandwidth", padding=8)
        f1.pack(fill="x", pady=4)
        ttk.Button(f1, text="HF (VARA HF)", command=lambda: self.send_cdc("MODE HF")).pack(side="left", padx=4)
        ttk.Button(f1, text="FM Narrow", command=lambda: self.send_cdc("MODE FM")).pack(side="left", padx=4)
        ttk.Button(f1, text="2G (Data2G)", command=lambda: self.send_cdc("MODE 2G")).pack(side="left", padx=4)
        ttk.Label(f1, text="BW:").pack(side="left", padx=(14, 4))
        for bw in ("500", "1200", "2300", "2750"):
            ttk.Button(f1, text=bw, width=5, command=lambda b=bw: self.send_cdc(f"BW {b}")).pack(side="left", padx=2)
        ttk.Button(f1, text="Query MODE", command=lambda: self.send_cdc("MODE")).pack(side="right", padx=4)

        f2 = ttk.LabelFrame(self.tab_cdc, text="USB / Transport Mode (reboots Teensy)", padding=8)
        f2.pack(fill="x", pady=4)
        ttk.Button(f2, text="RNDIS (USB Ethernet)", command=lambda: self.send_cdc("MODE RNDIS")).pack(side="left", padx=4)
        ttk.Button(f2, text="Multi-COM (3x Serial)", command=lambda: self.send_cdc("MODE MULTICOM")).pack(side="left", padx=4)
        ttk.Button(f2, text="Bluetooth MUX (UART3)", command=self.activate_mux_mode).pack(side="left", padx=4)
        self.auto_mux_bridge_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(f2, text="Auto-start DMUX Bridge on MUX", variable=self.auto_mux_bridge_var).pack(side="left", padx=10)

        f3 = ttk.LabelFrame(self.tab_cdc, text="TX PTT Timers (ms, EEPROM)", padding=8)
        f3.pack(fill="x", pady=4)
        ttk.Label(f3, text="PTT Lead (0..500 ms):").pack(side="left")
        self.ptt_lead_var = tk.StringVar(value="50")
        ttk.Entry(f3, textvariable=self.ptt_lead_var, width=6).pack(side="left", padx=4)
        ttk.Button(f3, text="Set Lead", command=lambda: self.send_cdc(f"PTTLEAD {self.ptt_lead_var.get().strip()}")).pack(side="left", padx=4)
        ttk.Label(f3, text="PTT Tail (0..500 ms):").pack(side="left", padx=(12, 0))
        self.ptt_tail_var = tk.StringVar(value="20")
        ttk.Entry(f3, textvariable=self.ptt_tail_var, width=6).pack(side="left", padx=4)
        ttk.Button(f3, text="Set Tail", command=lambda: self.send_cdc(f"PTTTAIL {self.ptt_tail_var.get().strip()}")).pack(side="left", padx=4)
        ttk.Button(f3, text="Get Timers", command=lambda: self.send_cdc("PTTLEAD")).pack(side="right", padx=4)

        f4 = ttk.LabelFrame(self.tab_cdc, text="VARA VERSION Strings (EEPROM)", padding=8)
        f4.pack(fill="x", pady=4)
        r_hf = ttk.Frame(f4); r_hf.pack(fill="x", pady=2)
        ttk.Label(r_hf, text="HF VERSION:", width=14).pack(side="left")
        self.ver_hf_var = tk.StringVar(value="VARA HF v4.9.0")
        ttk.Entry(r_hf, textvariable=self.ver_hf_var, width=28).pack(side="left", padx=4)
        ttk.Button(r_hf, text="Save HF", command=lambda: self.send_cdc(f"VERSTR HF {self.ver_hf_var.get().strip()}")).pack(side="left", padx=4)
        ttk.Button(r_hf, text="Get VERSTR", command=lambda: self.send_cdc("VERSTR")).pack(side="right", padx=4)

        r_fm = ttk.Frame(f4); r_fm.pack(fill="x", pady=2)
        ttk.Label(r_fm, text="FM VERSION:", width=14).pack(side="left")
        self.ver_fm_var = tk.StringVar(value="VARA FM v4.4.0")
        ttk.Entry(r_fm, textvariable=self.ver_fm_var, width=28).pack(side="left", padx=4)
        ttk.Button(r_fm, text="Save FM", command=lambda: self.send_cdc(f"VERSTR FM {self.ver_fm_var.get().strip()}")).pack(side="left", padx=4)

        r_2g = ttk.Frame(f4); r_2g.pack(fill="x", pady=2)
        ttk.Label(r_2g, text="2G Mode ID:", width=14).pack(side="left")
        self.ver_2g_mode_var = tk.StringVar(value="HF")
        ttk.Combobox(r_2g, textvariable=self.ver_2g_mode_var, values=["HF", "FM", "CUSTOM"], width=10, state="readonly").pack(side="left", padx=4)
        ttk.Label(r_2g, text="Custom (<=18 chars):").pack(side="left", padx=4)
        self.ver_2g_custom_var = tk.StringVar(value="NOMAD 2G v5.0.13")
        ttk.Entry(r_2g, textvariable=self.ver_2g_custom_var, width=22).pack(side="left", padx=4)
        ttk.Button(r_2g, text="Save 2G", command=self.save_ver_2g).pack(side="left", padx=4)
        self._add_cdc_mini_console(self.tab_cdc)

    def _build_tab_dmux(self):
        f_top = ttk.LabelFrame(self.tab_dmux, text="MUX Bridge & Local TCP Demux", padding=8)
        f_top.pack(fill="x", pady=4)
        r1 = ttk.Frame(f_top); r1.pack(fill="x", pady=2)
        ttk.Label(r1, text="Listen IP:").pack(side="left")
        self.mux_ip_var = tk.StringVar(value="127.0.0.1")
        ttk.Entry(r1, textvariable=self.mux_ip_var, width=14).pack(side="left", padx=4)
        ttk.Label(r1, text="CMD:").pack(side="left")
        self.mux_cmd_var = tk.StringVar(value="8300")
        ttk.Entry(r1, textvariable=self.mux_cmd_var, width=6).pack(side="left", padx=2)
        ttk.Label(r1, text="DATA:").pack(side="left")
        self.mux_data_var = tk.StringVar(value="8301")
        ttk.Entry(r1, textvariable=self.mux_data_var, width=6).pack(side="left", padx=2)
        ttk.Label(r1, text="KISS:").pack(side="left")
        self.mux_kiss_var = tk.StringVar(value="8302")
        ttk.Entry(r1, textvariable=self.mux_kiss_var, width=6).pack(side="left", padx=2)
        ttk.Label(r1, text="KISS VARA:").pack(side="left")
        self.mux_kissv_var = tk.StringVar(value="8100")
        ttk.Entry(r1, textvariable=self.mux_kissv_var, width=6).pack(side="left", padx=2)
        self.btn_bridge = ttk.Button(r1, text="Start MUX Bridge", command=self.toggle_bridge)
        self.btn_bridge.pack(side="right", padx=4)

        f_bt = ttk.LabelFrame(self.tab_dmux, text="Bluetooth / UART3 Controls (sent on Primary CDC)", padding=8)
        f_bt.pack(fill="x", pady=4)
        r2 = ttk.Frame(f_bt); r2.pack(fill="x", pady=2)
        ttk.Button(r2, text="MUX STATS", command=lambda: self.send_cdc("MUX STATS")).pack(side="left", padx=3)
        ttk.Button(r2, text="UART3 Status", command=lambda: self.send_cdc("UART3")).pack(side="left", padx=3)
        ttk.Button(r2, text="UART3 ON", command=lambda: self.send_cdc("UART3 ON")).pack(side="left", padx=3)
        ttk.Button(r2, text="TRANSBT ON", command=lambda: self.send_cdc("TRANSBT ON")).pack(side="left", padx=3)
        ttk.Button(r2, text="TRANSBT OFF", command=lambda: self.send_cdc("TRANSBT OFF")).pack(side="left", padx=3)
        ttk.Button(r2, text="BTDBG ON", command=lambda: self.send_cdc("BTDBG ON")).pack(side="left", padx=3)
        ttk.Button(r2, text="BTDBG OFF", command=lambda: self.send_cdc("BTDBG OFF")).pack(side="left", padx=3)

        r3 = ttk.Frame(f_bt); r3.pack(fill="x", pady=2)
        ttk.Label(r3, text="BT Test String:").pack(side="left")
        self.bt_text_var = tk.StringVar(value="HELLO_BT")
        ttk.Entry(r3, textvariable=self.bt_text_var, width=30).pack(side="left", padx=4)
        ttk.Button(r3, text="Send BT <text>", command=lambda: self.send_cdc(f"BT {self.bt_text_var.get()}")).pack(side="left", padx=4)

        f_con = ttk.LabelFrame(self.tab_dmux, text="DMUX / Secondary COM Console", padding=6)
        f_con.pack(fill="both", expand=True, pady=4)
        self.dmux_log = tk.Text(f_con, height=14, bg="#111", fg="#9f9", font=("Consolas", 9))
        self.dmux_log.pack(fill="both", expand=True)
        r4 = ttk.Frame(f_con); r4.pack(fill="x", pady=(4, 0))
        self.dmux_cmd_entry = ttk.Entry(r4)
        self.dmux_cmd_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.dmux_cmd_entry.bind("<Return>", lambda e: self.send_dmux_cli())
        ttk.Button(r4, text="Send", command=self.send_dmux_cli).pack(side="left", padx=(0, 4))
        ttk.Button(r4, text="Select All", command=lambda: self.select_all_text(self.dmux_log)).pack(side="left", padx=(0, 2))
        ttk.Button(r4, text="Copy", command=lambda: self.copy_text(self.dmux_log)).pack(side="left", padx=(0, 2))
        ttk.Button(r4, text="Clear", command=lambda: self.dmux_log.delete("1.0", "end")).pack(side="left")

    def _build_tab_station(self):
        f1 = ttk.LabelFrame(self.tab_station, text="Station Identity", padding=8)
        f1.pack(fill="x", pady=4)
        ttk.Label(f1, text="Callsign:").pack(side="left")
        self.call_var = tk.StringVar()
        ttk.Entry(f1, textvariable=self.call_var, width=14).pack(side="left", padx=4)
        ttk.Button(f1, text="Set MYCALL", command=lambda: self.send_cdc(f"MYCALL {self.call_var.get().strip()}")).pack(side="left", padx=4)
        ttk.Label(f1, text="Grid:").pack(side="left", padx=(12, 0))
        self.grid_var = tk.StringVar()
        ttk.Entry(f1, textvariable=self.grid_var, width=10).pack(side="left", padx=4)
        ttk.Button(f1, text="Set GRID", command=lambda: self.send_cdc(f"GRID {self.grid_var.get().strip()}")).pack(side="left", padx=4)

        f2 = ttk.LabelFrame(self.tab_station, text="Autonomous & ARQ Policies (default OFF)", padding=8)
        f2.pack(fill="x", pady=4)
        for label, cmd, opts in [
            ("AUTOPING:", "AUTOPING", ("OFF", "AUTO", "ON")),
            ("UNATTENDED:", "UNATTENDED", ("OFF", "ON")),
            ("BBS:", "BBS", ("OFF", "AUTO", "ON")),
            ("CW ID:", "CWID", ("OFF", "AUTO")),
            ("GPS -> CDC:", "GPSserial", ("OFF", "SUM", "ON")),
        ]:
            row = ttk.Frame(f2); row.pack(fill="x", pady=2)
            ttk.Label(row, text=label, width=14).pack(side="left")
            for o in opts:
                lbl = o if o else "Status"
                full_cmd = f"{cmd} {o}".strip()
                ttk.Button(row, text=lbl, width=8, command=lambda c=full_cmd: self.send_cdc(c)).pack(side="left", padx=3)

        f3 = ttk.LabelFrame(self.tab_station, text="Audio Gains (0..20) & BUSY Squelch", padding=8)
        f3.pack(fill="x", pady=4)
        r_g = ttk.Frame(f3); r_g.pack(fill="x", pady=2)
        ttk.Label(r_g, text="GAIN IN:").pack(side="left")
        self.gain_in_var = tk.StringVar(value="7")
        ttk.Entry(r_g, textvariable=self.gain_in_var, width=5).pack(side="left", padx=3)
        ttk.Button(r_g, text="Set IN", command=lambda: self.send_cdc(f"GAIN IN {self.gain_in_var.get().strip()}")).pack(side="left", padx=3)
        ttk.Label(r_g, text="GAIN OUT:").pack(side="left", padx=(10, 0))
        self.gain_out_var = tk.StringVar(value="3")
        ttk.Entry(r_g, textvariable=self.gain_out_var, width=5).pack(side="left", padx=3)
        ttk.Button(r_g, text="Set OUT", command=lambda: self.send_cdc(f"GAIN OUT {self.gain_out_var.get().strip()}")).pack(side="left", padx=3)
        ttk.Button(r_g, text="GAIN GET", command=lambda: self.send_cdc("GAIN GET")).pack(side="left", padx=4)
        ttk.Button(r_g, text="GAIN SAVE", command=lambda: self.send_cdc("GAIN SAVE")).pack(side="left", padx=4)
        ttk.Button(r_g, text="Toggle RX Mon (R)", command=lambda: self.send_cdc("R")).pack(side="right", padx=4)

        r_b = ttk.Frame(f3); r_b.pack(fill="x", pady=4)
        ttk.Label(r_b, text="BUSY:").pack(side="left")
        for b in ("OFF", "NORM", "TIGHT"):
            ttk.Button(r_b, text=b, command=lambda v=b: self.send_cdc(f"BUSY {v}")).pack(side="left", padx=3)
        self.busy_db_var = tk.StringVar(value="-46")
        ttk.Entry(r_b, textvariable=self.busy_db_var, width=6).pack(side="left", padx=(10, 3))
        ttk.Button(r_b, text="Set dBFS", command=lambda: self.send_cdc(f"BUSY {self.busy_db_var.get().strip()}")).pack(side="left", padx=3)
        self._add_cdc_mini_console(self.tab_station)

    def _build_tab_rndis(self):
        f1 = ttk.LabelFrame(self.tab_rndis, text="RNDIS IPv4 Configuration (Teensy EEPROM)", padding=8)
        f1.pack(fill="x", pady=4)
        for lbl, var_name, default, cmd in [
            ("Teensy IP:", "rndis_ip_var", "192.168.7.2", "NET IP"),
            ("Host Target IP:", "rndis_host_var", "192.168.7.1", "NET HOST"),
            ("Netmask:", "rndis_mask_var", "255.255.255.0", "NET MASK"),
        ]:
            row = ttk.Frame(f1); row.pack(fill="x", pady=2)
            ttk.Label(row, text=lbl, width=16).pack(side="left")
            v = tk.StringVar(value=default)
            setattr(self, var_name, v)
            ttk.Entry(row, textvariable=v, width=18).pack(side="left", padx=4)
            ttk.Button(row, text=f"Apply {cmd}", command=lambda c=cmd, var=v: self.send_cdc(f"{c} {var.get().strip()}")).pack(side="left", padx=4)

        f2 = ttk.LabelFrame(self.tab_rndis, text="RNDIS TCP Ports (EEPROM, reboot to rebind)", padding=8)
        f2.pack(fill="x", pady=4)
        r_p = ttk.Frame(f2); r_p.pack(fill="x", pady=2)
        self.rndis_cmd_p = tk.StringVar(value="8300")
        self.rndis_data_p = tk.StringVar(value="8301")
        self.rndis_kiss_p = tk.StringVar(value="8302")
        self.rndis_kissv_p = tk.StringVar(value="8100")
        for lbl, v in [("CMD:", self.rndis_cmd_p), ("DATA:", self.rndis_data_p), ("KISS:", self.rndis_kiss_p), ("KISS VARA:", self.rndis_kissv_p)]:
            ttk.Label(r_p, text=lbl).pack(side="left", padx=(6, 2))
            ttk.Entry(r_p, textvariable=v, width=6).pack(side="left", padx=2)
        ttk.Button(r_p, text="Save Ports", command=self.save_rndis_ports).pack(side="left", padx=8)

        f3 = ttk.LabelFrame(self.tab_rndis, text="Network Diagnostics", padding=8)
        f3.pack(fill="x", pady=4)
        ttk.Button(f3, text="NET Status", command=lambda: self.send_cdc("NET")).pack(side="left", padx=4)
        ttk.Button(f3, text="TEST NET", command=lambda: self.send_cdc("TEST NET")).pack(side="left", padx=4)
        ttk.Button(f3, text="PING HOST", command=lambda: self.send_cdc("PING HOST")).pack(side="left", padx=4)
        ttk.Button(f3, text="Reset Defaults (NET RESET)", command=lambda: self.send_cdc("NET RESET")).pack(side="right", padx=4)
        self._add_cdc_mini_console(self.tab_rndis)

    def _add_cdc_mini_console(self, parent):
        f = ttk.LabelFrame(parent, text="USB CDC Response / Log", padding=4)
        f.pack(fill="both", expand=True, pady=(6, 0))
        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=(0, 2))
        txt = tk.Text(f, height=8, bg="#101418", fg="#d8e2ec", font=("Consolas", 9))
        ttk.Button(bar, text="Clear", command=self.clear_cdc_logs).pack(side="right", padx=(2, 0))
        ttk.Button(bar, text="Copy", command=lambda w=txt: self.copy_text(w)).pack(side="right", padx=2)
        ttk.Button(bar, text="Select All", command=lambda w=txt: self.select_all_text(w)).pack(side="right", padx=2)
        txt.pack(fill="both", expand=True)
        self.cdc_mini_logs.append(txt)

    def select_all_text(self, w: tk.Text):
        w.tag_add("sel", "1.0", "end-1c")
        w.focus_set()

    def copy_text(self, w: tk.Text):
        try:
            data = w.get("sel.first", "sel.last")
        except tk.TclError:
            data = w.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(data)

    def clear_cdc_logs(self):
        self.cdc_log.delete("1.0", "end")
        for w in self.cdc_mini_logs:
            w.delete("1.0", "end")

    def _build_tab_console(self):
        bar = ttk.Frame(self.tab_console); bar.pack(fill="x", pady=(0, 4))
        for txt, cmd in [("S (Status)", "S"), ("VER", "VER"), ("DBG ON", "DBG ON"), ("DBG OFF", "DBG OFF"), ("SHOWLOG", "SHOWLOG"), ("?", "?"), ("???", "???")]:
            ttk.Button(bar, text=txt, command=lambda c=cmd: self.send_cdc(c)).pack(side="left", padx=2)
        ttk.Button(bar, text="Clear", command=self.clear_cdc_logs).pack(side="right", padx=2)
        ttk.Button(bar, text="Copy", command=lambda: self.copy_text(self.cdc_log)).pack(side="right", padx=2)
        ttk.Button(bar, text="Select All", command=lambda: self.select_all_text(self.cdc_log)).pack(side="right", padx=2)

        self.cdc_log = tk.Text(self.tab_console, bg="#101418", fg="#d8e2ec", font=("Consolas", 9))
        self.cdc_log.pack(fill="both", expand=True)

        inp = ttk.Frame(self.tab_console); inp.pack(fill="x", pady=(4, 0))
        self.cdc_cmd_entry = ttk.Entry(inp)
        self.cdc_cmd_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.cdc_cmd_entry.bind("<Return>", lambda e: self.send_cdc_entry())
        ttk.Button(inp, text="Send", command=self.send_cdc_entry).pack(side="left")

    def refresh_ports(self):
        ports = list_serial_ports()
        self.cdc_combo["values"] = ports
        self.dmux_combo["values"] = ports
        if ports and not self.cdc_port_var.get():
            self.cdc_port_var.set(ports[0])
        if len(ports) > 1 and not self.dmux_port_var.get():
            self.dmux_port_var.set(ports[1])

    def toggle_cdc(self):
        if self.cdc_link.is_open:
            self.cdc_link.close()
            self.btn_cdc_conn.config(text="Connect CDC")
            self.lbl_cdc_state.config(text="Disconnected", foreground="red")
            return
        port = extract_port_name(self.cdc_port_var.get())
        if not port:
            messagebox.showwarning("NOMAD Service", "Select Primary COM port first.")
            return
        try:
            self.cdc_link.open(port, int(self.cdc_baud_var.get()), True)
            self.btn_cdc_conn.config(text="Disconnect CDC")
            self.lbl_cdc_state.config(text=f"Connected ({port})", foreground="green")
        except Exception as exc:
            messagebox.showerror("CDC Error", str(exc))

    def toggle_dmux(self):
        if self.dmux_link.is_open:
            self.bridge.stop()
            self.btn_bridge.config(text="Start MUX Bridge")
            self.dmux_link.close()
            self.btn_dmux_conn.config(text="Connect DMUX")
            self.lbl_dmux_state.config(text="Disconnected", foreground="red")
            return
        port = extract_port_name(self.dmux_port_var.get())
        if not port:
            messagebox.showwarning("NOMAD Service", "Select Secondary COM port first.")
            return
        try:
            self.dmux_link.open(port, int(self.dmux_baud_var.get()), self.dmux_dtr_var.get())
            self.btn_dmux_conn.config(text="Disconnect DMUX")
            self.lbl_dmux_state.config(text=f"Connected ({port})", foreground="green")
        except Exception as exc:
            messagebox.showerror("DMUX Error", str(exc))

    def activate_mux_mode(self):
        self.send_cdc("MODE MUX")
        if self.auto_mux_bridge_var.get() and self.dmux_link.is_open and not self.bridge.running:
            self.root.after(1500, self.start_bridge_if_needed)

    def start_bridge_if_needed(self):
        if self.dmux_link.is_open and not self.bridge.running:
            self.toggle_bridge()

    def toggle_bridge(self):
        if self.bridge.running:
            self.bridge.stop()
            self.btn_bridge.config(text="Start MUX Bridge")
            return
        if not self.dmux_link.is_open:
            messagebox.showwarning("MUX Bridge", "Connect Secondary COM (DMUX/BT) first.")
            return
        try:
            self.bridge.start(
                self.mux_ip_var.get().strip(),
                int(self.mux_cmd_var.get()),
                int(self.mux_data_var.get()),
                int(self.mux_kiss_var.get()),
                int(self.mux_kissv_var.get()),
            )
            self.btn_bridge.config(text="Stop MUX Bridge")
        except Exception as exc:
            messagebox.showerror("MUX Bridge Error", str(exc))

    def save_ver_2g(self):
        m = self.ver_2g_mode_var.get()
        if m == "CUSTOM":
            txt = self.ver_2g_custom_var.get().strip()[:18]
            self.send_cdc(f"VERSTR 2G CUSTOM {txt}")
        else:
            self.send_cdc(f"VERSTR 2G {m}")

    def save_rndis_ports(self):
        self.send_cdc(
            f"NET PORTS {self.rndis_cmd_p.get().strip()} {self.rndis_data_p.get().strip()} "
            f"{self.rndis_kiss_p.get().strip()} {self.rndis_kissv_p.get().strip()}"
        )

    def send_cdc(self, cmd: str):
        if not self.cdc_link.is_open:
            self.log_cdc(f"[LOCAL] Not connected (skipped: {cmd})\n")
            return
        self.cdc_link.write((cmd + "\n").encode("utf-8"))

    def send_cdc_entry(self):
        cmd = self.cdc_cmd_entry.get().strip()
        if cmd:
            self.cdc_cmd_entry.delete(0, "end")
            self.send_cdc(cmd)

    def send_dmux_cli(self):
        cmd = self.dmux_cmd_entry.get().strip()
        if not cmd:
            return
        self.dmux_cmd_entry.delete(0, "end")
        if self.bridge.running:
            self.bridge.send_mux(CH_CLI, (cmd + "\n").encode("utf-8"))
        elif self.dmux_link.is_open:
            self.dmux_link.write((cmd + "\n").encode("utf-8"))

    def log_cdc(self, text: str):
        self.cdc_log.insert("end", text)
        self.cdc_log.see("end")
        for w in self.cdc_mini_logs:
            w.insert("end", text)
            w.see("end")

    def log_dmux(self, msg: str):
        self.root.after(0, lambda: (self.dmux_log.insert("end", msg + "\n"), self.dmux_log.see("end")))

    def log_dmux_raw(self, text: str):
        self.root.after(0, lambda: (self.dmux_log.insert("end", text), self.dmux_log.see("end")))

    def _poll_serial(self):
        if self.cdc_link.is_open:
            chunk = self.cdc_link.read_chunk()
            if chunk:
                self.log_cdc(chunk.decode("utf-8", errors="replace"))
        if self.dmux_link.is_open and not self.bridge.running:
            chunk = self.dmux_link.read_chunk()
            if chunk:
                self.dmux_log.insert("end", chunk.decode("utf-8", errors="replace"))
                self.dmux_log.see("end")
        self.root.after(30, self._poll_serial)

    def _on_close(self):
        self.bridge.stop()
        self.cdc_link.close()
        self.dmux_link.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    NomadServiceApp(root)
    root.mainloop()
