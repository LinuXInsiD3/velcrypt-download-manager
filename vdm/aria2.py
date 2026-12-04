"""Small JSON-RPC client and managed aria2 daemon for VDM Alpha."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Any


class Aria2Error(RuntimeError):
    pass


class Aria2Client:
    def __init__(self, port: int = 6800, secret: str = "") -> None:
        self.url = f"http://127.0.0.1:{port}/jsonrpc"
        self.secret = secret
        self._request_id = 0

    def call(self, method: str, params: list[Any] | None = None) -> Any:
        self._request_id += 1
        rpc_params = list(params or [])
        if self.secret:
            rpc_params.insert(0, f"token:{self.secret}")
        payload = {
            "jsonrpc": "2.0",
            "id": str(self._request_id),
            "method": method,
            "params": rpc_params,
        }
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=2.5) as response:
                result = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            raise Aria2Error(f"aria2 RPC tidak dapat dihubungi: {exc}") from exc
        if "error" in result:
            error = result["error"]
            raise Aria2Error(error.get("message", "Kesalahan aria2"))
        return result.get("result")


class Aria2Daemon:
    def __init__(self, download_dir: Path, port: int = 6800) -> None:
        self.download_dir = download_dir.expanduser()
        self.port = port
        self.process: subprocess.Popen | None = None
        config_dir = Path.home() / ".config" / "velcrypt-download-manager"
        config_dir.mkdir(parents=True, exist_ok=True)
        self.session_file = config_dir / "aria2.session"
        self.log_file = config_dir / "aria2.log"

    def start(self) -> None:
        if shutil.which("aria2c") is None:
            raise Aria2Error("aria2c belum terpasang. Jalankan: sudo apt install aria2")
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.session_file.touch(exist_ok=True)
        command = [
            "aria2c",
            "--enable-rpc=true",
            "--rpc-listen-all=false",
            "--rpc-listen-port", str(self.port),
            "--rpc-allow-origin-all=false",
            "--continue=true",
            "--file-allocation=none",
            "--max-concurrent-downloads=3",
            "--max-connection-per-server=8",
            "--split=8",
            "--min-split-size=1M",
            "--check-certificate=true",
            "--save-session", str(self.session_file),
            "--save-session-interval=30",
            "--input-file", str(self.session_file),
            "--dir", str(self.download_dir),
            "--console-log-level=warn",
            "--summary-interval=0",
        ]
        log = self.log_file.open("a", encoding="utf-8")
        self.process = subprocess.Popen(
            command, stdout=log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, start_new_session=True,
        )
        client = Aria2Client(self.port)
        for _ in range(40):
            if self.process.poll() is not None:
                raise Aria2Error(f"aria2 berhenti. Periksa log: {self.log_file}")
            try:
                client.call("aria2.getVersion")
                return
            except Aria2Error:
                time.sleep(0.15)
        self.stop()
        raise Aria2Error("Waktu tunggu aria2 habis saat memulai daemon.")

    def stop(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None
