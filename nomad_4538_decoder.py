#!/usr/bin/env python3
"""
NOMAD-4538 Public Reference Decoder (48 kHz, 16-bit mono PCM WAV)
Supports all 3 tiers of the open NOMAD-4538 amateur radio waveform:
  - Tier 1: NOMAD-MFSK (25 / 50 baud 8-FSK, 1300..1700 Hz, LFSR-hopped)
  - Tier 2: NOMAD-4538 Narrow (400 baud @ 1500 Hz, BPSK/QPSK/8-PSK/16-QAM)
  - Tier 3: NOMAD-4538 Wide   (1600 baud @ 1650 Hz, BPSK/QPSK/8-PSK/16-QAM)

Zero external dependencies (Python 3.8+ standard library only).
Usage:
    python nomad_4538_decoder.py recording_48k.wav
"""

import math
import struct
import sys
import wave
from typing import List, Optional, Tuple

FS_HZ = 48000
TAU = 2.0 * math.pi

# --- CRC-8 (Header) & CRC-16/GENIBUS (Payload) ---
def crc8(data: bytes) -> int:
    c = 0x5A
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0x07) & 0xFF if (c & 0x80) else (c << 1) & 0xFF
    return c


def crc16_genibus_ok(frame: bytes) -> bool:
    if len(frame) < 3:
        return False
    crc = 0xFFFF
    for b in frame[:-2]:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    crc ^= 0xFFFF
    rx_crc = (frame[-2] << 8) | frame[-1]
    return crc == rx_crc


# --- PN-15 Scrambler (x^15 + x^14 + 1, seed 0x4A5B) ---
def scramble_inplace(buf: bytearray) -> None:
    lfsr = 0x4A5B
    for i in range(len(buf)):
        mask = 0
        for bit in range(8):
            fb = ((lfsr >> 14) ^ (lfsr >> 13)) & 1
            lfsr = ((lfsr << 1) | fb) & 0x7FFF
            mask |= fb << (7 - bit)
        buf[i] ^= mask


# --- K=7 Viterbi Decoder (G0=0x6D, G1=0x4F, soft LLR: >0 => bit 0, <0 => bit 1) ---
G0, G1 = 0x6D, 0x4F
NEXT_OUT = []
for _st in range(64):
    row = []
    for _b in (0, 1):
        full = ((_st << 1) | _b) & 0x7F
        c0 = (full & G0).bit_count() & 1
        c1 = (full & G1).bit_count() & 1
        row.append((full & 0x3F, c0, c1))
    NEXT_OUT.append(row)


def coded_bit_len(payload_bytes: int, rep: int, punctured: bool) -> int:
    nbits = payload_bytes * 8 + 6
    base = nbits + (nbits + 1) // 2 if punctured else nbits * 2
    return base * max(1, rep)


def deinterleave_llr(llrs: List[int], orig_len: int, cols: int = 16) -> List[int]:
    rows = (orig_len + cols - 1) // cols
    out = [0] * orig_len
    for r in range(rows):
        for c in range(cols):
            orig = r * cols + c
            if orig < orig_len:
                out[orig] = llrs[c * rows + r]
    return out


def decode_viterbi(llrs: List[int], payload_bytes: int, rep: int, punctured: bool) -> bytearray:
    nbits = payload_bytes * 8 + 6
    base_len = nbits + (nbits + 1) // 2 if punctured else nbits * 2
    r = max(1, rep)

    def comb(j: int) -> int:
        if j >= base_len:
            return 0
        s = 0
        for k in range(r):
            idx = k * base_len + j
            if idx < len(llrs):
                s += llrs[idx]
        return s

    INF = 10**9
    pm = [-INF] * 64
    pm[0] = 0
    tb = [0] * nbits
    j = 0
    for i in range(nbits):
        l0 = comb(j)
        if punctured and (i & 1) == 1:
            l1, has1 = 0, False
            j += 1
        else:
            l1, has1 = comb(j + 1), True
            j += 2

        npm = [-INF] * 64
        tb_row = 0
        for st in range(64):
            cur = pm[st]
            if cur <= -INF // 2:
                continue
            for b in (0, 1):
                nst, c0, c1 = NEXT_OUT[st][b]
                m = cur + (l0 if c0 == 0 else -l0)
                if has1:
                    m += l1 if c1 == 0 else -l1
                if m > npm[nst]:
                    npm[nst] = m
                    if b == 1:
                        tb_row |= 1 << nst
                    else:
                        tb_row &= ~(1 << nst)
        pm = npm
        tb[i] = tb_row

    out = bytearray(payload_bytes)
    st = 0
    for i in range(nbits - 1, -1, -1):
        b = (tb[i] >> st) & 1
        if i < payload_bytes * 8 and b:
            out[i >> 3] |= 1 << (7 - (i & 7))
        # Find predecessor state for tail-biting/zero-tail traceback
        for pst in range(64):
            if NEXT_OUT[pst][b][0] == st:
                st = pst
                break
    return out


