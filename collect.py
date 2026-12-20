import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from contextlib import ExitStack
from functools import partial
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

import psutil

from arc import parse, prepare
from assets import FILES, ROOT, digest, verify

settings = {"temperature": 0, "max_tokens": 8, "seed": 17, "stream": False}
grammar = "root ::= [{letters}]" if "--unconstrained" not in sys.argv else None
server = ROOT / "b13418" / "llama-server.exe"


def request(i, path, payload=None):
    data = json.dumps(payload).encode() if payload else None
    req = Request(
        f"http://127.0.0.1:{18320 + i}/{path}",
        data,
        {"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=30) as resp:
        return json.load(resp)


def generate(i, prompt, letters, answer):
    start = time.perf_counter()
    for attempt in (1, 2):
        try:
            response = request(
                i,
                "v1/chat/completions",
                {
                    "messages": [{"role": "user", "content": prompt}],
                    **settings,
                    **({"grammar": grammar.format(letters=letters)} if grammar else {}),
                },
            )
            text = response["choices"][0]["message"]["content"]
            letter = parse(text, letters)
            return {
                "status": "ok",
                "attempt": attempt,
                "seconds": time.perf_counter() - start,
                "usage": response["usage"],
                "letter": letter,
                "correct": letter == answer,
                "output_hash": hashlib.sha256(text.encode()).hexdigest(),
            }
        except (OSError, HTTPException):
            if attempt == 2:
                return {
                    "status": "missing",
                    "attempt": attempt,
                    "seconds": time.perf_counter() - start,
                }


def record(db, key, call):
    if db.execute("select 1 from calls where id=?", (key,)).fetchone():
        return
    result = call()
    with db:
        db.execute("insert into calls values (?,?)", (key, json.dumps(result)))


def run(dev=False, held_out=False):
    if held_out:
        from development import TAG
        from policy import FREEZE, load_frozen

        _, frozen = load_frozen()
        if frozen["collection"] != TAG or not grammar:
            raise ValueError(
                "Held-out collection requires the corrected frozen configuration"
            )
    verify()
    pilot, all_items = prepare()
    args = ["-c", "2048", "-np", "1", "-ngl", "99", "--host", "127.0.0.1"]
    with ExitStack() as stack:
        processes = []
        templates = []
        for i, size in enumerate(["0.5", "1.5"]):
            log_path = target_log(size, held_out)
            log = stack.enter_context(log_path.open("wb"))
            p = subprocess.Popen(
                [
                    server,
                    *args,
                    "--port",
                    str(18320 + i),
                    "-m",
                    ROOT / (size + ".gguf"),
                ],
                stdout=log,
                stderr=log,
            )
            stack.callback(p.wait)
            stack.callback(p.terminate)
            processes.append(psutil.Process(p.pid))
            for _ in range(180):
                if p.poll() != None:
                    raise RuntimeError(f"Check {log_path}")
                try:
                    request(i, "health")
                    break
                except OSError:
                    time.sleep(0.5)
            else:
                raise TimeoutError()
            template = request(i, "props")["chat_template"]
            if not template or (templates and templates[0] != template):
                raise ValueError("template")
            templates.append(template)
            warm = generate(
                i,
                "Which is a planet?\nA. Earth\nB. Sun\nAnswer with only the letter of the correct choice.",
                "AB",
                "A",
            )
            if warm["status"] != "ok":
                raise RuntimeError(f"Warm-up failed for {size}")
            print("warm", i, warm, flush=True)
        config = json.dumps(
            {
                "files": FILES,
                "args": args,
                "settings": settings,
                **({"grammar": grammar} if grammar else {}),
                "template": templates[0],
                "binary": digest(server),
                "split": digest(ROOT / "split.json"),
                "renderer": digest(Path(__file__).with_name("arc.py")),
            },
            sort_keys=True,
        )
        tag = hashlib.sha256(config.encode()).hexdigest()
        print(tag, flush=True)
        if held_out:
            if tag != frozen["collection"]:
                raise ValueError("Live runtime differs from the frozen configuration")
            target = FREEZE.parent / f"held-out-{digest(FREEZE)}.sqlite"
        else:
            (ROOT / f"{tag}.json").write_text(config)
            target = ROOT / f"{tag}.sqlite"
        db = sqlite3.connect(target)
        stack.callback(db.close)
        db.execute("pragma journal_mode=wal")
        db.execute("pragma synchronous=normal")
        db.execute("create table if not exists calls(id text primary key,result text)")
        jobs = [(x, 0) for x in (all_items if dev else pilot)]
        if held_out:
            jobs = [(item, 0) for item in held_out_items()]
        elif not dev:
            jobs.extend((x, 1) for x in pilot[:20])
        for n, ((key, prompt, letters, answer), repeat) in enumerate(jobs):
            for i in [n % 2, 1 - n % 2]:
                record(
                    db,
                    f"{key}:{repeat}:{i}",
                    partial(generate, i, prompt, letters, answer),
                )
            if (n + 1) % 20 == 0:
                print(
                    n + 1,
                    [p.memory_info().peak_wset // 1048576 for p in processes],
                    flush=True,
                )


def target_log(size, held_out):
    return ROOT / (f"held-out-{size}.log" if held_out else f"{size}.log")


def held_out_items():
    import pyarrow.parquet as pq

    from arc import render

    manifest = json.loads((ROOT / "split.json").read_text())
    excluded = {key for key, _, _ in manifest["removed"]}
    for subset in ("Easy", "Challenge"):
        path = ROOT / f"{subset}-test.parquet"
        for row in pq.read_table(path).to_pylist():
            key = f"test/{subset}/{row['id']}"
            if key not in excluded:
                try:
                    item = render(row)
                except ValueError:
                    print(f"Excluded invalid held-out item {key}", flush=True)
                    continue
                yield key, *item


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dev", action="store_true")
    mode.add_argument("--held-out", action="store_true")
    mode.add_argument("--unconstrained", action="store_true")
    inputs = parser.parse_args()
    run(inputs.dev, inputs.held_out)
