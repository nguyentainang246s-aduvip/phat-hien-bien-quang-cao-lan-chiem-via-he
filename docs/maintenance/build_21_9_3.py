"""Dựng bộ demo v2.0 hoặc v2.1 từ danh sách tệp đã kiểm tra."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = "DATN20224083_v2.0_"
EVIDENCE = HERE / "evidence"
BASE = json.loads((EVIDENCE / "21_9_1_regression.json").read_text(encoding="utf8"))
HASHES = BASE["before_after"]["sha256"]
PATCH_21_9_5 = {
    "CHAY_DEMO.cmd": "594b00308487923a07424de2c6ed054fb46f6773935efc57a52f5e52ca4258da",
    "src/dashboard/web_app.py": "79dd785765eb09327dbc0c7533658596dcf45f81dbd873263aad82bcd6994d31",
    "tests/test_dashboard_review.py": "fc0c81cc58cfb2874153af765d1bed74d1aa6a7334a14be1a9410aaff74f4e75",
    "tests/test_launch_demo.py": "b8bd260a6e640da10de3c713d0126d9241bc18a50908ff8b784e88ad8c9151bc",
}
PATCH_2_1 = {
    "src/dashboard/dashboard.css": "846731f4181350b15fec89e81550cda89a12a0d643c5635a1b415f7d0dc02683",
    "src/dashboard/web_app.py": "610d376bfdf0f7d51f90e7ab335cc6409edcfd096bcd41fdede93e6f92009d90",
    "src/dashboard/video_upload.py": "5329ba4b770e26c40edf316c7efd7c68bec4d253aa81c38870f0877e17265884",
    "src/dashboard/upload.js": "7f8cbafc14c2031e28323de317b7d80f4f8d63486c1720404fa4b480284a25fd",
    "tests/test_video_upload.py": "4a31f2f3e8f8bc35861616db3e3bc0641e9a4fb42d49867422bf8ea96caa8cbc",
}
WORD = "taikhoan&terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx"
IMAGE = "data/images/Gemini_Generated_Image_137eek137eek137e.png"

# Các mô-đun đo lường và đầu vào mà pytest.ini, check_modes và check_21_8_4 đọc.
FIXTURES = {
    "13_4": "anchors.json inputs.json ket_qua.json",
    "13_5": "run_ab.py measure.py references.json",
    "13_6": "canh_bao.csv ket_qua.json",
    "13_9": "validation.json",
    "14": "test_stage14.py monitor.py evaluate.py alerts.csv evidence.csv signs.csv summary.json dashboard.json",
    "15": "test_soak.py analyze.py prepare.py input.json skip11/diag_crop.json skip11/diag_crop.csv "
          "skip11/diag_full.json skip11/diag_full.csv",
    "16": "test_edge_eval.py edge_eval.py compare_edge.py decision.json clips/probe_05.json",
    "17": "test_stage17.py night.json",
    "18": "snapshot.py manifest.json release.json signs.csv skip11/summary.json "
          "evaluation/system_eval_results.json evaluation/synthetic_stress_test_results.json",
    "21_3": "check_modes.py check_web.py browser.cjs",
}


def payload():
    paths = {key for key in HASHES if key.startswith((
        "src/", "tests/", "deploy/pi4/", "configs/", "models/", "data/videos/",
        "scripts/", "docs/maintenance/check_21_7_"
    )) and not key.endswith(".gitkeep")}
    paths.update(("CHAY_DEMO.cmd", "main.py", "requirements.txt", "requirements-test.txt",
                  "requirements-data.txt", "pytest.ini", WORD, IMAGE,
                  "docs/maintenance/DEMO_21_7_5.html", "docs/maintenance/check_21_8_4.py",
                  "artifacts/evaluation/system_eval_results.json",
                  "artifacts/evaluation/synthetic_stress_test_results.json"))
    for stage, names in FIXTURES.items():
        paths.update(f"docs/reports/muc_{stage}/{name}" for name in names.split())
    for stage, skip in ((15, 2), (15, 11), (16, 11)):
        names = ["run.json", "samples.csv", "events.jsonl", "summary.json"]
        if stage == 15:
            names.extend(["detail_7.csv", "restart.json"])
        paths.update(f"docs/reports/muc_{stage}/skip{skip}/{name}" for name in names)
    for stage in (16, 17):
        prefix = f"docs/reports/muc_{stage}/"
        paths.update(prefix + "clips/" + name for name in
                     ("alerts.csv", "signs.csv", "clips.csv", "evidence.csv", "metrics.json", "monitor.json"))
        paths.update((prefix + "preset/check.json", prefix + "preset/monitor.json"))
    for name in ("21_6_4_observations.json", "21_7_5_demo.json", "21_9_1_regression.json",
                 "21_9_2_clean_install.json", "21_8_4/system_eval_results.json",
                 "21_8_4/synthetic_stress_test_results.json"):
        paths.add("docs/maintenance/evidence/" + name)
    # Chỉ lấy ảnh cắt có tham chiếu từ kết quả mẫu của Dashboard.
    archive = ROOT / "artifacts/evaluation/system_eval_results.json"
    refs = set()

    def crops(obj):
        if obj.get("best_crop_path"):
            key = obj["best_crop_path"].replace(chr(92), "/")
            if not re.fullmatch(r"artifacts/evaluation/video_eval_crops/\w+/track_\d+_conf\d+\.jpg", key):
                raise ValueError(key)
            refs.add(key)
        return obj

    json.loads(archive.read_text(encoding="utf8"), object_hook=crops)
    if len(refs) != 21:
        raise ValueError("Kiểm tra lại ảnh mẫu của Dashboard")
    return paths | refs


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def package_name(version):
    return "DATN20224083_v2.1" if version == "2.1" else PREFIX + version


def sources(version):
    hashes = HASHES.copy()
    paths = payload()
    if version in ("21.9.5", "2.1"):
        hashes.update(PATCH_21_9_5)
    if version == "2.1":
        paths.update(PATCH_2_1)
        hashes.update(PATCH_2_1)
    result = {}
    for key in sorted(paths):
        path = ROOT / key
        if not path.resolve(strict=True).is_relative_to(ROOT):
            raise ValueError(key)
        if key in hashes and digest(path) != hashes[key]:
            raise ValueError(f"{key} khác nguồn đã kiểm tra cho {version}")
        result[key] = path.read_bytes()
    template = (HERE / "README_21_9_3.md.in").read_bytes()
    if version == "2.1":
        template = template.decode("utf8").replace("v2.0 · Mục 21.9.3", "v2.1", 1)
        template = template.replace("## 2. Chọn cách trình diễn", """## 2. Chọn cách trình diễn

