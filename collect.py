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


def run(dev=False):
    verify()
    pilot, all_items = prepare()
    args = ["-c", "2048", "-np", "1", "-ngl", "99", "--host", "127.0.0.1"]
    with ExitStack() as stack:
        processes = []
        templates = []
        for i, size in enumerate(["0.5", "1.5"]):
            log = stack.enter_context((ROOT / f"{size}.log").open("wb"))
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
                    raise RuntimeError(f"check {size}.log")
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
        (ROOT / f"{tag}.json").write_text(config)
        db = sqlite3.connect(ROOT / f"{tag}.sqlite")
        stack.callback(db.close)
        db.execute("pragma journal_mode=wal")
        db.execute("pragma synchronous=normal")
        db.execute("create table if not exists calls(id text primary key,result text)")
        jobs = [(x, 0) for x in (all_items if dev else pilot)]
        if not dev:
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


if __name__ == "__main__":
    run(sys.argv[1:] == ["--dev"])
