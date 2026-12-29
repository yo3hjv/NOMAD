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
1. **Carrier & Symbol Rate Scaled for Amateur SSB Filters (`1650 Hz / 1600 baud`):**
   - Official STANAG 4538 uses an **`1800 Hz` carrier at `2400 baud`**, occupying roughly `600–3000 Hz`.
   - On standard amateur HF SSB transceivers (such as the Lab599 TX-500MP with `~2.4 kHz` crystal/DSP roofing filters), the outer edges of a `2400 baud` signal hit the SSB filter roll-off. In on-radio bench tests (`v12.3.14_fullstanag`), `1800 Hz / 2400 baud` achieved only **1/15 (6.7%)** connection success over real radios.
   - NOMAD's active on-air mode scales the waveform to **`1650 Hz` carrier / `1600 baud`** (`~850–2450 Hz` / `~2.4 kHz` SSB passband, peak `L6 = 3200 bps`), fitting comfortably inside standard SSB passbands. Over the exact same radios, this raised link success to **25/25 (100%)** with ~4 dB better SNR margin and `1084–1184 bps` effective throughput on `10 KB` transfers.
   - Because of this scaling, NOMAD's `1600 baud` mode is **interoperable with other NOMAD TNCs**, not with external `2400 baud` military STANAG 4538 hardware.
2. **ARQ Session & Host Transport Layer:**
   - NOMAD pairs the STANAG-derived PHY/HARQ engine with its own lightweight ARQ state machine (`CONNECT` / `ACK` / `NACK` / `DISCONNECT`) and standard host interfaces (`TCP 8300/8301`, Multi-COM, Bluetooth MUX), rather than the full NATO 3G ALE synchronous scanning/calling suite (Annex A/B).

---

## 3. Technical Positioning & Non-Compatibility Statement

Although **NOMAD STANAG-derived mode for hamradio\*** references **NATO STANAG 4538**, **NOMAD's mode and official STANAG 4538 are not compatible or interoperable over the air.**

While technically related, the similarities between the two are limited and NOMAD's implementation is strictly **derivative**:
- It follows the original technical direction of the standard (single-carrier serial-tone PSK/QAM bursts, convolutional FEC with Viterbi decoding, and HARQ soft-combining).
- However, it introduces deliberate adaptations for standard amateur radio SSB hardware (scaling the waveform to **`1650 Hz / 1600 baud`** to fit `2.4 kHz` amateur transceiver filters, paired with NOMAD's own lightweight ARQ session layer).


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
