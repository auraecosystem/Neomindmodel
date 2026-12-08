# NeoMind — Build-up and verification record

Repository: `auraecosystem/Neomindmodel`

## Execution scope

This execution is limited to this repository. No third-party repositories, services, models, package integrations, external documentation, or remote synchronization were added.

The security/documentation baseline was previously recorded on `execution/local-core-hardening`. The current attention work is isolated on `execution/attention-hardening`, created from the current `main`. The default branch has not been changed by this attention execution.

## Verified source findings

### Current model path

The current `NeomindAI.py` entry point:

- Uses `data/` by default and accepts a local `NEOMIND_DATA_DIR` override.
- Extracts six file statistics and pads/truncates them to 16 numeric features.
- Tokenizes text by lowercased word regex and builds a vocabulary in memory for that run.
- Encodes numeric input with an EDQ feed-forward branch.
- Encodes token sequences with an embedding and GRU branch.
- Fuses the two branches and predicts 16 numeric values.
- Uses `targets = numeric_data.clone()`, so its current objective is numeric reconstruction rather than next-token language modelling.
- Saves versioned PyTorch state dictionaries.

The script still performs dataset discovery and prints tensor shapes at module import. The model is an experiment, not a complete independent language-model runtime.

### Model architecture gaps

- No stable, serialized native tokenizer/vocabulary contract is implemented in the inspected training entry point.
- No verified decoder-only causal Transformer training pipeline is established by that entry point.
- No next-token cross-entropy objective or autoregressive generation path is demonstrated there.
- The optional Qiskit import is not declared in the root requirements; its fallback scalar uses randomness during forward execution.
- The separate `computation.py` attention implementation needs dedicated tensor-shape, causal-mask, grouped-query, and cached-position tests before it can be treated as a working Transformer component.

### Build and test gaps

- Root `requirements.txt` declares the existing ML, vision, numerical, and robotics Python dependencies.
- No root `pyproject.toml` or `setup.py` was found; editable installation is not a supported command.
- No root `tests/` suite was found in the inspected tree.
- `Docs/build.yaml` and the Dockerfile contained permissive dependency/install commands that can hide failures.
- The Dockerfile contains duplicated build stages and a fallback shell command; no container build was run.
- No training run, checkpoint round-trip, ROS 2 build, or hardware test was run in this execution.

## Security hardening on this branch

The repository tree contained a tracked root `.env` file with weak/example credentials and configuration secrets, plus a tracked `app/.env` file containing local command text.

Actions on this branch:

1. Removed the tracked root `.env`.
2. Removed the tracked `app/.env`.
3. Added a root `.gitignore` covering environment files, Python caches, local datasets, model checkpoints, build outputs, and logs.

**Security status (rechecked):** neither `.env` nor `app/.env` is present at those paths on the current `main` branch. This verifies the current tree only; historical Git objects may still retain prior contents. Rotate any credentials that were real or reused. The file contents are intentionally not reproduced here.

## Local-only policy check

The current `NeomindAI.py` source uses local dataset paths and does not contain the former automatic clone/pull workflow. A repository-scoped source search for `git clone` returned no matches on the default branch. This check does not prove that every script in the repository is free of network behavior; individual scripts still require review before execution.

## Recommended local setup

Use Python 3.11 and a virtual environment. Install only the project's currently declared requirements:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Do not use `pip install -e .`; root package metadata is absent. Do not run hardware-facing scripts as generic smoke tests.

## Execution status

| Item | Status |
|---|---|
| Repository tree and primary training entry point inspected | Verified |
| Local-only dataset path in `NeomindAI.py` | Verified |
| Root `.env` removed on execution branch | Committed |
| `app/.env` removed on execution branch | Committed |
| Secret/environment ignore rules added | Committed |
| README corrected to distinguish implemented model from proposal | Committed |
| Full repository network behavior audit | Not complete |
| Python dependency installation | Not run |
| Automated unit tests | Not established / not run |
| Full model training | Not run |
| Checkpoint save/reload validation | Not run |
| Docker build | Not run |
| ROS 2 and hardware integration | Not run |

## Highest-priority next engineering task

Create a small, hardware-free test suite for the existing model components, beginning with tensor shape and training-objective tests. Then isolate the experimental attention code and validate RoPE, causal masking, grouped-query attention, and cached decoding independently before advertising a causal language model.


## Attention hardening — execution branch

Branch: `execution/attention-hardening`

The existing attention implementation had concrete correctness gaps: RoPE generated a frequency dimension twice the required size; the sliding window admitted future tokens; full attention was not causal by default; grouped-query attention did not expand KV heads; and cached decoding restarted rotary positions at zero.

Changes committed on this branch:

- Corrected RoPE frequency dimensions and added cached position offsets.
- Added scalar and per-dimension frequency scaling validation.
- Made local and full attention causal; local windows now cover the current token and preceding context only.
- Added grouped-query KV-head expansion with divisibility checks.
- Applied the same causal/window mask logic to cached decoding.
- Added input/configuration validation and a focused CPU unit-test module at `tests/test_attention.py`.

Verification status:

| Check | Status |
|---|---|
| Source changes committed to isolated branch | Committed |
| Focused attention tests authored | Committed |
| Tests executed against the committed remote branch | Not run |
| Full model training or integration validation | Not run |

Run the focused suite from the repository root with:

```bash
python -m unittest discover -s tests -p 'test_attention.py' -v
```

These changes harden this attention component; they do not establish that the complete NeoMind model is a trained autoregressive language model. The existing model entry point and training objective remain separate work.
