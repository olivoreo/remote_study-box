import os
import json
import config as cfg

DEFAULT_DB = {
    "projector_mode": cfg.DEFAULT_PROJECTOR_MODE,
    "target_os": cfg.DEFAULT_TARGET_OS,
    "ir_signal": [],
}


def _file_exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


def save_db(data):
    tmp = cfg.CONFIG_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    try:
        os.rename(tmp, cfg.CONFIG_FILE)
    except OSError:
        if _file_exists(cfg.CONFIG_FILE):
            os.remove(cfg.CONFIG_FILE)
        os.rename(tmp, cfg.CONFIG_FILE)


def load_db():
    if _file_exists(cfg.CONFIG_FILE + ".tmp") and not _file_exists(cfg.CONFIG_FILE):
        os.rename(cfg.CONFIG_FILE + ".tmp", cfg.CONFIG_FILE)

    if not _file_exists(cfg.CONFIG_FILE):
        data = dict(DEFAULT_DB)
        save_db(data)
        return data

    try:
        with open(cfg.CONFIG_FILE, "r") as f:
            raw = json.load(f)
        mode = raw.get("projector_mode", cfg.DEFAULT_PROJECTOR_MODE)
        os_name = raw.get("target_os", cfg.DEFAULT_TARGET_OS)
        ir_sig = raw.get("ir_signal", [])
        return {
            "projector_mode": mode if mode in ("RS", "IR") else cfg.DEFAULT_PROJECTOR_MODE,
            "target_os": os_name if os_name in ("windows", "macos") else cfg.DEFAULT_TARGET_OS,
            "ir_signal": ir_sig if isinstance(ir_sig, list) else [],
        }
    except Exception:
        data = dict(DEFAULT_DB)
        save_db(data)
        return data
