"""Tách mã thực thi và 13 clip đã đối chiếu để đo lại, sau đó niêm phong gói demo."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NAME = "DATN20224083_v2.0_M18"
MANIFEST = "manifest.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def sha(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def inventory():
    monitor = read(HERE.parent / "muc_17/clips/monitor.json")
    catalog = read(ROOT / "configs/video_catalog.json")["videos"]
    if len(catalog) != 6 or len(monitor["inputs"]) != 7:
        raise ValueError("Sai số lượng clip")
    refs = dict(monitor["sha256"])
    for item in monitor["inputs"]:
        refs[item["video"]] = item["sha"]
        refs[item["roi"]] = item["roi_sha"]
    for item in catalog:
        refs[item["video_path"]] = item["sha256"]
    videos = [name for name in refs if name.startswith("data/videos/")]
    if len(set(refs[v] for v in videos)) != 13:
        raise ValueError("Trùng tệp đầu vào")
    paths = ["main.py", "requirements.txt", "models/best.onnx", "models/best.pt",
             "scripts/check_video_catalog.py", *videos]
    for pattern in ("src/**/*.py", "src/dashboard/*.js", "src/dashboard/*.css",
                    "configs/roi_*.json", "configs/video_*.json", "configs/*.yaml",
                    "deploy/pi4/*.sh", "deploy/pi4/*.py", "deploy/pi4/*.txt",
                    "deploy/pi4/*.service", "deploy/pi4/README_PI4.md"):
        paths.extend(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern))
    result = {p: sha(ROOT / p) for p in sorted(paths)}
    for name, expected in refs.items():
        actual = sha(ROOT / name) if name.startswith("docs/") else result[name]
        if actual != expected:
            raise ValueError(f"{name} khác dữ liệu tham chiếu")
    return result


def stage(out):
    files = inventory()
    folder = out / "package"
    folder.mkdir(parents=True)
    for name, expected in files.items():
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
        if sha(dest) != expected:
            raise ValueError(name)
    save(out / "baseline.json", files)
    print("OK", len(files), "files")


def seal(out):
    files = read(out / "baseline.json")
    if files != inventory():
        raise ValueError("Mã hoặc dữ liệu đã thay đổi sau khi đo")
    folder = out / "package"
    for name in ("HUONG_DAN.md", "bao_cao.md", "so_lieu.csv", "evaluation.json", "review.json",
                 "skip11/summary.json", "skip11/samples.csv", "skip11/run.json", "pytest.txt", "demo.json",
                 "signs.csv", "alerts.csv", "preset/check.json", "preset/monitor.json",
                 "Dashboard_18.png", "So_anh_18.png", "restored.json", "report.html"):
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / name, dest)
        files[name] = sha(HERE / name)
    for name, expected in files.items():
        if sha(folder / name) != expected:
            raise ValueError(name)
    save(folder / MANIFEST, dict(version=NAME, sha256=files))
    target = out / (NAME + ".zip")
    with ZipFile(target, "x", compresslevel=3) as z:
        for name in [*files, MANIFEST]:
            method = ZIP_STORED if name.endswith((".mp4", ".pt", ".onnx")) else ZIP_DEFLATED
            z.write(folder / name, NAME + "/" + name, compress_type=method)
    check_zip(target, files)
    shutil.copyfile(folder / MANIFEST, out / MANIFEST)
    save(out / "release.json", dict(file=target.name, bytes=target.stat().st_size, sha256=sha(target),
                                    files_checked=len(files), video_count=13, manifest_sha256=sha(out / MANIFEST)))
    print("OK", target, sha(target))


def check_zip(target, files):
    with ZipFile(target) as z:
        expected = [NAME + "/" + n for n in [*files, MANIFEST]]
        if sorted(z.namelist()) != sorted(expected) or z.testzip():
            raise ValueError("Danh mục hoặc CRC của ZIP sai")
        if json.loads(z.read(NAME + "/" + MANIFEST))["sha256"] != files:
            raise ValueError("Danh mục mã băm sai")
        for name, expected_hash in files.items():
            with z.open(NAME + "/" + name) as stream:
                if file_digest(stream, "sha256").hexdigest() != expected_hash:
                    raise ValueError(name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "seal"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    (stage if args.action == "stage" else seal)(args.out.resolve())
