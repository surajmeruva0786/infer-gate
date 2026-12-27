"""Start the verified Windows backends and a loopback gateway from the checkout."""

import argparse
import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx

from assets import ROOT, digest
from policy import FREEZE, load_frozen
from src.infergate.llama import PAIR

BASE = "http://127.0.0.1:8000"
WINDOWS_SERVER_SHA256 = (
    "37252e6bf11a1d1f349ee7f89ad1fdd91f62d3c9cad9af09874403b96470d631"
)
WINDOWS_SERVER_ARGS = ["-c", "2048", "-np", "1", "-ngl", "99", "--host", "127.0.0.1"]


def wait_for(url, process):
    for _ in range(240):
        if process.poll() is not None:
            raise RuntimeError(f"Process exited before {url} became ready")
        try:
            if httpx.get(url, timeout=1, trust_env=False).is_success:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise TimeoutError(f"Timed out waiting for {url}")


def stop(process):
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)


def smoke(key, manual_only=False):
    from openai import OpenAI

    auth = {"Authorization": f"Bearer {key}"}
    assert httpx.get(BASE + "/ready", trust_env=False).status_code == 200
    assert httpx.get(BASE + "/v1/models", trust_env=False).status_code == 401
    if manual_only:
        rejected = httpx.post(
            BASE + "/v1/chat/completions",
            headers=auth,
            json={
                "model": "infergate/auto",
                "messages": [
                    {"role": "user", "content": "Which is a planet?\nA. Earth\nB. Sun"}
                ],
            },
            trust_env=False,
        )
        assert rejected.status_code == 503
        verify_examples(key, count=2)
        print(
            "Manual-only Windows gateway passed readiness, authentication and both clients",
            flush=True,
        )
        return
    use_large = OpenAI(base_url=BASE + "/v1", api_key=key, max_retries=0)
    manual = use_large.chat.completions.create(
        model=PAIR[0].alias,
        messages=[{"role": "user", "content": "Say hello."}],
        max_tokens=16,
    )
    assert manual.model == PAIR[0].alias and manual.choices[0].message.content
    quiz = use_large.chat.completions.with_raw_response.create(
        model="infergate/auto",
        messages=[{"role": "user", "content": "Which is a planet?\nA. Earth\nB. Sun"}],
    )
    result = quiz.parse()
    assert quiz.headers["x-infergate-routing"] == "frozen_policy"
    assert quiz.headers["x-request-id"] and result.choices[0].message.content in (
        "A",
        "B",
    )
    from policy import Router
    from src.infergate.gateway import quiz as render_quiz

    prompt, _ = render_quiz("Which is a planet?\nA. Earth\nB. Sun")
    router = Router(load_frozen()[0])
    assert result.model == PAIR[int(router.route(prompt))].alias
    print("Live manual", manual.model, manual.usage.total_tokens)
    print(
        "Live automatic",
        result.model,
        result.choices[0].message.content,
        result.usage.total_tokens,
    )
    print(
        "OpenAI client and offline/online route parity passed",
        flush=True,
    )
    verify_examples(key, count=3)


def verify_examples(key, count):
    process = subprocess.run(
        ["curl.exe", "--config", "-", "-fsS", BASE + "/v1/models"],
        input=f'header = "Authorization: Bearer {key}"\n',
        capture_output=True,
        check=True,
        text=True,
    )
    assert len(json.loads(process.stdout)["data"]) == count
    example_env = {**os.environ, "INFERGATE_API_KEY": key}
    for command in (
        [sys.executable, "examples/chat.py"],
        ["powershell.exe", "-NoProfile", "-File", "examples/chat.ps1"],
    ):
        run = subprocess.run(command, env=example_env, capture_output=True, check=False)
        if run.returncode:
            raise RuntimeError("Gateway client example failed")
    print("Both repository client examples passed", flush=True)


