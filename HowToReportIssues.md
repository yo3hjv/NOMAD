# How to Report Issues

If you encounter a bug, unexpected behavior, or compatibility issue with **NOMAD**, please open a ticket on the repository's **GitHub Issues** tab. A clear log and a short description of your setup make troubleshooting much faster.

---

## 1. Collect Debug Logs with `NOMAD_Manager` (`DBG ON`)

The easiest way to capture the exact serial output when an error occurs is the included **[NOMAD Windows Manager](../Tools/NOMAD_Manager/README.md)**:

1. Double-click **[`Tools/NOMAD_Manager/NOMAD_Manager.bat`](../Tools/NOMAD_Manager/NOMAD_Manager.bat)** and connect to the NOMAD CLI COM port (`115200 baud`, `DTR`/`RTS` unchecked).
2. In **`Station & Settings`**, click **`DBG ON`** (or type `DBG ON` in **`Console & Log`**).
3. Also run **`VER`**, **`Status (S)`**, and (if networking/VarAC is involved) **`NET`** so your log starts with your exact firmware version and configuration.
4. Reproduce the issue (send a beacon, connect, transfer a file, etc.).
5. Open the **`Console & Log`** tab and copy-paste the full log around the failure — especially any `[2G DBG]`, `[ARQ ...]`, `[PTT]`, `[RX AUDIO]`, `[GUARD]`, or `CrashReport` lines.

*(If you are on Linux/macOS, capture the same output from any serial terminal at `115200 baud` after sending `DBG ON`, `VER`, `S`, and `NET`.)*

---

## 2. Information to Include in Your GitHub Issue

When opening a new **Issue** on GitHub, please include:

1. **Firmware & DSP Version**: Output of `VER` (e.g., `NOMAD v4.0.5 / DSP v0.2.4`).
2. **Operating Role**: Were you using NOMAD in standalone **TNC** mode (CLI, Beacon, Broadcast, standalone BBS, AutoPing) or **MODEM** mode (driven by a PC application)?
3. **Modem, Bandwidth & USB Mode**:
   - Modem mode: `HF`, `FM`, or `2G`
   - Bandwidth (if applicable): `500`, `1200`, `2300`, or `2750` Hz
   - USB mode: `RNDIS` (`192.168.7.2`) or `MULTICOM`
4. **Connected Application**: Which software you were using (e.g., VarAC, Winlink Express, Pat, RMS Express, or CLI only).
5. **Hardware & Audio Setup**:
   - Interface & radio (e.g., LiNK-500MP Mark 1 / Mark 3 with TX-500MP, or custom TeensyRPR)
   - `GAIN IN` / `GAIN OUT` and `BUSY` threshold
   - Test environment: bench audio cable vs. on-air RF (approximate SNR / band conditions).
6. **What You Were Trying to Do**:
   - Step-by-step description of the action
   - Expected result vs. what actually happened.

---

## 3. Quick GitHub Issue Template

You can copy and fill out this template when creating a **GitHub Issue**:

````markdown
### Environment
- Firmware / DSP (`VER`):
- Role: [ ] Standalone TNC  [ ] PC Modem
- Mode (`HF` / `FM` / `2G`) & Bandwidth (`500` / `1200` / `2300` / `2750`):
- USB Mode (`RNDIS` / `MULTICOM`):
- Connected App (VarAC / Winlink / Pat / None):
- Hardware (LiNK-500MP Mk1/Mk3, Radio, Cable vs. On-Air RF):

### What I Was Trying to Do
(Describe the steps and what you expected to happen)

### What Happened Instead
(Describe the error, disconnect, or unexpected behavior)

### `DBG ON` Serial Log (`NOMAD_Manager` Console & Log)
```
(Paste log output here, including VER / S / NET if possible)
```
````
