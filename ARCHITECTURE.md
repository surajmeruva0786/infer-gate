# InferGate architecture · through Day 10

The Windows pipeline collects paired answers, builds frozen features and trains routing models. The FastAPI gateway serves the frozen policy through llama.cpp and provides manual chat through llama.cpp or Ollama. Container packaging remains in the release plan.

## Day 1 collection

1. [assets.py](assets.py) pins ARC Parquet files, Qwen GGUFs and llama.cpp b13418 archives. Downloads and extracted binaries stay in the external data directory.
2. [arc.py](arc.py) reads test IDs and question stems first, then validation and training rows. It filters overlapping stems, writes split.json, maps option labels by position and keeps the answer key separate from the prompt. The pilot samples 100 training rows per subset with seed 17.
3. [collect.py](collect.py) starts two local llama.cpp processes on 127.0.0.1 ports 18320 (0.5B) and 18321 (1.5B). It checks template equality and warms each model. Both see the same rendered item in alternating order. A grammar derived from the displayed letters limits output. The parser accepts one valid uppercase letter with optional terminal punctuation and surrounding whitespace.
4. Each configuration has a JSON manifest and SQLite database named by its SHA-256 digest. The configuration includes asset pins, server arguments, binary, template, decoding settings, renderer and split hashes. The calls table uses item, repeat and model index as its key. Results contain status, attempt count and elapsed time. Completed calls also store usage, parsed letter, correctness and an output hash. Restart skips existing keys, including recorded failures.
5. [report.py](report.py) checks the split digest and summarizes pilot IDs. [probe.py](probe.py) separately times CPU MiniLM encoding. Neither selects a deployment policy.

## Boundaries for integration

SQLite is an offline experiment store. Keep it out of the serving path. Share rendering and decoding constraints between evaluation and automatic serving. Keep failures distinct from wrong answers. Moving or editing arc.py can change the configuration digest if the file bytes change. Verify the intended dataset and run before resuming. See [development](DEVELOPMENT.md) and [benchmarks](BENCHMARKS.md).

## Day 2 offline analysis

| Module | Output consumed by the next stage |
|---|---|
| `development.load()` | Ordered tuples of item ID, rendered prompt, small correctness and large correctness. Split and subset stay in the ID. |
| `features.Encoder.encode()` | Wordpiece count and a unit vector, or no vector above 256 tokens. |
| `features.assemble()` | 385 floats per eligible item after appending standardized log length to 384 embedding values. |
| `baselines.gain()` | Probability of a large-only win minus probability of a small-only win. |
| `baselines.replay()` | Expected correct count at a fixed call budget, accounting for forced calls and ties at the cutoff. |

[development.py](development.py) independently audits the split and corrected SQLite outcomes, returning prompts and paired correctness in manifest order. [features.py](features.py) caches normalized 384-dimensional vectors, prompt and encoder revision hashes, wordpiece counts, timings and training-only length statistics. Above 256 tokens the length mask forces large and excludes the placeholder vector from fitting. [baselines.py](baselines.py) uses these features for validation replay and fresh single-prompt parity checks. No serving process or test generation is involved.

## Day 3 policy

[train_router.py](train_router.py) validates the cached prompts, fits PyTorch networks and refits the three logistic baselines. The candidate bundle stores numeric weights and the threshold in JSON. [policy.py](policy.py) scores normalized features and routes long inputs to large before classification. It loads the pinned encoder once per router instance. A new process checks single-prompt decisions against the validation replay. The freeze links the policy, validation report, neural weights and split by digest. [collect.py](collect.py) uses the same generation configuration for held-out answers and writes a separate database keyed by the freeze digest.

## Day 4 gateway

[src/infergate/gateway.py](src/infergate/gateway.py) loads the verified policy and an asynchronous HTTP pool through FastAPI lifespan. The gateway validates a capped request body and checks a bearer token against the configured digest. Automatic requests share the ARC renderer and Day 3 scorer. A single semaphore bounds concurrent encoder work. Manual requests target the requested alias unless the caller enables eligible fallback. [src/infergate/llama.py](src/infergate/llama.py) checks backend identity and context, tokenizes the formatted prompt and normalizes completion responses. The Windows launcher verifies the runtime and GGUF hashes before opening both loopback deployments.

## Day 5 held-out replay

[evaluate_held_out.py](evaluate_held_out.py) opens the freeze-specific database read-only and reconstructs the input with the canonical renderer. It verifies each pair against the answer key and replays the frozen policy. The longest-first ranking uses only wordpiece count, forced-route eligibility and the realized large-call budget. The evaluation exports aggregate statistics and a private routing fixture. The launcher sends the same fixture through authentication, quiz parsing, frozen scoring and the llama.cpp adapter, and compares the returned model with the recorded offline decision. Eight requests matched.

## Day 6 local failover

The optional [Ollama adapter](src/infergate/ollama.py) maps explicit gateway aliases to versioned imports on loopback port 18434, checks their imported blob digests and ChatML template, and translates native chat results into the gateway completion shape. The verified adapter runs the Ollama variants on CPU to leave GPU memory for llama.cpp. Its context check conservatively bounds Qwen byte-level BPE from the rendered message size.

For manual llama.cpp chat, an opt-in header allows a single call to the same-size Ollama import after a definite pre-send connection failure. Both attempts consume the original deadline. Permanent rejections, read timeouts and ambiguous send failures end the request. The response identifies the backend and whether it switched. Automatic quiz generation continues to require the canonical llama.cpp grammar.

## Day 7 admission and request logs

After bearer verification, the worker charges the request to the configured key's sliding-minute quota. A per-worker semaphore admits two chat requests by default. The 30-second deadline includes body parsing, admission, routing, local backend checks and fallback. Once the body is read, disconnect monitoring cancels outstanding work and releases admission. Redacted JSON logs use a pseudonymous client ID and server-selected request fields. They capture route reason, policy version, gain, token counts, queue and encoder timings, generation time, status and fallback. Unexpected errors return a generic 500.

## Day 8 container packaging

The Linux gateway runs as UID/GID 10001 in a separate image from inference. The build context excludes local artifacts. Compose mounts the serving bundle and source GGUF files read-only. Two amd64 llama.cpp CPU services verify the model hashes before binding on their internal network. Only the gateway port is published on host loopback. Host-native defaults use loopback, and operators can configure trusted backend hostnames through environment variables.

## Day 9 installation modes

The manual-only mode skips policy loading and omits automatic routing from discovery. It uses backend availability for readiness and serves explicit model aliases with the existing authentication, limits and context checks. Frozen mode restores the private bundle and requires verified policy readiness. Both modes use the same image and CPU Compose topology. Source exports omit private planning files and contain no staged artifacts.

## Day 10 timeout verification

Ollama native generation uses a 25-second read timeout with a two-second connect timeout. The gateway's 30-second request deadline covers body parsing, queueing, routing and any alternate attempt. A read timeout still ends the request without a retry. The scoped increase accommodates measured cold loading of the large CPU-served model. llama.cpp retains its original HTTP client timeouts.

The Windows Ollama launcher snapshots the children of its own server before stopping it. It terminates surviving owned workers and waits for exit. This keeps repeated local rehearsals from accumulating inference workers.
