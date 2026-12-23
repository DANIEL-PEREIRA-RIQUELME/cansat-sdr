"""FT232RL pin check (D2XX async bit-bang): reads each pin, then drives DTR# and RTS# and reads them back.
Bit map (FT232R): D0 TXD, D1 RXD, D2 RTS#, D3 CTS#, D4 DTR#, D5 DSR#, D6 DCD#, D7 RI#.
Usage: python ft232_pines.py [--serial SERIAL]. Close the serial port while this runs.
A pin that reads 0 while the FT232RL itself drives it to 1 is held to GND from outside (short)."""
import argparse, ctypes as C, time

parser = argparse.ArgumentParser(description="FT232RL pin short checker (Windows D2XX)")
parser.add_argument("--serial", help="USB serial number (optional; auto-detects device 0 if omitted)")
args = parser.parse_args()

ft = C.WinDLL(r"C:\Windows\System32\ftd2xx.dll")
NAMES = ["TXD", "RXD", "RTS#", "CTS#", "DTR#", "DSR#", "DCD#", "RI#"]
DTR, RTS = 0x10, 0x04

def chk(st, what):
    if st != 0:
        raise SystemExit(f"{what} failed, FT_STATUS={st}")

h = C.c_void_p()
if args.serial:
    chk(ft.FT_OpenEx(C.c_char_p(args.serial.encode()), 1, C.byref(h)), "FT_OpenEx")
else:
    chk(ft.FT_Open(0, C.byref(h)), "FT_Open(0)")

def mode(mask, m):
    chk(ft.FT_SetBitMode(h, C.c_ubyte(mask), C.c_ubyte(m)), "FT_SetBitMode")

def pins():
    v = C.c_ubyte(); chk(ft.FT_GetBitMode(h, C.byref(v)), "FT_GetBitMode"); return v.value

def show(tag, v):
    print(f"{tag:42s} 0x{v:02X}  " + " ".join(f"{n}={(v >> i) & 1}" for i, n in enumerate(NAMES)))

def write(b):
    n = C.c_ulong(); chk(ft.FT_Write(h, C.c_char_p(bytes([b])), 1, C.byref(n)), "FT_Write")

def try_sync(tag):
    """back to UART mode at 57600 and send STK500 GET_SYNC for 1.5 s"""
    mode(0x00, 0x00)
    chk(ft.FT_SetBaudRate(h, 57600), "baud")
    chk(ft.FT_SetDataCharacteristics(h, 8, 0, 0), "fmt")
    chk(ft.FT_SetTimeouts(h, 50, 50), "timeouts")
    chk(ft.FT_Purge(h, 3), "purge")
    got = b""; t0 = time.time(); buf = C.create_string_buffer(64); n = C.c_ulong()
    while time.time() - t0 < 1.5 and b"\x14\x10" not in got:
        ft.FT_Write(h, C.c_char_p(b"\x30\x20"), 2, C.byref(n))
        time.sleep(0.05)
        ft.FT_Read(h, buf, 64, C.byref(n)); got += buf.raw[:n.value]
    print(f"   -> GET_SYNC after {tag}: {'IN SYNC (bootloader answered)' if b'\x14\x10' in got else 'no answer'}  rx={got[:16]!r}")

chk(ft.FT_SetBaudRate(h, 9600), "baud")

# 1) every pin an input
mode(0x00, 0x01)
time.sleep(0.05)
for i in range(3):
    show(f"all inputs, read {i+1}", pins()); time.sleep(0.05)

# 2) drive DTR# only: HIGH, LOW, HIGH. Read back what the pin really is.
for line, bit in (("DTR#", DTR), ("RTS#", RTS)):
    mode(bit, 0x01)
    write(bit);  time.sleep(0.05); show(f"{line} driven HIGH (1)", pins())
    write(0x00); time.sleep(0.10); show(f"{line} driven LOW  (0)", pins())
    write(bit);  time.sleep(0.002); show(f"{line} driven HIGH again (falling+rising edge)", pins())
    try_sync(f"{line} LOW 100 ms pulse in bit-bang")
    mode(0x00, 0x01); time.sleep(1.5)

mode(0x00, 0x00)   # back to normal UART
ft.FT_Close(h)
print("done, FT232RL back to UART mode")
