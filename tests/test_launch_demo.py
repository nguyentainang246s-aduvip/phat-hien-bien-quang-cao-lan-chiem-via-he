"""Mục 21.4. Menu độc lập với DB thật, kiểm tra máy chủ trên cổng loopback do OS chọn."""
from http.client import HTTPConnection
from pathlib import Path
from queue import Queue
import socket
import subprocess
import sys
from unittest.mock import Mock
from urllib.parse import urlsplit

import pytest

import main
from scripts import launch_demo as demo


@pytest.mark.skipif(sys.platform != "win32", reason="Tệp CMD chỉ dành cho Windows")
def test_missing_demo_venv_reports_setup_from_different_directory(tmp_path):
    root = tmp_path / "Thử & demo"
    root.mkdir()
    launcher = root / "CHAY_DEMO.cmd"
    launcher.write_bytes((demo.ROOT / launcher.name).read_bytes())
    # CALL giữ dấu ngoặc kép quanh đường dẫn khi cmd /c phân tích ký tự &.
    result = subprocess.run(["cmd.exe", "/d", "/c", "call", str(launcher)], cwd=tmp_path,
                            input=b"\n", capture_output=True, timeout=10)
    assert result.returncode == 1
    assert b"py -3.12 -m venv .venv-demo" in result.stdout
    assert not (root / ".venv-demo").exists()


def test_reject_wrong_venv_before_loading_any_dependency(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(demo, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["launch_demo.py"])
    monkeypatch.setattr(sys, "prefix", str(tmp_path / ".venv-data"))
    check = Mock()
    monkeypatch.setattr(demo.subprocess, "run", check)
    assert demo.main() == 1
    check.assert_not_called()


@pytest.fixture
def runner(monkeypatch, tmp_path):
    monkeypatch.setattr(demo, "DEMO", tmp_path / "Hồ sơ thử")
    monkeypatch.setattr(demo, "check_inputs", lambda mode: {"performance": {"pi4_frame_skip": 7}})
    run = Mock(return_value=Mock(returncode=0))
    monkeypatch.setattr(demo.subprocess, "run", run)
    return run


def choose(monkeypatch, *answers):
    choices = iter((*answers, "0"))
    monkeypatch.setattr("builtins.input", lambda _: next(choices))
    demo.menu()


def test_quick_demo_shares_storage_and_uses_yaml_skip(runner, monkeypatch):
    choose(monkeypatch, "invalid", "")
    monitor, web = [call.args[0] for call in runner.call_args_list]
    for cmd in (monitor, web):
        assert cmd[0] == sys.executable
        assert cmd[cmd.index("--db") + 1] == str(demo.DEMO / "demo.db")
        assert cmd[cmd.index("--evidence-dir") + 1] == str(demo.DEMO / "evidence")
    assert "monitor" in monitor and "--headless" in monitor and "--edge-roi" in monitor
    assert str(demo.SAMPLE) in monitor and "--config" not in monitor
    assert "dashboard" in web and "--demo-web" in web and "--roi-crop" in web
    assert web[web.index("--skip-frames") + 1] == "7"
    assert web[web.index("--port") + 1] == "0"


def test_failed_monitor_does_not_show_old_records_as_new(runner, monkeypatch, capsys):
    runner.return_value.returncode = 2
    choose(monkeypatch, "1")
    runner.assert_called_once()
    assert "mã 2" in capsys.readouterr().out


def test_menu_individual_modes_and_reports(runner, monkeypatch):
    def run(cmd, cwd):
        assert cwd == demo.ROOT
        if "--report" in cmd:
            Path(cmd[cmd.index("--report") + 1]).write_text("OK", encoding="utf8")
        return Mock(returncode=0)

    runner.side_effect = run
    choose(monkeypatch, "2", "3", "4", "5", "5")
    calls = [call.args[0] for call in runner.call_args_list]
    assert [cmd[cmd.index("--mode") + 1] for cmd in calls] == [
        "dashboard", "monitor", "roi", "benchmark", "benchmark"]
    assert "--headless" not in calls[1]
    assert "--demo-web" in calls[2]
    assert str(demo.BENCH) in calls[3] and str(demo.BENCH_ROI) in calls[3]
    assert "--skip-frames" not in calls[3] and "100" in calls[3]
    assert len(list(demo.DEMO.glob("benchmark_*.md"))) == 2


def test_missing_onnx_blocks_run_even_when_pt_available(tmp_path, monkeypatch):
    from utils import config_loader
    monkeypatch.chdir(tmp_path)
    Path("main.py").write_text("# demo")
    Path("model.pt").write_bytes(b"pt")
    monkeypatch.setattr(config_loader, "load_settings", lambda: {
        "detector": {"model_path": "model.pt", "onnx_path": "missing.onnx"}})
    with pytest.raises(ValueError, match="missing.onnx"):
        demo.check_inputs("monitor")


def test_environment_failure_stops_before_menu(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(demo, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["launch_demo.py"])
    monkeypatch.setattr(sys, "prefix", str(tmp_path / ".venv-demo"))
    check = Mock(return_value=Mock(returncode=1))
    monkeypatch.setattr(demo.subprocess, "run", check)
    monkeypatch.setattr(demo, "menu", Mock())
    monkeypatch.setattr(demo.os, "environ", dict(demo.os.environ))
    assert demo.main() == 1
    assert check.call_args.args[0][-2:] == ["--profile", "demo"]
    demo.menu.assert_not_called()


@pytest.mark.parametrize("mode,query", [("dashboard", ""), ("roi", "tab=roi")])
def test_enter_stops_web_and_releases_port(mode, query, tmp_path, monkeypatch):
    from dashboard import web_app as web
    for key in ("db", "DB_PATH", "_dashboard_cfg"):
        monkeypatch.setattr(web, key, None)
    opened = Queue()
    ports = []

    def visit(_):
        url = urlsplit(opened.get(timeout=5))
        assert url.hostname == "127.0.0.1" and url.query == query and url.port
        ports.append(url.port)
        client = HTTPConnection(url.hostname, url.port, timeout=5)
        try:
            client.request("GET", "/api/auth/status")
            with client.getresponse() as reply:
                assert reply.status == 200
                reply.read()
        finally:
            client.close()
        return ""

    monkeypatch.setattr("webbrowser.open", lambda url: opened.put(url) or True)
    monkeypatch.setattr("builtins.input", visit)
    main.main(["--mode", mode, "--demo-web", "--port", "0", "--db", str(tmp_path / "db.sqlite")])
    assert len(ports) == 1 and opened.empty()
    with socket.socket() as sock:
        sock.settimeout(0.3)
        assert sock.connect_ex(("127.0.0.1", ports[0])) != 0


@pytest.mark.parametrize("args", [["--mode", "monitor"], ["--mode", "benchmark"],
                                  ["--mode", "roi", "--opencv"]])
def test_only_web_modes_accept_demo_web(args):
    with pytest.raises(SystemExit) as error:
        main.main([*args, "--demo-web"])
    assert error.value.code == 2
