# Windows feasibility pilot · 17 December 2026

Training data only. Seed 17 sampled 100 Easy and 100 Challenge items from [AI2 ARC by Allen Institute for AI](https://huggingface.co/datasets/allenai/ai2_arc/tree/210d026faf9955653af8916fad021475a3f00453), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include stem filtering, positional relabeling and a fixed letter instruction. Keep adapted data under the same terms. No per-item data published. [Asset pins](assets.py) include both Apache-2.0 Qwen2.5 Instruct Q4_K_M files. See [reproduction](DEVELOPMENT.md).

The preliminary split scan uses NFKC, case folding, collapsed whitespace and word trigram Jaccard ≥0.85. Test stems take precedence over validation, then training. Only IDs and stems were read for test. Of 7,787 rows, 39 were excluded across splits. Review near matches and conflicting keys on Day 2. Local split.json SHA-256 is `88b25880c67bbe19d1fa4b4e96281ef3d6359f1ce43ea7a7c3478316bf90f781`.

Xeon W-2133 (6 cores), 15.7 GiB usable RAM, Quadro P1000 4096 MiB, driver 581.80. llama.cpp b13418 CUDA 12.4, one process and one slot per model, 2,048 context, identical embedded chat template, temperature zero, seed 17, max eight tokens. Requests alternate model order per pair after a separate warm-up. Timings cover local HTTP calls including generation. Output hashes check exact repeats. Accuracy excludes repeats and counts malformed completions as incorrect.

## Original run · failed format criterion

Configuration `f6c72872eb9e7aeb0a2d8f2c6b9a6037217c038f18e8573c169adc1eafde95a8`. All 200 pairs completed. Only 150/200 small and 71/200 large outputs parsed, below 95% each. Correct counts were 84 and 58. Small alone won 62, large alone 36, both 22, neither 80. Mean calls took 93.3 and 247.9 ms. Each reproduced 20/20 outputs. The 440 calls took 74.41 seconds summed, zero retries. Peak working sets reached 1,208 and 1,754 MiB.

## Single correction

Restrict greedy decoding to one of the displayed letters through llama.cpp grammar `root ::= [ABCD]` for four choices, adapting to the actual option count. This changes the candidate configuration. Keep the same constraint for collection, evaluation and automatic serving. Preserve the original strict parser and isolate the runs. No reference key enters the grammar.

## Corrected run · pass

Configuration `81dcb7928e622e9a1a7ebe70797729ab834890a17e8653b2d233ae7000f1106a`. All 200 pairs completed (minimum 98%). Both models parsed 200/200 (minimum 95%). There were 69 correctness disagreements (minimum 20). The large model alone answered 62 correctly, small alone 7, both 110 and neither 21. Each model repeated 20/20 exact outputs. All 440 requests together took 59.44 seconds in client calls, with no retries or missing results.

| Qwen | Correct | Mean ms | Median ms | Peak working set MiB |
|---|---:|---:|---:|---:|
| 0.5B | 117/200 (58.5%) | 84.19 | 82.35 | 971 |
| 1.5B | 172/200 (86%) | 191.47 | 189.09 | 1,729 |

A device sample during collection showed 2,311 MiB used across the system and 73% GPU utilization. The warm mean difference was 107.28 ms. A four-thread CPU MiniLM ONNX probe averaged 7.15 ms for tokenization, encoding and normalized pooling over 200 prompts after five warm-ups. This suggests room for routing. It excludes the trained classifier and gateway. The probe overlapped the original pilot. No held-out or end-to-end benefit is established.

## Development collection started

| Split | Original | Exact exclusions | Near exclusions | Retained |
|---|---:|---:|---:|---:|
| Train | 3,370 | 25 | 1 | 3,344 (2,234 Easy, 1,110 Challenge) |
| Validation | 869 | 2 | 0 | 867 (570 Easy, 297 Challenge) |
| Test stems only | 3,548 | 8 | 3 | 3,537 |

Counts come from the preliminary manifest. No invalid development items were flagged. Reusing 200 corrected pairs left 4,011 new pairs at launch. At 0.27566 seconds per pair, that implies about 18.4 minutes of calls excluding startup, storage and retries. Verify actual completion separately. Do not generate test answers before policy freeze.
