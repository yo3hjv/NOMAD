# NOMAD STANAG-Derived Mode for Hamradio — Public Technical Overview

## 1. Is STANAG 4538 in the Public Domain?

**Yes.** **NATO STANAG 4538** (*Technical Standards for an Automatic Radio Control System for HF Communication Links*, Edition 1, NATO Standardization Agency) is an **unclassified, publicly available technical specification**. Its physical-layer waveforms (**LDL** — Low Data Rate Link, and **HDL** — High Data Rate Link) and **HARQ** (Hybrid Automatic Repeat reQuest with incremental redundancy) are also documented in related public standards such as **MIL-STD-188-141B/C (Appendix C — 3G ALE)**.

Because the specification is public and open, implementing its modulation, forward error correction (FEC), and HARQ principles in amateur radio or embedded software does not infringe proprietary waveform patents or closed commercial protocols.

---

## 2. How Does the NOMAD STANAG-Derived Mode for Hamradio Relate to Official STANAG 4538?

In technical and public documentation, NOMAD's implementation is presented as:

> **NOMAD STANAG-derived mode for hamradio\***

<sub>*Inspired by NATO STANAG 4538 LDL/HDL + HARQ principles, adapted to 1650 Hz / 1600 baud for 2.4 kHz amateur SSB hardware; not interoperable with standard STANAG 4538 modems.</sub>

### What NOMAD Shares with STANAG 4538
- **Single-carrier PSK/QAM burst structure** with known training/probe symbols for channel estimation and Doppler/VFO offset tracking.
- **Convolutional FEC (`K=7`) + Viterbi decoding** and block interleaving.
- **HARQ (Hybrid ARQ)** soft-combining / incremental redundancy across retransmissions (`harq_att`), allowing frames with marginal SNR to combine cleanly instead of discarding prior energy.
- **LDL & HDL profile hierarchy**: robust low-rate control/link modes (`LDL`) paired with higher-rate `PSK` / `16-QAM` data bursts (`HDL`).

### Where NOMAD Intentionally Differs from Official STANAG 4538
1. **3-Tier Bandwidth & SNR Scaling (`<= 500 Hz` Narrow + `2.4 kHz` Wide):**
   - Official STANAG 4538 uses a single **`1800 Hz` carrier at `2400 baud`** (`~600–3000 Hz`). On standard amateur HF SSB transceivers (with `~2.4 kHz` crystal/DSP roofing filters), the outer edges hit filter roll-off (`1/15 = 6.7%` in bench tests).
   - **NOMAD-4538** derives a **3-tier architecture** sharing the same `K=7` Viterbi FEC, PN-15 scrambler, block interleaver, and Chase HARQ engine:
     - **Tier 1 (`NOMAD-MFSK`, `<= 500 Hz`, `1300–1700 Hz`):** Clean-room **25 / 50 baud 8-FSK** with 8-bit Galois LFSR frequency hopping (`50 Hz` tone spacing, `37–75 bps` net) for deep negative-SNR beacons and emergency links (`-11..-14 dB`).
     - **Tier 2 (`NOMAD-4538 Narrow`, `<= 500 Hz`, `1500 Hz / 400 baud`):** Serial-tone `BPSK / QPSK / 8-PSK / 16-QAM` (`100–1066 bps` net, `RRC alpha=0.35`), sharing the exact `3 sps` baseband equalizer and `HARQ` core with Tier 3, ideal for `500 Hz` narrow channels and `GHDSS` broadcasts.
     - **Tier 3 (`NOMAD-4538 Wide`, `2.4 kHz`, `1650 Hz / 1600 baud`):** Serial-tone `BPSK / QPSK / 8-PSK / 16-QAM` (`100–3200 bps` net), fitting comfortably inside `2.4 kHz` amateur SSB filters (**25/25 = 100%** on-radio link success).
   - Because of these adaptations, NOMAD-4538 is **interoperable with other NOMAD TNCs** and open third-party implementations of this specification, not with external `2400 baud` military STANAG 4538 hardware.
