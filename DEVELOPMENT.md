# Windows development and reproduction

## Checking development collection

For the existing Day 1 run, check progress before running any setup commands. Run this read-only query in PowerShell from the repository root with the default data directory. SQLite may need permission to access its shared-memory files.

```powershell
Get-Content F:\infergate-data\development.log -Tail 3
@'
import json, sqlite3
from assets import ROOT, digest
tag = "81dcb7928e622e9a1a7ebe70797729ab834890a17e8653b2d233ae7000f1106a"
config = ROOT / (tag + ".json")
assert digest(config) == tag
assert json.loads(config.read_text())["split"] == digest(ROOT / "split.json")
items = json.loads((ROOT / "split.json").read_text())["dev"]
assert len(set(items)) == len(items) == 4211
path = ROOT / (tag + ".sqlite")
with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
    rows = {k: json.loads(v) for k, v in db.execute("SELECT id,result FROM calls")}
for split in ("train", "validation"):
    ids = [k for k in items if k.startswith(split + "/")]
    pairs = [[rows.get(f"{k}:0:{i}", {}) for i in (0, 1)] for k in ids]
    done = sum(all(r.get("status") == "ok" for r in pair) for pair in pairs)
    missing = sum(r.get("status") == "missing" for pair in pairs for r in pair)
    print(split, done, "complete pairs of", len(ids), "missing calls", missing)
'@ | .venv\Scripts\python -
```

The collector visits validation first, then training. The 200 corrected pilot pairs already count toward training. The log prints every 20 items and includes skipped items. Use the database to verify completion. Expect 4,211 unique complete pairs, or 8,422 primary calls, plus 40 repeat calls. The pilot report alone cannot verify this. An absent row may still be pending. A recorded missing call exhausted its retry and needs separate review.

If incomplete, check for a running collector with `Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object CommandLine -Match 'collect\.py'`. Only if stopped, resume with `.venv\Scripts\python -u collect.py --dev *> F:\infergate-data\resume.log`. Verify the printed configuration matches the tag above. Never merge the original `f6c72872` results into this run. Preserve the database and its WAL files together while active.

## Fresh setup and pilot reproduction

Tested on Windows x64 with Python 3.11.9, uv 0.9.27, curl.exe and NVIDIA driver 581.80. Use PowerShell from the repository root. Choose a private directory outside Git. Keep the loopback ports 18320 and 18321 free. The temporary llama.cpp servers have no authentication. Use a trusted workstation and avoid untrusted web pages while running.

```powershell
$env:INFERGATE_DATA = 'F:\infergate-data'
uv sync --locked --extra collection --extra probe --python (Get-Command python).Source
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check .
.venv\Scripts\python assets.py
.venv\Scripts\python collect.py
.venv\Scripts\python probe.py
.venv\Scripts\python report.py
```

[assets.py](assets.py) checks pinned SHA-256 digests before extracting llama.cpp b13418 and CUDA 12.4 libraries. Both GGUFs include their tokenizer and chat template. The collector checks template equality, records the template and runtime configuration, alternates request order, then repeats the first 20 pairs. Use `collect.py --unconstrained` only to reproduce the original failed format. A separate configuration hash isolates each run. Restart with the same arguments to resume. SQLite stores results by item, repeat and model. A completed malformed output scores zero. A missing response after two attempts remains missing. Logs and manifests live in the external directory. Copy logs before rerunning if needed.

After a documented pass, run `.venv\Scripts\python -u collect.py --dev` to reuse the corrected pilot and collect remaining training and validation outputs. Use the freeze-gated held-out command for test generation. Run one collector at a time. Keep source line endings unchanged for identical renderer hashes.

The system Python CUDA smoke test used existing PyTorch 2.6.0+cu124. Training dependencies are separate from this environment. Ollama CLI 0.32.5 was installed with no server connected. Docker CLI 29.1.5 was present. Neither backend was exercised in this pilot. The CPU timing probe uses ONNX Runtime and a pinned MiniLM tokenizer. It does not measure a trained policy.

## Day 2 reproduction

### Reuse the completed run

