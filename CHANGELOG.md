# Changelog

All notable user-facing changes to the **NOMAD** firmware and release tools are documented in this file (starting from `v4.0.0`).

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [4.0.8] - 2026-12-12

### Changed
- **Unified `BUSY` Gate Threshold (`HF` & `2G`)**:
  - Both `MODE HF` and `MODE 2G` now evaluate the `BUSY` Gate against **RMS in dBFS**, so `BUSY` threshold settings (`NORM`, `TIGHT`, custom dBFS) behave consistently across modes.
- **Intuitive `GAIN IN` / `GAIN OUT` (`0..20`) Scale**:
  - `GAIN OUT` is now **`0..20` ascending (`0` = mute, `1..20` = louder)** instead of the inverted `13..31` hardware scale.
  - `GAIN IN` is now **`0..20` (`0` = ADC mute for internal noise check, `1..20` = higher RX gain)**.
- **NOMAD Manager (`v4.0.8`)**:
  - Versioned `NOMAD_Manager.ps1` and `NOMAD_Manager.py` to `v4.0.8`, updated `GAIN IN` / `GAIN OUT` controls to `0..20`, and added a **`Copy All`** button in the **Console & Log** tab.


## [4.0.7] - 2026-12-11

### Fixed
- **VARA-Compatible HF L1 RX Stability (`RAM2` Memory Fix)**:
  - Fixed a `24,576`-byte heap out-of-memory panic that could occur on Teensy 4.0 during active HF ARQ/BBS sessions when demodulating or triggering on L1 FSK frames, by moving the temporary FSK pilot phasor table into the pre-allocated DSP memory arena.

## [4.0.6] - 2026-12-11

### Improved
- **Smart `BUSY` Squelch in `MODE 2G` (`DSP v0.2.5`)**:
  - `MODE 2G` `BUSY` now distinguishes real signals (Data2G, VARA, SSB, CW) from steady HF band noise using spectral peak-to-average + preamble detection, preventing false `BUSY ON` lockups on quiet/steady upper HF bands.

## [4.0.5] - 2026-12-10

### Improved
- **Data2G Weak-Signal & HF Band RX Sensitivity (`DSP v0.2.4`)**:
  - Lowered the Data2G preamble autocorrelation and energy thresholds so weak HF signals and negative-SNR bursts (`polar-k192-f8`, `qpsk-r1/5`) acquire reliably over the air.
  - Refined the `±50..±150 Hz` frequency-offset search step (`16` samples) and aligned the `w`-band header acceptance threshold (`0.25`) with the Data2G reference specification.

## [4.0.4] - 2026-12-10

### Fixed
- **Native Data2G `CQ` (`MODE 2G`)**:
  - Both VarAC `CQFRAME` and the CLI `CQ` command now transmit and decode natively over **Data2G** (`n10-qpsk-r1/5` in `BW500`, `qpsk-r1/5` otherwise) when `MODE 2G` is active, instead of falling back to VARA-compatible HF FSK.
  - Received Data2G `CQFRAME` bursts are forwarded to VarAC and logged in `SHOWLOG`.

## [4.0.3] - 2026-12-10

### Fixed
- **Data2G Reference Waveform Interoperability (`DSP v0.2.2`)**:
  - Fixed scattered pilot and data cell indexing after the header-copy frame (`kc`) so NOMAD Data2G TX and RX align bit-for-bit with the reference Data2G specification across all frames.

## [4.0.2] - 2026-12-10

### Added
- **Data2G Bandwidth Selection (`BW500` / `BW1200` / `BW2300`)**:
  - Added dedicated adaptive Data2G gear ladders for `BW500` (`n10` 10-carrier narrow band, `n10-qpsk-r1/5` → `n10-256l-r3/4`), `BW1200` (`w` 24-carrier mid band, `qpsk-r1/5` → `16qam-r1/2`), and `BW2300` (`w`/`w48` up to 48 carriers, `qpsk-r1/5` → `w48-256l-r5/8` 4-codeword bursts).
  - Added `BW1200` on the VARA-compatible TCP/COM command port (`8300` / `COM1`) and the `BW [500|1200|2300|2750]` CLI command.

## [4.0.1] - 2026-12-09

### Added
- **Compile-Time FM Version & TCP `MODEM` / `MODE` Queries**:
  - Added `VARA_FM_VERSION_REPLY` alongside `VARA_VERSION_REPLY` for VARA-compatible `VERSION` responses on port `8300` / `COM1`.
  - Added `MODEM` (reports active mode and supported modes `HF,FM,2G`) and `MODE <HF|FM|2G>` on port `8300` / `COM1` for modulation-aware client apps.
- **Documentation & Cross-Platform Manager Tools**:
  - Added `Tools/NOMAD_Manager/` GUI utilities for Windows (`NOMAD_Manager.bat`), Linux (`NOMAD_Manager_Linux.sh`), and macOS (`NOMAD_Manager_macOS.command`) with `DTR`/`RTS` flow-control checkboxes, station settings, and BBS management.
  - Added end-user documentation: `docs/CLI_COMMANDS.md`, `docs/HowToBBS.md`, and `docs/How_to_Report_Issues.md`.

## [4.0.0] - 2026-12-09

### Added
- **Full `MODE 2G` (Data2G OFDM + Polar/QC-LDPC) Release (`DSP v0.2.0`)**:
  - All 44 Data2G submodes verified on Teensy RPR hardware.
  - Seamless `0xD2` KISS transport for VarAC over `8100` / `COM3` with real SNR reporting and `SHOWLOG` integration.
  - Native `0xA2` P2P ARQ (`CONNECT`, `DISCONNECT`, `PING`, `AUTOPING`, `BBS`) with adaptive gear ladder up to `w48-64l-r3/4` and `w48-256l-r5/8` **4-codeword bursts** (`1,152` net bytes per burst).
  - Shared digital `BUSY` squelch & Listen-Before-Talk across `HF`, `FM`, and `2G`.
  - Native `BEACON`, `BCAST`, and `Pathfinder ^CALL` auto-reply in `MODE 2G`.

### Fixed
- **Standalone Flash BBS**: Fixed 256-byte NOR Flash page write alignment (`bbs_store.cpp`) and VarAC BBS greeting framing (`bbs_session.cpp`).
- **External Client Guard**: Preserves EEPROM `MODE` (`HF` / `FM` / `2G`) when external VARA-compatible applications connect.
