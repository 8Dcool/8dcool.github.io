"""Run python3 build.py after adding or replacing packages in debs/."""
from pathlib import Path
import bz2, email.utils, gzip, hashlib, io, lzma, subprocess, tarfile

root = Path(__file__).resolve().parent
entries = []
seen = set()
for deb in sorted((root / "debs").glob("*.deb")):
    members = subprocess.check_output(["ar", "t", deb], text=True).splitlines()
    member = next(name for name in members if name.startswith("control.tar"))
    raw = subprocess.check_output(["ar", "p", deb, member])
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        info = next(item for item in archive if item.name in ("control", "./control"))
        control = archive.extractfile(info).read().decode().strip()
    fields = dict(line.split(": ", 1) for line in control.splitlines()
                  if not line.startswith((" ", "\t")) and ": " in line)
    key = tuple(fields[k] for k in ("Package", "Version", "Architecture"))
    if key in seen or key[2] not in ("iphoneos-arm64", "all"):
        raise ValueError(key)
    seen.add(key)
    data = deb.read_bytes()
    entries.append(f"{control}\nFilename: debs/{deb.name}\nSize: {len(data)}\n"
                   f"MD5sum: {hashlib.md5(data).hexdigest()}\nSHA256: {hashlib.sha256(data).hexdigest()}\n\n")
if not entries:
    raise ValueError("No packages in debs/")
index = "".join(entries).encode()
files = {"Packages": index, "Packages.gz": gzip.compress(index, mtime=0),
         "Packages.bz2": bz2.compress(index), "Packages.xz": lzma.compress(index)}
release = f"""Origin: 8DCool
Label: 8DCool Repo
Suite: stable
Codename: stable
Architectures: iphoneos-arm64
Components: main
Description: Rootless jailbreak tweaks by 8DCool
Date: {email.utils.formatdate(usegmt=True)}
"""
for name, data in files.items():
    (root / name).write_bytes(data)
for tag, digest in (("MD5Sum", hashlib.md5), ("SHA256", hashlib.sha256)):
    release += tag + ":\n"
    for name, data in files.items():
        release += f" {digest(data).hexdigest()} {len(data)} {name}\n"
(root / "Release").write_text(release)
