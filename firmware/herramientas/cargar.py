"""Upload a .hex to the Pro Mini (ATmegaBOOT, STK500v1 @ 57600) without DTR auto-reset, then log Serial.

Why not avrdude: on both kit boards P1.1/F6 (DTR) are tied to GND by design, so auto-reset via P1 is unavailable. avrdude retries in
~1 s cycles and needs the port to itself, so the bootloader window is easy to miss. This script keeps
the port open, polls GET_SYNC every 50 ms and starts writing the moment the bootloader answers.

Entry into the bootloader, in order:
  1. soft: send "!BOOT" at 38400 (works if the running sketch includes SoftBoot.h)
  2. manual: press the Pro Mini RESET button ONCE while "PRESS RESET" is shown (window = --wait s)

Usage:
  python cargar.py <sketch.hex | build dir> [--port COM5] [--wait 90] [--log out.txt] [--monitor 25]
  python cargar.py --probe            only check which way enters the bootloader, write nothing
"""
import argparse, os, sys, time
import serial

SYNC_OK = b"\x14\x10"
PAGE = 128                 # ATmega328P flash page, bytes
APP_MAX = 0x7800           # 30720 B, the 2 KB ATmegaBOOT starts here


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def read_hex(path):
    if os.path.isdir(path):
        hexes = [f for f in os.listdir(path) if f.endswith(".ino.hex")]
        if not hexes:
            raise SystemExit(f"no .ino.hex in {path}")
        path = os.path.join(path, hexes[0])
    mem, base = {}, 0
    for line in open(path):
        line = line.strip()
        if not line.startswith(":"):
            continue
        b = bytes.fromhex(line[1:])
        if sum(b) & 0xFF:
            raise SystemExit(f"bad checksum in {path}: {line}")
        n, addr, typ, data = b[0], (b[1] << 8) | b[2], b[3], b[4:4 + b[0]]
        if typ == 0:
            for i, v in enumerate(data):
                mem[base + addr + i] = v
        elif typ == 2:
            base = ((data[0] << 8) | data[1]) << 4
        elif typ == 4:
            base = ((data[0] << 8) | data[1]) << 16
    top = max(mem) + 1
    if top > APP_MAX:
        raise SystemExit(f"program is {top} B, more than {APP_MAX} B")
    size = (top + PAGE - 1) // PAGE * PAGE
    return path, bytes(mem.get(i, 0xFF) for i in range(size)), top


class Stk:
    def __init__(self, s):
        self.s = s

    def cmd(self, payload, nresp=0, timeout=1.0):
        self.s.write(payload + b"\x20")
        want = 2 + nresp
        got, t0 = b"", time.time()
        while len(got) < want and time.time() - t0 < timeout:
            got += self.s.read(want - len(got))
        if len(got) != want or got[0] != 0x14 or got[-1] != 0x10:
            raise RuntimeError(f"bad reply to {payload[:1]!r}: {got!r}")
        return got[1:-1]


def try_sync(s, seconds):
    """poll GET_SYNC; True as soon as the bootloader answers"""
    s.baudrate = 57600
    s.reset_input_buffer()
    t0, tail = time.time(), b""
    while time.time() - t0 < seconds:
        s.write(b"\x30\x20")
        time.sleep(0.05)
        # read EVERYTHING waiting: a chatty sketch fills the buffer and would hide the reply
        tail = (tail + s.read(max(1, s.in_waiting)))[-8:]
        if SYNC_OK in tail:
            time.sleep(0.05)
            s.reset_input_buffer()
            return True
    return False


def send_boot_key(s):
    s.baudrate = 38400
    s.write(b"!BOOT")
    time.sleep(0.02)


def enter_bootloader(s, wait):
    """alternate "!BOOT" at 38400 (sketch with SoftBoot) and GET_SYNC at 57600 (bootloader after
    any reset: button, or a sketch that resets by itself) until one of them answers"""
    total = 2.0 + max(0, wait)
    t0, told = time.time(), False
    while time.time() - t0 < total:
        send_boot_key(s)
        if try_sync(s, 0.35):
            how = "soft-or-reset" if time.time() - t0 < 2.0 else "manual-or-reset"
            log(f"bootloader reached after {time.time() - t0:.1f} s")
            return how
        if not told and wait > 0 and time.time() - t0 > 2.0:
            log(f">>> PRESS THE PRO MINI RESET BUTTON ONCE NOW (waiting up to {wait} s) <<<")
            told = True
    return None


def program(s, image):
    stk = Stk(s)
    stk.cmd(b"\x30")                                   # sync again
    sig = stk.cmd(b"\x75", 3)
    hw = stk.cmd(b"\x41\x80", 1)[0]
    swmaj = stk.cmd(b"\x41\x81", 1)[0]
    swmin = stk.cmd(b"\x41\x82", 1)[0]
    log(f"signature {sig.hex()} (1e950f = ATmega328P), bootloader HW {hw} SW {swmaj}.{swmin}")
    if sig != b"\x1e\x95\x0f":
        raise RuntimeError("not an ATmega328P")
    stk.cmd(b"\x50")                                   # enter progmode
    t0 = time.time()
    for a in range(0, len(image), PAGE):
        w = a // 2
        stk.cmd(bytes([0x55, w & 0xFF, w >> 8]))
        stk.cmd(bytes([0x64, 0, PAGE, 0x46]) + image[a:a + PAGE])
    log(f"written {len(image)} B in {time.time() - t0:.1f} s")
    bad = 0
    for a in range(0, len(image), PAGE):
        w = a // 2
        stk.cmd(bytes([0x55, w & 0xFF, w >> 8]))
        back = stk.cmd(bytes([0x74, 0, PAGE, 0x46]), PAGE)
        if back != image[a:a + PAGE]:
            bad += 1
            log(f"VERIFY MISMATCH at 0x{a:04X}")
    if bad:
        raise RuntimeError(f"verify failed on {bad} pages")
    log(f"verified {len(image)} B OK")
    stk.cmd(b"\x51")                                   # leave progmode -> sketch starts


def monitor(s, seconds, logfile):
    s.baudrate = 38400
    log(f"serial monitor 38400 for {seconds} s")
    t0, buf = time.time(), b""
    while time.time() - t0 < seconds:
        buf += s.read(512)
    text = buf.decode("latin-1", "replace").replace("\r\n", "\n")
    print(text)
    if logfile:
        with open(logfile, "w", encoding="utf-8") as f:
            f.write(text)
        log(f"saved {logfile}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hex", nargs="?")
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--wait", type=int, default=90)
    ap.add_argument("--monitor", type=int, default=25)
    ap.add_argument("--log")
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()

    s = serial.Serial()
    s.port, s.timeout = a.port, 0.05
    s.dtr = s.rts = False
    s.baudrate = 38400
    s.open()
    try:
        if a.probe:
            how = enter_bootloader(s, a.wait)
            log(f"probe result: {how or 'bootloader NOT reached'}")
            if how:
                Stk(s).cmd(b"\x51")        # leave: sketch restarts
                monitor(s, a.monitor, a.log)
            return 0 if how else 1
        if not a.hex:
            ap.error("se requiere ruta a .hex o carpeta build/ (o usa --probe)")
        path, image, used = read_hex(a.hex)
        log(f"{path}: {used} B")
        how = enter_bootloader(s, a.wait)
        if not how:
            log("bootloader NOT reached: nothing written")
            return 1
        program(s, image)
        monitor(s, a.monitor, a.log)
        return 0
    finally:
        s.close()


if __name__ == "__main__":
    sys.exit(main())
