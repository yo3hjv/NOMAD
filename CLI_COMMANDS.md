# NOMAD CLI Commands Reference (`v5.0.10`)

Connect to the NOMAD CLI Virtual COM port at **115200 baud** (`New Line` / `\n` terminator), or use **[NOMAD TNC Manager](Tools/NOMAD_Manager/README.md)** for a graphical interface.

> [!TIP]
> **Using NOMAD with VarAC?** The easiest way to configure everything below is via **[NOMAD TNC Manager](Tools/NOMAD_Manager/README.md)** (**Station & Settings** tab + `R` in **Console & Log**):
> - **BBS & Timers**: set `BBS AUTO` (or `BBS OFF`) and `BEACON INT 0` / `BCAST INT 0` so standalone beacons don't fire when VarAC disconnects.
> - **RX Level (`GAIN IN 0..20`)**: `0` mutes the ADC (~`-70 dBFS` internal noise check); on live band noise, tune `GAIN IN` (`1..20`) for `RMS -38..-30 dBFS` and `Peak < -12 dBFS` via `R`, then `GAIN SAVE`.
> - **TX Level (`GAIN OUT 0..20`)**: `0` = mute, `1..20` = louder; tune for clean transceiver ALC, then `GAIN SAVE`.
> - **`BUSY` Gate (`RMS dBFS`)**: both `HF` and `2G` use RMS dBFS — set `BUSY` `3–6 dB` above your band noise RMS (e.g. `BUSY TIGHT` at `-32 dBFS` when band noise is `-35 dBFS`).

NOMAD organizes its console interface into two menus:
- **`?`** — Displays the live station status banner (`MYCALL`, `GRID`, `MODE`, `USB`, `AUTOPING`, `UNATTENDED`, `BBS`, `Log`, `Timers`, `Audio` gains) followed by all **Operational & Station Settings** commands.
- **`???`** — Displays the **Diagnostics, Audio Gains & Self-Test** menu (`GAIN`, `NET`, `DBG`, `S`, `VER`, hardware PTT/tone tests, loopbacks, benchmarks, and USB/TCP inspection).

---

## 1. Operational & Station Settings Menu (`?`)

| Command | Description |
| :--- | :--- |
| `MYCALL [call]` | Set or display station callsign (saved to EEPROM; default `NOCALL`). |
| `GRID [locator]` | Set or display Maidenhead grid locator (e.g. `GRID KN34BK`, saved to EEPROM). |
| `MODE [HF\|FM\|2G\|MULTICOM\|RNDIS\|MUX]` | Switch modem (`HF` VARA-compatible HF / `FM` VARA-compatible FM Narrow / `2G` Data2G OFDM) or USB/transport mode (`MULTICOM` / `RNDIS` / `MUX` Bluetooth Serial MUX, reboots). |
| `BW [500\|1200\|2300\|2750]` | Set ARQ bandwidth for `HF` (`500`/`2300`/`2750`) and `MODE 2G` (`500` = `n10` 10-carrier, `1200` = `w` 24-carrier, `2300` = `w48` 48-carrier). |
| `TX2G [submode] [text]` | Transmit a Data2G OFDM burst in any of the 44 submodes (e.g. `TX2G qpsk-r1/2 TEST`). |
| `CQ [call] [bw]` | Transmit a `CQ` frame (`HF` VARA-compatible, `FM`, or `2G` Data2G `CQFRAME`). |
| `BEACON [call] [grid]` | Transmit a VarAC Beacon (`KISS 0x02`, `20E<GRID><CALL>`) in active mode (`HF`, `FM`, or `2G`). |
| `BEACON INT <min>` | Set periodic Beacon interval in minutes (default `10`, `0 = OFF`). |
| `CWID [call]` | Transmit Morse CW ID with `PTT ON`. |
| `CHAT [L1\|L2\|L4] <text>` | Send a RADIOgram Chat message to `ALL`. |
| `BCAST [ALL\|@dst] <msg>` | Send a VarAC Broadcast (`AX.25 UI`). With no arguments, transmits the saved `BCAST MSG`. |
| `BCAST INT <min>` | Set periodic Broadcast interval in minutes (default `15`, `0 = OFF`). |
| `BCAST MSG <text>` | Save periodic Broadcast message in EEPROM (max `128` bytes). |
| `SHOWLOG` \| `CLEARLOG` | List or clear heard stations from the Flash ring-log (`BE`/`BC`, SSID, Grid, SN). |
| `PING <call>` | Send an RF Ping (`-T`) and display a 1-line result (`SN`, `RTT`, or `NO REPLY`). |
| `PINGRETRIES <1..15>` | Set RF Ping retry count (default `5`, saved to EEPROM). |
| `MULTIPING <c1,c2,...>` | Sequentially probe up to 8 stations via RF Ping. |
| `PATHFINDER <call>` | Send a VarAC Pathfinder query (`^<call>`); NOMAD also auto-replies from `SHOWLOG` in `HF`, `FM`, and `2G`. |
| `CONNECT <call>` | Initiate an ARQ session (`HF`/`FM` VARA-compatible or `2G` `0xA2`). |
| `DISCONNECT` \| `ABORT` | Gracefully close (`QRT`) or immediately abort the active ARQ session. |
| `AUTOPING [ON\|OFF\|AUTO]` | Configure standalone RF Ping auto-reply (`AUTO` = active when no TCP/CMD client is connected). |
| `UNATTENDED [ON\|OFF]` | Allow non-PING autonomous incoming ARQ links (default `OFF`). |
| `BUSY [NORM\|TIGHT\|OFF\|-60..-10]` | Set digital `BUSY` squelch threshold in EEPROM (`NORM = -46`, `TIGHT = -32`, `OFF`, or `-60..-10 dBFS`). |
| `BBS [ON\|OFF\|AUTO\|LIST\|READ\|POST\|DEL\|CLEAR]` | Configure and manage the standalone Flash BBS (`512` messages). |
| `?` | Display station summary and this operational menu. |
| `???` | Display the Diagnostics, Audio Gains & Self-Test menu. |

