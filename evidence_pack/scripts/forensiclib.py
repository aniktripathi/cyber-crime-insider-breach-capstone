"""forensiclib.py - small shared helpers for the Case Eclipse scripts.

All filesystem access goes through `debugfs` WITHOUT the -w flag, i.e. the
evidence image is only ever opened read-only.
"""
import datetime as dt
import hashlib
import re
import subprocess

MAGICS = [  # (signature, offset, name, typical extension)
    (b"\xff\xd8\xff", 0, "JPEG image", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", 0, "PNG image", ".png"),
    (b"%PDF-", 0, "PDF document", ".pdf"),
    (b"PK\x03\x04", 0, "ZIP archive", ".zip"),
]


def debugfs(img, cmd):
    r = subprocess.run(["debugfs", "-R", cmd, img], capture_output=True)
    return r.stdout


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def sha256_file(path, chunk=1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


def identify(data: bytes):
    for sig, off, name, ext in MAGICS:
        if data[off:off + len(sig)] == sig:
            return name, ext
    try:
        data[:512].decode("ascii")
        return "ASCII text", ".txt"
    except UnicodeDecodeError:
        return "unknown binary", ""


def utc(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def stat_inode(img, ref):
    """Parse `debugfs stat` for a path or <inode>. Returns dict."""
    txt = debugfs(img, f"stat {ref}").decode(errors="replace")
    d = {"inode": int(re.search(r"Inode: (\d+)", txt).group(1)),
         "size": int(re.search(r"Size: (\d+)", txt).group(1)),
         "links": int(re.search(r"Links: (\d+)", txt).group(1))}
    for f in ("ctime", "atime", "mtime", "crtime", "dtime"):
        m = re.search(rf"{f}: 0x([0-9a-f]+):\(?([0-9a-f]+)\)?", txt)
        if m:
            d[f] = int(m.group(1), 16)
            d[f + "_ns"] = int(m.group(2), 16) >> 2
    blocks = []
    if "EXTENTS:" in txt:
        for a, b in re.findall(r"\(\d+(?:-\d+)?\):(\d+)(?:-(\d+))?", txt.split("EXTENTS:")[1]):
            blocks += list(range(int(a), int(b or a) + 1))
    d["blocks"] = blocks
    return d


def walk(img, path="/"):
    """Yield (full_path, inode) for every allocated regular file."""
    out = debugfs(img, f"ls -p {path}").decode(errors="replace")
    for line in out.splitlines():
        parts = line.split("/")
        if len(parts) < 6 or not parts[1].isdigit():
            continue
        ino, mode, name = int(parts[1]), parts[2], parts[5]
        if name in (".", "..", "lost+found"):
            continue
        full = path.rstrip("/") + "/" + name
        if mode.startswith("040"):
            yield from walk(img, full)
        elif mode.startswith("100"):
            yield full, ino


def lsdel(img):
    """Return list of deleted inode numbers (dtime set, links == 0)."""
    out = debugfs(img, "lsdel").decode(errors="replace")
    return [int(m.group(1)) for m in
            (re.match(r"^\s*(\d+)\s+\d+\s+\d{6}\s", l) for l in out.splitlines()) if m]