def held_out_smoke(key):
    from openai import OpenAI

    from collect import held_out_items
    from evaluate_held_out import FIXTURE

    fixture = json.loads(FIXTURE.read_text())
    if fixture["freeze"] != digest(FREEZE):
        raise ValueError("Smoke fixture belongs to a different freeze")
    expected = {item["id"]: item["large"] for item in fixture["items"]}
    client = OpenAI(base_url=BASE + "/v1", api_key=key, max_retries=0)
    choices = []
    for item_id, prompt, letters, _ in held_out_items():
        if item_id not in expected:
            continue
        content = prompt.rsplit("\n", 1)[0]
        raw = client.chat.completions.with_raw_response.create(
            model="infergate/auto",
            messages=[{"role": "user", "content": content}],
        )
        result = raw.parse()
        assert raw.headers["x-infergate-routing"] == "frozen_policy"
        assert raw.headers["x-request-id"]
        assert result.model == PAIR[int(expected[item_id])].alias
        assert result.choices[0].message.content in letters
        choices.append(result.model)
    assert len(choices) == len(expected)
    print(
        f"Held-out gateway decisions matched offline replay for {len(choices)} requests: {dict(Counter(choices))}"
    )


def run(
    smoke_test,
    held_out_test=False,
    fallback_test=False,
    benchmark=None,
    manual_only=False,
):
    if manual_only:
        args, server_hash = WINDOWS_SERVER_ARGS, WINDOWS_SERVER_SHA256
    else:
        _, freeze = load_frozen()
        config_path = ROOT / (freeze["collection"] + ".json")
        if digest(config_path) != freeze["collection"]:
            raise ValueError("Pinned runtime configuration verification failed")
        config = json.loads(config_path.read_text())
        args, server_hash = config["args"], config["binary"]
    executable = ROOT / "b13418" / "llama-server.exe"
    if digest(executable) != server_hash:
        raise ValueError("Pinned runtime verification failed")
    env = os.environ.copy()
    env["INFERGATE_MANUAL_ONLY"] = "1" if manual_only else "0"
    test_key = (
        secrets.token_urlsafe(32)
        if smoke_test or held_out_test or fallback_test or benchmark
        else None
    )
    if test_key:
        env["INFERGATE_KEY_SHA256"] = hashlib.sha256(test_key.encode()).hexdigest()
    if benchmark:
        env["INFERGATE_REQUESTS_PER_MINUTE"] = "1000000"
    if not env.get("INFERGATE_KEY_SHA256"):
        raise RuntimeError("Set INFERGATE_KEY_SHA256 before starting the launcher")
    with ExitStack() as stack:
        started = time.perf_counter()
        if fallback_test or benchmark:
            from scripts.run_ollama import ollama_server

            stack.enter_context(ollama_server())
            env["INFERGATE_OLLAMA"] = "1"
        processes = []
        logs = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        for deployment in PAIR:
            model_path = ROOT / deployment.file
            if digest(model_path) != deployment.sha256:
                raise ValueError("Pinned model verification failed")
            log = stack.enter_context((logs / (deployment.alias + ".log")).open("w+b"))
            process = subprocess.Popen(
                [
                    executable,
                    *args,
                    "--port",
                    str(deployment.port),
                    "-m",
                    model_path,
                    "--alias",
                    deployment.alias,
                ],
                stdout=log,
                stderr=log,
            )
            stack.callback(stop, process)
            processes.append(process)
            try:
                wait_for(deployment.url + "/health", process)
            except (TimeoutError, RuntimeError):
                log.seek(0)
                print(log.read().decode(errors="replace")[-3000:], file=sys.stderr)
                raise
        gateway = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "src.infergate.gateway:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
                "--no-access-log",
            ],
            env=env,
        )
        stack.callback(stop, gateway)
        wait_for(BASE + "/health", gateway)
        if benchmark:
            from scripts.benchmark_live import run as benchmark_live

            benchmark_live(
                test_key, benchmark == "trial", (time.perf_counter() - started) * 1000
            )
        elif fallback_test:
            from scripts.verify_fallback import verify

            verify(test_key, processes)
        elif held_out_test:
            held_out_smoke(test_key)
        elif smoke_test:
            smoke(test_key, manual_only)
        else:
            gateway.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--smoke", action="store_true")
    modes.add_argument("--held-out-smoke", action="store_true")
    modes.add_argument("--fallback-smoke", action="store_true")
    modes.add_argument("--benchmark", choices=("trial", "full"))
    parser.add_argument("--manual-only", action="store_true")
    args = parser.parse_args()
    if args.manual_only and (
        args.held_out_smoke or args.fallback_smoke or args.benchmark
    ):
        parser.error("--manual-only only supports normal start or --smoke")
    run(
        args.smoke,
        args.held_out_smoke,
        args.fallback_smoke,
        args.benchmark,
        args.manual_only,
    )
