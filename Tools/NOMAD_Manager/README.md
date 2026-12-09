# NOMAD Windows Manager (`Tools/`)

A lightweight, **zero-dependency** graphical tool for **Windows 10 / 11** to configure NOMAD TNC settings and manage the onboard Flash BBS — no Python, drivers, or external libraries required.

![NOMAD Windows Manager](NOMAD_Manager.jpg)

---

## Files

- `NOMAD_Manager.bat` — Double-click launcher (starts the GUI without keeping a console window open).
- `NOMAD_Manager.ps1` — Built-in PowerShell / `.NET WinForms` application.

*(Keep both files in the same folder.)*

---

## How to Use

1. Connect your **LiNK-500MP / NOMAD** to the PC via USB.
2. Make sure no other serial terminal (PuTTY, Arduino IDE, etc.) is holding the NOMAD CLI COM port open.
3. Double-click **`NOMAD_Manager.bat`**.
4. Select the NOMAD CLI COM port from the dropdown and click **Connect** (`115200 baud`).
   - The tool automatically queries your station settings (`Sync Settings`) and `BBS LIST` to populate all fields.

### Tabs

- **Station & Settings**: Edit `MYCALL`, `GRID`, `MODE` (`HF` / `FM` / `2G`), `USB Mode` (`RNDIS` / `MULTICOM`), `AUTOPING`, `UNATTENDED`, `BBS` mode, `BUSY` squelch threshold, `BEACON` / `BCAST` timers & message, and SGTL5000 `GAIN IN` / `GAIN OUT` (+ `Save Gains`), plus quick TX/diagnostic buttons.
- **BBS Manager**: Refresh (`BBS LIST`), read messages (click **Read Selected** or double-click an entry), delete (`BBS DEL`), clear all (`BBS CLEAR`), and post new messages/bulletins (`BBS POST`).
- **Console & Log**: View live serial output and send any raw CLI command directly.

---

## Using on Another PC

- **Portable**: Copy the `Tools/` folder (or the entire release) to any Windows 10 / 11 PC — nothing needs to be installed.
- **Windows SmartScreen**: If you downloaded a `.zip` from GitHub, right-click the `.zip` → **Properties** → check **Unblock** before extracting (or click **More info → Run anyway** if SmartScreen prompts on first launch).
- **OS Support**: Windows 10 / 11 only. On Linux or macOS, use any serial terminal (`115200 baud`, `\n` line ending) with the commands in [`../../docs/CLI_COMMANDS.md`](../../docs/CLI_COMMANDS.md).
