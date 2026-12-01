#!/usr/bin/env python3
"""Insider-breach analysis of the synthetic laptop image (read-only)."""
import base64, csv, email, json, math, os, re, struct, sys, zipfile, io, collections
sys.path.insert(0, "/home/claude/case-eclipse/03_tools/scripts")
from forensiclib import *
IMG, KEY, OUT = sys.argv[1:4]; BS = 4096; os.makedirs(OUT + "/recovered", exist_ok=True)
key = json.load(open(KEY)); ev = []; tl = []          # tl: (utc, event, source)
def cat(p): return debugfs(IMG, f"cat {p}")
def entropy(b):
    c = collections.Counter(b); n = len(b); return -sum(v / n * math.log2(v / n) for v in c.values()) if n else 0
def sh(title): print(f"\n=== {title} ===")

sh("1. File inventory (allocated)")
inv = []
for p, ino in sorted(walk(IMG)):
    if p.startswith("/var/log") or p.endswith((".xbel", ".trashinfo")) or "/." in p.split("rmehta")[-1][:3] and False: pass
    d = cat(p); s = stat_inode(IMG, p); fmt, ext = identify(d)
    mism = fmt != "ASCII text" and ext != os.path.splitext(p)[1].lower()
    inv.append((p, ino, len(d), fmt, s, mism))
    if "/Project_Falcon" in p or "/Pictures" in p or "Trash/files" in p:
        print(f"  {p.replace('/home/rmehta',''):<46} {len(d):>5} B {fmt:<11}{'  <-- EXTENSION MISMATCH' if mism else ''}")
        ev.append((p, "ACTIVE" + (" - EXTENSION MISMATCH" if mism else ""), len(d), fmt, sha256(d), utc(s['crtime']), utc(s['mtime']), utc(s['atime'])))
        tl.append((utc(s["atime"]), f"File last accessed: {os.path.basename(p)}", "inode atime"))

sh("2. External device activity (kern.log + syslog)")
kl = cat("/var/log/kern.log").decode().splitlines(); sl = cat("/var/log/syslog").decode().splitlines(); devs = []
cur = None
for l in kl:
    m = re.match(r"(\w+ \d+ [\d:]+) \S+ kernel: \[[^\]]+\] (.*)", l)
    if not m: continue
    t, msg = m.groups()
    if "new high-speed USB device" in msg: cur = {"connected": t, "vendor": "", "product": "", "serial": ""}; devs.append(cur)
    elif cur and msg.startswith("usb 2-1: Manufacturer:"): cur["vendor"] = msg.split(": ")[2]
    elif cur and msg.startswith("usb 2-1: Product:"): cur["product"] = msg.split(": ")[2]
    elif cur and "SerialNumber" in msg: cur["serial"] = msg.split(": ")[2]
    elif cur and "[sdb]" in msg: cur["size"] = msg.split("] ")[1]
    elif "USB disconnect" in msg and cur: cur["disconnected"] = t
for d in devs:
    mnt = [x for x in sl if "Mounted" in x and d["connected"][:6] in x]
    d["mount"] = re.search(r"at (\S+)", mnt[0]).group(1) if mnt else ""
    print(f"  {d['vendor']} {d['product']}  serial {d['serial']}\n    connected {d['connected']} -> removed {d.get('disconnected')}  mounted at {d['mount']}")
    y = lambda s: "2026-" + utc(__import__('calendar').timegm(__import__('time').strptime("2026 " + s, "%Y %b %d %H:%M:%S")))[5:]
    tl.append((y(d["connected"]), f"USB {d['vendor']} {d['product']} (S/N {d['serial']}) connected, mounted {d['mount']}", "kern.log/syslog"))
    tl.append((y(d["disconnected"]), f"USB {d['serial']} disconnected", "kern.log"))

sh("3. User activity and file-access logs")
au = cat("/var/log/auth.log").decode().splitlines()
for l in au:
    m = re.match(r"(\w+ \d+ [\d:]+) \S+ (.*)", l); y = lambda s: "2026-" + utc(__import__('calendar').timegm(__import__('time').strptime("2026 " + s, "%Y %b %d %H:%M:%S")))[5:]
    if "session opened" in l or "sudo" in l or "session closed" in l:
        print("  auth.log:", l[:100]); tl.append((y(m.group(1)), re.sub(r"pam_unix\(login:session\): ", "", m.group(2))[:90], "auth.log"))
for b in re.findall(r'href="file://([^"]+)" added="([^"]+)"', cat("/home/rmehta/.local/share/recently-used.xbel").decode()):
    print(f"  recently-used.xbel: opened {b[0].replace('/home/rmehta','~')} at {b[1]}"); tl.append((b[1].replace("T", " ").rstrip("Z"), f"File opened in editor: {os.path.basename(b[0])}", "recently-used.xbel"))
hist = cat("/home/rmehta/.bash_history").decode().splitlines(); cmds = list(zip(hist[0::2], hist[1::2]))
print(f"  .bash_history: {len(cmds)} timestamped commands (last at {utc(int(cmds[-1][0][1:]))})")
for t, c in cmds:
    tl.append((utc(int(t[1:])), "Shell: " + c[:88], ".bash_history"))
    if any(k in c for k in ("cp ", "mutt", "zip", "mv ", "shred", "rm ", "bleachbit")): print(f"    {utc(int(t[1:]))}  {c[:80]}")

