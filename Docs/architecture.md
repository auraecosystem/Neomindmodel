# NeoMind Architecture

## Implemented training experiment

The current `NeomindAI.py` entry point implements a local-data feature-fusion experiment.

```mermaid
flowchart TD
    A["Local files: data/ or NEOMIND_DATA_DIR"] --> B["Numeric feature extraction"]
    A --> C["Word-index tokenization"]
    B --> D["EDQ feed-forward branch"]
    C --> E["Embedding + GRU branch"]
    D --> F["Feature fusion"]
    E --> F
    F --> G["16-value output"]
    B --> H["Numeric reconstruction target"]
    G --> I["MSE training"]
    H --> I
    I --> J["Versioned PyTorch state dictionary"]
```

The target is a copy of the numeric input. This experiment is therefore a numeric reconstruction task, not next-token language modelling.

## Proposed language-model direction

The decoder-only Transformer, native tokenizer, causal next-token objective, autoregressive generation, and checkpoint compatibility work remain proposed engineering targets until implemented and tested.

## Repository subsystem boundaries

- **Model research:** neural architectures, training experiments, model configuration, and checkpoints.
- **Data:** local-only training data and deterministic preprocessing.
- **Robotics:** sensors, actuators, embedded firmware, and ROS 2 experiments.
- **Runtime and utilities:** model loading, data helpers, and local execution support.
- **Documentation:** architecture, build guidance, and validation records.

These are repository areas, not proof of a unified production runtime.

## Local-only data boundary

```mermaid
flowchart LR
    A["NEOMIND_DATA_DIR"] --> B["Local dataset reader"]
    C["Repository data/"] --> B
    B --> D["Feature extraction"]
    D --> E["Training"]
    E --> F["Local checkpoint"]
    X["Automatic remote repository synchronization"] -. "disabled" .-> B
```

No external repository synchronization is part of the current training entry point.
