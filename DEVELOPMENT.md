# Windows pilot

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

After a documented pass only, run `.venv\Scripts\python -u collect.py --dev` to reuse the corrected pilot and collect remaining training and validation outputs. Test generation is unavailable by design. Run one collector at a time. Keep source line endings unchanged for identical renderer hashes.

The system Python CUDA smoke test used existing PyTorch 2.6.0+cu124. Training dependencies are separate from this environment. Ollama CLI 0.32.5 was installed with no server connected. Docker CLI 29.1.5 was present. Neither backend was exercised in this pilot. The CPU timing probe uses ONNX Runtime and a pinned MiniLM tokenizer. It does not measure a trained policy.
