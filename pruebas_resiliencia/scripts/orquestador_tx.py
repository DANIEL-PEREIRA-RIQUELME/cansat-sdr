#!/usr/bin/env python3
"""orquestador_tx - drive 1 or 2 round boards running tx_resiliencia.ino.
(prueba_rapida_tx2.ino has its own local 'r00' sequence and does not implement 'id'/'v'.)

What it does:
  * opens the board(s) at 38400 baud, sets ``id A`` / ``id B`` and prints their status (``?``);
  * optionally launches a timed test on both boards back-to-back (< 5 ms apart) with ``run <TEST>``;
    dual-TX tests (R07..R12) are sent as e.g. ``run R07`` and each board picks its own role (R07A/R07B);
  * logs every serial line with PC UTC ISO time and ``t_rel_s`` (seconds since the script started);
  * writes a JSON side-car with ``center_freq_hz``, ``sample_rate``, ``gain_db``, ``test_id`` and the
    ``events`` (EVT lines), ``hops`` (HOP lines) and ``warnings`` (WARN lines). Name it like the GNU Radio
    ``.cf32`` + ``.json`` and ``pruebas_resiliencia/analisis/cansat_rf.py::load_capture()`` picks it up automatically;
  * on Ctrl+C (and on every exit) sends ``stop`` to every board so no radio is left transmitting.

Examples:
  python orquestador_tx.py --list
  python orquestador_tx.py --port-a COM5                                  # status only
  python orquestador_tx.py --port-a COM5 --test R01 --gain 0 --wait-enter
  python orquestador_tx.py --port-a COM5 --port-b COM6 --test R07
  python orquestador_tx.py --port-a COM5 --port-b COM6 --cmd "p 3" --cmd "B:f 434020000" --interactive
  python orquestador_tx.py --port-a COM5 --test R05H --unlock             # external 3.3 V supply only!

Requires: pyserial (pip install pyserial).
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import serial
except ImportError:  # pragma: no cover
    sys.exit("pyserial is missing: pip install pyserial")

BAUD = 38400
HERE = Path(__file__).resolve().parent
DEFAULT_OUT_DIR = HERE.parent / "capturas_iq"
FC_FIXED = 433_820_000   # 100 kHz below 433.92 MHz (keeps RTL-SDR DC spike away)
FC_BAND = 433_850_000    # off-centre for R06/R09 sweeps & hops (avoids DC spike and mirror IQ images)
FC_R08 = 433_700_000     # R08 CW+CW/IM3: separates TX-A/TX-B, IM3 (433.62/434.22) and IQ images completely

# test -> (duration s, SDR centre frequency, needs 2 TX, description). Matches PLAN_PRUEBAS_RESILIENCIA.md.
TESTS: dict[str, tuple[int, int, bool, str]] = {
    "R00":  (30, FC_FIXED, False, "Bring-up: silence -> CW 433.92 -> 1k2 beacon (prueba_rapida_tx2 or tx_resiliencia)"),
    "R01":  (70, FC_FIXED, False, "Carson BW staircase 4k8 -> 300k/300k, whitening, len 50"),
    "R02":  (70, FC_FIXED, False, "CW -> FSK -> GFSK BT1.0/0.5/0.3 -> OOK 19k2 sh0/sh1"),
    "R03":  (60, FC_FIXED, False, "Pattern 0x00/0xAA/ASCII x DC-free none/whitening/manchester"),
    "R04":  (60, FC_FIXED, False, "PaRamp 3.4 ms .. 10 us with 55k bursts every 25 ms"),
    "R05":  (70, FC_FIXED, False, "Power staircase -2..+10 dBm (4k8 GFSK, per 500 ms, USB/EU safe)"),
    "R05H": (70, FC_FIXED, False, "Power staircase +10..+17 dBm (needs --unlock + external supply / attenuator)"),
    "R06":  (90, FC_BAND,  False, "Frequency comb 433.20..434.64 MHz, 180 kHz steps (inside EU SRD with Carson BW)"),
    "R06F": (30, FC_BAND,  False, "Fast sweep: same 9 channels, hop every 250 ms"),
    "R07":  (80, FC_FIXED, True,  "Co-channel capture: A 0 dBm, B OFF -> -2..+12 dBm"),
    "R08":  (60, FC_R08,   True,  "CW + CW crystal beat and IM3 (fc=433.70 MHz avoids DC/IQ image)"),
    "R09A": (90, FC_BAND,  True,  "Slow hop collision: A 433.92 fixed, B 433.52..434.32"),
    "R09B": (90, FC_BAND,  True,  "X-crossing: A sweeps up, B sweeps down"),
    "R09C": (40, FC_BAND,  True,  "Fast FHSS: A 433.92 4k8, B PRNG 8 ch every 200 ms"),
    "R10":  (70, FC_FIXED, True,  "Narrowband victim vs wideband aggressor at +150 kHz"),
    "R11":  (60, FC_FIXED, True,  "FSK victim vs OOK approaching +200 -> 0 kHz"),
    "R12":  (60, FC_FIXED, True,  "TDMA (with periodic sync) vs ALOHA -> 100 % synced collision"),
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def resolve_test(name: str) -> str:
    """Accept R07, R07A, R09A, R09A_B ... and return the TESTS key."""
    t = name.upper()
    for cand in (t, t[:-2] if len(t) > 2 and t[-2] == "_" else "", t[:-1]):
        if cand in TESTS:
            return cand
    raise SystemExit(f"unknown test {name!r}; use --list")


def parse_desc(desc: str) -> dict:
    """'pkt f_khz=433920 p=0 br=4800 ...' -> {'action': 'pkt', 'f_khz': 433920, ...}."""
    tokens = desc.split()
    params: dict = {"action": tokens[0] if tokens else ""}
    for tok in tokens[1:]:
        key, _, val = tok.partition("=")
        try:
            params[key] = int(val)
        except ValueError:
            params[key] = val
    return params


class Recorder:
    """Thread-safe sink for every serial line: console, text log and structured events."""

    def __init__(self, show_tx: bool):
        self.t0 = time.perf_counter()
        self.lock = threading.Lock()
        self.show_tx = show_tx
        self.raw: list[str] = []          # tab-separated log lines, written to disk at the end
        self.events: list[dict] = []
        self.hops: list[dict] = []
        self.warnings: list[dict] = []
        self.ended: set[str] = set()      # boards that printed EVT ...,END,...
        self.last_step: dict[str, str] = {}
        self.run_t_rel: float | None = None

    def t_rel(self) -> float:
        return time.perf_counter() - self.t0

    def record(self, board: str, text: str, outgoing: bool = False) -> None:
        t_rel = self.t_rel()
        t_epoch = time.time()
        t_utc = utc_now().isoformat(timespec="milliseconds")
        with self.lock:
            arrow = ">" if outgoing else "<"
            self.raw.append(f"{t_utc}\t{t_rel:.3f}\t{board}\t{arrow}\t{text}")
            if outgoing or self.show_tx or not text.startswith("TX,"):
                print(f"[{t_rel:8.3f}] {board}{arrow} {text}", flush=True)
            if outgoing:
                return
            base = {"board": board, "t_utc": t_utc, "t_epoch_s": round(t_epoch, 4), "t_rel_s": round(t_rel, 4)}
            if self.run_t_rel is not None:
                base["t_run_s"] = round(t_rel - self.run_t_rel, 4)
            parts = text.split(",")
            try:
                if parts[0] == "EVT" and len(parts) >= 6:
                    p = text.split(",", 5)
                    ev = dict(base, fw_ms=int(p[1]), id=p[2], test=p[3], step=p[4], desc=p[5])
                    ev["params"] = parse_desc(p[5]) if p[4] != "END" else {}
                    self.events.append(ev)
                    self.last_step[board] = p[4]
                    if p[4] == "END":
                        self.ended.add(board)
                elif parts[0] == "HOP" and len(parts) == 4:
                    self.hops.append(dict(base, fw_ms=int(parts[1]), id=parts[2], f_khz=int(parts[3])))
                elif parts[0] == "WARN":
                    self.warnings.append(dict(base, text=text))
            except ValueError:
                pass  # garbled line (e.g. right after reset): keep it only in the raw log


class Board:
    def __init__(self, name: str, port: str, rec: Recorder, baud: int = BAUD):
        self.name, self.port, self.rec = name, port, rec
        self.ser = serial.Serial(port, baud, timeout=0.1, write_timeout=1.0)
        self.alive = True
        self.thread = threading.Thread(target=self._reader, name=f"rx-{name}", daemon=True)
        self.thread.start()

    def _reader(self) -> None:
        # Accumulate until '\n' so long EVT lines are never truncated across pyserial timeouts (audit M7).
        buf = bytearray()
        while self.alive:
            try:
                chunk = self.ser.read(self.ser.in_waiting or 1)
            except (serial.SerialException, OSError) as exc:
                if self.alive:
                    self.rec.record(self.name, f"# serial error: {exc}")
                break
            if not chunk:
                continue
            buf.extend(chunk)
            while True:
                nl = buf.find(b"\n")
                if nl < 0:
                    break
                line_bytes = bytes(buf[:nl])
                del buf[:nl + 1]
                text = line_bytes.decode("ascii", "replace").strip()
                if text:
                    self.rec.record(self.name, text)
        if buf:
            text = buf.decode("ascii", "replace").strip()
            if text:
                self.rec.record(self.name, text)

    def send(self, cmd: str) -> None:
        self.ser.write((cmd + "\n").encode("ascii"))
        self.rec.record(self.name, cmd, outgoing=True)

    def close(self) -> None:
        self.alive = False
        self.thread.join(timeout=1.0)
        self.ser.close()


def safe_stop(boards: list[Board]) -> None:
    """Send stop twice to every board: the radio ends in standby whatever was running."""
    for _ in range(2):
        for b in boards:
            try:
                b.send("stop")
            except (serial.SerialException, OSError):
                pass
        time.sleep(0.15)


def send_cmds(boards: dict[str, Board], cmds: list[str]) -> None:
    """'p 3' goes to every board, 'A:p 3' / 'B:p 3' only to that board."""
    for raw in cmds:
        target, sep, rest = raw.partition(":")
        if sep and target.strip().upper() in boards:
            boards[target.strip().upper()].send(rest.strip())
        else:
            for b in boards.values():
                b.send(raw.strip())
        time.sleep(0.15)


def interactive(boards: dict[str, Board]) -> None:
    print("# interactive: '<cmd>' to all boards, 'A:<cmd>' / 'B:<cmd>' to one, 'quit' to exit", flush=True)
    while True:
        try:
            line = input()
        except EOFError:
            return
        if line.strip().lower() in ("quit", "exit", "q"):
            return
        if line.strip():
            send_cmds(boards, [line])


def find_recent_cf32(out_dir: Path, since_epoch: float) -> Path | None:
    """Locate the newest .cf32 recorded by GNU Radio during this run (audit M10)."""
    if not out_dir.exists():
        return None
    candidates = [p for p in out_dir.glob("*.cf32") if p.stat().st_mtime >= since_epoch]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def output_paths(args, test: str | None, fc: int, stamp: str, since_epoch: float) -> tuple[Path, Path, Path | None]:
    matched_iq: Path | None = None
    if not args.iq_name and not args.meta_out:
        matched_iq = find_recent_cf32(DEFAULT_OUT_DIR, since_epoch - 5.0)
    if matched_iq is not None:
        meta = matched_iq.with_name(matched_iq.name + ".json")
    else:
        base = args.iq_name or f"{stamp}_{test or 'manual'}_fc{fc // 1000}k_fs{args.fs // 1000}k_g{args.gain:g}.cf32"
        if not base.endswith(".cf32"):
            base += ".cf32"
        if args.meta_out:
            meta = Path(args.meta_out)
            if meta.is_dir() or not meta.suffix:
                meta = meta / (base + ".json")
        else:
            meta = DEFAULT_OUT_DIR / (base + ".json")
    log = meta.with_name(meta.name.removesuffix(".json") + ".serial.log")
    return meta, log, matched_iq


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Orchestrate 1-2 CANSAT round boards (tx_resiliencia) and write the IQ JSON side-car.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Ctrl+C at any time sends 'stop' to every board before closing the ports.")
    p.add_argument("--list", action="store_true", help="list the available tests and exit")
    p.add_argument("--port-a", help="serial port of board A (e.g. COM5)")
    p.add_argument("--port-b", help="serial port of board B (e.g. COM6), needed for R07..R12")
    p.add_argument("--baud", type=int, default=BAUD, help="baud rate (default 38400)")
    p.add_argument("--test", help="test to launch: R00..R12, R05H, R06F, R09A, R09B, R09C")
    p.add_argument("--both", action="store_true",
                   help="also run single-TX tests (R00..R06F) on board B (default: board A only)")
    p.add_argument("--unlock", action="store_true", help="send 'unlock' first (required by R05H)")
    p.add_argument("--cmd", action="append", default=[],
                   help="command sent before the test; 'A:'/'B:' prefix targets one board (repeatable)")
    p.add_argument("--interactive", action="store_true", help="type commands after setup / after the test")
    p.add_argument("--wait-enter", action="store_true",
                   help="wait for Enter before 'run' (start the GNU Radio recording first)")
    p.add_argument("--fc", type=int, help="SDR centre frequency in Hz (default: per test, 433.82, 433.85 or 433.70 MHz)")
    p.add_argument("--fs", type=int, default=2_400_000, help="SDR sample rate in S/s (default 2400000)")
    p.add_argument("--gain", type=float, default=0.0, help="SDR manual gain in dB (default 0)")
    p.add_argument("--iq-name", help="name of the .cf32 recorded by GNU Radio (JSON = <name>.json)")
    p.add_argument("--meta-out", help=f"JSON path or directory (default {DEFAULT_OUT_DIR})")
    p.add_argument("--notes", default="", help="free text stored in the JSON")
    p.add_argument("--show-tx", action="store_true", help="also print TX,... packet lines on the console")
    p.add_argument("--fw-quiet", action="store_true", help="send 'v off' (no TX lines from the firmware)")
    p.add_argument("--tail", type=float, default=1.0, help="seconds to keep logging after END (default 1)")
    return p


def print_list() -> None:
    print(f"{'test':6} {'dur':>4}  {'fc MHz':>7}  {'TX':>2}  description")
    for name, (dur, fc, dual, desc) in TESTS.items():
        print(f"{name:6} {dur:>3}s  {fc / 1e6:7.2f}  {2 if dual else 1:>2}  {desc}")
    print("\nDual tests: each board runs its role (R07 -> R07A on id A, R07B on id B).")


def main() -> int:
    args = build_parser().parse_args()
    if args.list:
        print_list()
        return 0
    if not args.port_a:
        build_parser().error("--port-a is required (or use --list)")

    test = resolve_test(args.test) if args.test else None
    duration, fc_test, dual, _ = TESTS[test] if test else (0, FC_FIXED, False, "")
    fc = args.fc or fc_test
    if test == "R05H" and not args.unlock:
        sys.exit("R05H goes up to +17 dBm: add --unlock and power the boards from an external 3.3 V supply")
    if dual and not args.port_b:
        print(f"# WARNING: {test} is a dual-TX test but only --port-a was given (board A role only)")

    rec = Recorder(show_tx=args.show_tx)
    boards: dict[str, Board] = {}
    started_utc = utc_now()
    started_epoch = time.time()
    stamp = started_utc.strftime("%Y%m%d_%H%M%S")
    run_info: dict = {}
    completed = False
    try:
        for name, port in (("A", args.port_a), ("B", args.port_b)):
            if port:
                boards[name] = Board(name, port, rec, args.baud)
        time.sleep(0.3)
        for name, b in boards.items():
            b.send("")          # flush a partial line left in the firmware buffer
            b.send("stop")
            b.send(f"id {name}")
            b.send("v off" if args.fw_quiet else "v on")
            if args.unlock:
                b.send("unlock")
            b.send("?")
        time.sleep(0.6)
        send_cmds(boards, args.cmd)

        if test:
            targets = [b for n, b in boards.items() if dual or n == "A" or args.both]
            if args.wait_enter:
                input(f"# start the GNU Radio recording (fc={fc / 1e6:.3f} MHz), then press Enter to run {test} ...")
            cmd = f"run {test}"
            payload = (cmd + "\n").encode("ascii")
            t_first = time.perf_counter()
            for b in targets:             # back-to-back, logging only afterwards
                b.ser.write(payload)
            skew_ms = (time.perf_counter() - t_first) * 1000.0
            rec.run_t_rel = t_first - rec.t0
            run_info = {"run_command": cmd, "targets": [b.name for b in targets],
                        "run_sent_utc": utc_now().isoformat(timespec="milliseconds"),
                        "run_sent_t_rel_s": round(rec.run_t_rel, 4), "run_write_skew_ms": round(skew_ms, 3)}
            for b in targets:
                rec.record(b.name, cmd, outgoing=True)
            print(f"# {test} launched on {', '.join(run_info['targets'])} (write skew {skew_ms:.2f} ms), "
                  f"~{duration} s", flush=True)

            deadline = time.perf_counter() + duration + 10.0
            last_sync = time.perf_counter()
            while time.perf_counter() < deadline and not all(b.name in rec.ended for b in targets):
                # In R12, periodically resync both boards during TDMA & synced-collision steps (audit M6).
                if test == "R12" and len(targets) == 2 and time.perf_counter() - last_sync >= 2.0:
                    with rec.lock:
                        steps = set(rec.last_step.values())
                    if steps and steps.issubset({"0", "1", "5"}):
                        for b in targets:
                            b.ser.write(b"sync\n")
                        for b in targets:
                            rec.record(b.name, "sync", outgoing=True)
                        last_sync = time.perf_counter()
                time.sleep(0.1)
            completed = all(b.name in rec.ended for b in targets)
            if not completed:
                print("# WARNING: END not received from every board before the timeout", flush=True)
            time.sleep(args.tail)

        if args.interactive:
            interactive(boards)
    except KeyboardInterrupt:
        print("\n# Ctrl+C: stopping every board ...", flush=True)
    except serial.SerialException as exc:
        print(f"# serial error: {exc}", flush=True)
    finally:
        safe_stop(list(boards.values()))
        time.sleep(0.3)
        for b in boards.values():
            b.close()

    meta_path, log_path, matched_iq = output_paths(args, test, fc, stamp, started_epoch)
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("t_utc\tt_rel_s\tboard\tdir\tline\n" + "\n".join(rec.raw) + "\n", encoding="utf-8")
    print(f"# serial log: {log_path}")
    if test or rec.events:
        grc_meta: dict = {}
        iq_candidate = matched_iq or meta_path.with_name(meta_path.name.removesuffix(".json"))
        grc_sidecar = Path(str(iq_candidate) + ".grc.json")
        if grc_sidecar.exists():
            try:
                grc_meta = json.loads(grc_sidecar.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                grc_meta = {}
        t_iq_start = grc_meta.get("t_start_epoch_s")
        if isinstance(t_iq_start, (int, float)):
            for ev in rec.events:
                if "t_epoch_s" in ev:
                    ev["t_iq_s"] = round(ev["t_epoch_s"] - t_iq_start, 4)
            for hp in rec.hops:
                if "t_epoch_s" in hp:
                    hp["t_iq_s"] = round(hp["t_epoch_s"] - t_iq_start, 4)
        meta = {
            "center_freq_hz": grc_meta.get("center_freq_hz", fc),
            "sample_rate": grc_meta.get("sample_rate", args.fs),
            "gain_db": grc_meta.get("gain_db", args.gain),
            "ppm": grc_meta.get("ppm", 0),
            "rx_ppm_correction": grc_meta.get("rx_ppm_correction", 0.0),
            "test_id": test or "manual",
            "iq_file": meta_path.name.removesuffix(".json"),
            "iq_file_matched": matched_iq is not None,
            "timestamp": run_info.get("run_sent_utc", started_utc.isoformat(timespec="milliseconds")),
            "notes": args.notes,
            "completed": completed,
            "test_duration_s": duration,
            "grc_recording": grc_meta or None,
            "orchestrator": {"script": "orquestador_tx.py", "baud": args.baud,
                             "ports": {n: b.port for n, b in boards.items()},
                             "started_utc": started_utc.isoformat(timespec="milliseconds"), **run_info},
            "events": rec.events,
            "hops": rec.hops,
            "warnings": rec.warnings,
        }
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"# JSON side-car: {meta_path}  ({len(rec.events)} events, {len(rec.hops)} hops, "
              f"{len(rec.warnings)} warnings, matched_iq={matched_iq is not None})")
    return 0 if (completed or not test) else 1


if __name__ == "__main__":
    sys.exit(main())