---

## 2. Diagnostics, Audio Gains & Test Menu (`???`)

| Command | Description |
| :--- | :--- |
| `GAIN IN <0..20>` | Set SGTL5000 `Line-In` RX gain (`0` = ADC mute for internal noise check, `1..20` = higher RX gain). |
| `GAIN OUT <0..20>` | Set SGTL5000 `Line-Out` TX level (`0` = mute, `1..20` = louder TX output). |
| `GAIN GET` \| `GAIN SAVE` | Display current RX/TX gain levels or save them to EEPROM. |
| `NET` | Show USB RNDIS / Multi-COM interface and VARA-compatible TCP server status. |
| `DBG [ON\|OFF]` | Toggle verbose PHY / PTT / ARQ debug logs on Serial. |
| `S` \| `VER` | Show current modem status (`Fs`, codec, PTT, tone) or firmware/DSP version. |
| `P` / `G` / `T` | Toggle `PTT` (`P`), audio test tone (`G`), or `PTT + test tone` (`T`). |
| `+` / `-` | Step test tone frequency by `±100 Hz` (`300..3000 Hz`). |
| `R` | Toggle RX audio level & detected tone frequency monitor. |
| `B` / `TURBO [k] [sigma]` | Run onboard 1024-pt FFT and Turbo decoder benchmarks. |
| `TEST L1\|L2\|L4 [text]` | Transmit an explicit FSK `L1`/`L2` or PSK `L4` test burst. |
| `LOOPBACK [text]` / `LOOPBACK AUDIO [text]` | Run internal SGTL5000 digital loopback or external `Line-Out → Line-In` patch-cable loopback. |
| `DELTAF [0..150]` | Set/get max RX carrier frequency offset search (Hz, default `100`). |
| `TEST NET` | Run the 7-stage USB RNDIS & VARA-compatible TCP self-test suite. |
| `RNDIS` / `TCP` / `TCPDBG ON\|OFF` | Inspect RNDIS control log, last 64 TCP events, or live TCP debug stream. |
| `PING` / `PING HOST` | ICMP Ping host PC/phone (`192.168.7.1`) over USB RNDIS. |
| `MUX` \| `MUX STATS` | Show Serial MUX bridge state, active channels, COBS/CRC8 counters, and queue depths. |
| `UART3 [ON [baud]\|OFF]` | Enable/disable or inspect hardware `UART3` (`Serial3`, default `9600 bps`) used for Bluetooth Serial MUX. |
| `BTDBG [ON\|OFF]` \| `BT <text>` | Toggle raw `UART3` Bluetooth RX/TX hex debug or send a raw test string over Bluetooth. |

---

## 3. Operational Notes

- **External Client Guard (`CMD 8300` / `COM1`)**: While an external VARA-compatible app (VarAC, Winlink Express, Pat) is connected, standalone autonomous TX (`BEACON INT`, `BCAST INT`, `AUTOPING`, `BBS`) and CLI RF-TX commands are automatically paused, while read/admin commands (`S`, `NET`, `SHOWLOG`, `BBS LIST/READ`, `GAIN`, `DBG`) remain active.
- **TCP Modulation Queries (`8300` / `COM1`)**: VARA-compatible apps receive standard `VERSION` replies (`VARA_VERSION_REPLY` in `HF`/`2G`, `VARA_FM_VERSION_REPLY` in `FM`), while modulation-aware apps can query `MODEM` (returns `MODEM <HF|FM|2G> SUPPORTED HF,FM,2G FW=... DSP=...`) and switch modes via `MODE <HF|FM|2G>`.