2. **ARQ Session & Host Transport Layer:**
   - NOMAD pairs the STANAG-derived PHY/HARQ engine with its own lightweight ARQ state machine (`CONNECT` / `ACK` / `NACK` / `DISCONNECT`) and standard host interfaces (`TCP 8300/8301`, Multi-COM, Bluetooth MUX), rather than the full NATO 3G ALE synchronous scanning/calling suite (Annex A/B).

---

## 3. Technical Positioning & Non-Compatibility Statement

Although **NOMAD STANAG-derived mode for hamradio\*** references **NATO STANAG 4538**, **NOMAD's mode and official STANAG 4538 are not compatible or interoperable over the air.**

While technically related, the similarities between the two are limited and NOMAD's implementation is strictly **derivative**:
- It follows the original technical direction of the standard (single-carrier serial-tone PSK/QAM bursts, convolutional FEC with Viterbi decoding, and HARQ soft-combining).
- However, it introduces deliberate adaptations for amateur radio HF channels and `500 Hz` / `2.4 kHz` transceiver filters: **Tier 1 (`NOMAD-MFSK` 25/50 baud 8-FSK)** for negative-SNR robustness, **Tier 2 (`1500 Hz / 400 baud`)** for `<= 500 Hz` narrow channels, and **Tier 3 (`1650 Hz / 1600 baud`)** for `2.4 kHz` SSB, all paired with NOMAD's own lightweight ARQ session layer.


---

## 4. Public Reference Links (Standard, Modulation & Protocol)

The following public, verified resources describe the STANAG 4538 physical-layer waveforms (8-PSK/PSK serial-tone at `1800 Hz / 2400 baud`), FLSU/RLSU link setup, and xDL (**LDL** / **HDL**) + HARQ protocols:

1. **Signal Identification Wiki — STANAG 4538:**  
   https://www.sigidwiki.com/wiki/STANAG_4538  
   *(Modulation parameters, `1800 Hz` carrier, `2400 baud`, USB 3 kHz channel, BW0–BW5 waveforms, FLSU/LDL/HDL overview.)*
2. **MIL-STD-188-141C (Official US DoD Standard PDF — Appendix C, 3G ALE / HDL / LDL):**  
   http://hflink.com/standards/MIL_STD_188-141C.pdf  
   *(Full public US DoD specification defining the 3G HF link automation, burst waveforms, and data link architecture closely aligned with NATO STANAG 4538.)*
3. **Wikipedia — Automatic Link Establishment (2G & 3G / STANAG 4538):**  
   https://en.wikipedia.org/wiki/Automatic_link_establishment  
   *(Overview of 3rd-generation ALE, STANAG 4538, and xDL data protocols.)*
4. **FFI (Norwegian Defence Research Establishment) — Testing of STANAG 4538 3G HF:**  
   https://www.ffi.no/publikasjoner/arkiv/testing-of-stanag-4538-3g-hf-implemented-in-harris-rf-5800h  
   *(Public technical report analyzing STANAG 4538 FLSU, LDL, and HDL performance over HF channels.)*
5. **RapidM — HF Waveforms Overview (STANAG 4538 xDL / FLSU / RLSU):**  
   https://www.rapidm.com/waveforms/  
   *(Concise industry reference summarizing STANAG 4538 LDL/HDL data link modes and burst structures.)*

---

## 5. Open 3-Tier Air-Interface Specification (`NOMAD-4538`, FW `14.0.6+`)

To allow any developer or radio amateur to independently implement a compatible transmitter, receiver, or monitor, all physical-layer parameters of the 3-tier **NOMAD-4538** architecture are documented openly below.

