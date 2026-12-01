#!/usr/bin/env python3
"""Builds a SYNTHETIC corporate laptop disk (ext4) for the insider-breach exercise. All data fictional."""
import base64, calendar, hashlib, io, json, os, random, re, subprocess, sys, time, zipfile
from PIL import Image
OUT, KEY = sys.argv[1], sys.argv[2]
W = "/tmp/cap3_src"; os.makedirs(W, exist_ok=True); random.seed(7)
def ep(s): return calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M:%S"))
def wr(name, data):
    p = os.path.join(W, name); open(p, "wb").write(data if isinstance(data, bytes) else data.encode()); return p
def zipb(members):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in members.items():
            zi = zipfile.ZipInfo(n, date_time=(2026, 11, 18, 12, 8, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; z.writestr(zi, d)
    return b.getvalue()
def pdf(text):
    s = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    o = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
         b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
         b"<< /Length %d >>\nstream\n" % len(s) + s + b"\nendstream", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"; off = []
    for i, x in enumerate(o, 1): off.append(len(out)); out += b"%d 0 obj\n" % i + x + b"\nendobj\n"
    xr = len(out); out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % x for x in off)
    return out + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % xr
def png():
    b = io.BytesIO(); Image.new("RGB", (300, 180), (70, 120, 190)).save(b, "PNG"); return b.getvalue()

HOST = "CORP-LT-0412"
roadmap = "PROJECT FALCON - CONFIDENTIAL\nLaunch: Q2 2027\nTarget price band: INR 1.2-1.5 lakh\nKey partner: Orion Components (fictional)\n" * 4
salary = "SALARY REVIEW 2026 - RESTRICTED (fictional)\nEmp 1041: 18.5 LPA\nEmp 1042: 22.0 LPA\nEmp 1043: 31.2 LPA\n"
clients = "client,contact,value\nHelios Retail,A. Rao,4.2cr\nBluePeak Ltd,S. Nair,3.1cr\nVerma Logistics,K. Verma,1.8cr\n" * 5
pricing = "sku,cost,price\nF-100,41000,120000\nF-200,52000,149000\n" * 60       # > 1 block so shred overwrite is visible
budget_pdf = pdf("Falcon budget FY27 total INR 9.4 crore - confidential")
board_png = png()
old_zip = zipb({"falcon_design_notes.txt": "Design notes v0.3 (fictional)\n" * 20})
holiday_zip = zipb({"Client_List.csv": clients, "Falcon_Roadmap.txt": roadmap})

def mail():
    b64 = base64.encodebytes(holiday_zip).decode()
    return (f"From r.mehta@northwind.example Wed Nov 18 12:14:51 2026\nFrom: Rohan Mehta <r.mehta@northwind.example>\nTo: r.mehta.personal@example.org\n"
            f"Subject: Holiday pics\nDate: Wed, 18 Nov 2026 12:14:51 +0000\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=BND\n\n--BND\nContent-Type: text/plain\n\nSee attached.\n\n"
            f"--BND\nContent-Type: image/jpeg\nContent-Disposition: attachment; filename=holiday_photo.jpg\nContent-Transfer-Encoding: base64\n\n{b64}--BND--\n")
def kern(ts, msg): return f"{ts} {HOST} kernel: [{random.randint(1000,9999)}.{random.randint(100,999)}] {msg}"
def usb(day, t, num, vendor, prod, man, serial, dev, size, disc):
    d = f"Nov {day}"; L = []
    L += [kern(f"{d} {t}", f"usb 2-1: new high-speed USB device number {num} using xhci_hcd"),
          kern(f"{d} {t}", "usb 2-1: New USB device found, idVendor=%s, idProduct=5581, bcdDevice= 1.00" % vendor),
          kern(f"{d} {t}", f"usb 2-1: Product: {prod}"), kern(f"{d} {t}", f"usb 2-1: Manufacturer: {man}"),
          kern(f"{d} {t}", f"usb 2-1: SerialNumber: {serial}"),
          kern(f"{d} {t}", f"sd 6:0:0:0: [{dev}] {size} 512-byte logical blocks"),
          kern(f"{d} {disc}", f"usb 2-1: USB disconnect, device number {num}")]
    return L
kernlog = ["Nov 16 08:30:10 %s kernel: [   0.000] Linux version 6.5.0 (synthetic)" % HOST]
kernlog += usb(17, "18:42:03", 5, "0781", "Ultra", "SanDisk", "4C5300091022115577", "sdb", 61497344, "18:51:30")
kernlog += usb(18, "19:03:12", 6, "0951", "DataTraveler 3.0", "Kingston", "0014780D12345678", "sdb", 30777344, "19:12:44")
syslog = ["Nov 17 18:42:09 %s udisksd[812]: Mounted /dev/sdb1 at /media/rmehta/USB1 on behalf of uid 1000" % HOST,
          "Nov 17 18:51:20 %s udisksd[812]: Unmounted /dev/sdb1 (was /media/rmehta/USB1)" % HOST,
          "Nov 18 19:03:18 %s udisksd[812]: Mounted /dev/sdb1 at /media/rmehta/KINGSTON on behalf of uid 1000" % HOST,
          "Nov 18 19:11:50 %s udisksd[812]: Unmounted /dev/sdb1 (was /media/rmehta/KINGSTON)" % HOST]
auth = []
for d, t in (("17", "08:31:02"), ("18", "08:40:15"), ("19", "08:44:09")):
    auth.append(f"Nov {d} {t} {HOST} login[611]: pam_unix(login:session): session opened for user rmehta")
auth.append(f"Nov 19 08:57:02 {HOST} sudo: rmehta : TTY=pts/0 ; PWD=/home/rmehta ; USER=root ; COMMAND=/usr/bin/apt install bleachbit -y")
auth.append(f"Nov 19 09:07:30 {HOST} login[611]: pam_unix(login:session): session closed for user rmehta")
hist_cmds = [("2026-11-17 18:43:10", "cd ~/Documents/Project_Falcon && ls -la"),
 ("2026-11-17 18:44:05", "cp -r ~/Documents/Project_Falcon /media/rmehta/USB1/"),
 ("2026-11-17 18:50:40", "sync && umount /media/rmehta/USB1"),
 ("2026-11-18 12:08:21", "zip /tmp/holiday.zip ~/Documents/Project_Falcon/Client_List.csv ~/Documents/Project_Falcon/Falcon_Roadmap.txt"),
 ("2026-11-18 12:09:02", "mv /tmp/holiday.zip ~/Pictures/holiday_photo.jpg"),
 ("2026-11-18 12:14:48", "mutt -s 'Holiday pics' -a ~/Pictures/holiday_photo.jpg -- r.mehta.personal@example.org < /dev/null"),
 ("2026-11-18 19:04:30", "cp ~/Documents/Project_Falcon/salary_review.txt /media/rmehta/KINGSTON/"),
 ("2026-11-18 19:11:40", "umount /media/rmehta/KINGSTON"),
 ("2026-11-19 08:57:00", "sudo apt install bleachbit -y"),
 ("2026-11-19 09:00:21", "mv ~/Documents/Project_Falcon/Client_List.csv ~/.local/share/Trash/files/"),
 ("2026-11-19 09:01:10", "rm ~/Documents/Project_Falcon/Falcon_Budget.pdf ~/Pictures/board_preview.png ~/Documents/Project_Falcon/Falcon_Roadmap_old.zip"),
 ("2026-11-19 09:03:44", "shred -u -n 3 ~/Documents/Project_Falcon/pricing_sheet.csv"),
 ("2026-11-19 09:06:15", "bleachbit --clean system.tmp bash.history")]
hist = "".join(f"#{ep(t)}\n{c}\n" for t, c in hist_cmds)
def bm(path, added, mod, vis): return f'  <bookmark href="file://{path}" added="{added}" modified="{mod}" visited="{vis}"><info><metadata><bookmark:applications><bookmark:application name="gedit" exec="gedit %u" count="1"/></bookmark:applications></metadata></info></bookmark>'
xbel = '<?xml version="1.0"?>\n<xbel version="1.0">\n' + "\n".join([
 bm("/home/rmehta/Documents/Project_Falcon/Falcon_Roadmap.txt", "2026-11-17T18:43:40Z", "2026-11-17T18:43:40Z", "2026-11-17T18:43:40Z"),
 bm("/home/rmehta/Documents/Project_Falcon/salary_review.txt", "2026-11-18T19:03:55Z", "2026-11-18T19:03:55Z", "2026-11-18T19:03:55Z"),
 bm("/home/rmehta/Documents/Project_Falcon/Client_List.csv", "2026-11-18T12:07:30Z", "2026-11-18T12:07:30Z", "2026-11-18T12:07:30Z")]) + "\n</xbel>\n"
trashinfo = "[Trash Info]\nPath=/home/rmehta/Documents/Project_Falcon/Client_List.csv\nDeletionDate=2026-11-19T09:00:21\n"

F = {  # fs path -> (content, crtime, mtime, atime)
 "/home/rmehta/Documents/Project_Falcon/Falcon_Roadmap.txt": (roadmap, "2026-10-05 10:00:00", "2026-11-10 15:20:11", "2026-11-17 18:44:06"),
 "/home/rmehta/Documents/Project_Falcon/salary_review.txt": (salary, "2026-10-20 09:10:00", "2026-10-20 09:10:00", "2026-11-18 19:04:31"),
 "/home/rmehta/Documents/Project_Falcon/Falcon_Budget.pdf": (budget_pdf, "2026-10-12 11:00:00", "2026-10-12 11:00:00", "2026-11-17 18:44:07"),
 "/home/rmehta/Documents/Project_Falcon/Falcon_Roadmap_old.zip": (old_zip, "2026-09-01 10:00:00", "2026-09-01 10:00:00", "2026-11-17 18:44:07"),
 "/home/rmehta/Documents/Project_Falcon/pricing_sheet.csv": (pricing, "2026-10-14 16:00:00", "2026-11-12 10:30:00", "2026-11-17 18:44:08"),
 "/home/rmehta/Pictures/holiday_photo.jpg": (holiday_zip, "2026-11-18 12:09:02", "2026-11-18 12:08:21", "2026-11-18 12:14:49"),
 "/home/rmehta/Pictures/board_preview.png": (board_png, "2026-10-12 11:05:00", "2026-10-12 11:05:00", "2026-11-12 11:00:00"),
 "/home/rmehta/.local/share/Trash/files/Client_List.csv": (clients, "2026-10-01 10:00:00", "2026-10-30 12:00:00", "2026-11-18 12:08:20"),
 "/home/rmehta/.local/share/Trash/info/Client_List.csv.trashinfo": (trashinfo, "2026-11-19 09:00:21", "2026-11-19 09:00:21", "2026-11-19 09:00:21"),
 "/home/rmehta/.local/share/recently-used.xbel": (xbel, "2026-09-01 10:00:00", "2026-11-18 19:03:55", "2026-11-18 19:03:55"),
 "/home/rmehta/.bash_history": (hist, "2026-09-01 10:00:00", "2026-11-19 09:06:15", "2026-11-19 09:06:15"),
 "/home/rmehta/sent": (mail(), "2026-11-18 12:14:51", "2026-11-18 12:14:51", "2026-11-18 12:14:51"),
 "/var/log/kern.log": ("\n".join(kernlog) + "\n", "2026-11-16 08:30:10", "2026-11-18 19:12:44", "2026-11-19 09:00:00"),
 "/var/log/syslog": ("\n".join(syslog) + "\n", "2026-11-16 08:30:10", "2026-11-18 19:11:50", "2026-11-19 09:00:00"),
 "/var/log/auth.log": ("\n".join(auth) + "\n", "2026-11-16 08:30:10", "2026-11-19 09:07:30", "2026-11-19 09:08:00"),
}
dirs = ["/home", "/home/rmehta", "/home/rmehta/Documents", "/home/rmehta/Documents/Project_Falcon", "/home/rmehta/Pictures",
        "/home/rmehta/.local", "/home/rmehta/.local/share", "/home/rmehta/.local/share/Trash", "/home/rmehta/.local/share/Trash/files",
        "/home/rmehta/.local/share/Trash/info", "/var", "/var/log"]
subprocess.run(["dd", "if=/dev/zero", f"of={OUT}", "bs=1M", "count=24", "status=none"], check=True)
subprocess.run(["mkfs.ext4", "-q", "-F", "-b", "4096", "-O", "^has_journal", "-L", "CORP_LT_ROOT", OUT], check=True)
cmds = [f"mkdir {d}" for d in dirs]
for i, (p, (c, *_)) in enumerate(F.items()):
    cmds.append(f"write {wr('f%d' % i, c)} {p}")
open("/tmp/cap3_build.cmd", "w").write("\n".join(cmds) + "\n")
subprocess.run(["debugfs", "-w", "-f", "/tmp/cap3_build.cmd", OUT], check=True, capture_output=True)
def dbg(c, w=False):
    return subprocess.run(["debugfs"] + (["-w"] if w else []) + ["-R", c, OUT], capture_output=True, text=True).stdout
def st(p):
    t = dbg(f"stat {p}"); blocks = []
    for a, b in re.findall(r"\(\d+(?:-\d+)?\):(\d+)(?:-(\d+))?", t.split("EXTENTS:")[1]): blocks += list(range(int(a), int(b or a) + 1))
    return int(re.search(r"Inode: (\d+)", t).group(1)), int(re.search(r"Size: (\d+)", t).group(1)), blocks
for p, (c, cr, mo, ac) in F.items():
    for fld, v, ns in (("crtime", cr, 311), ("mtime", mo, 523), ("atime", ac, 877), ("ctime", mo, 149)):
        dbg(f"sif {p} {fld} 0x{ep(v):x}", True); dbg(f"sif {p} {fld}_extra 0x{(ns * 1234567 % 999999999) << 2:x}", True)
key = {"deleted": {}, "shredded": {}}
for p in ["/home/rmehta/Documents/Project_Falcon/Falcon_Budget.pdf", "/home/rmehta/Pictures/board_preview.png", "/home/rmehta/Documents/Project_Falcon/Falcon_Roadmap_old.zip"]:
    ino, size, bl = st(p); key["deleted"][p] = {"inode": ino, "size": size, "sha256": hashlib.sha256(F[p][0] if isinstance(F[p][0], bytes) else F[p][0].encode()).hexdigest()}
    dbg(f"rm {p}", True); dbg(f"sif <{ino}> dtime 0x{ep('2026-11-19 09:01:10'):x}", True)
sp = "/home/rmehta/Documents/Project_Falcon/pricing_sheet.csv"
ino, size, bl = st(sp)
key["shredded"][sp] = {"inode": ino, "size": size, "sha256": hashlib.sha256(pricing.encode()).hexdigest()}
with open(OUT, "r+b") as im:                      # shred -n 3: three passes, final random
    for _ in range(3):
        for k, b in enumerate(bl):
            im.seek(b * 4096); im.write(os.urandom(4096))
dbg(f"rm {sp}", True); dbg(f"sif <{ino}> dtime 0x{ep('2026-11-19 09:03:44'):x}", True)
json.dump(key, open(KEY, "w"), indent=2); print("sample disk built:", OUT)
