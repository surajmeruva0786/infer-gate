"""Run a private loopback Ollama server with the verified local GGUF imports."""

import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from assets import ROOT, digest
from scripts.run_gateway import stop, wait_for
from src.infergate.ollama import IMPORTED_SHA256, OLLAMA_PAIR, TEMPLATE, tag


def stop_ollama(process):
    try:
        children = psutil.Process(process.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        children = []
    try:
        stop(process)
    finally:
        for child in children:
            try:
                child.terminate()
            except psutil.NoSuchProcess:
                continue
        _, alive = psutil.wait_procs(children, timeout=5)
        for child in alive:
            try:
                if child.status() != psutil.STATUS_ZOMBIE:
                    child.kill()
            except psutil.NoSuchProcess:
                continue
        _, alive = psutil.wait_procs(alive, timeout=5)
        for child in alive:
            try:
                if child.status() != psutil.STATUS_ZOMBIE:
                    raise RuntimeError("Ollama worker did not stop")
            except psutil.NoSuchProcess:
                continue


@contextmanager
def ollama_server():
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        env = {
            **os.environ,
            "OLLAMA_HOST": "127.0.0.1:18434",
            "OLLAMA_MODELS": str(ROOT / "ollama-models"),
            "OLLAMA_NO_CLOUD": "1",
            "OLLAMA_MAX_LOADED_MODELS": "1",
        }
        with (directory / "ollama.log").open("w+b") as log:
            process = subprocess.Popen(
                ["ollama", "serve"], env=env, stdout=log, stderr=log
            )
            try:
                wait_for(OLLAMA_PAIR[0].url + "/api/version", process)
                for deployment in OLLAMA_PAIR:
                    model = ROOT / deployment.file
                    if digest(model) != deployment.sha256:
                        raise ValueError("Pinned GGUF digest mismatch")
                    modelfile = directory / "Modelfile"
                    modelfile.write_text(
                        f'FROM "{model}"\nTEMPLATE """{TEMPLATE}"""\n',
                        encoding="utf-8",
                        newline="\n",
                    )
                    imported = subprocess.run(
                        ["ollama", "create", tag(deployment), "-f", modelfile],
                        env=env,
                        capture_output=True,
                        check=False,
                    )
                    if imported.returncode:
                        print(
                            imported.stderr.decode(errors="replace")[-3500:],
                            file=sys.stderr,
                        )
                        imported.check_returncode()
                    blob = (
                        ROOT
                        / "ollama-models"
                        / "blobs"
                        / ("sha256-" + IMPORTED_SHA256[deployment.file])
                    )
                    if (
                        not blob.is_file()
                        or digest(blob) != IMPORTED_SHA256[deployment.file]
                    ):
                        raise ValueError(
                            "Ollama import differs from the verified runtime blob"
                        )
                yield
            except (RuntimeError, TimeoutError, subprocess.CalledProcessError):
                log.seek(0)
                print(log.read().decode(errors="replace")[-3500:], file=sys.stderr)
                raise
            finally:
                stop_ollama(process)


if __name__ == "__main__":
    try:
        with ollama_server():
            print("Ollama ready on port 18434. Press Ctrl+C to stop.", flush=True)
            import threading

            threading.Event().wait()
    except KeyboardInterrupt:
        pass