### 5.0 Occupied Bandwidths Across the 3 Tiers
- **Tier 1 (`NOMAD-MFSK`, `1500 Hz` center, 8-FSK @ `50 Hz` tone spacing `1325–1675 Hz`):**
  - `4538-mfsk-25` (`25 baud`): **`~400 Hz`** occupied BW (`~1300–1700 Hz`)
  - `4538-mfsk-50` (`50 baud`): **`~450 Hz`** occupied BW (`~1275–1725 Hz`)
  - Both fit cleanly inside a **`<= 500 Hz`** narrow filter.
- **Tier 2 (`NOMAD-4538 Narrow`, `1500 Hz` carrier, `400 baud`, `RRC alpha = 0.35`):**
  - **`~400 Hz`** (`-3 dB`) / **`~540 Hz`** total RRC passband (`400 × 1.35`, `~1230–1770 Hz`), intended for **`<= 500 Hz`** narrow channels.
- **Tier 3 (`NOMAD-4538 Wide`, `1650 Hz` carrier, `1600 baud`, `RRC alpha = 0.35`):**
  - **`~1600 Hz`** (`-3 dB`) / **`~2160 Hz`** total RRC passband (`1600 × 1.35`, `~570–2730 Hz`), fitting cleanly inside standard **`2.4 kHz`** amateur SSB transceiver filters.

### 5.1 Profile, Ladder (`L1..Ln`), Highway & Net Data Rate Table (`0..11`)

ARQ levels (`L1..Ln`) are numbered **strictly monotonically in ascending order of net bitrate** along the active bandwidth ladder (`BW 500`: `L1..L6`, `BW AUTO`: `L1..L8`, `BW 2400`: `L1..L6`), while the over-the-air 4-bit physical header keeps the fixed `Profile Index` (`0..11`):

| Profile Idx | Profile Name | Tier | `BW 500` | `BW AUTO` | `BW 2400` | Carrier / Span | Highway (Baud / Mod / Raw bps) | FEC (`K=7`) | Max Payload | Net Data Rate |
|---|---|---|---|---|---|---|---|---|---|---|
| `6` | `4538-mfsk-25` | 1 (MFSK) | **`L1`** | **`L1`** | — | `1300–1700 Hz` | `25` baud / `8-FSK` / `75 bps` | `1/2`, `rep=2` | `64 B` | **`37 bps`** |
| `7` | `4538-mfsk-50` | 1 (MFSK) | **`L2`** | **`L2`** | — | `1300–1700 Hz` | `50` baud / `8-FSK` / `150 bps` | `1/2`, `rep=1` | `96 B` | **`75 bps`** |
| `8` | `4538-n-bpsk` | 2 (Narrow) | **`L3`** | — | — | `1500 Hz` | `400` baud / `BPSK` / `400 bps` | `1/2`, `rep=2` | `48 B` | **`100 bps`** |
| `0` | `4538-ldl-150` | 3 (Wide) | — | **`L3`** | **`L1`** | `1650 Hz` | `1600` baud / `BPSK` / `1600 bps` | `1/2`, `rep=4` | `48 B` | **`100 bps`** |
| `1` | `4538-ldl-300` | 3 (Wide) | — | **`L4`** | **`L2`** | `1650 Hz` | `1600` baud / `BPSK` / `1600 bps` | `1/2`, `rep=2` | `64 B` | **`200 bps`** |
| `9` | `4538-n-qpsk` | 2 (Narrow) | **`L4`** | — | — | `1500 Hz` | `400` baud / `QPSK` / `800 bps` | `1/2`, `rep=1` | `96 B` | **`400 bps`** |
| `2` | `4538-ldl-600` | 3 (Wide) | — | **`L5`** | **`L3`** | `1650 Hz` | `1600` baud / `QPSK` / `3200 bps` | `1/2`, `rep=2` | `96 B` | **`400 bps`** |
| `10` | `4538-n-8psk` | 2 (Narrow) | **`L5`** | — | — | `1500 Hz` | `400` baud / `8-PSK` / `1200 bps` | `2/3` (punc) | `160 B` | **`800 bps`** |
| `3` | `4538-hdl-1200` | 3 (Wide) | — | **`L6`** | **`L4`** | `1650 Hz` | `1600` baud / `QPSK` / `3200 bps` | `1/2`, `rep=1` | `160 B` | **`800 bps`** |
| `11` | `4538-n-16qam` | 2 (Narrow) | **`L6`** | — | — | `1500 Hz` | `400` baud / `16-QAM` / `1600 bps` | `2/3` (punc) | `224 B` | **`1066 bps`** |
| `4` | `4538-hdl-2400` | 3 (Wide) | — | **`L7`** | **`L5`** | `1650 Hz` | `1600` baud / `8-PSK` / `4800 bps` | `2/3` (punc) | `256 B` | **`1600 bps`** |
| `5` | `4538-hdl-4800` | 3 (Wide) | — | **`L8`** | **`L6`** | `1650 Hz` | `1600` baud / `16-QAM` / `6400 bps` | `2/3` (punc) | `288 B` | **`3200 bps`** |

