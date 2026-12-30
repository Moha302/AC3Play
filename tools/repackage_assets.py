#!/usr/bin/env python3
"""Rename the package path baked into Winlator's prebuilt .tzst assets.

The new id must be exactly as long as the old one, so binary offsets stay valid.
Usage: pip install zstandard; python3 repackage_assets.py app/src/main/assets
"""
import io, sys, tarfile
from pathlib import Path
import zstandard

OLD, NEW = b"com.winlator", b"com.ac3.play"
assert len(OLD) == len(NEW)
PREFIXES = (b"/data/data/", b"/data/user/0/")

def swap(data: bytes):
    hits = 0
    for p in PREFIXES:
        hits += data.count(p + OLD)
        data = data.replace(p + OLD, p + NEW)
    return data, hits

def swap_str(s: str):
    out, hits = swap(s.encode("utf-8", "surrogateescape"))
    return out.decode("utf-8", "surrogateescape"), hits

def patch(path: Path) -> int:
    raw = zstandard.ZstdDecompressor().stream_reader(path.open("rb")).read()
    out, total = io.BytesIO(), 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as src, \
         tarfile.open(fileobj=out, mode="w:", format=tarfile.GNU_FORMAT) as dst:
        for m in src:
            m.linkname, n = swap_str(m.linkname)
            total += n
            if m.isfile():
                data, n = swap(src.extractfile(m).read())
                total += n
                m.size = len(data)
                dst.addfile(m, io.BytesIO(data))
            else:
                dst.addfile(m)
    if total:
        path.write_bytes(zstandard.ZstdCompressor(level=19).compress(out.getvalue()))
    return total

def main() -> None:
    files = sorted(Path(sys.argv[1]).rglob("*.tzst"))
    if not files:
        sys.exit("ERROR: no .tzst files found")
    total = 0
    for f in files:
        n = patch(f)
        total += n
        if n:
            print(f"{f.name}: {n} paths renamed")
    if not total:
        sys.exit("ERROR: nothing renamed (wrong folder, or already patched)")
    print(f"OK: {total} paths renamed")

if __name__ == "__main__":
    main()
