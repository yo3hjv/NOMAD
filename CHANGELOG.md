# Changelog

All notable user-facing changes to the **NOMAD** firmware and release tools are documented in this file (starting from `v4.0.0`).

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.0.10] - 2026-12-13

### Improved
- **High-Speed OFDM (`BW2300` / `BW2750`) Performance**:
  - Cached the `HF_SEED` OFDM phase table in RAM, eliminating 52,352-iteration PRNG loops from every OFDM `Stage 1` scan and `best_grid` derotation pass.
  - **Verified on-air (`BW2750`)**: Zero RX ring buffer drops across full VarAC file transfers up to **`L13` (`3877 bps RX`)** (`L11` `46 ms`, `L12` `51 ms`, `L13` `75 ms`) with `<SFOK>` completion.

## [5.0.9] - 2026-12-13

### Improved
- **`L12+` OFDM Turbo Iteration Cap**:
  - Capped Turbo decoder iterations at `6` for `L12+` (`k > 10,000`), keeping `8` for `L10`/`L11` (`48–53 ms`), preventing non-converging `L13+` frames from saturating the `128 ms` audio scan window.

## [5.0.8] - 2026-12-13

### Improved
- **Non-Blocking PTT Lead/Tail Timing**:
  - Moved `PTT_LEAD_MS` and `PTT_TAIL_MS` to `setup.h` (both defaulting to `50 ms`) and replaced blocking TX key-up delays with a non-blocking state machine so audio RX and Bluetooth Serial MUX frames continue draining during PTT lead-in.

## [5.0.7] - 2026-12-13

### Improved
- **Turbo Decoder Max Iterations for `BW2300` / `BW2750`**:
  - Raised Turbo decoder iterations from `4` to `8` for `L10+` OFDM and high-level PSK frames (`k > 2000`), giving marginal `QPSK 3/4` and `8-PSK` frames (`L11..L13`) extra convergence margin while clean frames still exit early.

## [5.0.6] - 2026-12-13

### Improved
- **OFDM `L11+` Stage 2 Tail-Pilot Gate & RX Profiling**:
  - Added a tail-marker coherence gate before full `Stage 2` OFDM grid extraction and Turbo decoding, preventing repeated `116 ms+` decodes on incomplete/partial `L11..L17` frames.
  - Extended `[RX PROF]` (`DBG ON`) telemetry with `tail_skip` and `turbo` counters.
  - **Verified on-air (`BW2300`)**: Zero RX ring buffer drops across full VarAC file transfers (`L10` `2011 bps`, `L11` `2682 bps`) with `<SFOK>` completion.

## [5.0.5] - 2026-12-13

### Fixed
- **Reliable Multi-Kilobyte VarAC File Transfers over Bluetooth (`9600 bps`)**:
  - Added `2048 B` RX / `1024 B` TX `DMAMEM` buffers on `UART3` (`Serial3`), preventing `cobs_err` packet drops during `~79 ms` OFDM audio processing windows.
  - **Verified on-air**: Bidirectional `6,848 B` (`9,142 B` wire) `.VarAC_gzip` transfers over BT MUX complete cleanly with `<SFOK>` up to `L11` (`2423 bps`).

## [5.0.4] - 2026-12-13

### Fixed
- **Multi-Frame `textcomp` Compatibility with `VARA HF v4.9.0`**:
  - Reset `textcomp` encoder state to `START_STATE` at the start of every compressed ARQ frame, fixing multi-frame VarAC file transfers against `VARA HF v4.9.0` where Frame 2+ previously failed `<SFOK>`.
- **Serial MUX Keepalive Watchdog**:
  - Reset the MUX keepalive timer on every valid CRC8 frame (including `DATA`/`CMD`/`KISS`) and increased `MUX_KEEPALIVE_TIMEOUT_MS` to `10000 ms`, preventing false `[MUX] Failsafe` disconnects during large `9600 bps` BT file streams.

## [5.0.3] - 2026-12-13

### Improved
- **OFDM `Stage 2` CPU Optimization & Winlink `BW2300`/`BW500` Verification**:
  - Optimized `Stage 2` fine timing search (`4×` faster) and removed redundant pre-grid DFT loops, restoring `64`-block `loop()` audio draining.
  - Verified live on-air with zero RX ring buffer drops across `BW2300` and full Winlink B2F session completion on `BW500`.
  - Updated CLI `?` / `???` help menus with `MODE MUX` and `MUX | MUX STATS`.

## [5.0.2] - 2026-12-13

### Fixed
- **`BW2300` / `BW2750` `START_LEVEL` Codebook Overflow**:
  - Capped `session_start_cap()` at `7` (`START_LEVELS`) across all bandwidths so `BW2300`/`BW2750` connections transmit a valid `START_LEVEL` frame.
- **`BW2300` RX Ring Buffer Overflow**:
  - Added pre-grid OFDM pilot verification before full symbol extraction and increased `RX_RING_BUFFER_SIZE` to `20480` (`426 ms`).
- **Winlink `COMPRESSION ON` Command**:
  - Added `"ON"` handling in TCP `COMPRESSION` command so Winlink Express does not disable modem-level compression.
- **Debug Labels**:
  - Added `CONNECT_REQ_2300`, `CONNECT_REPLY_2300`, `CONNECT_REQ_2750`, and `CONNECT_REPLY_2750` labels to `[RX ANN]` debug logs.

## [5.0.1] - 2026-12-12

### Added
- **Bluetooth Serial MUX (`Operational Mode 6` / `MODE MUX`)**:
  - Added `MODE MUX` with COBS + CRC8 multiplexed transport (`CMD 8300`, `DATA 8301`, `KISS 8100`, `CLI`, `MGMT`) over hardware `UART3` (`Serial3` @ `9600 bps`), keeping USB CDC free for local CLI and `DBG ON` monitoring.
  - Added `MUX` / `MUX STATS`, `UART3 [ON [baud]|OFF]`, `BTDBG [ON|OFF]`, `BT <text>`, and `TRANSBT [ON|OFF]` CLI commands.
  - Added selectable baudrate (`9600`..`921600`) and **MUX Bridge** support in `NOMAD_Manager` (`V.5.0.0-dev`), documented in [`BT Instructions.md`](BT%20Instructions.md).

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
