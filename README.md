# NeoMind

NeoMind is an independent AI model research project. The repository also contains experimental robotics, sensor, embedded, and application code. These areas are not yet one verified end-to-end runtime.

## Project boundaries

- Core model development and datasets remain local to this repository.
- Automatic repository cloning, pulling, and remote synchronization are disabled in the current training entry point.
- No third-party repositories or copied implementations are included by this build guide.
- Hardware-facing modules must not be run as ordinary model tests.

## Current model implementation

The current `NeomindAI.py` implementation is a multimodal-style feature-fusion experiment:

1. Reads supported local files from `data/` or `NEOMIND_DATA_DIR`.
2. Extracts numeric file features into 16-element vectors.
3. Builds a run-local word-index vocabulary and padded token sequences.
4. Encodes numeric features through an EDQ feed-forward branch.
5. Encodes text through an embedding and GRU branch.
6. Fuses both representations and predicts a 16-value output.
7. Trains against a copy of the numeric input and saves versioned PyTorch weights.

This is **not yet a decoder-only autoregressive language model**. The current objective is numeric feature reconstruction, not next-token prediction. The word-index tokenizer is rebuilt from local data on each run and is not a versioned native tokenizer.

## Proposed research direction

The README's proposed decoder-only Transformer configuration is a research target, not an implemented or benchmarked model. Native tokenizer design, causal next-token training, autoregressive generation, and reproducible checkpoint compatibility remain open engineering tasks.

## Repository areas

| Area | Role |
|---|---|
| `NeomindAI.py` | Current local-data feature-fusion training experiment |
| `computation.py` | RoPE and attention experiment |
| `ai/` | ANN and SNN experiments |
| `Model/` | Model configuration |
| `Utils/`, `models/` | Data, training, and loading utilities |
| `ros2/`, `sensors/`, `Arduino/`, `robot_brain_system/` | Robotics and hardware experiments |
| `Docs/`, `docs/` | Project and architecture documentation |

## Local development

The repository's declared Python dependencies are listed in `requirements.txt`. Use an isolated environment and install only the dependencies already declared by the project:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run the current training experiment only with a prepared local dataset:

```bash
NEOMIND_DATA_DIR="$PWD/data" python NeomindAI.py
```

The script trains and writes a versioned `.pth` checkpoint. It uses PyTorch and may select CUDA when available. It is not a hardware-free robotics simulator.

## Validation status

| Capability | Status |
|---|---|
| Local-only dataset discovery | Implemented in `NeomindAI.py` |
| Automatic remote repository synchronization | Removed from the current training entry point |
| EDQ + GRU feature-fusion experiment | Implemented |
| Numeric reconstruction training objective | Implemented |
| Native versioned tokenizer | Not implemented |
| Decoder-only causal Transformer | Not verified as implemented |
| Next-token training and generation | Not implemented in the current entry point |
| Root automated test suite | Not established |
| Full training run and checkpoint reload | Not verified |
| ROS 2 / hardware runtime | Not verified |

See [Docs/Buildup.md](Docs/Buildup.md) for findings, security notes, and remaining validation work.

## Security

Local environment files are excluded by `.gitignore`. Do not commit real credentials or production configuration. Previously committed secrets may remain in Git history; removing a file from a branch does not rotate credentials or erase historical Git objects.