### 5.2 Common Frame, FEC, Scrambler & CRC Rules
1. **Payload Framing & CRC-16:** `frame = payload || CRC16-GENIBUS(payload)` (`poly = 0x1021`, `init = 0xFFFF`, `xorout = 0xFFFF`, big-endian 2 bytes).
2. **Data Whitening:** `frame` is XORed in-place with a 15-bit LFSR (`x^15 + x^14 + 1`, initial seed `0x4A5B`, MSB-first per byte).
3. **Convolutional FEC (`K=7`):** Generator polynomials `G0 = 0x6D` (`1101101`), `G1 = 0x4F` (`1001111`), `6` zero tail bits. Optional rate-`2/3` puncturing keeps `[c0, c1]` on even input bits and `[c0]` on odd input bits. Optional repetition `rep` (`1`, `2`, or `4`) repeats the coded bit block for Chase HARQ soft combining.
4. **Block Interleaver:** `16` columns (`rows = ceil(coded_bits / 16)`), written row-by-row and read column-by-column.

### 5.3 Tier 2 & Tier 3 Serial-Tone Burst Structure (`400 baud @ 1500 Hz` / `1600 baud @ 1650 Hz`)
- **Pulse Shaping:** Root-Raised-Cosine (`alpha = 0.35`, span `3` symbols; `SPS = 30` at `1600 baud`, `SPS = 120` at `400 baud` @ `48 kHz`).
- **Lead-In:** Pure unmodulated carrier (`[1, 0]`, default `100 ms`) for RX AGC settling.
- **Sync Preamble (32 BPSK symbols):** `[1,1,1,1,1,-1,-1,-1, 1,1,-1,1,1,1,-1,1, -1,1,-1,-1,-1,-1,1,-1, -1,1,-1,1,1,-1,-1,1]`.
- **Physical Header (24 bits, repeated 3x = 72 BPSK symbols):** `[b0, b1, b2]` where `b0 = (profile_idx << 4) | ((harq_seq & 0x03) << 2) | (len >> 8)`, `b1 = len & 0xFF`, `b2 = CRC8([b0, b1])` (`poly = 0x07`, `init = 0x5A`).
- **Pilots:** `4` BPSK pilot symbols `[1, -1, 1, 1]` inserted after every `32` data symbols for phase/channel tracking.

### 5.4 Tier 1 `NOMAD-MFSK` Burst Structure (`25 / 50 baud` 8-FSK, `1300–1700 Hz`)
- **Sync (8 symbols @ 50 baud):** Alternating `±150 Hz` tones around `1500 Hz` with pattern `[1, 1, -1, 1, -1, -1, 1, -1]`.
- **Header (20 8-FSK symbols @ 50 baud):** `3` bytes `[(speed50 << 7) | (harq_seq & 0x7F), plen, CRC8]`, `K=7` rate `1/2` (`60` coded bits = `20` 3-bit symbols), hopped with `step = 0..19`.
- **Data (25 or 50 baud, `50 Hz` tone spacing in `[-175, +175] Hz`):** Hopped per symbol (`step = 32 + sym_idx`) via clean-room 8-bit Galois LFSR:
  `s = 0x5D ^ ((step * 0x37) & 0xFF)`, stepped 3 times (`if s & 1: s = (s >> 1) ^ 0xB8 else: s >>= 1`), `tone_rf = 1500 + (-175 + ((tone ^ (s & 7)) * 50)) Hz`.

