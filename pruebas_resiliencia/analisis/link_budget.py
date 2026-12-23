#!/usr/bin/env python3
"""Link budget calculator.

Examples:
  python3 link_budget.py --f 433.92e6 --ptx 10 --gtx 0 --grx 10 --lrx 1 --d 1000 --sens -118
  python3 link_budget.py --f 433.92e6 --ptx 10 --cable-att 50          # bench: power at the SDR input
  python3 link_budget.py --f 433.92e6 --ptx 10 --grx 10 --sens -114 --max-range --margin 10
"""

import argparse
import math
import sys


def fspl_db(d_m: float, f_hz: float) -> float:
    return 20 * math.log10(d_m) + 20 * math.log10(f_hz) - 147.55


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--f", type=float, default=433.92e6, help="frequency [Hz]")
    p.add_argument("--ptx", type=float, default=10, help="TX power [dBm]")
    p.add_argument("--gtx", type=float, default=0, help="TX antenna gain [dBi]")
    p.add_argument("--ltx", type=float, default=0, help="TX losses [dB]")
    p.add_argument("--grx", type=float, default=0, help="RX antenna gain [dBi]")
    p.add_argument("--lrx", type=float, default=0, help="RX losses (cable, connectors) [dB]")
    p.add_argument("--d", type=float, default=1000, help="distance [m]")
    p.add_argument("--sens", type=float, default=None, help="receiver sensitivity [dBm]")
    p.add_argument("--bw", type=float, default=125e3, help="noise bandwidth [Hz]")
    p.add_argument("--nf", type=float, default=7, help="receiver noise figure [dB]")
    p.add_argument("--cable-att", type=float, default=None, help="bench mode: total attenuation TX->RX [dB]")
    p.add_argument("--max-range", action="store_true")
    p.add_argument("--margin", type=float, default=10, help="fade margin for --max-range [dB]")
    a = p.parse_args(argv)

    noise = -174 + 10 * math.log10(a.bw) + a.nf
    eirp = a.ptx + a.gtx - a.ltx
    print(f"f = {a.f/1e6:.3f} MHz, lambda = {299.792458/a.f*1e6:.3f} m, lambda/4 = {299.792458/a.f*1e6/4*100:.2f} cm")
    print(f"EIRP = {eirp:.1f} dBm ({10**(eirp/10):.1f} mW), ERP = {eirp-2.15:.1f} dBm ({10**((eirp-2.15)/10):.1f} mW)")
    if a.cable_att is not None:
        prx = a.ptx - a.cable_att
        print(f"bench: P at receiver input = {prx:.1f} dBm  (keep an RTL-SDR between about -60 and -30 dBm)")
        return 0
    L = fspl_db(a.d, a.f)
    prx = eirp - L + a.grx - a.lrx
    print(f"FSPL({a.d:g} m) = {L:.1f} dB")
    print(f"P_rx = {prx:.1f} dBm ; noise ({a.bw/1e3:g} kHz, NF {a.nf} dB) = {noise:.1f} dBm ; SNR = {prx-noise:.1f} dB")
    if a.sens is not None:
        print(f"margin over sensitivity ({a.sens} dBm) = {prx - a.sens:.1f} dB")
        if a.max_range:
            allowed = eirp + a.grx - a.lrx - a.sens - a.margin
            d_max = 10 ** ((allowed - 20 * math.log10(a.f) + 147.55) / 20)
            print(f"max free-space range with {a.margin} dB margin: {d_max/1000:.1f} km (line of sight!)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
