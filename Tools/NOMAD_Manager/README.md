# NOMAD Manager (`Tools/NOMAD_Manager/`)

A lightweight, **zero-dependency** graphical tool for **Windows 10 / 11**, **Linux**, and **macOS** to configure NOMAD TNC settings and manage the onboard Flash BBS.

![NOMAD Windows Manager](NOMAD_Manager.jpg)

---

## Files

- **Windows**: `NOMAD_Manager.bat` + `NOMAD_Manager.ps1` (built-in PowerShell / `.NET WinForms`, zero external dependencies).
- **Linux**: `NOMAD_Manager_Linux.sh` + `NOMAD_Manager.py` (Python 3 + `tkinter`; uses `pyserial` if installed, or built-in POSIX `termios` fallback).
- **macOS**: `NOMAD_Manager_macOS.command` + `NOMAD_Manager.py` (Python 3 + `tkinter`; uses `pyserial` if installed, or built-in POSIX `termios` fallback).

*(Keep the launcher and script files in the same folder.)*

---

## How to Use

1. Connect your **LiNK-500MP / NOMAD** to the PC via USB.
2. Make sure no other serial terminal (PuTTY, Arduino IDE, etc.) is holding the NOMAD CLI COM port open.
3. Launch the tool for your OS:
   - **Windows**: Double-click **`NOMAD_Manager.bat`**.
   - **Linux**: Run `chmod +x NOMAD_Manager_Linux.sh` once, then double-click or run `./NOMAD_Manager_Linux.sh`.
   - **macOS**: Run `chmod +x NOMAD_Manager_macOS.command` once, then double-click **`NOMAD_Manager_macOS.command`** in Finder.
4. Select the **native Teensy USB Serial** port from the dropdown (keep `DTR` and `RTS` unchecked unless needed) and click **Connect** (`115200 baud`).
   - **Important**: Connect to the native **Teensy USB Serial** COM port — **not** to the two **Silicon Labs CP21xx** USB-to-UART ports (those are used by the LiNK-500MP CAT/PTT adapter).
   - The tool automatically queries your station settings (`Sync Settings`) and `BBS LIST` to populate all fields.

   ![NOMAD COM Ports](NOMAD_Com_Ports.jpg)

### Tabs

- **Station & Settings**: Edit `MYCALL`, `GRID`, `MODE` (`HF` / `FM` / `2G`), `USB Mode` (`RNDIS` / `MULTICOM`), `AUTOPING`, `UNATTENDED`, `BBS` mode, `BUSY` squelch threshold, `BEACON` / `BCAST` timers & message, and SGTL5000 `GAIN IN` / `GAIN OUT` (+ `Save Gains`), plus quick TX/diagnostic buttons.
- **BBS Manager**: Refresh (`BBS LIST`), read messages (click **Read Selected** or double-click an entry), delete (`BBS DEL`), clear all (`BBS CLEAR`), and post new messages/bulletins (`BBS POST`).
- **Console & Log**: View live serial output and send any raw CLI command directly.

---

## Using on Another PC

- **Portable**: Copy the `Tools/NOMAD_Manager/` folder (or the entire release) to any Windows, Linux, or macOS machine.
- **Windows SmartScreen**: If you downloaded a `.zip` from GitHub, right-click the `.zip` → **Properties** → check **Unblock** before extracting (or click **More info → Run anyway** if SmartScreen prompts on first launch).
- **Linux / macOS Notes**: Requires Python 3 with `tkinter` (`sudo apt install python3-tk` on Debian/Ubuntu if not already installed). On Linux, your user must belong to the `dialout` group (`sudo usermod -aG dialout $USER`) to open `/dev/ttyACM*`.
