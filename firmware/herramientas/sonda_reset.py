"""1) Is a sketch alive? send '?' at 38400 and print any reply.
2) Does a DTR/RTS pulse enter the bootloader? pulse, then STK500 GET_SYNC (0x30 0x20) at 57600, expect 0x14 0x10."""
import sys, time, serial
PORT = sys.argv[1] if len(sys.argv) > 1 else "COM5"

def opn(baud):
    s = serial.Serial(); s.port, s.baudrate, s.timeout = PORT, baud, 0.05
    s.dtr = False; s.rts = False; s.open(); return s

s = opn(38400)
s.reset_input_buffer(); s.write(b"?\n"); time.sleep(1.5)
r = s.read(200); print("sketch reply to '?':", repr(r)); s.close()

def sync_after(line, low_ms):
    s = opn(57600)
    s.reset_input_buffer()
    if line:
        setattr(s, line, True); time.sleep(low_ms / 1000); setattr(s, line, False)
    got = b""; t0 = time.time()
    while time.time() - t0 < 1.5:
        s.write(b"\x30\x20"); time.sleep(0.06)
        got += s.read(64)
        if b"\x14\x10" in got: break
    s.close()
    ok = b"\x14\x10" in got
    print(f"GET_SYNC after {line or 'nothing'} ({low_ms} ms): {'IN SYNC' if ok else 'no sync'}  t={time.time()-t0:.2f}s  rx={got[:20]!r}")
    return ok

sync_after(None, 0)
for line in ("dtr", "rts"):
    for ms in (1, 50, 250):
        sync_after(line, ms)
        time.sleep(1.2)   # let any bootloader time out back into the sketch
