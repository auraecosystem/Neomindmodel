# Inspect environment
neomind doctor

# Validate configuration
neomind config validate configs/neomind.yaml

# Inspect local dataset
neomind dataset inspect dataset/train.txt

# Validate dataset
neomind dataset validate dataset/

# Train tokenizer
neomind tokenizer train dataset/train.txt

# Inspect vocabulary
neomind tokenizer inspect artifacts/tokenizer/

# Train model
neomind train --config configs/neomind.yaml

# Resume training
neomind train --resume checkpoints/latest/

# Inspect checkpoint
neomind checkpoint inspect checkpoints/latest/

# Generate text
neomind generate --checkpoint checkpoints/latest/

# Evaluate model
neomind evaluate --checkpoint checkpoints/latest/

# Run tests
neomind test
