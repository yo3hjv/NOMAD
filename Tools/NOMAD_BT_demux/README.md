# NOMAD BT Demux

Simplified Bluetooth-to-VARA TCP demultiplexer for **NOMAD TNC** (`MODE MUX`, firmware `v5.x`).

Presents a Bluetooth-paired NOMAD modem to **VarAC**, **Winlink Express**, or **Pat** as a standard local VARA TCP modem (`127.0.0.1:8300/8301/8302/8100`) with status LEDs and a live VARA command log.

## Quick Start
1. Pair the NOMAD Bluetooth module in Windows (use the **Outgoing** Bluetooth SPP COM port).
2. Run **`NOMAD_BT_demux.bat`**.
3. Select the **BT COM Port** (`9600` baud default, `DTR` checked) and click **Connect BT**.
4. *(First-time setup, if NOMAD is not yet in `MODE MUX`)*: click **Activate BT MUX** — sends `MODE MUX` over the serial link so NOMAD reboots into Bluetooth MUX mode without needing any other tool.
5. Click **Start VARA Demux** (listens on the configured IP/ports, default `127.0.0.1` ports `8300/8301/8302/8100`).
6. Point **VarAC** or **Winlink Express** to that IP and Command port (`127.0.0.1:8300`).