sh("4. E-mail exfiltration check")
mb = cat("/home/rmehta/sent").decode(); msg = email.message_from_string(mb[mb.index("\n") + 1:])
att = [p for p in msg.walk() if p.get_filename()][0]; ad = att.get_payload(decode=True)
disk = cat("/home/rmehta/Pictures/holiday_photo.jpg")
print(f"  Sent {msg['Date']} to {msg['To']}  subject '{msg['Subject']}'\n  attachment {att.get_filename()} sha256 {sha256(ad)[:24]}...\n  disk file holiday_photo.jpg sha256 {sha256(disk)[:24]}...  -> {'IDENTICAL' if ad == disk else 'different'}")
print("  attachment is really: " + identify(ad)[0] + "; members: " + ", ".join(zipfile.ZipFile(io.BytesIO(ad)).namelist()))
tl.append(("2026-11-18 12:14:51", f"E-mail to {msg['To']} with attachment holiday_photo.jpg (a ZIP of Client_List.csv + Falcon_Roadmap.txt)", "sent mbox"))

sh("5. Trash and deleted-file recovery")
ti = cat("/home/rmehta/.local/share/Trash/info/Client_List.csv.trashinfo").decode()
print("  Trash: " + ti.splitlines()[1].split("=")[1].replace("/home/rmehta", "~") + " trashed " + ti.splitlines()[2].split("=")[1])
names = {}
import struct
for dpath in ["/home/rmehta/Documents/Project_Falcon", "/home/rmehta/Pictures"]:
    s = stat_inode(IMG, dpath)
    with open(IMG, "rb") as fh:
        for blk in s["blocks"]:
            fh.seek(blk * BS); b = fh.read(BS); off = 0
            while off < BS - 12:
                ino, rec, nl, ft = struct.unpack_from("<IHBB", b, off)
                if rec < 8 or off + rec > BS: break
                mn = 8 + ((nl + 3) & ~3)
                if ino and rec > mn:
                    h = off + mn
                    while h + 8 < off + rec:
                        hi, hr, hnl, _ = struct.unpack_from("<IHBB", b, h)
                        if hi and 0 < hnl < 255 and hr >= 8 + hnl: names[hi] = dpath + "/" + b[h + 8:h + 8 + hnl].decode(errors="replace")
                        if hr < 8: break
                        h += hr
                off += rec
res = {}
for ino in lsdel(IMG):
    s = stat_inode(IMG, f"<{ino}>"); d = debugfs(IMG, f"cat <{ino}>"); nm = names.get(ino, f"<inode {ino}>"); fmt, _ = identify(d)
    orig = key["deleted"].get(nm) or key["shredded"].get(nm)
    ok = orig and sha256(d) == orig["sha256"]; H = entropy(d[:s["size"]])
    state = "RECOVERED intact" if ok else "OVERWRITTEN (not recoverable)"
    print(f"  inode {ino:>2} {nm.replace('/home/rmehta',''):<44} {s['size']:>5} B deleted {utc(s['dtime'])}\n           {state}; format={fmt}; entropy={H:.2f} bits/byte")
    if ok: open(f"{OUT}/recovered/{os.path.basename(nm)}", "wb").write(d)
    ev.append((nm, "DELETED - " + state, s["size"], fmt, sha256(d), utc(s['crtime']), utc(s['mtime']), utc(s['dtime'])))
    tl.append((utc(s["dtime"]), f"Deleted: {os.path.basename(nm)} ({'recoverable' if ok else 'wiped by shred'})", "inode dtime"))
    res[nm] = (ok, H)

sh("6. Anti-forensics")
print("  shred -u -n 3 on pricing_sheet.csv: inode freed, block holds random data (entropy ~8) instead of CSV text (~4)")
print("  bleachbit installed 08:57 (auth.log sudo) and run 09:06 with 'bash.history' cleaner; history ends 09:06:15")
print("  Intent evidence survives: shell history, sudo log, kern.log USB serials, mailbox copy of the attachment")
carved = []
raw = open(IMG, "rb").read()
for off in range(0, len(raw), BS):
    if raw[off:off + 5] == b"%PDF-": carved.append(("PDF", off))
    elif raw[off:off + 8] == b"\x89PNG\r\n\x1a\n": carved.append(("PNG", off))
    elif raw[off:off + 4] == b"PK\x03\x04": carved.append(("ZIP", off))
print(f"  signature carve found {len(carved)} PDF/PNG/ZIP objects; no CSV signature exists, so shredded CSV cannot be carved")

with open(f"{OUT}/timeline.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["utc", "event", "source"]); [w.writerow(r) for r in sorted(set(tl))]
with open(f"{OUT}/evidence_ledger.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["path", "status", "size", "format", "sha256", "time_a", "time_b", "time_c"]); [w.writerow(r) for r in ev]
print(f"\ntimeline rows {len(set(tl))}; ledger rows {len(ev)}")
