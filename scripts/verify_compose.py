"""Build and verify a dedicated local CPU Compose project, then remove its containers."""

import argparse
import hashlib
import os
import secrets
import subprocess
import time
from contextlib import suppress
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:18080"
SMALL = "qwen2.5-0.5b-instruct"
LARGE = "qwen2.5-1.5b-instruct"


def verify(artifacts, models, manual_only=False, reuse_images=False):
    token = secrets.token_urlsafe(32)
    env = {
        **os.environ,
        "INFERGATE_KEY_SHA256": hashlib.sha256(token.encode()).hexdigest(),
        "INFERGATE_ARTIFACTS_DIR": str(artifacts.resolve(strict=True)),
        "INFERGATE_MODELS_DIR": str(models.resolve(strict=True)),
        "INFERGATE_PORT": "18080",
        "INFERGATE_MANUAL_ONLY": "1" if manual_only else "0",
    }
    command = [
        "docker",
        "compose",
        "--project-name",
        f"infergate-smoke-{secrets.token_hex(4)}",
    ]

    def compose(*args):
        subprocess.run([*command, *args], env=env, check=True)

    compose("config", "--quiet")
    if not reuse_images:
        compose("build", "gateway", "llama-small")
    try:
        compose("up", "-d", "--no-build")
        compose(
            "exec",
            "-T",
            "gateway",
            "/app/.venv/bin/python",
            "-c",
            "import time,httpx\n"
            "urls=['http://llama-small:18320/health','http://llama-large:18321/health']\n"
            "with httpx.Client(timeout=2, trust_env=False) as client:\n"
            " for _ in range(90):\n"
            "  try:\n"
            "   if all(client.get(url).is_success for url in urls): break\n"
            "  except httpx.HTTPError: pass\n"
            "  time.sleep(1)\n"
            " else: raise TimeoutError('Both CPU models must finish loading')\n",
        )
        headers = {"Authorization": f"Bearer {token}"}
        with httpx.Client(base_url=BASE, timeout=35, trust_env=False) as client:
            for _ in range(90):
                with suppress(httpx.HTTPError):
                    if client.get("/ready", timeout=2).status_code == 200:
                        break
                time.sleep(1)
            else:
                raise TimeoutError("Compose gateway never became ready")

            def complete(model, content):
                return client.post(
                    "/v1/chat/completions",
                    headers=headers,
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": content}],
                        **({"max_tokens": 12} if model != "infergate/auto" else {}),
                    },
                )

            assert client.get("/health").status_code == 200
            assert client.get("/v1/models").status_code == 401
            ids = {
                row["id"]
                for row in client.get("/v1/models", headers=headers)
                .raise_for_status()
                .json()["data"]
            }
            assert ids == (
                {SMALL, LARGE} if manual_only else {SMALL, LARGE, "infergate/auto"}
            )
            for alias in (SMALL, LARGE):
                answer = complete(alias, "Say hello.")
                assert answer.raise_for_status().json()["model"] == alias
                assert answer.headers["x-infergate-backend"] == "llama.cpp"
            quiz = "Which is a planet?\nA. Earth\nB. Sun"
            automatic = complete("infergate/auto", quiz)
            if manual_only:
                assert automatic.status_code == 503
            else:
                assert automatic.raise_for_status().json()["choices"][0]["message"][
                    "content"
                ] in ("A", "B")
                assert automatic.headers["x-infergate-routing"] == "frozen_policy"
            compose("stop", "llama-small")
            assert complete(SMALL, "Say hello.").status_code == 503
            if manual_only:
                assert (
                    complete(LARGE, "Say hello.").raise_for_status().json()["model"]
                    == LARGE
                )
            else:
                forced = complete("infergate/auto", quiz)
                assert forced.raise_for_status().json()["model"] == LARGE
                assert forced.headers["x-infergate-routing"] == "only_eligible_model"
        compose(
            "exec",
            "-T",
            "gateway",
            "/app/.venv/bin/python",
            "-c",
            "import os; assert os.getuid()==10001; assert os.statvfs('/data').f_flag & os.ST_RDONLY",
        )
        mode = "manual-only" if manual_only else "frozen policy"
        print(
            f"CPU Compose ({mode}) passed auth, both aliases, routing, outage and non-root read-only checks",
            flush=True,
        )
    except Exception:
        compose("logs", "--tail", "25")
        raise
    finally:
        compose("down")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("--manual-only", action="store_true")
    parser.add_argument(
        "--reuse-images", action="store_true", help="Use the already-built local images"
    )
    args = parser.parse_args()
    verify(args.artifacts, args.models, args.manual_only, args.reuse_images)
