# NOMAD Standalone Flash BBS — User & Sysop Guide

NOMAD includes a built-in, persistent **Flash Bulletin Board System (BBS)** (`256 KB`, up to **512 messages**) that runs autonomously on the Teensy RPR with **no PC required**. Remote stations can connect over **VARA-compatible HF**, **VARA-compatible FM**, or **Data2G (`MODE 2G`)** using VarAC or another NOMAD TNC.

---

## 1. Sysop Setup (Required Settings)

Before remote stations can connect to your standalone BBS, configure these settings on the CLI (or via the Windows GUI tool):

1. **Set Station Identity**:
   - `MYCALL <YOURCALL>` (must not be `NOCALL`)
   - `GRID <LOCATOR>` (e.g., `GRID KN34BK`)
2. **Allow Incoming Connections**:
   - **`UNATTENDED ON`** — **Required!** By default `UNATTENDED` is `OFF`, which only answers RF `PING` (`-T`) probes and rejects normal ARQ connections.
3. **Enable BBS Mode**:
   - **`BBS AUTO`** *(default)* — BBS answers automatically whenever no external application (VarAC / Winlink) is connected to the TCP `DATA` port (`8301` / `COM2`).
   - `BBS ON` — Always enabled.
   - `BBS OFF` — Disabled.
4. **Optional: Set Digital `BUSY` Squelch**:
   - `BUSY NORM` (`-46 dBFS`), `BUSY TIGHT` (`-32 dBFS`), or `BUSY OFF` depending on band noise.

> [!WARNING]
> **No QSY Support in Standalone BBS Mode — Use Dedicated Frequencies!**
> When running in standalone TNC BBS mode, NOMAD does **not** control the transceiver's CAT/VFO and **cannot QSY** on request from a VarAC caller. To avoid blocking calling channels, **do not operate your standalone BBS on standard VARA-compatible HF or FM calling frequencies** — park the radio on a separate, dedicated BBS frequency instead.

---

## 2. Fast Sysop Administration (Windows GUI Tool)

The fastest way to post bulletins, load announcements, read incoming messages, or clean up the BBS is the **NOMAD Windows Manager** included in this repository:

- Double-click **[`Tools/NOMAD_Manager/NOMAD_Manager.bat`](../Tools/NOMAD_Manager/NOMAD_Manager.bat)** (see [`Tools/NOMAD_Manager/README.md`](../Tools/NOMAD_Manager/README.md)).
- Connect to the NOMAD CLI COM port (`115200 baud`, with `DTR`/`RTS` unchecked).
- Open the **`BBS Manager`** tab:
  - **Refresh List**: Loads all stored messages from Flash (`BBS LIST`).
  - **Read Selected**: Double-click any message (or click **Read Selected**) to view its full headers and body.
  - **Post New BBS Message**: Enter `To` (`ALL` for a public bulletin, or a specific callsign for a private message), `Subject`, and `Body`, then click **Post Message**.
  - **Delete Selected / Clear All**: Remove individual messages or wipe the entire Flash BBS.

### Sysop CLI Equivalents (`115200 baud`)

You can also manage the BBS from any serial terminal:

| Command | Action |
| :--- | :--- |
| `BBS AUTO` \| `ON` \| `OFF` | Set BBS operating mode (saved to EEPROM). |
| `BBS LIST` | List all stored messages (`#id`, `[P]`/`[B]`, From, To, Subject). |
| `BBS READ <id>` | Print the full content of message `#<id>`. |
| `BBS POST <to\|ALL> <subject> \| <body>` | Post a message (`ALL` = bulletin `[B]`; callsign = private `[P]`). |
| `BBS DEL <id>` | Delete message `#<id>`. |
| `BBS CLEAR` | Erase all messages from Flash. |

---

## 3. Remote User Guide (Over RF)

Remote operators connect to your station's callsign (`MYCALL`) using **VarAC** or another NOMAD TNC (`CONNECT <CALL>`). Upon connecting, NOMAD greets the caller with the BBS banner and prompt.

### Privacy & Retention Rules
- **Bulletins (`ALL`)**: Visible to and readable by any connecting station.
- **Private Messages**: Only visible to the **sender** and the **recipient** (other stations cannot list or read them).
- **Persistence**: Messages remain stored in Flash after being read until deleted (`K <id>` / `BBS DEL <id>` / `BBS CLEAR`).

### RF BBS Commands

| Command | Description |
| :--- | :--- |
| `H` / `HELP` / `?` | Display the list of available BBS commands. |
| `L` | List all messages visible to you (bulletins + your private mail). |
| `LM` | List **your private messages** only. |
| `LB` | List **public bulletins** (`ALL`) only. |
| `R <id>` / `READ <id>` | Read message `#<id>`. |
| `S <call>` | Send a private message to `<call>`. The BBS prompts for Subject, then Body. End the body with `/EX` or `.` on a new line. |
| `SB <topic>` | Post a public bulletin (`ALL`). Enter Subject, then Body, and finish with `/EX` or `.` on a new line. |
| `K <id>` / `KILL <id>` | Delete message `#<id>` (allowed only if you are the sender or recipient). |
| `LH` / `LASTHEARD` | Show up to **10** most recently heard stations from `SHOWLOG` (callsign, `BE`/`BC`, grid, SNR, age). |
| `I` / `INFO` | Display BBS station callsign, grid, and Flash storage usage (`N / 512`). |
| `B` / `BYE` / `Q` / `QUIT` | Close the BBS session and disconnect cleanly. |

### VarAC VMail Compatibility
When connecting from **VarAC**, NOMAD automatically detects VarAC's framing and also supports **VarAC VMail** (`<VW>` / `<SM><SBJ:...><MSG:...>`) to deliver messages directly into the Flash BBS without manual terminal commands.
