"""Mục 21.2 – kiểm tra bộ cài mà không thay gói trên máy đang chạy pytest."""
from types import SimpleNamespace
import subprocess
import sys

import pytest

from scripts import check_env as env


def test_profiles_keep_the_two_opencv_packages_separate():
    profiles = {key: env.read_pins(env.ROOT / name) for key, name in env.PROFILES.items()}
    demo, test, data = (profiles[key] for key in ("demo", "test", "data"))
    assert "lap" in demo and "onnxruntime" in demo
    assert not {"roboflow", "pytest"} & demo.keys()
    assert set(env.OPENCV) & demo.keys() == {"opencv-python"}
    assert test == {**demo, "pytest": "9.1.1"}
    assert "roboflow" in data and "ultralytics" not in data
    assert set(env.OPENCV) & data.keys() == {"opencv-python-headless"}


@pytest.mark.parametrize("line,reason", [
    ("-r base.txt", "vòng"),
    ("opencv_python==4", "Hai phiên bản"),
    ("unknown>=1", "dòng 2"),
])
def test_invalid_pins_are_reported(tmp_path, line, reason):
    path = tmp_path / "base.txt"
    path.write_text(f"opencv-python==5 # desktop\n{line}\n", encoding="utf8")
    with pytest.raises(ValueError, match=reason):
        env.read_pins(path)


def test_package_diagnostics_are_cumulative(monkeypatch):
    packages = {"opencv-python": "5", "opencv-contrib-python": "5", "numpy": "2",
                "onnxruntime": "1", "torch": "2"}
    monkeypatch.setattr(env, "installed", packages.get)

    def fake_import(name):
        if name == "torch":
            raise OSError("DLL missing")
        return SimpleNamespace(get_available_providers=lambda: [])

    monkeypatch.setattr(env, "import_module", fake_import)
    errors = env.check_packages({"lap": "1", "numpy": "1", "onnxruntime": "1", "torch": "2"})
    for issue in ("cv2", "lap", "numpy", "CPUExecutionProvider", "DLL missing"):
        assert any(issue in error for error in errors)


def test_aliases_and_data_loader(monkeypatch):
    seen = []
    monkeypatch.setattr(env, "installed", {"opencv-python-headless": "4", "roboflow": "1"}.get)
    monkeypatch.setattr(env, "import_module", seen.append)
    errors = env.check_packages({"opencv-python-headless": "4", "roboflow": "1"})
    assert seen == ["cv2", "roboflow"] and "Roboflow" in errors[0]


@pytest.mark.parametrize("profile,pip_code,node,ok", [
    ("demo", 0, None, True),
    ("data", 0, None, True),
    ("demo", 1, "node", False),
    ("test", 0, None, False),
    ("test", 0, "node", True),
])
def test_gate_uses_current_interpreter_and_pip_check(monkeypatch, capsys, profile, pip_code, node, ok):
    monkeypatch.setattr(sys, "prefix", "test-venv")
    monkeypatch.setattr(env, "check_packages", lambda _: [])
    monkeypatch.setattr(env.shutil, "which", lambda _: node)

    def run(args, **kwargs):
        assert args == [sys.executable, "-B", "-m", "pip", "check"]
        return subprocess.CompletedProcess(args, pip_code, "roboflow conflict" if pip_code else "", "")

    monkeypatch.setattr(env.subprocess, "run", run)
    assert env.verify_environment(profile) is ok
    output = capsys.readouterr().out
    if pip_code:
        assert "roboflow conflict" in output
    if profile == "test" and not node:
        assert "Node.js" in output
    assert ("[OK]" in output) == ok