# --- Profile Table (0..11) ---
# (name, tier, mod_type, rep, punctured, max_payload)
PROFILES = [
    ("4538-ldl-150",  3, "bpsk",  4, False, 48),
    ("4538-ldl-300",  3, "bpsk",  2, False, 64),
    ("4538-ldl-600",  3, "qpsk",  2, False, 96),
    ("4538-hdl-1200", 3, "qpsk",  1, False, 160),
    ("4538-hdl-2400", 3, "8psk",  1, True,  256),
    ("4538-hdl-4800", 3, "16qam", 1, True,  288),
    ("4538-mfsk-25",  1, "8fsk",  2, False, 64),
    ("4538-mfsk-50",  1, "8fsk",  1, False, 96),
    ("4538-n-bpsk",   2, "bpsk",  2, False, 48),
    ("4538-n-qpsk",   2, "qpsk",  1, False, 96),
    ("4538-n-8psk",   2, "8psk",  1, True,  160),
    ("4538-n-16qam",  2, "16qam", 1, True,  224),
]


# ==============================================================================
# Tier 1 Decoder: NOMAD-MFSK (25 / 50 baud 8-FSK @ 1500 Hz, 1300..1700 Hz)
# ==============================================================================
MFSK_DECIM = 16
MFSK_BB_HZ = FS_HZ // MFSK_DECIM  # 3000 Hz
MFSK_SYNC = [1, 1, -1, 1, -1, -1, 1, -1]
MFSK_SYNC_SPS = 60  # 50 baud @ 3 kHz


def mfsk_hop(sym_idx: int) -> int:
    s = (0x5D ^ ((sym_idx * 0x37) & 0xFF)) & 0xFF
    for _ in range(3):
        lsb = s & 1
        s >>= 1
        if lsb:
            s ^= 0xB8
    return s & 7


def mfsk_tone_hz(sym_idx: int, tone: int) -> float:
    return -175.0 + ((tone ^ mfsk_hop(sym_idx)) & 7) * 50.0


