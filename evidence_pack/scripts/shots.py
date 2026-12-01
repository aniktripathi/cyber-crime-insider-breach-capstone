import csv, textwrap
from PIL import Image, ImageDraw, ImageFont
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 16)
BOLD = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 16)
def shot(name, title, cmd, lines, maxw=86):
    wr = []
    for l in lines: wr += textwrap.wrap(l.rstrip(), maxw, subsequent_indent="    ", drop_whitespace=False) or [""]
    LH = 22; W = int(maxw * 9.64) + 40; H = 40 + 30 + LH * (len(wr) + 1)
    im = Image.new("RGB", (W, H), (24, 26, 31)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 34), fill=(52, 55, 64))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse((12 + i * 22, 10, 24 + i * 22, 22), fill=c)
    d.text((W // 2 - len(title) * 4.5, 8), title, font=FONT, fill=(205, 208, 215))
    y = 44; d.text((18, y), "$ " + cmd, font=BOLD, fill=(120, 220, 140)); y += LH + 6
    for l in wr:
        col = (225, 228, 235)
        if any(k in l for k in ("RECOVERED", "VERIFIED", "IDENTICAL", "MISMATCH")): col = (255, 214, 120)
        if "OVERWRITTEN" in l or "shred" in l and "Shell" in l: col = (255, 130, 130)
        d.text((18, y), l, font=FONT, fill=col); y += LH
    im.save(f"shots/{name}.png")
A = open("work/analysis.log").read().splitlines()
acq = [l for l in open("work/acq.txt").read().splitlines() if "SHA-256" in l or "RESULT" in l]
shot("s1_hash", "bash - acquisition", "dd ... ; sha256sum  (excerpt of acquisition.log)", acq)
i2 = A.index("=== 2. External device activity (kern.log + syslog) ===")
i4 = A.index("=== 4. E-mail exfiltration check ===")
i6 = A.index("=== 6. Anti-forensics ===")
shot("s2_usb_logs", "python - analyze.py (sections 2-3)", "python3 analyze.py evidence_image.dd ...", [l for l in A[i2:i4] if not l.startswith("  auth.log: Nov 1") or "sudo" in l])
shot("s3_deleted_email", "python - analyze.py (sections 4-6)", "python3 analyze.py evidence_image.dd ...  # continued", A[i4:])
rows = list(csv.DictReader(open("work/out/timeline.csv")))
tl = [f"{r['utc']}  {r['event'][:58]:<58} {r['source']}" for r in rows if not r['event'].startswith("File last accessed")]
shot("s4_timeline", "timeline.csv (merged, UTC)", "python3 analyze.py ... > timeline.csv", tl[:26], maxw=96)
print("ok")
