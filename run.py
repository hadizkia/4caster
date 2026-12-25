"""Start the bot from the encrypted application bundle.

bundle.bin is a zip of the application, encrypted with Fernet; the key comes from the BUNDLE_KEY secret (or a local
bundle.key file). The archive is unpacked into a private temporary directory and bot.py is run from there with
the given arguments, e.g. `python run.py poll` or `python run.py refresh`. `python run.py --script NAME.py ARGS`
runs another script of the bundle instead (its output is the caller's business: keep public job logs neutral).
"""
from __future__ import annotations

import base64
import io
import os
import runpy
import subprocess
import sys
import tempfile
import traceback
import warnings
import zipfile
from pathlib import Path

import requests
from cryptography.fernet import Fernet

HERE = Path(__file__).resolve().parent


def notify_admin(text: str):
    """Errors go to the admin privately, never into the (public) job log."""
    token, admin = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("ADMIN_ID")
    if token and admin:
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          data={"chat_id": admin, "text": text[:4000]}, timeout=20)
        except requests.RequestException:
            pass


def main():
    warnings.filterwarnings("ignore")
    key = os.environ.get("BUNDLE_KEY") or (HERE / "bundle.key").read_text().strip()
    app = Path(tempfile.mkdtemp(prefix="app-"))
    blob = (HERE / "bundle.bin").read_bytes()
    if blob[:1] == b"\x80":  # the token is stored as raw bytes, not base64 text
        blob = base64.urlsafe_b64encode(blob)
    raw = Fernet(key.encode()).decrypt(blob)
    zipfile.ZipFile(io.BytesIO(raw)).extractall(app)
    extra = app / "requirements-app.txt"
    if extra.exists():
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r",
                            str(extra)], capture_output=True, text=True)
        if r.returncode:
            print("dependency install failed", flush=True)
            notify_admin("dependency install failed:\n" + r.stderr[-3000:])
            sys.exit(1)
    os.environ.setdefault("WX_WORK", str(HERE / "cache"))
    args = sys.argv[1:]
    script = "bot.py"
    if args[:1] == ["--script"] and len(args) > 1 and not Path(args[1]).is_absolute() and ".." not in args[1]:
        script, args = args[1], args[2:]
    sys.path.insert(0, str(app))
    sys.argv = [str(app / script), *args]
    try:
        runpy.run_path(str(app / script), run_name="__main__")
    except SystemExit:
        raise
    except BaseException as e:
        print(f"run failed: {type(e).__name__}", flush=True)
        notify_admin("run failed:\n" + traceback.format_exc()[-3500:])
        sys.exit(1)


if __name__ == "__main__":
    main()
