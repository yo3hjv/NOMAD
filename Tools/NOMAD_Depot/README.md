# NOMAD Service (`NOMAD_Depot`)

Full configuration, diagnostics, and Bluetooth Serial MUX Bridge utility for **NOMAD TNC**.

> **Compatibility:** Requires NOMAD firmware **`v5.0.13` or newer** (`NET IP/HOST/MASK/PORTS`, `PTTLEAD/PTTTAIL`, `VERSTR`, `CWID AUTO/OFF`, `MODE MUX`).

## Quick Start
1. Ensure Python 3 (`pyserial` recommended: `pip install pyserial`) is installed.
2. Run **`NOMAD_Service.bat`**.
3. Use the top bar to **Refresh** and **Connect** to:
   - **Primary COM (USB CDC)** (`115200` baud) — local CLI, RNDIS, Station, PTT, Version strings, and Console.
   - **Secondary COM (DMUX / BT COM)** (`9600` baud default, configurable baud & DTR) — Bluetooth SPP MUX Bridge and BT diagnostics.

## Tabs Overview
1. **USB CDC**: Modem mode (`HF` / `FM` / `2G`), Bandwidth, USB/Transport mode (`RNDIS` / `MULTICOM` / `MUX` with auto-start Bridge option), PTT Lead/Tail timers, and VARA `VERSION` strings (`HF`, `FM`, `2G` HF/FM/Custom up to 18 chars).
2. **DMUX COM**: Secondary COM controls, configurable MUX Bridge IP/ports (`8300`/`8301`/`8302`/`8100`), `UART3`, `TRANSBT`, `BTDBG`, `BT <text>`, `MUX STATS`, and dedicated DMUX/BT console.
3. **Station & Settings**: `MYCALL`, `GRID`, `AUTOPING`, `UNATTENDED`, `BBS`, `CWID [AUTO|OFF]`, `GAIN IN/OUT`, `BUSY`, `BEACON` / `BCAST`.
4. **RNDIS Settings**: Teensy IP, Host IP, Netmask, Teensy RNDIS TCP ports, `NET` status, `TEST NET`, `PING HOST`, and `NET RESET`.
5. **Console & Log**: Live USB CDC CLI terminal with quick diagnostic buttons (`S`, `VER`, `DBG`, `SHOWLOG`, `?`, `???`).
