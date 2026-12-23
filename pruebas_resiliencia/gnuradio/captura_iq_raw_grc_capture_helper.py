import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

_active_path = None
_active_meta = None
_t_start_epoch = None


def _utc_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _safe_tag(tag):
    clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(tag).strip()).strip("._")
    return clean or "captura"


def _write_meta(cf32_path, meta):
    try:
        Path(cf32_path + ".grc.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except OSError:
        pass


def select_path(grabar, out_dir, test_tag, center_freq, samp_rate, rf_gain, ppm_corr):
    global _active_path, _active_meta, _t_start_epoch

    if grabar:
        if _active_path is not None:
            # Already recording: ignore mid-capture UI edits so the file is never split.
            return _active_path
        os.makedirs(out_dir, exist_ok=True)
        now_utc = datetime.now(timezone.utc)
        stamp = now_utc.strftime("%Y%m%d_%H%M%S")
        tag = _safe_tag(test_tag)
        fc_k = int(round(float(center_freq) / 1000.0))
        fs_k = int(round(float(samp_rate) / 1000.0))
        g_int = int(round(float(rf_gain)))
        fname = f"{stamp}_{tag}_fc{fc_k}k_fs{fs_k}k_g{g_int}.cf32"
        full = os.path.join(out_dir, fname)
        _t_start_epoch = time.time()
        _active_path = full
        _active_meta = {
            "iq_file": fname,
            "format": "complex64 (.cf32)",
            "center_freq_hz": float(center_freq),
            "sample_rate": float(samp_rate),
            "gain_db": float(rf_gain),
            "agc": False,
            "ppm": float(ppm_corr),
            "rx_ppm_correction": 0.0,
            "t_start_utc": now_utc.isoformat(timespec="milliseconds"),
            "t_start_epoch_s": round(_t_start_epoch, 4),
            "t_stop_utc": None,
            "t_stop_epoch_s": None,
            "duration_wall_s": None,
        }
        _write_meta(full, _active_meta)
        return full

    if _active_path is not None and _active_meta is not None:
        t_stop = time.time()
        _active_meta["t_stop_utc"] = _utc_iso()
        _active_meta["t_stop_epoch_s"] = round(t_stop, 4)
        if _t_start_epoch is not None:
            _active_meta["duration_wall_s"] = round(t_stop - _t_start_epoch, 4)
        _write_meta(_active_path, _active_meta)
        _active_path = None
        _active_meta = None
        _t_start_epoch = None
    return os.devnull