**Thêm video của bạn** · Chọn **2** trong menu, đăng nhập **Quản trị** rồi mở **Video AI** hoặc **Vùng ROI**. Bấm **＋ Thêm video**, chọn một tệp MP4 tối đa 512 MiB. Ưu tiên H.264 để xem video gốc trên trình duyệt. Chọn **Mở trong ROI Studio**, vẽ vùng, lưu và bấm **Thử ROI với AI**.

Tệp tải lên nằm ở `data/videos/uploads/` và được giữ sau khi tắt ứng dụng. Người xem Dashboard có thể thấy video. Tên tệp trùng sẽ bị từ chối. Video cùng nội dung dùng chung ROI. Các tệp tải thêm không tự tham gia bộ chấm điểm.""", 1)
        result["README.md"] = template.encode("utf8")
    else:
        result["README.md"] = template.replace(b"21.9.3", version.encode("ascii"), 1)
    result["check_package.py"] = (HERE / "check_package.py").read_bytes()
    # Bỏ liên kết tới báo cáo lịch sử chỉ có trong kho phát triển.
    pi = "deploy/pi4/README_PI4.md"
    result[pi] = re.sub(r"\[([^\]]+)\]\(\.\./\.\./docs/reports/[^)]+\)", r"\1",
                        result[pi].decode("utf8")).encode("utf8")
    return dict(sorted(result.items()))


def stage(folder, data):
    folder.mkdir(parents=True, exist_ok=False)
    for name, content in data.items():
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    print(f"{len(data)} tệp tại {folder}")

def manifest_bytes(data, version):
    meta = {
        "name": package_name(version),
        "stage": version,
        "base_commit": "086bbdb9dfa7d4d11430b9d232e1e0270de3130e" if version == "2.1" else BASE["base_commit"],
        "source": "Local working tree including uncommitted changes. README and Pi guide adapted for this ZIP.",
        "algorithm": "SHA-256",
        "scope": "All payload files relative to the package root. manifest.json is excluded from its own inventory.",
        "file_count": len(data),
        "total_bytes": sum(map(len, data.values())),
        "files": {name: {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
                  for name, body in data.items()},
    }
    return (json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode("utf8")


def verify(path, data, version):
    prefix = package_name(version) + "/"
    expected = {**data, "manifest.json": manifest_bytes(data, version)}
    with ZipFile(path) as archive:
        names = archive.namelist()
        if names != [prefix + key for key in expected] or len(set(map(str.casefold, names))) != len(names):
            raise ValueError("Sai danh sách hoặc trùng tên trong ZIP")
        for key, content in expected.items():
            # read() kiểm CRC khi đọc hết từng tệp. So sánh trực tiếp cả nội dung.
            if archive.read(prefix + key) != content:
                raise ValueError("Sai nội dung " + key)
    print(f"ZIP OK · {len(data)} tệp và manifest.json · {digest(path)}")


def seal(destination, stage_dir, data, version):
    package = package_name(version)
    for key, content in data.items():
        if (stage_dir / key).read_bytes() != content:
            raise ValueError("Khác bản chuẩn bị: " + key)
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="pack-", dir=destination.parent) as tmp:
        folder = Path(tmp) / package
        folder.mkdir()
        archive = folder / (package + ".zip")
        manifest = manifest_bytes(data, version)
        with ZipFile(archive, "x") as z:
            for key, body in {**data, "manifest.json": manifest}.items():
                entry = ZipInfo(package + "/" + key, date_time=(2026, 12, 20, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = (0o100755 if key.endswith(".sh") else 0o100644) << 16
                method = ZIP_STORED if key.endswith((".png", ".jpg", ".docx", ".mp4")) else ZIP_DEFLATED
                z.writestr(entry, body, compress_type=method)
        verify(archive, data, version)
        (folder / "manifest.json").write_bytes(manifest)
        (folder / (package + ".zip.sha256")).write_bytes(f"{digest(archive)}  {archive.name}\n".encode("ascii"))
        folder.rename(destination)
    print(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "seal", "verify"))
    parser.add_argument("--stage", type=Path, help="Thư mục chứa bản chuẩn bị")
    parser.add_argument("--version", choices=("21.9.3", "21.9.5", "2.1"), default="2.1")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.action != "verify" and args.stage is None:
        parser.error("Cần --stage")
    package = package_name(args.version)
    destination = args.out or ROOT / "artifacts/releases" / package
    data = sources(args.version)
    if args.action == "stage":
        stage(args.stage, data)
    elif args.action == "seal":
        seal(destination, args.stage, data, args.version)
    else:
        archive = destination / (package + ".zip")
        verify(archive, data, args.version)
        if (destination / "manifest.json").read_bytes() != manifest_bytes(data, args.version):
            raise ValueError("Sai danh mục kèm ZIP")
        if (destination / (package + ".zip.sha256")).read_text(encoding="ascii").split() != [digest(archive), archive.name]:
            raise ValueError("Sai mã băm kèm ZIP")


if __name__ == "__main__":
    main()
