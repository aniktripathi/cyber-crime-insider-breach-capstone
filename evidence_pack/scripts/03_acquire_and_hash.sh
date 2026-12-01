#!/usr/bin/env bash
# 03_acquire_and_hash.sh -- forensic acquisition + SHA-256 verification
# Usage: 03_acquire_and_hash.sh <source_device_or_file> <output_dir>
# Simulates a write-blocked acquisition: the SOURCE is made read-only (chmod 444)
# and is hashed BEFORE and AFTER imaging; the image is hashed independently.
set -euo pipefail
SRC="$1"; OUT="$2"; IMG="$OUT/evidence_image.dd"; LOG="$OUT/acquisition.log"
mkdir -p "$OUT"
ts() { date -u +"%Y-%m-%dT%H:%M:%SZ"; }
{
echo "=== CASE ECLIPSE : ACQUISITION LOG ==="
echo "[$(ts)] Examiner : ${ANALYST:-Examiner-01}"
echo "[$(ts)] Host     : $(uname -srm)"
echo "[$(ts)] Source   : $SRC  ($(stat -c %s "$SRC") bytes)"
chmod 444 "$SRC"; echo "[$(ts)] Source set read-only (software write-block simulation)"
PRE=$(sha256sum "$SRC" | cut -d' ' -f1); echo "[$(ts)] SHA-256 (source, BEFORE imaging): $PRE"
PREMD5=$(md5sum "$SRC" | cut -d' ' -f1);  echo "[$(ts)] MD5     (source, BEFORE imaging): $PREMD5"
echo "[$(ts)] Command  : dd if=$SRC of=$IMG bs=4096 conv=noerror,sync status=none"
dd if="$SRC" of="$IMG" bs=4096 conv=noerror,sync status=none
echo "[$(ts)] dd exit code: $?"
chmod 444 "$IMG"
IMGH=$(sha256sum "$IMG" | cut -d' ' -f1);  echo "[$(ts)] SHA-256 (image)                 : $IMGH"
IMGMD5=$(md5sum "$IMG" | cut -d' ' -f1);   echo "[$(ts)] MD5     (image)                 : $IMGMD5"
POST=$(sha256sum "$SRC" | cut -d' ' -f1);  echo "[$(ts)] SHA-256 (source, AFTER imaging) : $POST"
[ "$PRE" = "$IMGH" ] && [ "$PRE" = "$POST" ] && [ "$PREMD5" = "$IMGMD5" ] \
  && echo "[$(ts)] RESULT: VERIFIED - source(before) == image == source(after)" \
  || { echo "[$(ts)] RESULT: *** HASH MISMATCH ***"; exit 2; }
} | tee "$LOG"
( cd "$OUT" && sha256sum evidence_image.dd > evidence_image.dd.sha256 )
