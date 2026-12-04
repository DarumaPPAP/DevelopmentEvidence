"""検証用ZIPを安全に展開し、原録画とCSVの整合性を照合する。Git操作は行わない。"""
import argparse
import csv
import hashlib
import io
import json
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "projects/DesignMemory/2026/DV-20261204-001/experiments/test-movie/payload"
EXPECTED_ZIP = "1b5f9d9c912c2089e638995f1c816515b82b9007abcf7011bb8191cdec9ce8a2"
EXPECTED_CSV = "969da0b539039a3a94f909e6ecdd8b327781ce17904b055501f43a151d56d0ab"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    args = p.parse_args()
    with args.archive.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == EXPECTED_ZIP, "削減版ZIPのSHA-256が不一致")
    require(not TARGET.exists(), "展開先が存在します。上書きしません。")
    with zipfile.ZipFile(args.archive) as z:
        entries = z.infolist()
        names = {x.filename for x in entries}
        require(len(entries) == len(names), "重複パス")
        require(sum(x.file_size for x in entries) < 300_000_000, "展開容量上限")
        for entry in entries:
            path = PurePosixPath(entry.filename)
            require(not path.is_absolute() and ".." not in path.parts and "\\" not in entry.filename and not stat.S_ISLNK(entry.external_attr >> 16), "不正なパス")
        raw = z.read("metrics.csv")
        require(digest(raw) == EXPECTED_CSV, "元測定CSVと不一致")
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        videos = [r for r in rows if r["original"]]
        require(len(rows) == 53 and len(videos) == 49, "試行数または録画数が不一致")
        require(len({r["original"] for r in videos}) == 49, "重複動画")
        for r in videos:
            require(digest(z.read(r["original"])) == r["sha256"], "動画ハッシュ不一致: " + r["id"])
        retention = json.loads(z.read("retention-manifest.json"))
        for r in retention["retained"]:
            b = z.read(r["path"])
            require(len(b) == r["bytes"] and digest(b) == r["sha256"], "保存ファイル不一致: " + r["path"])
        require("comparison.html" in names, "比較ページがありません")
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TARGET.parent) as temp:
            staging = Path(temp) / "payload"
            staging.mkdir()
            z.extractall(staging)
            shutil.move(str(staging), str(TARGET))
    print("PASS: 元CSV53試行・原録画49本・保存一覧のハッシュ照合")
    print("展開先:", TARGET)

if __name__ == "__main__":
    main()
