import subprocess
import sys
import time

import pytest

psutil = pytest.importorskip("psutil")
pytest.importorskip("httpx")
pytest.importorskip("onnxruntime")

from scripts.run_ollama import stop_ollama


def test_launcher_stops_owned_worker():
    parent = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "import subprocess,sys,time; "
                "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)']); "
                "print(p.pid,flush=True); time.sleep(30)"
            ),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        pid = int(parent.stdout.readline())
        worker = psutil.Process(pid)
        stop_ollama(parent)
        # On POSIX the killed orphan can briefly remain as a zombie.
        deadline = time.monotonic() + 2
        while worker.is_running() and time.monotonic() < deadline:
            try:
                if worker.status() == psutil.STATUS_ZOMBIE:
                    break
            except psutil.NoSuchProcess:
                break
            time.sleep(0.01)
        else:
            assert not worker.is_running()
    finally:
        if parent.poll() is None:
            stop_ollama(parent)
        parent.stdout.close()