def decode_mfsk_all(samples: List[int]) -> List[Tuple[str, bytes]]:
    # Downconvert 1500 Hz -> 3 kHz complex baseband
    dphi = -TAU * 1500.0 / FS_HZ
    dr, di = math.cos(dphi), math.sin(dphi)
    lr, li = 1.0, 0.0
    bb_r, bb_i = [], []
    ar, ai, cnt = 0.0, 0.0, 0
    for s in samples:
        x = float(s)
        ar += x * lr
        ai += x * li
        lr, li = lr * dr - li * di, lr * di + li * dr
        cnt += 1
        if cnt == MFSK_DECIM:
            bb_r.append(ar / MFSK_DECIM)
            bb_i.append(ai / MFSK_DECIM)
            ar, ai, cnt = 0.0, 0.0, 0
            n = math.hypot(lr, li)
            if n > 1e-6:
                lr, li = lr / n, li / n

    def tone_energy(pos: int, length: int, f_hz: float) -> float:
        w = -TAU * f_hz / MFSK_BB_HZ
        cdr, cdi = math.cos(w), math.sin(w)
        cr, ci = 1.0, 0.0
        sr, si = 0.0, 0.0
        for k in range(length):
            xr, xi = bb_r[pos + k], bb_i[pos + k]
            sr += xr * cr - xi * ci
            si += xr * ci + xi * cr
            cr, ci = cr * cdr - ci * cdi, cr * cdi + ci * cdr
        return (sr * sr + si * si) / max(1, length * length)

    def sync_score(pos: int) -> float:
        sig, opp = 0.0, 0.0
        for i, p in enumerate(MFSK_SYNC):
            f_on = p * 150.0
            sig += tone_energy(pos + i * MFSK_SYNC_SPS, MFSK_SYNC_SPS, f_on)
            opp += tone_energy(pos + i * MFSK_SYNC_SPS, MFSK_SYNC_SPS, -f_on)
        return (sig - opp) / (sig + opp + 1e-12) if sig > 1e-12 else 0.0

    def extract_llrs(pos: int, sps: int, n_syms: int, hop_base: int) -> List[int]:
        out = []
        for s in range(n_syms):
            e = [tone_energy(pos + s * sps, sps, mfsk_tone_hz(s + hop_base, t)) for t in range(8)]
            me = max(e)
            noise = max(1e-12, (sum(e) - me) / 7.0)
            scale = 64.0 / (noise * 4.0 + me * 0.25)
            for b in range(3):
                sh = 2 - b
                m0 = max(e[t] for t in range(8) if ((t >> sh) & 1) == 0)
                m1 = max(e[t] for t in range(8) if ((t >> sh) & 1) == 1)
                v = int(max(-200.0, min(200.0, (m0 - m1) * scale)))
                out.append(v)
        return out

    decoded = []
    sync_bb = len(MFSK_SYNC) * MFSK_SYNC_SPS
    hdr_bb = 20 * 60
    pos = 0
    while pos + sync_bb + hdr_bb + 60 <= len(bb_r):
        sc = sync_score(pos)
        if sc < 0.45:
            pos += 15
            continue
        best_p, best_s = pos, sc
        for p in range(max(0, pos - 15), min(len(bb_r) - sync_bb - hdr_bb, pos + 16), 3):
            s2 = sync_score(p)
            if s2 > best_s:
                best_p, best_s = p, s2
        hdr_llrs = extract_llrs(best_p + sync_bb, 60, 20, 0)
        hdr = decode_viterbi(hdr_llrs[:60], 3, 1, False)
        if crc8(bytes(hdr[:2])) != hdr[2]:
            pos = max(pos + 15, best_p + 15)
            continue
        speed50 = (hdr[0] & 0x80) != 0
        plen = hdr[1]
        if plen == 0 or plen > 96:
            pos = max(pos + 15, best_p + 15)
            continue
        rep = 1 if speed50 else 2
        sps = 60 if speed50 else 120
        cbits = coded_bit_len(plen + 2, rep, False)
        tbits = ((cbits + 15) // 16) * 16
        nsyms = (tbits + 2) // 3
        dstart = best_p + sync_bb + hdr_bb
        if dstart + nsyms * sps > len(bb_r):
            break
        dllrs = extract_llrs(dstart, sps, nsyms, 32)
        deilv = deinterleave_llr(dllrs[:tbits], cbits, 16)
        frame = decode_viterbi(deilv, plen + 2, rep, False)
        scramble_inplace(frame)
        if crc16_genibus_ok(bytes(frame)):
            name = "4538-mfsk-50" if speed50 else "4538-mfsk-25"
            decoded.append((name, bytes(frame[:plen])))
            pos = dstart + nsyms * sps
        else:
            pos = max(pos + 30, best_p + 30)
    return decoded


# ==============================================================================
# Tier 2 & 3 Decoder: Serial-Tone PSK/QAM (400 baud @ 1500 Hz / 1600 baud @ 1650 Hz)
# ==============================================================================
PREAMBLE = [
    1, 1, 1, 1, 1, -1, -1, -1, 1, 1, -1, 1, 1, 1, -1, 1,
    -1, 1, -1, -1, -1, -1, 1, -1, -1, 1, -1, 1, 1, -1, -1, 1,
]
PILOT = [1, -1, 1, 1]
RX_LPF_TAPS = [
    -0.000700, -0.000527, -0.000312,  0.000070,  0.000764,  0.001919,  0.003673,  0.006141,
     0.009394,  0.013450,  0.018267,  0.023740,  0.029699,  0.035923,  0.042146,  0.048083,
     0.053439,  0.057938,  0.061341,  0.063461,  0.064181,  0.063461,  0.061341,  0.057938,
     0.053439,  0.048083,  0.042146,  0.035923,  0.029699,  0.023740,  0.018267,  0.013450,
     0.009394,  0.006141,  0.003673,  0.001919,  0.000764,  0.000070, -0.000312, -0.000527,
    -0.000700,
]
RX_MF_TAPS = [
     0.019443, -0.020348, -0.062699, -0.028828,  0.114111,  0.291848,  0.372945,
     0.291848,  0.114111, -0.028828, -0.062699, -0.020348,  0.019443,
]
PSK8_LUT = [
    (1.0, 0.0), (0.70710677, 0.70710677), (-0.70710677, 0.70710677), (0.0, 1.0),
    (0.70710677, -0.70710677), (0.0, -1.0), (-1.0, 0.0), (-0.70710677, -0.70710677),
]


def demap_soft(re: float, im: float, mod_type: str) -> List[int]:
    if mod_type == "bpsk":
        return [int(max(-200.0, min(200.0, re * 100.0)))]
    if mod_type == "qpsk":
        s = 100.0 / 0.70710677
        return [
            int(max(-200.0, min(200.0, re * s))),
            int(max(-200.0, min(200.0, im * s))),
        ]
    if mod_type == "8psk":
        out = []
        for b in range(3):
            sh = 2 - b
            d0, d1 = 1e9, 1e9
            for g, (pr, pi) in enumerate(PSK8_LUT):
                d2 = (re - pr) ** 2 + (im - pi) ** 2
                if ((g >> sh) & 1) == 0:
                    d0 = min(d0, d2)
                else:
                    d1 = min(d1, d2)
            out.append(int(max(-200.0, min(200.0, (d1 - d0) * 140.0))))
        return out
    # 16-QAM
    lv = 1.0 / math.sqrt(10.0)
    k = 100.0 / (2.0 * lv)
    return [
        int(max(-200.0, min(200.0, re * k))),
        int(max(-200.0, min(200.0, (2.0 * lv - abs(re)) * k))),
        int(max(-200.0, min(200.0, im * k))),
        int(max(-200.0, min(200.0, (2.0 * lv - abs(im)) * k))),
    ]


def decode_serial_all(samples: List[int], narrow: bool) -> List[Tuple[str, bytes]]:
    carrier = 1500.0 if narrow else 1650.0
    baud = 400 if narrow else 1600
    w = TAU * carrier / FS_HZ
    dr, di = math.cos(w), -math.sin(w)
    lr, li = 1.0, 0.0

    lpf_r, lpf_i = [0.0] * 41, [0.0] * 41
    mf_r, mf_i = [0.0] * 13, [0.0] * 13
    lidx, midx, dcnt = 0, 0, 0
    d2_r, d2_i, d2_cnt = 0.0, 0.0, 0
    bb_r, bb_i = [], []

    for s in samples:
        x = s / 32768.0
        lpf_r[lidx] = 2.0 * x * lr
        lpf_i[lidx] = 2.0 * x * li
        lr, li = lr * dr - li * di, lr * di + li * dr
        n = math.hypot(lr, li)
        if n > 1e-6:
            lr, li = lr / n, li / n

        dcnt += 1
        if dcnt >= 10:
            dcnt = 0
            yr, yi = 0.0, 0.0
            idx = lidx
            for tap in RX_LPF_TAPS:
                yr += lpf_r[idx] * tap
                yi += lpf_i[idx] * tap
                idx = 40 if idx == 0 else idx - 1
            emit = True
            if narrow:
                d2_r += yr
                d2_i += yi
                d2_cnt += 1
                if d2_cnt >= 4:
                    yr, yi = d2_r * 0.25, d2_i * 0.25
                    d2_r, d2_i, d2_cnt = 0.0, 0.0, 0
                else:
                    emit = False
            if emit:
                mf_r[midx], mf_i[midx] = yr, yi
                mr, mi = 0.0, 0.0
                j = midx
                for tap in RX_MF_TAPS:
                    mr += mf_r[j] * tap
                    mi += mf_i[j] * tap
                    j = 12 if j == 0 else j - 1
                midx = (midx + 1) % 13
                bb_r.append(mr)
                bb_i.append(mi)
        lidx = (lidx + 1) % 41

    def get_frac(pos: int, frac: float) -> Optional[Tuple[float, float]]:
        if frac == 0.0:
            return (bb_r[pos], bb_i[pos]) if 0 <= pos < len(bb_r) else None
        i0, t = (pos, frac) if frac > 0.0 else (pos - 1, 1.0 + frac)
        if i0 < 0 or i0 + 1 >= len(bb_r):
            return None
        return (bb_r[i0] + (bb_r[i0 + 1] - bb_r[i0]) * t,
                bb_i[i0] + (bb_i[i0 + 1] - bb_i[i0]) * t)

    def get_derot(start: int, sym_i: int, frac: float, cfo: float) -> Optional[Tuple[float, float]]:
        pt = get_frac(start + sym_i * 3, frac)
        if pt is None:
            return None
        ang = -cfo * sym_i
        ca, sa = math.cos(ang), math.sin(ang)
        return (pt[0] * ca - pt[1] * sa, pt[0] * sa + pt[1] * ca)

    decoded = []
    pos = 0
    needed_hdr = (32 + 72) * 3
    while pos + needed_hdr <= len(bb_r):
        diff_r, diff_i, pwr = 0.0, 0.0, 0.0
        for i in range(31):
            r0, i0 = bb_r[pos + i * 3], bb_i[pos + i * 3]
            r1, i1 = bb_r[pos + (i + 1) * 3], bb_i[pos + (i + 1) * 3]
            pd = PREAMBLE[i] * PREAMBLE[i + 1]
            diff_r += (r1 * r0 + i1 * i0) * pd
            diff_i += (i1 * r0 - r1 * i0) * pd
            pwr += r0 * r0 + i0 * i0
        if pwr < 1e-6 or (diff_r * diff_r + diff_i * diff_i) < (0.35 * pwr) ** 2:
            pos += 1
            continue

        # Refine peak & sub-sample timing
        best_p, best_mag2 = pos, diff_r * diff_r + diff_i * diff_i
        for cand in range(pos + 1, min(len(bb_r) - needed_hdr, pos + 4)):
            dr2, di2 = 0.0, 0.0
            for i in range(31):
                r0, i0 = bb_r[cand + i * 3], bb_i[cand + i * 3]
                r1, i1 = bb_r[cand + (i + 1) * 3], bb_i[cand + (i + 1) * 3]
                pd = PREAMBLE[i] * PREAMBLE[i + 1]
                dr2 += (r1 * r0 + i1 * i0) * pd
                di2 += (i1 * r0 - r1 * i0) * pd
            m2 = dr2 * dr2 + di2 * di2
            if m2 > best_mag2:
                best_p, best_mag2 = cand, m2
        pos = best_p

        best_frac, best_dr, best_di, best_fm2 = 0.0, 0.0, 0.0, -1.0
        for fi in range(-2, 3):
            cf = fi * 0.25
            dr2, di2 = 0.0, 0.0
            for i in range(31):
                a, b = get_frac(pos + i * 3, cf), get_frac(pos + (i + 1) * 3, cf)
                if a is None or b is None:
                    break
                pd = PREAMBLE[i] * PREAMBLE[i + 1]
                dr2 += (b[0] * a[0] + b[1] * a[1]) * pd
                di2 += (b[1] * a[0] - b[0] * a[1]) * pd
            if dr2 * dr2 + di2 * di2 > best_fm2:
                best_frac, best_dr, best_di, best_fm2 = cf, dr2, di2, dr2 * dr2 + di2 * di2

        cfo_0 = math.atan2(best_di, best_dr)
        cfo_step = TAU * 3.0 / baud
        cfo, hr, hi, bcoh = cfo_0, 0.0, 0.0, -1.0
        for st in range(-3, 4):
            cc = cfo_0 + st * cfo_step
            cr, ci = 0.0, 0.0
            for i in range(32):
                s = get_derot(pos, i, best_frac, cc)
                if s is None:
                    break
                cr += s[0] * PREAMBLE[i]
                ci += s[1] * PREAMBLE[i]
            if cr * cr + ci * ci > bcoh:
                bcoh, cfo, hr, hi = cr * cr + ci * ci, cc, cr / 32.0, ci / 32.0

        h2 = hr * hr + hi * hi
        if h2 < 1e-8:
            pos += 1
            continue
        eq_r, eq_i = hr / h2, -hi / h2

        # Decode 24-bit repeated header (72 BPSK symbols)
        hdr = bytearray(3)
        for bi in range(3):
            bv = 0
            for bit in range(8):
                acc = 0.0
                for rep in range(3):
                    si = 32 + rep * 24 + bi * 8 + bit
                    s = get_derot(pos, si, best_frac, cfo)
                    if s is not None:
                        acc += s[0] * eq_r - s[1] * eq_i
                if acc < 0.0:
                    bv |= 1 << (7 - bit)
            hdr[bi] = bv

        if crc8(bytes(hdr[:2])) != hdr[2]:
            pos += 1
            continue
        pidx = (hdr[0] >> 4) & 0x0F
        plen = ((hdr[0] & 0x03) << 8) | hdr[1]
        if pidx >= len(PROFILES) or plen == 0 or plen > PROFILES[pidx][5]:
            pos += 1
            continue

        pname, _, mod_type, rep, punc, _ = PROFILES[pidx]
        cbits = coded_bit_len(plen + 2, rep, punc)
        rows = (cbits + 15) // 16
        tbits = rows * 16
        bps = {"bpsk": 1, "qpsk": 2, "8psk": 3, "16qam": 4}[mod_type]
        nsyms = (tbits + bps - 1) // bps
        npilots = (nsyms // 32) * 4
        end_pos = pos + (32 + 72 + nsyms + npilots) * 3
        if end_pos + 5 >= len(bb_r):
            break

        llrs = []
        si = 32 + 72
        dcount = 0
        while dcount < nsyms:
            s = get_derot(pos, si, best_frac, cfo)
            er, ei = s[0] * eq_r - s[1] * eq_i, s[0] * eq_i + s[1] * eq_r
            llrs.extend(demap_soft(er, ei, mod_type))
            si += 1
            dcount += 1
            if dcount % 32 == 0 and dcount < nsyms:
                pr, pi = 0.0, 0.0
                for p in PILOT:
                    sp = get_derot(pos, si, best_frac, cfo)
                    pr += sp[0] * p
                    pi += sp[1] * p
                    si += 1
                ph2 = (pr / 4.0) ** 2 + (pi / 4.0) ** 2
                if ph2 > 1e-8:
                    eq_r, eq_i = (pr / 4.0) / ph2, -(pi / 4.0) / ph2

        deilv = deinterleave_llr(llrs[:tbits], cbits, 16)
        frame = decode_viterbi(deilv, plen + 2, rep, punc)
        scramble_inplace(frame)
        if crc16_genibus_ok(bytes(frame)):
            decoded.append((pname, bytes(frame[:plen])))
        pos = end_pos
    return decoded


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python nomad_4538_decoder.py <recording_48k.wav>")
        sys.exit(1)
    with wave.open(sys.argv[1], "rb") as wf:
        assert wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == FS_HZ, \
            "WAV must be 48000 Hz, 16-bit, mono PCM"
        raw = wf.readframes(wf.getnframes())
    samples = list(struct.unpack(f"<{len(raw) // 2}h", raw))

    results = []
    for pname, payload in decode_mfsk_all(samples):
        results.append(("Tier 1 MFSK", pname, payload))
    for pname, payload in decode_serial_all(samples, narrow=True):
        results.append(("Tier 2 Narrow", pname, payload))
    for pname, payload in decode_serial_all(samples, narrow=False):
        results.append(("Tier 3 Wide", pname, payload))

    if not results:
        print("No valid NOMAD-4538 frames decoded.")
    for tier, pname, payload in results:
        text = payload.decode("utf-8", errors="replace")
        print(f"[{tier}] {pname} ({len(payload)} B): {text!r}")


if __name__ == "__main__":
    main()