The existing files are under `F:\infergate-data`. Run this read-only check before rebuilding anything. It verifies that the cache matches the saved run. The full baseline script also compares each key against the rendered prompt and pinned encoder revision.

```powershell
$root = 'F:\infergate-data'
$run = Get-Content -Raw (Join-Path $root 'day2.json') | ConvertFrom-Json
$cache = Join-Path $root "features-$($run.config).npz"
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $cache).Hash -ne $run.cache) {
    throw 'Feature cache differs from the recorded Day 2 run'
}
$run.correct
```

The NPZ contains 4,211 rows in manifest order. Load `keys`, `vectors`, `lengths` and `times` with NumPy using `allow_pickle=False`. The scalar `mean` and `std` apply to natural log wordpiece counts. Obtain labels from `development.load()`. Never assume the first 3,344 rows are training examples. Rebuilding replaces the timing samples and changes the file digest. Preserve the previous cache and report together if comparing runs.

### Rebuild the development results

Use the corrected completed database and the verified MiniLM files from the probe. Run from the repository root in PowerShell with write access to the external directory.

```powershell
uv sync --locked --all-extras
.venv\Scripts\python development.py
.venv\Scripts\python features.py
.venv\Scripts\python baselines.py
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .
```

The feature build rechecks the database and replaces the local features-81dcb792…npz cache. Skip it to reuse existing embeddings. The baseline run verifies row alignment, normalization, scaling and inference parity, then writes day2.json and day2-timing.npz under INFERGATE_DATA. It fits linear models in memory. The split arrays in day2.json contain total, small correct, large correct, losses, ties and wins in that order. Never substitute the unconstrained database.

## Day 3 training and freeze

```powershell
uv sync --locked --all-extras
.venv\Scripts\python -u train_router.py --verify
```

Use `train_router.py` without arguments to train in a fresh data directory that contains the Day 2 assets. The existing freeze prevents an accidental rerun. The verified bundle lives under `F:\infergate-data\day3`. It includes `policy.json`, `freeze.json`, `validation.json` and the two seed-17 weight files. The validation report contains inner split IDs and all six learning curves. The existing freeze SHA-256 is `f003859acbccddc91422edec2cecf09498c34a3c19c75e9ef6b41ee3989b20ee`. Treat the frozen files as immutable for this evaluation.

`collect.py --held-out` checks the freeze and live runtime identity before loading test keys. Its SQLite filename includes the freeze digest. Use the same command to resume after interruption and keep the database, WAL and freeze together. `held-out.log` tracks progress. The first 20-question repeats are confined to the pilot. The held-out job expects up to 3,537 pairs after the stem audit and reports any invalid rows.

## Day 4 Windows gateway

Run commands from the repository root. Use the pinned runtime, model files and Day 3 artifacts in the external data directory. The launcher uses ports 8000, 18320 and 18321 and shuts down its own processes on exit.

```powershell
uv sync --locked --all-extras
.venv\Scripts\python scripts/run_gateway.py --smoke
```

For an interactive gateway, generate a fresh bearer token in PowerShell and configure its digest before launching. Keep the token available for the calling client.

```powershell
$infergateToken = .venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(32))"
$env:INFERGATE_KEY_SHA256 = $infergateToken | .venv\Scripts\python -c "import hashlib,sys; print(hashlib.sha256(sys.stdin.readline().strip().encode()).hexdigest())"
.venv\Scripts\python scripts/run_gateway.py
```

Public endpoints are GET /health and GET /ready. GET /v1/models and POST /v1/chat/completions require bearer authentication. Manual aliases are `qwen2.5-0.5b-instruct` and `qwen2.5-1.5b-instruct`. Text messages accept system, user and assistant roles. Manual max_tokens defaults to 128.

For `infergate/auto`, send one user message with a question followed by consecutive lettered options, one per line. Example content is `Which is a planet?\nA. Earth\nB. Sun`. Omit generation settings or send temperature 0 and max_tokens 8. The receiver appends the training instruction and constructs the letter grammar. Callers are responsible for limiting automatic requests to English quiz items in the trained domain. The adapter checks formatted prompt and output length using the backend's [template and tokenization endpoints](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).

