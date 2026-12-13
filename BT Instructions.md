# NOMAD TNC — Bluetooth Operation Guide (`NOMAD Manager V.5.0.0-dev`)

This guide explains how to connect and operate **NOMAD TNC** over **Bluetooth** using **NOMAD Manager V.5.0.0-dev** with **VarAC** and **Winlink Express**.

---

## 1. Why Serial MUX? (The Rationale Behind MUX)

Over USB (`RNDIS` or `MULTICOM`), NOMAD can expose a virtual network interface or multiple USB COM ports.  
Over **Bluetooth SPP (Serial Port Profile)**, however, the hardware provides **only a single serial COM port** (`UART3` @ `9600 bps`), whereas **VarAC** and **Winlink Express** require **multiple simultaneous TCP/IP streams** plus a CLI management channel:

- **TCP `8300`** — VARA Command & Status (`MYCALL`, `CONNECT`, `BW`, `PTT`, `BUFFER`, etc.)
- **TCP `8301`** — VARA Binary Data payload stream
- **TCP `8302` / `8100`** — KISS frames (VarAC Beacons, Broadcasts, Pathfinder)
- **CLI** — NOMAD configuration & diagnostics (`?`, `MODE`, `BW`, `GAIN`, `DBG`, `MUX STATS`)

**Serial MUX** solves this by multiplexing all of these logical channels over the single `9600 bps` Bluetooth serial link using **COBS framing + CRC8** (`0x00` packet delimiter):

- `CH 0x00`: Management (`HELLO`, `KEEPALIVE`, `PONG`, TCP connect/disconnect events)
- `CH 0x01`: VARA Command (`127.0.0.1:8300`)
- `CH 0x02`: VARA Data (`127.0.0.1:8301`)
- `CH 0x03`: KISS (`127.0.0.1:8302` and `127.0.0.1:8100`)
- `CH 0x04`: NOMAD CLI console

**NOMAD Manager V.5.0.0-dev** runs on your PC as the **MUX Bridge**: it talks COBS/CRC8 over the Bluetooth COM port and exposes standard local VARA TCP ports on `127.0.0.1` so VarAC and Winlink Express work unmodified. Meanwhile, the USB port (if plugged in) stays free for local CLI/debug monitoring without saturating the `9600 bps` Bluetooth link.

---

## 2. Prerequisites & TNC Setup

1. **Pair Bluetooth on Windows**:
   - Pair your PC with the NOMAD / LiNK500MP Bluetooth module (e.g., `FSC-BT1036`).
   - Check **Windows Device Manager -> Ports (COM & LPT)** and note the outgoing **Standard Serial over Bluetooth link** COM port (e.g., `COM50`).
2. **Select Operational Mode 6 on the TNC**:
   - On the NOMAD TNC, select **Operational Mode 6** (**Serial MUX**).
   - *(Alternatively, via USB/BT CLI you can run `MODE MUX`, which saves MUX mode to EEPROM and reboots into `UART3 @ 9600 bps`.)*
3. **Verify Station Settings** (once, via CLI):
   - `MYCALL <YOURCALL>`
   - `GRID <YOURGRID>`
   - `MODE HF` (or `MODE FM` depending on your radio/band)

---

## 3. Connecting with NOMAD Manager V.5.0.0-dev

1. Launch **NOMAD Manager (`V.5.0.0-dev`)**.
2. In the **COM Port** dropdown, select your Bluetooth SPP port (e.g., `COM50`).
3. In the **Baud:** dropdown, select **`9600`** *(must match `UART3` Bluetooth baudrate)*.
4. Click **Connect**.
   - The status bar will show `Connected (COMxx @ 9600)`.
   - Optional: type `?` in the command input and press Enter to verify the CLI responds.
5. Click **MUX Bridge**.
   - The button turns active and the console logs:
     `[MUX] Bridge started: 127.0.0.1:8300/8301/8302/8100 (CH 0x04 CLI active)`
   - Keep **NOMAD Manager** open with **MUX Bridge** running for the entire session.

---

## 4. Using with VarAC