### 5.5 FEC, Chase HARQ Soft-Combining & ARQ Speed / Tier Adaptation
1. **Short-Frame Viterbi Advantage:** Payload frames are kept short (`48–288 B`, `~0.5–1.5 s` per burst in Tiers 2–3), where a **`K=7` convolutional code + 16-column block interleaver + soft-decision Viterbi** avoids the high-latency interleaver/block overhead of long Turbo codes while delivering rapid ARQ turnaround.
2. **Chase HARQ (Soft-Decision LLR Combining):**
   - Each ARQ `DATA` burst carries a 2-bit `harq_seq` (or 7-bit in MFSK) in the physical header.
   - If a burst fails `CRC16-GENIBUS`, the receiver does **not** discard its demodulated soft bits (`i16` LLRs). Instead, it stores them in `HarqBuffer` indexed by `(harq_seq, profile_idx)` and **sums the new LLRs with prior attempts** (`comb[i] += new_llr[i]`, saturating `i16`) before re-running Viterbi. Repeated transmissions under fading or QRN therefore gain ~`+3 dB` per combining step until CRC passes.
3. **ARQ Ladders & Rate Adaptation (`BW 500`, `BW 2400`, `BW AUTO`):**
   - **`BW 500` Ladder:** `[4538-mfsk-25, 4538-mfsk-50, 4538-n-bpsk, 4538-n-qpsk, 4538-n-8psk, 4538-n-16qam]` (`<= 500 Hz` end-to-end).
   - **`BW AUTO` Ladder:** `[4538-mfsk-25, 4538-mfsk-50, 4538-ldl-150, 4538-ldl-300, 4538-ldl-600, 4538-hdl-1200, 4538-hdl-2400, 4538-hdl-4800]` (switches to Tier 1 MFSK when SNR drops below `-6.5 dB`).
   - **`BW 2400` Ladder:** `[4538-ldl-150 .. 4538-hdl-4800]` (Tier 3 only).
4. **Predictive Step-Up / Step-Down & Re-Fragmentation:**
   - **Receiver-Recommended Profile (`rec_prof`):** Every `PKT_ACK` carries `rec_prof` computed from the receiver's measured SNR (`min_snr_db` thresholds: `-14, -11, -6, -1.5/1.0, +1.5/+2.5, +3.5, +5.5 dB`).
   - **Asymmetric Hysteresis:** Step-down is **immediate** (`target < cur_profile`, or after `2` consecutive retries on timeout), whereas step-up requires **`2` consecutive clean ACKs** (`retries == 0`) and advances **one step at a time** along the active ladder.
   - **Dynamic Re-Fragmentation on Step-Down:** If an in-flight chunk exceeds `max_payload` of the lower profile after stepping down, the excess tail bytes are cleanly prepended back to `app_tx_buf` so no data is lost or truncated.
   - **Dynamic RTT & Turnaround Guard:** `StanagArqSession` measures peer TX overhead (`PTTLead + LeadIn + PTTTail`) exchanged during `CONN_REQ`/`CONN_ACK` and adapts ARQ retry timers dynamically (`measured_rtt_ms` EWMA).

---

## 6. Reference PC Decoder (Python)

A standalone, zero-dependency Python 3 decoder implementing all 3 tiers (**Tier 1 MFSK**, **Tier 2 Narrow 400 baud**, and **Tier 3 Wide 1600 baud**) from standard `48 kHz` 16-bit mono WAV recordings is provided alongside this document:

- [nomad_4538_decoder.py](nomad_4538_decoder.py)

```bash
python nomad_4538_decoder.py recording_48k.wav
```
