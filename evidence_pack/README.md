# Insider breach sample case - evidence pack

Synthetic laptop image (ext4) created for this exercise. All data is fictional.

1. gunzip -k image/evidence_image.dd.gz, then sha256sum -c evidence_image.dd.sha256
2. python3 scripts/analyze.py image/evidence_image.dd logs/answer_key.json output

scripts/build_sample.py rebuilds the image (hash differs on rebuild). Needs e2fsprogs (debugfs), Python 3, Pillow.
