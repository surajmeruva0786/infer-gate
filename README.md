# InferGate

InferGate is a local OpenAI-compatible gateway for two pinned Qwen2.5 models. Choose a model explicitly for ordinary chat. An experimental ARC quiz route is available when you provide the verified frozen MiniLM policy bundle.

## Windows quick start

Install Python 3.11, uv and Git. From the checkout, choose a directory with room for both model files and the Windows runtime. This path fetches the pinned CUDA build and requires a compatible NVIDIA driver. The Linux amd64 CPU setup is below.

~~~powershell
$env:INFERGATE_DATA = 'F:/infergate-data'
uv sync --locked --extra gateway --extra probe --extra collection --python 3.11
.venv\Scripts\python assets.py --runtime-only
.venv\Scripts\python scripts/run_gateway.py --manual-only --smoke
~~~

The smoke command starts and stops its own services and verifies readiness, authentication, curl and the OpenAI Python client. For an interactive session, generate your own token and set its digest as described in the development guide. Set INFERGATE_API_KEY to the raw token in the client shell. Run scripts/run_gateway.py with --manual-only in one shell and examples/chat.py or examples/chat.ps1 in another. [Windows launch and bearer setup](DEVELOPMENT.md#day-4-windows-gateway)

## CPU Compose

The CPU inference images target Linux amd64, including Docker Desktop's Linux engine on Windows. Prepare the original pinned 0.5.gguf and 1.5.gguf files. The Windows download command above prepares them. On Linux, download the two pinned model files directly and use the filenames and SHA-256 values recorded in assets.py. Create an empty directory under artifacts for a manual-only run. Then run the Compose verification command with that directory and the directory containing the two GGUFs.

~~~powershell
uv sync --locked --extra gateway --extra probe --extra collection --python 3.11
New-Item -ItemType Directory -Force artifacts/manual
.venv\Scripts\python scripts/verify_compose.py artifacts/manual F:/infergate-data --manual-only
~~~

On a Linux amd64 host, use the same `uv sync` command, then `mkdir -p artifacts/manual` and `.venv/bin/python scripts/verify_compose.py artifacts/manual /absolute/path/to/models --manual-only`.

For interactive Compose, set INFERGATE_MANUAL_ONLY=1, INFERGATE_ARTIFACTS_DIR to the empty directory, INFERGATE_MODELS_DIR to the models directory, and INFERGATE_KEY_SHA256 to your token digest. Run docker compose build gateway llama-small and docker compose up -d --no-build. The gateway publishes port 8000 on host loopback. [Compose build and shutdown](DEVELOPMENT.md#day-8-cpu-compose-on-linux-amd64) · [Pinned asset paths and checksums](assets.py)

## Study-app integration

Run the [study-app example](examples/study_app.py) against a running manual gateway to verify OpenAI client discovery, a two-turn chat and explicit model selection. The [rehearsal guide](DEVELOPMENT.md#study-app-integration-rehearsal) covers bearer setup and an optional backend-outage check. The [frontend brief](FRONTEND_BRIEF.md) records what the rehearsal means for the local playground.

## Experimental routing and limitations

Use the verified private artifacts or regenerate the policy locally using the development steps. Stage only the serving files for the container and leave manual-only mode disabled. Automatic routing is limited to English ARC-style questions on the frozen llama.cpp grammar path. On 3,537 held-out questions, the frozen policy scored 72.75%, versus 73.03% for longest-first at identical large-model usage and 84.45% for always-large. It also missed the live latency gate. The two backends share one machine and its availability. [Model card](MODEL_CARD.md) · [Benchmark report](BENCHMARKS.md) · [Reproduction guide](DEVELOPMENT.md)

## Attribution and security

InferGate source code is licensed under Apache 2.0. The release includes documentation and aggregate benchmarks. The derived checkpoint stays private. [License](LICENSE) · [Regenerate the routing policy](DEVELOPMENT.md#regenerate-the-routing-policy) · [Release notes](RELEASE_NOTES.md)

The benchmark uses AI2's ARC Easy and Challenge, CC BY-SA 4.0, pinned at revision 210d026faf9955653af8916fad021475a3f00453. InferGate filters overlapping stems and adapts questions into lettered prompts. The source models are Qwen2.5 0.5B and 1.5B Instruct Q4_K_M GGUF, and the encoder is all-MiniLM-L6-v2. The upstream cards list Apache 2.0 for those models. The llama.cpp runtime is distributed under its upstream terms. Keep upstream notices when redistributing an upstream artifact. [ARC](https://huggingface.co/datasets/allenai/ai2_arc) · [Qwen 0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) · [Qwen 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) · [llama.cpp license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE)

Keep the raw bearer token in the client environment and the digest in the gateway environment. Keep unauthenticated model servers on loopback or the private Compose network. Treat the local model store, dataset, request logs, collected responses and frozen serving bundle as private. Use the source archive for review and provide the documented model downloads separately.