Both modes accept stream=false. Completions return the actual model, an `x-request-id` and an `x-infergate-routing` header. The initial gateway limits the request body to 64 KiB and has a 30-second deadline. Per-key quotas, generation concurrency, structured logs and alternate-backend retries are scheduled for later checkpoints.

## Day 5 held-out replay

The completed held-out SQLite database stays with `freeze.json` under the external data directory. Reuse the saved database and verified encoder to reproduce the evaluation.

```powershell
uv sync --locked --all-extras
.venv\Scripts\python evaluate_held_out.py
.venv\Scripts\python plot_held_out.py
.venv\Scripts\python scripts/run_gateway.py --held-out-smoke
```

The replay verifies the pinned test files, the model and split digests, and each recorded correctness flag. It writes `held-out-report.json` with aggregate metrics and a private `held-out-parity.json` with fixture IDs and decisions. The plotting command regenerates the tracked accuracy figure. The optional live command sends eight frozen fixtures through the authenticated gateway. It checks served model, request ID, routing reason and letter format. Runtime outputs remain in the external directory.

## Day 6 Ollama and fallback

From the repository root, run the full local smoke and runtime comparison. It starts private servers, imports both pinned GGUFs, exercises the four model aliases, compares 50 training prompts per model and stops the small llama.cpp process to test recovery. It cleans up the servers it owns. Ports 8000, 18320, 18321 and 18434 must be free.

```powershell
.venv\Scripts\python scripts/run_gateway.py --fallback-smoke
```

