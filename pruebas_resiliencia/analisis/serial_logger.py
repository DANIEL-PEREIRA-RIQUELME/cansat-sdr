#!/usr/bin/env python3
"""Log the serial console of tx_node / rx_node to a file with PC timestamps.

Every line is stored as:  <iso_timestamp>\t<unix_time>\t<line from the Arduino>
Optional commands can be sent at start (e.g. to configure the node), one per --cmd.

Requires pyserial (pip install pyserial).

Example:
  python3 serial_logger.py COM5 ../resultados/T09/rx_run01.log --cmd "m 1k2" --cmd "f 433920000" --cmd reset
"""

import argparse
import sys
import time
from datetime import datetime, timezone


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port")
    p.add_argument("out")
    p.add_argument("--baud", type=int, default=38400)
    p.add_argument("--cmd", action="append", default=[], help="command sent after opening (repeatable)")
    p.add_argument("--seconds", type=float, default=None, help="stop after N seconds")
    a = p.parse_args(argv)

    try:
        import serial
    except ImportError:
        print("pyserial not installed: pip install pyserial")
        return 1

    ser = serial.Serial(a.port, a.baud, timeout=0.5)
    time.sleep(2.0)  # opening the port resets most Arduinos (DTR); wait for the bootloader
    t_end = time.time() + a.seconds if a.seconds else None
    with open(a.out, "a", buffering=1) as fh:
        fh.write(f"# start {datetime.now(timezone.utc).isoformat()} port={a.port} baud={a.baud}\n")
        for c in a.cmd:
            ser.write((c + "\n").encode())
            fh.write(f"# sent: {c}\n")
            time.sleep(0.2)
        try:
            while t_end is None or time.time() < t_end:
                raw = ser.readline()
                if not raw:
                    continue
                line = raw.decode(errors="replace").rstrip()
                now = time.time()
                fh.write(f"{datetime.fromtimestamp(now, timezone.utc).isoformat()}\t{now:.3f}\t{line}\n")
                print(line)
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
