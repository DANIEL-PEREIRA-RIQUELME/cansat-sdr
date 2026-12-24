#!/usr/bin/env python3
"""Demodulate RFM69 FSK packets from an IQ capture and parse LowPowerLab-format frames (tx_node).

Steps: find the transmitter -> shift to 0 Hz -> decimate -> quadrature discriminator -> bit slicer
-> search preamble+sync (0xAA 0x2D <net>) -> length, to, from, ctl, payload, CRC (tries several CRC-16
variants and the AES 16-byte padding) -> optional AES-128-ECB decryption.

Examples:
  python3 fsk_demod.py ../capturas_iq/T08_55k.cu8 --bitrate 55555 --net 100
  python3 fsk_demod.py ../capturas_iq/synth_dual.cu8 --bitrate 1200 --f-tx 434000000   # pick one of two TX
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

import cansat_rf as rf


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("capture")
    p.add_argument("--fs", type=float)
    p.add_argument("--fc", type=float)
    p.add_argument("--rx-ppm", type=float)
    p.add_argument("--bitrate", type=float, required=True)
    p.add_argument("--fdev", type=float, default=50e3, help="expected deviation (sets the filter bandwidth)")
    p.add_argument("--f-tx", type=float, help="TX frequency to decode [Hz] (default: strongest signal)")
    p.add_argument("--net", type=int, default=100, help="networkID = 2nd sync byte")
    p.add_argument("--aes-key", default=None, help="16-char ASCII key, e.g. sampleEncryptKey")
    p.add_argument("--thresh-db", type=float, default=10.0, help="burst detection threshold over the floor")
    p.add_argument("--csv", default=None, help="write decoded packets to this CSV")
    a = p.parse_args(argv)

    cap = rf.load_capture(a.capture, a.fs, a.fc, a.rx_ppm)
    if rf.clipping_ratio(cap) > 1e-4:
        print("!! WARNING: capture is clipping; decoding may fail and levels are meaningless")
    if a.f_tx:
        f_off = a.f_tx / (1 + cap.rx_ppm * 1e-6) - cap.fc
    else:
        spec = rf.welch_spectrum(cap.iq, cap.fs, 8192, max_hold=True)
        peaks = rf.find_peaks_db(spec)
        if not peaks:
            print("no signal found")
            return 1
        # centre of the strongest pair of tones if they look like FSK, otherwise the strongest peak
        f_off = max(peaks, key=lambda t: t[1])[0]
        near = [pk for pk in peaks if abs(pk[0] - f_off) < 2.5 * a.fdev]
        if len(near) >= 2:
            f_off = float(np.mean(sorted(near, key=lambda t: t[1])[-2:], axis=0)[0])
    bw = 2 * (a.fdev + a.bitrate)
    x, fs2 = rf.mix_and_decimate(cap.iq, cap.fs, f_off, bw)
    sps = fs2 / a.bitrate
    print(f"decoding around {cap.true_freq(f_off)/1e6:.6f} MHz, fs after decimation {fs2/1e3:.1f} kS/s "
          f"({sps:.1f} samples/bit)")

    key = a.aes_key.encode() if a.aes_key else None
    if key and len(key) != 16:
        print("AES key must be 16 bytes")
        return 1
    packets, _ = rf.decode_lpl_bursts(x, fs2, a.bitrate, a.net, a.thresh_db, key)

    ok = sum(1 for pk in packets if pk.crc_variant)
    print(f"{len(packets)} frames with sync found, {ok} with valid CRC\n")
    for pk in packets:
        f_abs = cap.true_freq(f_off + pk.freq_offset_hz)
        txt = pk.payload.decode("ascii", errors="replace").replace("\n", "\\n")
        print(f"t={pk.t_s:8.3f}s  f={f_abs/1e6:.6f} MHz  {pk.level_dbfs:6.1f} dBFS  len={pk.length:3d} "
              f"to={pk.to} from={pk.frm} ctl={pk.ctl}  CRC={'OK ' + pk.crc_variant if pk.crc_variant else 'FAIL'}"
              f"{'  [' + pk.note + ']' if pk.note else ''}")
        print(f"      payload: {txt[:80]}")
    if a.csv:
        Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
        with open(a.csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["t_s", "f_hz", "level_dbfs", "length", "to", "from", "ctl", "crc", "note", "payload_hex"])
            for pk in packets:
                w.writerow([f"{pk.t_s:.4f}", f"{cap.true_freq(f_off + pk.freq_offset_hz):.1f}", f"{pk.level_dbfs:.1f}",
                            pk.length, pk.to, pk.frm, pk.ctl, pk.crc_variant or "FAIL", pk.note, pk.payload.hex()])
    return 0


if __name__ == "__main__":
    sys.exit(main())