1. Open **VarAC** and go to **Settings -> Rig Control and VARA Configuration**.
2. Configure the VARA modem connection:
   - **Modem Type**: `VARA HF` (or `VARA FM`, matching NOMAD's `MODE HF` / `MODE FM`)
   - **VARA Host / IP**: `127.0.0.1`
   - **Command Port**: `8300`
   - **Data Port**: `8301`
   - **KISS Port** (if used for Beacons/Broadcasts): `8100` (or `8302`)
   - **Do NOT** set VarAC to auto-launch `VARA.exe` — `NOMAD Manager` is already providing the VARA TCP ports.
3. Save settings and let VarAC connect to `127.0.0.1`.
   - NOMAD Manager will log `[MUX TCP :8300] Client connected` and `[MUX TCP :8301] Client connected`.
   - NOMAD will pause autonomous background transmissions (`[GUARD] External VARA client connected`) and route all VarAC QSOs, VMails, Chat, and File Transfers over Bluetooth MUX.

---

## 5. Using with Winlink Express

1. Open **Winlink Express**.
2. Select **Vara HF Winlink** (or **Vara FM Winlink**) from **Open Session:** and open the session window.
3. Open **Settings -> Vara TNC Setup**:
   - **VARA TNC Host / IP**: `127.0.0.1`
   - **VARA TNC Command Port**: `8300` *(Winlink automatically uses `8301` for Data)*
   - **Disable / uncheck** automatic launch of `VARA.exe` (since `NOMAD Manager` is already listening on `127.0.0.1:8300/8301`).
4. Ensure NOMAD is in the matching RF mode (`MODE HF` or `MODE FM` via CLI). Winlink Express will automatically send the required `BW500` / `BW2300` and `COMPRESSION` commands on `8300`.
5. Click **Start** in the Winlink session to connect to an RMS gateway.

---

## 6. Local CLI & Live Monitoring (Physical USB Connection)

For full real-time monitoring and verbose diagnostics while operating over Bluetooth, **physically connect a USB cable** between the NOMAD TNC and your PC and open the **USB CDC COM port** in a serial terminal (e.g., Arduino Serial Monitor, PuTTY, TeraTerm, or a separate `NOMAD Manager` instance):

- **Why physical USB is required for live monitoring**: By design, continuous debug and telemetry output (`DBG ON`, `R`, `[ARQ]`, `[RX PHY]`, `[RX ANN]`, `[PTT]`, `[RX PROF]`) is sent **only to the physical USB CDC port** so it never saturates the `9600 bps` Bluetooth MUX link.
- **What Bluetooth CLI (`CH 0x04`) shows**: Inside `NOMAD Manager` (when connected via Bluetooth + `MUX Bridge`), the CLI console only receives responses to commands you explicitly enter there (such as `?`, `MUX STATS`, `MODE`, `BW`).
- **Recommended monitoring commands on USB CLI**:
  - `DBG ON` / `DBG OFF` — enable/disable verbose PHY, ARQ, and PTT logs
  - `MUX STATS` — inspect live MUX frame counters (`rx_ok`, `crc_err`, `cobs_err`, `tx_ok`)
  - `NET` — view active TCP/MUX connection state

---

## 7. Operational Notes & Troubleshooting

- **Always start `MUX Bridge` before VarAC / Winlink**: If `MUX Bridge` is not active, VarAC / Winlink will report `Connection refused` on `127.0.0.1:8300`.
- **Baudrate must be `9600`**: Leaving `Baud:` at `115200` on a `9600 bps` Bluetooth link will cause unreadable CLI output and failed MUX handshakes.
- **RF Mode vs Transport Mode**: Operational Mode 6 (`MODE MUX`) only selects the *Bluetooth MUX transport*. You can still switch RF modes and bandwidths (`MODE HF`, `MODE FM`, `MODE 2G`, `BW 500`, `BW 2300`, `BW 2750`) from the NOMAD Manager CLI console while `MUX Bridge` is running.
- **Bluetooth Failsafe**: If Bluetooth disconnects or `MUX Bridge` is stopped, NOMAD's keepalive watchdog automatically aborts any active TX, exits MUX mode (`[MUX] Failsafe -> returned to CLI mode`), and restores normal CLI operation.
- **Checking Link Health**: Run `MUX STATS` in the CLI console to inspect `rx_ok`, `crc_err`, `cobs_err`, and `tx_ok` counters.
