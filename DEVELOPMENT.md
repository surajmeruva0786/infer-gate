# Windows pilot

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

After a documented pass only, run `.venv\Scripts\python -u collect.py --dev` to reuse the corrected pilot and collect remaining training and validation outputs. Test generation is unavailable by design. Run one collector at a time. Keep source line endings unchanged for identical renderer hashes.

The system Python CUDA smoke test used existing PyTorch 2.6.0+cu124. Training dependencies are separate from this environment. Ollama CLI 0.32.5 was installed with no server connected. Docker CLI 29.1.5 was present. Neither backend was exercised in this pilot. The CPU timing probe uses ONNX Runtime and a pinned MiniLM tokenizer. It does not measure a trained policy.