For interactive use, run `.venv\Scripts\python scripts/run_ollama.py` in a separate PowerShell window. Set `$env:INFERGATE_OLLAMA = '1'` in the gateway window and follow the [gateway launch instructions](#day-4-windows-gateway). The authenticated model list includes `ollama/qwen2.5-0.5b-instruct` and `ollama/qwen2.5-1.5b-instruct`. The verified Ollama version is 0.32.5. Imports stay under `INFERGATE_DATA/ollama-models`. Ollama reserializes the source GGUFs. The launcher checks both the upstream and imported SHA-256 digests. All 291 tensors in the small model and 339 in the large model matched by name, shape, quantization type and bytes. Reverify the imported blobs before changing Ollama versions.

On a manual llama.cpp request send `X-InferGate-Fallback: same-model` to permit one Ollama attempt after a pre-send connection failure. Successful recovery returns the Ollama model alias plus `x-infergate-backend: ollama` and `x-infergate-fallback: same_model_pre_send`. The 30-second request deadline covers both paths. Native Ollama chat uses the imported ChatML template and a 2,048-token context. Its UTF-8 byte bound is conservative and can reject prompts that fit the same model in llama.cpp. Automatic quiz requests require the llama.cpp letter grammar. See [Ollama chat API](https://docs.ollama.com/api/chat) and [Modelfile reference](https://docs.ollama.com/modelfile).

## Day 7 gateway checks and benchmarks

Gateway settings are positive integers. The defaults are `INFERGATE_REQUESTS_PER_MINUTE=30`, `INFERGATE_INFLIGHT=2` and `INFERGATE_BODY_LIMIT=65536`. The single supported bearer key shares its rolling quota across model discovery and chat. An authenticated invalid request still consumes quota. HTTP 429 includes Retry-After. Logs are JSON lines on stderr. The launcher disables Uvicorn access logs.

Set `INFERGATE_API_KEY` to the raw token for [curl](examples/chat.ps1) or the [OpenAI Python client](examples/chat.py). The gateway process still uses the digest. The following commands run quality checks, client smoke tests and benchmark trials.

```powershell
uv sync --locked --all-extras
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts/run_gateway.py --smoke
.venv\Scripts\python benchmark_gateway.py
.venv\Scripts\python scripts/run_gateway.py --benchmark trial
```

For formal timing, run `scripts/run_gateway.py --benchmark full`, then run `benchmark_gateway.py --full` on an otherwise idle machine. Both scripts use a dedicated quota profile, and synthetic load additionally uses 16 slots. The synthetic report uses a mock upstream and in-process ASGI. The live report samples 200 held-out items with seed 17 and interleaves direct, manual and automatic calls across three repeats before a separate Ollama pass. JSON reports are written under the ignored `artifacts` folder. Use the two reports for their respective workload types.

## Study-app integration rehearsal

1. Start the manual gateway using the interactive [Windows or CPU Compose quick start](README.md). The `--smoke` shortcut shuts down its services on completion. Run the fixture once both backends have finished loading. Gateway readiness alone only requires one eligible backend. If a Windows completion returns HTTP 504 during concurrent local inference or builds, let those workloads finish before retrying the fixture.
2. Set `INFERGATE_API_KEY` to the raw bearer token in the client shell. The gateway uses the SHA-256 digest in `INFERGATE_KEY_SHA256`. Set the OpenAI base URL to the local origin plus `/v1`. If you changed the Compose host port, also change the fixture's base URL.
3. From the checkout run the following. The example prints status and model metadata. Prompts, responses and credentials are omitted from its output.

~~~powershell
.venv\Scripts\python examples/study_app.py --base-url http://127.0.0.1:8000/v1
~~~

On Linux use `.venv/bin/python`. To exercise an outage with your dedicated manual-only test Compose project running, run `docker compose stop llama-small` with the same project name and environment used at startup. Rerun the example with `--expect-small-unavailable`. It requires HTTP 503 for the small alias and then explicitly selects the large alias. Restore the backend with `docker compose start llama-small` or tear down the test project with `docker compose down`.

The fixture works against the published v0.1.0 API. To repeat the baseline rehearsal, start the gateway from a fresh checkout at tag `v0.1.0` and invoke the new example by its path in this checkout. [Frontend brief](FRONTEND_BRIEF.md)

CI defines a gateway-runtime audit and a broader audit of all extras. The runtime audit passed. Day 7's broader audit flagged the optional Pillow dependency. The Day 9 plotting change removed Pillow from the lockfile. See the Day 9 audit results below for Torch coverage.

## Day 8 CPU Compose on Linux amd64

Use Docker Engine with Compose and the pinned local model files. On Windows these commands target Docker Desktop's Linux engine. Run from the repository root.

```powershell
.venv\Scripts\python review_benchmarks.py
.venv\Scripts\python stage_serving.py artifacts/serving
.venv\Scripts\python scripts/verify_compose.py artifacts/serving F:/infergate-data
```

The smoke command builds two non-root images and starts a dedicated Compose project on local port 18080. It waits for both CPU models and removes its temporary stack on exit. The source data directory is used for the two model-file mounts. The gateway receives only the staged serving artifacts and loads them read-only.

For interactive use set `INFERGATE_ARTIFACTS_DIR` to the absolute staging path and `INFERGATE_MODELS_DIR` to the directory containing the original `0.5.gguf` and `1.5.gguf`. Set `INFERGATE_KEY_SHA256` using the token instructions above. Then run `docker compose build gateway llama-small` and `docker compose up -d --no-build`. The gateway publishes port 8000 on 127.0.0.1 by default. `docker compose down` stops the stack. Use `/health` for process liveness and `/ready` for the verified router and at least one eligible inference backend. The CPU services check the model SHA-256 at each start.

The gateway image installs the locked inference dependencies. Training and plotting extras stay outside the image. The CPU runtime uses the checksummed [llama.cpp b13418 Linux release](https://github.com/ggml-org/llama.cpp/releases/tag/b13418). The model services have no published ports and share an internal network with the gateway.

For a gateway container with Windows-native inference, keep both pinned llama.cpp processes on host loopback using ports 18320 and 18321, the canonical aliases and 2,048-token contexts. Pass `INFERGATE_LLAMA_SMALL_HOST=host.docker.internal` and `INFERGATE_LLAMA_LARGE_HOST=host.docker.internal` to the gateway container, publish only the gateway on host loopback, and mount the staged artifacts at `/data` read-only. A Docker Desktop probe reached the native small model using this hostname while the native server was bound to 127.0.0.1. See [Docker Desktop networking](https://docs.docker.com/desktop/features/networking/networking-how-tos/).

## Day 9 fresh checkout and release checks

Use the [quick start](README.md) for a manual-only installation with no ARC or frozen bundle dependency. If you have the frozen private bundle, omit `--manual-only` on the Windows launcher or leave `INFERGATE_MANUAL_ONLY` at its default `0` for Compose. If staging for a frozen run, use a dedicated directory. The staging command rejects extra files in its destination. The manual-only gateway advertises both manual aliases, becomes ready when an eligible llama.cpp backend is live, and returns 503 to automatic quiz calls.

The rehearsal used separate local clones and clean virtual environments. The original checkout at `e60e829` passed with preverified private assets. The updated rehearsal reused cached GGUFs and ZIP archives when verifying and installing the pinned runtime into an isolated directory. Model acquisition commands remain documented for developers without a cache. Windows checkouts preserve LF for `arc.py` because the frozen configuration verifies its exact bytes.

The optional chart now uses Vega-Lite for SVG rendering. `pip-audit` reported no known vulnerabilities for the packages it covered after the dependency change. Its PyPI lookup skipped the CPU-specific Torch wheel. A separate upstream-version lookup found no known vulnerabilities for Torch 2.16.0. Treat that lookup as upstream coverage only.

A Docker Desktop snapshot error interrupted repeated builds during the rehearsal. Rebuild the CPU image with `docker build --no-cache -f Dockerfile.llama-cpu -t infergate-llama-cpu:b13418 .` when the cache fails. After a verified build, pass `--reuse-images` to the Compose smoke for a second configuration without exporting the cached layers again. Git source archives omit the private planning files through `.gitattributes`. Use an approved source export for external review and keep deployment assets, keys, datasets, responses and request logs private.

## Day 10 final checks

The tested baseline is commit `0d89fa19a41b18ec4fd34a15c9496312c2aedab0`. A separate checkout contains the locally tested Day 10 changes. See the [release notes](RELEASE_NOTES.md) for gate outcomes. The final timeout fix increases Ollama's generation read allowance to 25 seconds inside the shared 30-second request deadline. Ambiguous read failures remain ineligible for fallback.

The final check sequence uses a locked clean install, Ruff, pytest, `train_router.py --verify`, the Windows client smoke, the Ollama fallback smoke and both CPU Compose modes. Keep the original evaluation artifacts intact. The final fallback rehearsal used an isolated copy of the runtime data and generated a separate aggregate recovery report.

## Regenerate the routing policy

Run from a Windows checkout with Python 3.11, uv and a compatible NVIDIA driver for the pinned llama.cpp CUDA runtime. Use a dedicated empty data directory with space for the pinned weights, datasets and runtime. Start with the frozen renderer from the release and keep the inference ports free. These commands use the project's pinned data and model revisions. Full paired collection and training take longer than the manual-chat quick start.

```powershell
$env:INFERGATE_DATA = Join-Path $PWD 'artifacts/regeneration'
uv sync --locked --all-extras --python 3.11
.venv\Scripts\python assets.py
.venv\Scripts\python probe.py
.venv\Scripts\python -u collect.py
.venv\Scripts\python -u collect.py --dev
.venv\Scripts\python features.py
.venv\Scripts\python baselines.py
.venv\Scripts\python -u train_router.py
.venv\Scripts\python -u train_router.py --verify
```

The corrected collector should report configuration `81dcb7928e622e9a1a7ebe70797729ab834890a17e8653b2d233ae7000f1106a`. Restart paired collection with the same mode to resume interrupted work. The training step writes the classifier, neural checkpoints and freeze under `INFERGATE_DATA/day3`. Keep those files local. Runtime measurements are machine-dependent and can change the regenerated freeze digest.

For held-out reproduction, run `collect.py --held-out`, `evaluate_held_out.py` and `plot_held_out.py` after training and verification. For gateway verification run `scripts/run_gateway.py --smoke` with the same data directory. The public release includes the aggregate reports alongside the benchmark write-up.
