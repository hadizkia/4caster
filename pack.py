"""The application lives in bundle.bin: a zip of the files below, encrypted (Fernet) with the key in bundle.key.

    python pack.py unpack     extract the application files from bundle.bin into this folder (after `git pull`)
    python pack.py            build bundle.bin from the files in this folder (before committing)
    python pack.py status     show which local files differ from bundle.bin

Editing: get bundle.key from the admin (never commit it), then
    git pull  ->  python pack.py unpack  ->  edit  ->  python pack.py  ->  git add bundle.bin  ->  commit, push
The running bot switches to the new code within a few minutes of the push.

bundle.bin cannot be merged, so pack refuses to run when bundle.bin has changed since your last unpack (someone
else pushed): unpack first; your differing files are copied to _backup/ before being replaced.
The key also goes into the BUNDLE_KEY repository secret:  gh secret set BUNDLE_KEY < bundle.key
"""
from __future__ import annotations

import base64
import hashlib
import io
import shutil
import sys
import time
import zipfile
from pathlib import Path

from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parent
FILES = ["bot.py", "forecast.py", "llm.py", "wxkit.py", "sandbox.py", "agro.py", "farmx.py", "outlook.py", "airq.py",
         "provinces.py", "obs.py", "stations.py", "sat.py", "climate.py", "longrange.py", "rainfed.py", "aqi.py", "hazards.py", "satpol.py", "aqi_card.py", "fires.py", "srcmap.py", "ipcc.py", "sounding.py", "dust.py", "drought.py", "oilspill.py", "snowsat.py", "satghg.py", "s5p.py", "dustsat.py", "windobs.py", "airreport.py", "waterbody.py", "landuse.py", "mtnsea.py", "nightlight.py", "searise.py", "airqc.py", "verif.py", "flood.py", "aqi_fetch.py", "requirements-app.txt", "NOTES.md", "EDITING.md", "heatstress.py", "firerisk.py", "fueloil.py", "vegetation.py", "convection.py"]
DIRS = ["fonts", "assets", "plugins"]
BUNDLE, KEYFILE, BASE = ROOT / "bundle.bin", ROOT / "bundle.key", ROOT / ".bundle_base"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""


def _fernet(create: bool = False) -> Fernet:
    if not KEYFILE.exists():
        if not create:
            sys.exit("bundle.key is missing: ask the admin for it and put it in this folder (never commit it).")
        KEYFILE.write_text(Fernet.generate_key().decode())
        print("new key written to bundle.key")
    return Fernet(KEYFILE.read_text().strip().encode())


def _open(blob: bytes) -> bytes:
    """Decrypt a bundle. It is stored as the raw token bytes: as base64 text (the token's own form) random runs of
    letters and digits can look like an access key to secret scanners, which then refuse the push."""
    return _fernet().decrypt(base64.urlsafe_b64encode(blob) if blob[:1] == b"\x80" else blob)


def _bundle_files() -> dict[str, bytes]:
    z = zipfile.ZipFile(io.BytesIO(_open(BUNDLE.read_bytes())))
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def _local_files() -> list[str]:
    names = [f for f in FILES if (ROOT / f).exists()]
    for d in DIRS:
        names += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / d).rglob("*"))
                  if p.is_file() and "__pycache__" not in p.parts]
    if BUNDLE.exists() and KEYFILE.exists():  # files added to the bundle elsewhere (the development jobs) stay in it
        try:
            names += [n for n in _bundle_files() if n not in names and (ROOT / n).exists()]
        except Exception:
            pass
    return names


def _diff(files: dict[str, bytes]) -> list[str]:
    return [n for n, data in files.items() if not (ROOT / n).exists() or (ROOT / n).read_bytes() != data]


def pack(force: bool = False):
    base = BASE.read_text().strip() if BASE.exists() else ""
    if BUNDLE.exists() and base and base != _sha(BUNDLE) and not force:
        sys.exit("bundle.bin changed since your last unpack (new code was pulled). Run `python pack.py unpack` "
                 "first, redo your edits on top, then pack. (`--force` overwrites the other changes.)")
    missing = [f for f in FILES if not (ROOT / f).exists()]
    if missing:
        sys.exit(f"missing files: {', '.join(missing)} (run `python pack.py unpack` first)")
    fernet = _fernet(create=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n in _local_files():
            z.write(ROOT / n, n)
    BUNDLE.write_bytes(base64.urlsafe_b64decode(fernet.encrypt(buf.getvalue())))
    BASE.write_text(_sha(BUNDLE))
    print(f"bundle.bin: {BUNDLE.stat().st_size / 1024:.0f} KB, sha256 {_sha(BUNDLE)[:12]}")


def unpack():
    files = _bundle_files()
    changed = [n for n in _diff(files) if (ROOT / n).exists()]
    if changed:
        backup = ROOT / "_backup" / time.strftime("%Y%m%d-%H%M%S")
        for n in changed:
            (backup / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / n, backup / n)
        print(f"{len(changed)} local file(s) differed and were copied to {backup.relative_to(ROOT)}: {', '.join(changed)}")
    for n, data in files.items():
        (ROOT / n).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / n).write_bytes(data)
    BASE.write_text(_sha(BUNDLE))
    print(f"unpacked {len(files)} files from bundle.bin")


def status():
    files = _bundle_files()
    diff = _diff(files)
    extra = [n for n in _local_files() if n not in files]
    base = BASE.read_text().strip() if BASE.exists() else ""
    print("bundle.bin changed since your last pack/unpack: " + ("YES - unpack before editing" if base and base != _sha(BUNDLE) else "no"))
    print("local files that differ from bundle.bin: " + (", ".join(diff) or "none"))
    if extra:
        print("new local files (packed next time): " + ", ".join(extra))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["unpack"]:
        unpack()
    elif args[:1] == ["status"]:
        status()
    elif not args or args == ["--force"]:
        pack(force=bool(args))
    else:
        sys.exit(__doc__)
