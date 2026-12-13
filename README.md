# NOMAD — Autonomous VARA-Compatible & Data2G TNC for LiNK-500MP

**NOMAD** (` since v4.0.0`) is a turnkey, standalone digital sound-modem firmware that combines **VARA-compatible HF**, **VARA-compatible FM**, and **Data2G (`MODE 2G`)** in a single hardware unit. Designed for the **Teensy RPR** board inside the **[LiNK-500MP](https://diy599.net/products/link500mp-tnc)** interface (for **Lab599 Discovery TX-500 / TX-500MP**, tested and compatible with **Mark 1** and **Mark 3**), it turns your interface into an autonomous TNC — with zero hardware modifications.

Want to build your own hardware? You can build a compatible Teensy RPR board using the open hardware design here: [HardLabs RobustRobby / TeensyRPR](https://www.hardlabs.io/boards/robustrobby--rpr-tnc--teensyrpr).

---

## Why a Hardware TNC Instead of a Software Modem?

- **Single USB Cable & Native RNDIS**: Plug in one USB cable and NOMAD appears as a high-speed USB Ethernet (**RNDIS**) network adapter (`192.168.7.2`) — no virtual audio cables, no OS soundcard mixer surprises, and no audio sample-rate drift.
- **Zero Host DSP Load**: All modulation, demodulation, FEC decoding, and ARQ timing run deterministically on the Teensy 4.0 @ 600 MHz, freeing your PC, tablet, or phone.
- **Field & Standalone Ready**: Works even without a host computer for beacons, RF ping, Pathfinder, heard-station logging, and onboard Flash BBS.

---

## Repurposing LiNK-500MP / Teensy RPR

The **LiNK-500MP** (compatible with **Mark 1** and **Mark 3**) houses two independent processors connected via an internal USB 2.0 High-Speed hub:
- **CAT Controller** (`ATmega328PB` / `CP2102`) dedicated to radio CAT control.
- **Teensy RPR** (`Teensy 4.0` ARM Cortex-M7 @ 600 MHz + `NXP SGTL5000` 24-bit stereo audio codec + hardware PTT) wired directly to the transceiver's audio lines.

By flashing **NOMAD** onto the Teensy RPR, the LiNK-500MP becomes a self-contained, multi-mode digital TNC with full hardware PTT and calibrated audio levels saved in EEPROM.

---

## Why Data2G (`MODE 2G`)?

Alongside VARA-compatible HF and VARA-compatible FM, NOMAD includes a full **Data2G** (`MODE 2G`) modem:
- **Higher TX Efficiency & Average RF Power**: Data2G uses OFDM with controlled Peak-to-Average Power Ratio (PAPR) via Active Constellation Extension (ACE) and calibrated clipping. Because the waveform envelope is tighter, your transceiver delivers **higher average output power** without ALC compression or splatter — a major advantage on portable and QRP stations like the TX-500.
- **Modern Forward Error Correction**: Combines **Polar codes** (for ultra-robust headers, ACKs, beacons, and short frames) with **5G-style QC-LDPC** (for high-throughput data frames) across **44 submodes**.
- **Adaptive Multi-Codeword ARQ**: Automatically scales from deep-noise QPSK down to high-speed 64-QAM / 256-QAM **4-codeword bursts** (`1,152 bytes` per burst) as channel SNR improves.

---

## Supported Modes, Levels & Gears

| Modem Mode | CLI Selector | Protocol / Compatibility | Bandwidth & Levels / Gears |
| :--- | :--- | :--- | :--- |
| **VARA-Compatible HF** | `MODE HF` | VARA-compatible apps (Winlink Express, VarAC, Pat, RMS Express) | **500 Hz**: `L1`–`L13`<br>**2300 Hz**: `L1`–`L16`<br>**2750 Hz**: `L1`–`L16` |
| **VARA-Compatible FM** | `MODE FM` | VARA-compatible FM Narrow (P2P) | **Narrow FM**: `L1`–`L5` |
| **Data2G** | `MODE 2G` | Native `0xD2` KISS (VarAC) + `0xA2` ARQ + all 44 submodes via `TX2G` | **BW500** (`n10`: 9 gears, `n10-qpsk-r1/5` → `n10-256l-r3/4`)<br>**BW1200** (`w`: 5 gears, `qpsk-r1/5` → `16qam-r1/2`)<br>**BW2300** (`w`/`w48`: 9 gears, `qpsk-r1/5` → `w48-256l-r5/8`, up to **4 CW/burst**) |

### Data2G (`MODE 2G`) Adaptive Gear Ladder

| Gear | Submode | Modulation & Rate | Payload / Burst | SNR Threshold |
| :---: | :--- | :--- | :--- | :--- |
| `0` | `qpsk-r1/5` | QPSK `1/5` (LDPC) | 46 B (1 CW) | `< 1.5 dB` |
| `1` | `qpsk-r1/3` | QPSK `1/3` (LDPC) | 76 B (1 CW) | `≥ 1.5 dB` |
| `2` | `qpsk-r1/2` | QPSK `1/2` (LDPC) | 116 B (1 CW) | `≥ 5.0 dB` |
| `3` | `qpsk-r3/4` | QPSK `3/4` (LDPC) | 176 B (1 CW) | `≥ 8.0 dB` |
| `4` | `16qam-r1/2` | 16-QAM `1/2` (LDPC) | 236 B (1 CW) | `≥ 11.0 dB` |
| `5` | `w48-16qam-r3/4` | 16-QAM `3/4` Wide (LDPC) | 356 B (1 CW) | `≥ 14.0 dB` |
| `6` | `w48-16qam-r5/6` | 16-QAM `5/6` Wide (LDPC) | 396 B (1 CW) | `≥ 18.0 dB` |
| `7` | `w48-64l-r3/4` | 64-QAM `3/4` Wide (LDPC) | up to **1,064 B** (4 CW) | `≥ 21.0 dB` |
| `8` | `w48-256l-r5/8` | 256-QAM `5/8` Wide (LDPC) | up to **1,184 B** (4 CW) | `≥ 25.0 dB` |

*(Each ARQ data codeword carries an 8-byte `0xA2` framing header, yielding up to `1,152` net payload bytes per 4-CW burst in Gear `8`.)*

---

## Key Capabilities

- **Plug-and-Play Software Compatibility**: Works out of the box with **VarAC**, **Winlink Express**, **Pat**, **RMS Express**, and other VARA-compatible software over native USB Ethernet (**RNDIS**, `192.168.7.2` on ports `8300` CMD, `8301` DATA, `8100`/`8302` KISS), **Multi-COM** USB mode (`COM0` CLI + `COM1` CMD + `COM2` DATA + `COM3` KISS), or **Bluetooth Serial MUX** (`Operational Mode 6` / `MODE MUX` via `NOMAD Manager` — see [BT Instructions.md](BT%20Instructions.md)).
- **Android Companion App (Upcoming)**: A dedicated **Android application** is currently in development to control NOMAD and operate portable digital modes directly from your phone or tablet over USB.
- **Modulation & Bandwidth-Aware App Support**: Answers standard VARA-compatible `VERSION` queries (`VERSION VARA HF v4.9.0` / `VERSION VARA FM v4.4.0`), supports `BW500` / `BW1200` / `BW2300` (`BW2750` in HF) on the command port in both `HF` and `2G`, plus `MODEM` (reports active mode and all supported modes `HF,FM,2G`) and `MODE <HF|FM|2G>`.
- **Standalone / Field-Ready TNC**: Operate even without a PC or when idle:
  - Periodic **Beacons** (`BEACON INT`) and **Broadcasts** (`BCAST INT`) with Listen-Before-Talk (`BUSY`).
  - **RF Ping** (`PING`), **Multi-Ping** (`MULTIPING`), **Auto-Ping** (`AUTOPING`), and **VarAC Pathfinder** (`^CALL` query & auto-reply).
  - **Onboard Flash BBS** (`256 KB`, up to `512` messages) accessible over RF with VarAC VMail (`<VW>` / `<SM>`) and `LH` (LastHeard) support.
  - **Heard Stations Log** (`SHOWLOG`, `64 KB` / `2048` entries) with SNR, grid, and timestamp.
  - **Digital `BUSY` Squelch**: Adjustable presets (`NORM -46 dBFS`, `TIGHT -32 dBFS`, `OFF`, or `-60..-10 dBFS`) across HF, FM, and 2G.

---

## Firmware Upload (Teensy Loader — No Disassembly)

You do **not** need to open the LiNK-500MP enclosure or install any compiler to flash NOMAD.

1. Download the **[Teensy Loader](https://www.pjrc.com/teensy/loader.html)** application for your OS (Windows / macOS / Linux).
2. Extract the `.hex` firmware file from [`FW_build/NOMAD_TNC_4.0.1.zip`](FW_build/NOMAD_TNC_4.0.1.zip).
3. Connect the **LiNK-500MP** to your PC via USB.
4. Open **Teensy Loader** and load the extracted `.hex` file (**File → Open HEX File**), then enable **Auto** mode (green arrow button).
5. Trigger Teensy bootloader mode by opening the Teensy USB Serial port at **134 baud** (for example with any serial terminal or `mode COMx BAUD=134` on Windows) — Teensy Loader will automatically program and reboot the board.
6. Open a serial terminal at **115200 baud** (`New Line` terminator) on the NOMAD CLI port, confirm the `NOMAD v4.0.1` banner, and set your callsign (`MYCALL <YOURCALL>`) and grid (`GRID <YOURGRID>`).

---

## CLI Commands & Windows Manager Tool

NOMAD includes an interactive serial console (`115200 baud`, `New Line`) with two built-in menus: `?` (station & operating settings) and `???` (diagnostics, audio gain calibration, and network tests).

- **CLI Reference**: **[`CLI_COMMANDS.md`](CLI_COMMANDS.md)**
- **Standalone BBS Guide**: **[`docs/HowToBBS.md`](docs/HowToBBS.md)**
- **Reporting Bugs & Logs**: **[`docs/How_to_Report_Issues.md`](docs/How_to_Report_Issues.md)**
- **NOMAD TNC Manager (Recommended GUI)**: **[`Tools/NOMAD_Manager`](Tools/NOMAD_Manager/README.md)** — double-click [`Tools/NOMAD_Manager/NOMAD_Manager.bat`](Tools/NOMAD_Manager/NOMAD_Manager.bat) on Windows (or use the Python app on Linux/macOS) to configure station settings, calibrate audio gains, monitor RX levels, and manage the onboard Flash BBS.

### Quick Setup & Calibration for VarAC Users

For the smoothest experience with **VarAC**, configure these four items using **[NOMAD TNC Manager](Tools/NOMAD_Manager/README.md)** (under **Station & Settings** and **Console & Log**):

1. **BBS & Standalone Timers**:
   - Set **BBS** to **`AUTO`** (standalone BBS answers only when VarAC is closed) or **`OFF`**. Avoid `BBS ON` when using VarAC, as it starts a BBS session on every incoming ARQ link.
   - Set **Beacon Int** and **Bcast Int** to **`0`** if you want VarAC to handle beacons/broadcasts exclusively (otherwise NOMAD will transmit its own EEPROM beacon as soon as VarAC disconnects).
2. **RX Audio Level (`GAIN IN 0..20`)**:
   - In **Console & Log**, send `R` to enable the live RX monitor (`[RX] Peak ... | RMS ...`).
   - You can check the internal ADC noise floor with `GAIN IN 0` (ADC mute, typically `~ -70 dBFS`).
   - On live band noise, adjust **`GAIN IN`** (`1..20`) so **`RMS` sits around `-38` to `-30 dBFS`** and **`Peak` stays below `-12..-15 dBFS`** (zero `CLIPPING` on strong signals), then click **Save Gains** (`GAIN SAVE`).
3. **TX Audio Level (`GAIN OUT 0..20`)**:
   - Increase **`GAIN OUT`** (`0` = mute, `1..20` = louder) until your transceiver shows clean TX drive without excessive ALC compression, then click **Save Gains**.
4. **`BUSY` Gate (`RMS dBFS`)**:
   - Both `MODE HF` and `MODE 2G` evaluate `BUSY` against **RMS in dBFS**. Pick a threshold **`3–6 dB` above your band noise RMS** (for example, if band noise is `-35 dBFS`, **`TIGHT (-32 dBFS)`** is ideal; if your band noise is higher, raise the custom `BUSY` threshold or lower `GAIN IN`).

---

## Upstream DSP & Protocol Credits

NOMAD builds upon the open-source DSP and protocol work of:
- **Xara** — [https://github.com/Tom-Neverwinter/xara-streisand/blob/main/README.md](https://github.com/Tom-Neverwinter/xara-streisand/blob/main/README.md)
- **Data2G** — [https://github.com/arodland/Data2G/](https://github.com/arodland/Data2G/)

---

## Authors

- **Adrian — YO3HJV**
- **Robert — YO3ZRO**
