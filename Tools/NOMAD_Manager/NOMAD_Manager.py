#!/usr/bin/env python3
"""
NOMAD TNC Manager (v5.1.2) — Cross-platform GUI + Serial MUX TCP Bridge.
Uses pyserial if available, with a pure-stdlib termios/glob fallback on Linux/macOS.
"""

import glob
import os
import re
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
MGMT_PONG      = 0x7F

FLAG_SINGLE = 0x05
FLAG_START  = 0x01
FLAG_MORE   = 0x02
FLAG_END    = 0x04
MUX_MAX_PAY = 240
PORT_TO_CH  = {8300: CH_CMD, 8301: CH_DATA, 8302: CH_KISS, 8100: CH_KISS}


def crc8_calc(data: bytes) -> int:
    crc = 0
    for byte in data:
        crc ^= byte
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

try:
    import serial
    import serial.tools.list_ports
    HAS_PYSERIAL = True
except ImportError:
    HAS_PYSERIAL = False
    if os.name == "posix":
        import fcntl
        import select
        import struct
        import termios


class PosixRawSerial:
    """Minimal zero-dependency POSIX serial wrapper (Linux / macOS fallback)."""

    def __init__(self, device: str, baud: int = 115200, dtr: bool = False, rts: bool = False):
        self.fd = os.open(device, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attrs = termios.tcgetattr(self.fd)
        attrs[0] = 0  # iflag
        attrs[1] = 0  # oflag
        attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL  # cflag
        attrs[3] = 0  # lflag
        speed = getattr(termios, f"B{baud}", termios.B115200)
        attrs[4] = speed
        attrs[5] = speed
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        self.set_dtr(dtr)
        self.set_rts(rts)

    def _set_modem_bit(self, bit: int, on: bool):
        TIOCMBIS = getattr(termios, "TIOCMBIS", 0x5416)
        TIOCMBIC = getattr(termios, "TIOCMBIC", 0x5417)
        try:
            fcntl.ioctl(self.fd, TIOCMBIS if on else TIOCMBIC, struct.pack("I", bit))
        except OSError:
            pass

    def set_dtr(self, on: bool):
        self._set_modem_bit(getattr(termios, "TIOCM_DTR", 0x002), on)

    def set_rts(self, on: bool):
        self._set_modem_bit(getattr(termios, "TIOCM_RTS", 0x004), on)

    def write(self, data: bytes):
        os.write(self.fd, data)

    def read_available(self) -> bytes:
        r, _, _ = select.select([self.fd], [], [], 0)
        if r:
            try:
                return os.read(self.fd, 4096)
            except BlockingIOError:
                return b""
        return b""

    def close(self):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None


def list_serial_ports():
    if HAS_PYSERIAL:
        names = {p.device for p in serial.tools.list_ports.comports()}
    elif sys.platform == "darwin":
        names = set(glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/cu.usbserial*") + glob.glob("/dev/cu.SLAB*"))
    else:
        names = set(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))

    def sort_key(s: str):
        m = re.search(r"(\d+)$", s)
        return (re.sub(r"\d+$", "", s), int(m.group(1)) if m else 9999)

    return sorted(names, key=sort_key)


class NomadManagerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NOMAD TNC Manager (v5.1.2)")
        self.geometry("840x600")
        self.minsize(780, 540)

        self.port = None
        self.rx_buf = ""
        self.cobs_buf = bytearray()
        self.mux_active = False
        self.mux_stop_ev = threading.Event()
        self.mux_tx_lock = threading.Lock()
        self.mux_tx_seq = [0] * 6
        self.tcp_lock = threading.Lock()
        self.tcp_clients = {}
        self.reading_bbs_list = False
        self.reading_bbs_msg = False
        self.bbs_msg_lines = []

        self._build_ui()
        self.refresh_ports()
        self.after(50, self._poll_serial)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")

        ttk.Label(top, text="CLI Port:").pack(side="left")
        self.cmb_port = ttk.Combobox(top, state="readonly", width=22)
        self.cmb_port.pack(side="left", padx=4)

        ttk.Label(top, text="Baud:").pack(side="left")
        self.var_baud = tk.StringVar(value="115200")
        self.cmb_baud = ttk.Combobox(
            top,
            textvariable=self.var_baud,
            values=("9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"),
            width=8,
        )
        self.cmb_baud.pack(side="left", padx=4)

        ttk.Button(top, text="Refresh", command=self.refresh_ports).pack(side="left", padx=2)
        self.btn_connect = ttk.Button(top, text="Connect", command=self.toggle_connect)
        self.btn_connect.pack(side="left", padx=2)
        self.btn_sync = ttk.Button(top, text="Sync Settings", command=self.sync_all, state="disabled")
        self.btn_sync.pack(side="left", padx=2)
        self.btn_mux = ttk.Button(top, text="MUX Bridge", command=self.toggle_mux_bridge, state="disabled")
        self.btn_mux.pack(side="left", padx=2)

        self.var_dtr = tk.BooleanVar(value=False)
        self.var_rts = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="DTR", variable=self.var_dtr, command=self._apply_dtr).pack(side="left", padx=4)
        ttk.Checkbutton(top, text="RTS", variable=self.var_rts, command=self._apply_rts).pack(side="left", padx=2)

        self.lbl_status = ttk.Label(top, text="Disconnected", foreground="red")
        self.lbl_status.pack(side="left", padx=8)

        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=6, pady=6)
        self.tabs = tabs

        self.tab_settings = ttk.Frame(tabs, padding=8)
        self.tab_bbs = ttk.Frame(tabs, padding=8)
        self.tab_console = ttk.Frame(tabs, padding=8)
        tabs.add(self.tab_settings, text="Station & Settings")
        tabs.add(self.tab_bbs, text="BBS Manager")
        tabs.add(self.tab_console, text="Console & Log")

        self._build_settings_tab()
        self._build_bbs_tab()
        self._build_console_tab()

    def _build_settings_tab(self):
        grid = ttk.Frame(self.tab_settings)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        # Station Identity
        g1 = ttk.LabelFrame(grid, text="Station Identity", padding=8)
        g1.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        ttk.Label(g1, text="MYCALL:").grid(row=0, column=0, sticky="w")
        self.var_call = tk.StringVar()
        ttk.Entry(g1, textvariable=self.var_call, width=16).grid(row=0, column=1, padx=4, pady=2)
        ttk.Button(g1, text="Set", command=lambda: self._send_if(self.var_call.get(), "MYCALL")).grid(row=0, column=2)

        ttk.Label(g1, text="GRID:").grid(row=1, column=0, sticky="w")
        self.var_grid = tk.StringVar()
        ttk.Entry(g1, textvariable=self.var_grid, width=16).grid(row=1, column=1, padx=4, pady=2)
        ttk.Button(g1, text="Set", command=lambda: self._send_if(self.var_grid.get(), "GRID")).grid(row=1, column=2)

        # Modem & USB
        g2 = ttk.LabelFrame(grid, text="Modem & USB Mode", padding=8)
        g2.grid(row=0, column=1, sticky="nsew", padx=4, pady=4)
        ttk.Label(g2, text="Modem:").grid(row=0, column=0, sticky="w")
        self.var_modem = tk.StringVar()
        ttk.Combobox(g2, textvariable=self.var_modem, values=["HF", "FM", "2G"], state="readonly", width=14).grid(row=0, column=1, padx=4, pady=2)
        ttk.Button(g2, text="Apply", command=lambda: self._send_if(self.var_modem.get(), "MODE")).grid(row=0, column=2)

        ttk.Label(g2, text="Transport:").grid(row=1, column=0, sticky="w")
        self.var_usb = tk.StringVar()
        ttk.Combobox(g2, textvariable=self.var_usb, values=["RNDIS", "MULTICOM", "MUX"], state="readonly", width=14).grid(row=1, column=1, padx=4, pady=2)
        ttk.Button(g2, text="Apply (Reboot)", command=self._apply_usb).grid(row=1, column=2)

        # Standalone & BUSY
        g3 = ttk.LabelFrame(grid, text="Standalone & BUSY Squelch", padding=8)
        g3.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        self.var_autoping = tk.StringVar()
        self.var_unatt = tk.StringVar()
        self.var_bbs_mode = tk.StringVar()
        self.var_busy = tk.StringVar()

        for r, (lbl, var, vals, cmd) in enumerate([
            ("AUTOPING:", self.var_autoping, ["AUTO", "ON", "OFF"], "AUTOPING"),
            ("UNATTENDED:", self.var_unatt, ["OFF", "ON"], "UNATTENDED"),
            ("BBS Mode:", self.var_bbs_mode, ["AUTO", "ON", "OFF"], "BBS"),
        ]):
            ttk.Label(g3, text=lbl).grid(row=r, column=0, sticky="w")
            ttk.Combobox(g3, textvariable=var, values=vals, state="readonly", width=12).grid(row=r, column=1, padx=4, pady=2)
            ttk.Button(g3, text="Set", command=lambda v=var, c=cmd: self._send_if(v.get(), c)).grid(row=r, column=2)

        ttk.Label(g3, text="BUSY Gate:").grid(row=3, column=0, sticky="w")
        ttk.Combobox(g3, textvariable=self.var_busy, values=["NORM", "TIGHT", "OFF", "-50", "-40", "-35"], width=12).grid(row=3, column=1, padx=4, pady=2)
        ttk.Button(g3, text="Set", command=lambda: self._send_if(self.var_busy.get(), "BUSY")).grid(row=3, column=2)

        # Timers & Audio Gains
        g4 = ttk.LabelFrame(grid, text="Timers & Audio Gains", padding=8)
        g4.grid(row=1, column=1, sticky="nsew", padx=4, pady=4)
        self.var_beacon = tk.IntVar(value=10)
        self.var_bcast = tk.IntVar(value=15)
        self.var_gain_in = tk.IntVar(value=7)
        self.var_gain_out = tk.IntVar(value=3)

        ttk.Label(g4, text="BEACON (min):").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(g4, from_=0, to=1440, textvariable=self.var_beacon, width=8).grid(row=0, column=1, padx=4, pady=2)
        ttk.Button(g4, text="Set", width=6, command=lambda: self.send_cli(f"BEACON INT {self.var_beacon.get()}")).grid(row=0, column=2)
        ttk.Button(g4, text="TX Now", width=8, command=lambda: self.send_cli("BEACON")).grid(row=0, column=3, padx=2)

        ttk.Label(g4, text="BCAST (min):").grid(row=1, column=0, sticky="w")
        ttk.Spinbox(g4, from_=0, to=1440, textvariable=self.var_bcast, width=8).grid(row=1, column=1, padx=4, pady=2)
        ttk.Button(g4, text="Set", width=6, command=lambda: self.send_cli(f"BCAST INT {self.var_bcast.get()}")).grid(row=1, column=2)
        ttk.Button(g4, text="TX Now", width=8, command=lambda: self.send_cli("BCAST")).grid(row=1, column=3, padx=2)

        ttk.Label(g4, text="GAIN IN (0..20):").grid(row=2, column=0, sticky="w")
        ttk.Spinbox(g4, from_=0, to=20, textvariable=self.var_gain_in, width=8).grid(row=2, column=1, padx=4, pady=2)
        ttk.Button(g4, text="Set", width=6, command=lambda: self.send_cli(f"GAIN IN {self.var_gain_in.get()}")).grid(row=2, column=2)

        ttk.Label(g4, text="GAIN OUT (0..20):").grid(row=3, column=0, sticky="w")
        ttk.Spinbox(g4, from_=0, to=20, textvariable=self.var_gain_out, width=8).grid(row=3, column=1, padx=4, pady=2)
        ttk.Button(g4, text="Set", width=6, command=lambda: self.send_cli(f"GAIN OUT {self.var_gain_out.get()}")).grid(row=3, column=2)
        ttk.Button(g4, text="Save Gains", command=lambda: self.send_cli("GAIN SAVE")).grid(row=2, column=3, rowspan=2, sticky="ns", padx=2, pady=2)

        # Quick Actions
        g5 = ttk.LabelFrame(grid, text="Broadcast Text & Quick Actions", padding=8)
        g5.grid(row=2, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        row1 = ttk.Frame(g5)
        row1.pack(fill="x", pady=2)
        ttk.Label(row1, text="BCAST MSG:").pack(side="left")
        self.var_bcast_msg = tk.StringVar()
        ttk.Entry(row1, textvariable=self.var_bcast_msg).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(row1, text="Save Msg", command=lambda: self._send_if(self.var_bcast_msg.get(), "BCAST MSG")).pack(side="left")

        row2 = ttk.Frame(g5)
        row2.pack(fill="x", pady=4)
        for txt, cmd, sw in [
            ("SHOWLOG", "SHOWLOG", True),
            ("CWID", "CWID", False),
            ("Status (S)", "S", True),
            ("NET", "NET", True),
            ("VER", "VER", True),
        ]:
            ttk.Button(row2, text=txt, command=lambda c=cmd, s=sw: self._quick(c, s)).pack(side="left", padx=2)

    def _build_bbs_tab(self):
        bar = ttk.Frame(self.tab_bbs)
        bar.pack(fill="x", pady=2)
        ttk.Button(bar, text="Refresh List", command=lambda: self.send_cli("BBS LIST")).pack(side="left", padx=2)
        ttk.Button(bar, text="Read Selected", command=self._bbs_read).pack(side="left", padx=2)
        ttk.Button(bar, text="Delete Selected", command=self._bbs_del).pack(side="left", padx=2)
        ttk.Button(bar, text="Clear All", command=self._bbs_clear).pack(side="right", padx=2)

        self.lst_bbs = tk.Listbox(self.tab_bbs, height=7, font=("Courier", 10))
        self.lst_bbs.pack(fill="x", pady=4)
        self.lst_bbs.bind("<Double-Button-1>", lambda _e: self._bbs_read())

        self.txt_bbs_body = tk.Text(self.tab_bbs, height=8, state="disabled", font=("Courier", 10))
        self.txt_bbs_body.pack(fill="both", expand=True, pady=4)

        gp = ttk.LabelFrame(self.tab_bbs, text="Post New BBS Message", padding=8)
        gp.pack(fill="x", pady=4)
        r1 = ttk.Frame(gp)
        r1.pack(fill="x", pady=2)
        ttk.Label(r1, text="To:").pack(side="left")
        self.var_post_to = tk.StringVar(value="ALL")
        ttk.Entry(r1, textvariable=self.var_post_to, width=14).pack(side="left", padx=4)
        ttk.Label(r1, text="Subject:").pack(side="left")
        self.var_post_subj = tk.StringVar()
        ttk.Entry(r1, textvariable=self.var_post_subj).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(r1, text="Post Message", command=self._bbs_post).pack(side="left")

        r2 = ttk.Frame(gp)
        r2.pack(fill="x", pady=2)
        ttk.Label(r2, text="Body:").pack(side="left", anchor="n")
        self.txt_post_body = tk.Text(r2, height=3)
        self.txt_post_body.pack(side="left", fill="x", expand=True, padx=4)

    def _build_console_tab(self):
        self.txt_console = tk.Text(self.tab_console, state="disabled", font=("Courier", 10))
        self.txt_console.pack(fill="both", expand=True, pady=4)
        bot = ttk.Frame(self.tab_console)
        bot.pack(fill="x")
        self.var_raw = tk.StringVar()
        ent = ttk.Entry(bot, textvariable=self.var_raw)
        ent.pack(side="left", fill="x", expand=True, padx=2)
        ent.bind("<Return>", lambda _e: self._send_raw())
        ttk.Button(bot, text="Send", command=self._send_raw).pack(side="left", padx=2)
        ttk.Button(bot, text="DBG ON", command=lambda: self.send_cli("DBG ON")).pack(side="left", padx=2)
        ttk.Button(bot, text="DBG OFF", command=lambda: self.send_cli("DBG OFF")).pack(side="left", padx=2)
        ttk.Button(bot, text="Copy All", command=self._copy_console).pack(side="left", padx=2)
        ttk.Button(bot, text="Clear", command=self._clear_console).pack(side="left", padx=2)

    def _append_console(self, text: str):
        self.txt_console.config(state="normal")
        self.txt_console.insert("end", text)
        self.txt_console.see("end")
        self.txt_console.config(state="disabled")

    def _copy_console(self):
        txt = self.txt_console.get("1.0", "end-1c")
        if txt:
            self.clipboard_clear()
            self.clipboard_append(txt)

    def _clear_console(self):
        self.txt_console.config(state="normal")
        self.txt_console.delete("1.0", "end")
        self.txt_console.config(state="disabled")

    def refresh_ports(self):
        cur = self.cmb_port.get()
        ports = list_serial_ports()
        self.cmb_port["values"] = ports
        if cur in ports:
            self.cmb_port.set(cur)
        elif ports:
            self.cmb_port.set(ports[0])

    def _apply_dtr(self):
        if self.port:
            if HAS_PYSERIAL:
                self.port.dtr = self.var_dtr.get()
            else:
                self.port.set_dtr(self.var_dtr.get())

    def _apply_rts(self):
        if self.port:
            if HAS_PYSERIAL:
                self.port.rts = self.var_rts.get()
            else:
                self.port.set_rts(self.var_rts.get())

    def toggle_connect(self):
        if self.port:
            self._close_port()
            return
        pname = self.cmb_port.get()
        if not pname:
            return
        try:
            baud = int(self.var_baud.get().strip())
            if baud <= 0:
                raise ValueError("Baudrate must be positive")
        except ValueError:
            messagebox.showerror("Invalid Baudrate", "Enter a valid positive integer baudrate (e.g. 9600, 115200).")
            return
        try:
            if HAS_PYSERIAL:
                sp = serial.Serial()
                sp.port = pname
                sp.baudrate = baud
                sp.timeout = 0
                sp.dtr = self.var_dtr.get()
                sp.rts = self.var_rts.get()
                sp.open()
                self.port = sp
            elif os.name == "posix":
                self.port = PosixRawSerial(pname, baud, self.var_dtr.get(), self.var_rts.get())
            else:
                messagebox.showerror("Missing pyserial", "Install pyserial (`pip install pyserial`).")
                return
            self.btn_connect.config(text="Disconnect")
            self.btn_sync.config(state="normal")
            self.btn_mux.config(state="normal")
            self.lbl_status.config(text=f"Connected ({pname} @ {baud})", foreground="green")
            self.sync_all()
        except Exception as exc:
            messagebox.showerror("Connection Error", str(exc))

    def _close_port(self):
        self._stop_mux_bridge()
        if self.port:
            try:
                self.port.close()
            except Exception:
                pass
            self.port = None
        self.btn_connect.config(text="Connect")
        self.btn_sync.config(state="disabled")
        self.btn_mux.config(state="disabled")
        self.lbl_status.config(text="Disconnected", foreground="red")

    def send_cli(self, cmd: str):
        if not self.port:
            messagebox.showinfo("Not Connected", "Please connect to the NOMAD CLI serial port first.")
            return
        try:
            if self.mux_active:
                self._mux_send_frame(CH_CLI, (cmd + "\n").encode("utf-8"))
            else:
                self.port.write((cmd + "\n").encode("utf-8"))
            self._append_console(f"> {cmd}\n")
        except Exception as exc:
            messagebox.showerror("Write Error", str(exc))

    def _mux_send_frame(self, ch: int, payload: bytes):
        if not self.port:
            return
        if not payload:
            self._mux_send_chunk(ch, FLAG_SINGLE, b"")
            return
        offset = 0
        total = len(payload)
        while offset < total:
            chunk = payload[offset : offset + MUX_MAX_PAY]
            flags = (FLAG_START if offset == 0 else 0) | (FLAG_MORE if offset + len(chunk) < total else FLAG_END)
            self._mux_send_chunk(ch, flags, chunk)
            offset += len(chunk)

    def _mux_send_chunk(self, ch: int, flags: int, chunk: bytes):
        with self.mux_tx_lock:
            seq = self.mux_tx_seq[ch] if ch < 6 else 0
            if ch < 6:
                self.mux_tx_seq[ch] = (self.mux_tx_seq[ch] + 1) & 0xFF
            body = bytes([ch, seq, flags]) + chunk
            pkt = cobs_encode(body + bytes([crc8_calc(body)])) + b"\x00"
            if self.port:
                self.port.write(pkt)

    def toggle_mux_bridge(self):
        if self.mux_active:
            self._stop_mux_bridge()
        else:
            self._start_mux_bridge()

    def _start_mux_bridge(self):
        if not self.port or self.mux_active:
            return
        self.var_dtr.set(True)
        self._apply_dtr()
        self.cobs_buf.clear()
        self.rx_buf = ""
        self.mux_stop_ev.clear()
        self.mux_active = True
        self.btn_mux.config(text="Stop MUX")
        self.lbl_status.config(text=f"MUX Bridge ({self.cmb_port.get()})", foreground="blue")
        self._mux_send_frame(CH_MGMT, bytes([MGMT_HELLO]))
        self._append_console("[MUX] Bridge started: 127.0.0.1:8300/8301/8302/8100 (CH 0x04 CLI active)\n")
        threading.Thread(target=self._mux_ka_loop, daemon=True).start()
        for p in (8300, 8301, 8302, 8100):
            threading.Thread(target=self._mux_tcp_server, args=(p,), daemon=True).start()

    def _stop_mux_bridge(self):
        if not self.mux_active:
            return
        try:
            self._mux_send_frame(CH_MGMT, bytes([MGMT_OFF]))
        except Exception:
            pass
        self.mux_active = False
        self.mux_stop_ev.set()
        with self.tcp_lock:
            for s in list(self.tcp_clients.values()):
                try:
                    s.close()
                except Exception:
                    pass
            self.tcp_clients.clear()
        self.btn_mux.config(text="MUX Bridge")
        if self.port:
            self.lbl_status.config(text=f"Connected ({self.cmb_port.get()})", foreground="green")
        self._append_console("[MUX] Bridge stopped -> CLI mode\n")

    def _mux_ka_loop(self):
        while not self.mux_stop_ev.is_set() and self.mux_active:
            try:
                self._mux_send_frame(CH_MGMT, bytes([MGMT_KEEPALIVE]))
            except Exception:
                break
            time.sleep(1.0)

    def _mux_tcp_server(self, port: int):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind(("127.0.0.1", port))
            srv.listen(2)
            srv.settimeout(0.5)
        except Exception as exc:
            self.after(0, lambda e=exc, p=port: self._append_console(f"[MUX TCP :{p}] Bind error: {e}\n"))
            return
        ch = PORT_TO_CH[port]
        while not self.mux_stop_ev.is_set() and self.mux_active:
            try:
                conn, _addr = srv.accept()
            except socket.timeout:
                continue
            except Exception:
                break
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            conn.settimeout(0.5)
            with self.tcp_lock:
                old = self.tcp_clients.get(port)
                self.tcp_clients[port] = conn
            if old:
                try:
                    old.close()
                except Exception:
                    pass
            self._mux_send_frame(CH_MGMT, bytes([MGMT_TCP_CONN, port & 0xFF, (port >> 8) & 0xFF]))
            self.after(0, lambda p=port: self._append_console(f"[MUX TCP :{p}] Client connected\n"))
            try:
                while not self.mux_stop_ev.is_set() and self.mux_active:
                    try:
                        data = conn.recv(2048)
                    except socket.timeout:
                        continue
                    if not data:
                        break
                    self._mux_send_frame(ch, data)
            except Exception:
                pass
            finally:
                with self.tcp_lock:
                    if self.tcp_clients.get(port) is conn:
                        del self.tcp_clients[port]
                try:
                    conn.close()
                except Exception:
                    pass
                if self.mux_active:
                    self._mux_send_frame(CH_MGMT, bytes([MGMT_TCP_DISC, port & 0xFF, (port >> 8) & 0xFF]))
                    self.after(0, lambda p=port: self._append_console(f"[MUX TCP :{p}] Client disconnected\n"))
        try:
            srv.close()
        except Exception:
            pass

    def _mux_send_to_tcp(self, port: int, data: bytes):
        with self.tcp_lock:
            sock = self.tcp_clients.get(port)
        if sock:
            try:
                sock.sendall(data)
            except Exception:
                pass

    def _send_if(self, val: str, prefix: str):
        v = val.strip()
        if v:
            self.send_cli(f"{prefix} {v}")

    def _apply_usb(self):
        u = self.var_usb.get()
        if u and messagebox.askyesno("Confirm", "Changing USB mode will reboot NOMAD. Continue?"):
            self.send_cli(f"MODE {u}")

    def _quick(self, cmd: str, switch_console: bool):
        self.send_cli(cmd)
        if switch_console:
            self.tabs.select(self.tab_console)

    def sync_all(self):
        def worker():
            for c in ["MYCALL", "GRID", "MODE", "AUTOPING", "UNATTENDED", "BBS", "BUSY", "GAIN GET", "BBS LIST"]:
                if not self.port:
                    break
                self.after(0, lambda cmd=c: self.send_cli(cmd))
                time.sleep(0.05)

        threading.Thread(target=worker, daemon=True).start()

    def _poll_serial(self):
        if self.port:
            try:
                data = self.port.read(4096) if HAS_PYSERIAL else self.port.read_available()
                if data:
                    if self.mux_active:
                        for b in data:
                            if b == 0:
                                if self.cobs_buf:
                                    dec = cobs_decode(bytes(self.cobs_buf))
                                    self.cobs_buf.clear()
                                    if dec and len(dec) >= 4 and crc8_calc(dec[:-1]) == dec[-1]:
                                        ch, pay = dec[0], dec[3:-1]
                                        if ch == CH_MGMT:
                                            if len(pay) >= 3 and pay[0] == MGMT_CREDIT:
                                                credit = pay[1] | (pay[2] << 8)
                                                paused = (credit == 0)
                                                if paused != self.mux_data_paused:
                                                    self.mux_data_paused = paused
                                                    self.after(0, lambda p=paused, c=credit: self._append_console(
                                                        f"[MUX] DATA flow {'PAUSED' if p else 'RESUMED'} (credit={c})\n"
                                                    ))
                                        elif ch == CH_CLI:
                                            self.rx_buf += pay.decode("utf-8", errors="replace")
                                            while "\n" in self.rx_buf:
                                                line, self.rx_buf = self.rx_buf.split("\n", 1)
                                                self._process_line(line.rstrip("\r"))
                                        elif ch == CH_CMD:
                                            self._mux_send_to_tcp(8300, pay)
                                        elif ch == CH_DATA:
                                            self._mux_send_to_tcp(8301, pay)
                                        elif ch == CH_KISS:
                                            self._mux_send_to_tcp(8302, pay)
                                            self._mux_send_to_tcp(8100, pay)
                            else:
                                self.cobs_buf.append(b)
                    else:
                        self.rx_buf += data.decode("utf-8", errors="replace")
                        while "\n" in self.rx_buf:
                            line, self.rx_buf = self.rx_buf.split("\n", 1)
                            self._process_line(line.rstrip("\r"))
            except Exception:
                self._close_port()
        self.after(15 if self.mux_active else 50, self._poll_serial)

    def _process_line(self, line: str):
        self._append_console(line + "\n")

        if m := re.search(r"Station\s*:\s*(\S+).*Grid:\s*(\S+)", line):
            self.var_call.set(m.group(1))
            self.var_grid.set(m.group(2))
        if m := re.search(r"Mode\s*:\s*(HF|FM|2G)\b.*USB:\s*(RNDIS|MULTICOM)", line):
            self.var_modem.set(m.group(1))
            self.var_usb.set(m.group(2))
        if m := re.search(r"AUTOPING=(ON|OFF|AUTO)", line):
            self.var_autoping.set(m.group(1))
        if m := re.search(r"UNATTENDED=(ON|OFF)", line):
            self.var_unatt.set(m.group(1))
        if m := re.search(r"BBS=(ON|OFF|AUTO)", line):
            self.var_bbs_mode.set(m.group(1))
        if m := re.search(r"^\[STATION\]\s+MYCALL\s*=\s*(\S+)", line):
            self.var_call.set(m.group(1))
        if m := re.search(r"^\[STATION\]\s+GRID\s*=\s*(\S+)", line):
            self.var_grid.set("" if m.group(1) == "(unset)" else m.group(1))
        if m := re.search(r"^\[MODE\]\s+Modem:\s*(HF|FM|2G)\s*\|\s*(?:USB|Transport):\s*(RNDIS|MULTICOM|Multi-COM|Serial MUX|MUX)", line):
            self.var_modem.set(m.group(1))
            t = m.group(2)
            self.var_usb.set("MUX" if "MUX" in t else ("MULTICOM" if "MULTI" in t.upper() else "RNDIS"))
        if m := re.search(r"^\[AUTOPING\]\s+(ON|OFF|AUTO)\b", line):
            self.var_autoping.set(m.group(1))
        if m := re.search(r"^\[UNATTENDED\]\s+(ON|OFF)\b", line):
            self.var_unatt.set(m.group(1))
        if m := re.search(r"^\[BBS\]\s+(ON|OFF|AUTO)\b", line):
            self.var_bbs_mode.set(m.group(1))
        if m := re.search(r"^\[BUSY\]\s+(NORM|TIGHT|OFF|CUSTOM)\b", line):
            if m.group(1) == "CUSTOM" and (m2 := re.search(r"\((-?\d+)\s*dBFS\)", line)):
                self.var_busy.set(m2.group(1))
            else:
                self.var_busy.set(m.group(1))
        if m := re.search(r"^\[GAIN\]\s+IN\s+(\d+).*OUT\s+(\d+)", line):
            self.var_gain_in.set(max(0, min(20, int(m.group(1)))))
            self.var_gain_out.set(max(0, min(20, int(m.group(2)))))

        if line.startswith("--- BBS Messages ---"):
            self.reading_bbs_list = True
            self.lst_bbs.delete(0, "end")
            return
        if self.reading_bbs_list:
            if line.startswith("--- Total:"):
                self.reading_bbs_list = False
                if self.lst_bbs.size() == 0:
                    self.lst_bbs.insert("end", "(empty - 0 messages)")
            elif line.strip() and line.strip() != "(empty)":
                self.lst_bbs.insert("end", line.strip())
            return

        if re.match(r"^--- #\d+ ", line):
            self.reading_bbs_msg = True
            self.bbs_msg_lines = [line]
            return
        if self.reading_bbs_msg:
            if line.startswith("--- End ---"):
                self.reading_bbs_msg = False
                self.txt_bbs_body.config(state="normal")
                self.txt_bbs_body.delete("1.0", "end")
                self.txt_bbs_body.insert("1.0", "\n".join(self.bbs_msg_lines))
                self.txt_bbs_body.config(state="disabled")
            else:
                self.bbs_msg_lines.append(line)

    def _selected_bbs_id(self):
        sel = self.lst_bbs.curselection()
        if not sel:
            return None
        txt = self.lst_bbs.get(sel[0])
        m = re.search(r"#(\d+)", txt)
        return m.group(1) if m else None

    def _bbs_read(self):
        mid = self._selected_bbs_id()
        if mid:
            self.send_cli(f"BBS READ {mid}")

    def _bbs_del(self):
        mid = self._selected_bbs_id()
        if mid:
            self.send_cli(f"BBS DEL {mid}")
            self.after(150, lambda: self.send_cli("BBS LIST"))

    def _bbs_clear(self):
        if messagebox.askyesno("Confirm Clear", "Delete ALL BBS messages from Flash?"):
            self.send_cli("BBS CLEAR")
            self.lst_bbs.delete(0, "end")
            self.txt_bbs_body.config(state="normal")
            self.txt_bbs_body.delete("1.0", "end")
            self.txt_bbs_body.config(state="disabled")

    def _bbs_post(self):
        to = self.var_post_to.get().strip().upper()
        subj = self.var_post_subj.get().strip()
        body = " ".join(self.txt_post_body.get("1.0", "end").splitlines()).strip()
        if not to or not subj or not body:
            messagebox.showinfo("Missing Fields", "Please fill To, Subject, and Body.")
            return
        self.send_cli(f"BBS POST {to} {subj} | {body}")
        self.var_post_subj.set("")
        self.txt_post_body.delete("1.0", "end")
        self.after(150, lambda: self.send_cli("BBS LIST"))

    def _send_raw(self):
        c = self.var_raw.get().strip()
        if c:
            self.send_cli(c)
            self.var_raw.set("")

    def _on_close(self):
        self._close_port()
        self.destroy()


if __name__ == "__main__":
    app = NomadManagerApp()
    app.mainloop()
