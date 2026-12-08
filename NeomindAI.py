# =====================================================
# NeoMind AI – Complete from-scratch self-updating system
# Author: Seriki Yakub
# =====================================================

import os
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
import random
import re
import time
import glob

# Optional quantum simulation
use_qiskit = False
try:
    from qiskit import QuantumCircuit, Aer, execute
    use_qiskit = True
except:
    use_qiskit = False

# ------------------------------
# 1. Local-only data source
# ------------------------------
# Training data is read only from this project's local data/ directory.
# Set NEOMIND_DATA_DIR to use another local directory. No repository cloning,
# pulling, or remote synchronization is performed.
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_DATA_DIR = os.environ.get(
    "NEOMIND_DATA_DIR",
    os.path.join(PROJECT_DIR, "data")
)

# ------------------------------
# 2️⃣ Numeric features extraction
# ------------------------------
def extract_numeric_features(repo_path):
    features = []
    for root, _, files in os.walk(repo_path):
        for file in files:
            if file.endswith(('.txt', '.md', '.py', '.json')):
                try:
                    path = os.path.join(root, file)
                    content = open(path, 'r', encoding='utf-8', errors='ignore').read()
                    num_lines = content.count('\n')
                    num_words = len(content.split())
                    num_chars = len(content)
                    num_funcs = content.count('def ')
                    num_classes = content.count('class ')
                    num_comments = content.count('#')
                    features.append([num_lines, num_words, num_chars, num_funcs, num_classes, num_comments])
                except:
                    pass
    return features

def build_numeric_data():
    if not os.path.isdir(LOCAL_DATA_DIR):
        return torch.empty((0, 16), dtype=torch.float)

    features = extract_numeric_features(LOCAL_DATA_DIR)
    # Each local file contributes one fixed-width numeric feature vector.
    numeric_data = [
        (f + [0] * (16 - len(f))) if len(f) < 16 else f[:16]
        for f in features
    ]
    if not numeric_data:
        return torch.empty((0, 16), dtype=torch.float)
    return torch.tensor(numeric_data, dtype=torch.float)

numeric_data = build_numeric_data()
print(f"Numeric features shape: {numeric_data.shape}")

# ------------------------------
# 3️⃣ Text data loading & tokenization
# ------------------------------
def read_texts_from_repo(repo_path):
    texts = []
    for root, _, files in os.walk(repo_path):
        for file in files:
            if file.endswith(('.txt', '.md', '.py', '.json')):
                try:
                    content = open(os.path.join(root, file), 'r', encoding='utf-8', errors='ignore').read()
                    texts.append(content)
                except:
                    pass
    return texts

def tokenize_texts(texts, vocab=None, max_len=32):
    if vocab is None:
        vocab = {}
    tokenized = []
    for text in texts:
        words = re.findall(r'\b\w+\b', text.lower())
        encoded = [vocab.setdefault(w, len(vocab)+1) for w in words]
        tokenized.append(encoded[:max_len])
    return tokenized, vocab

def build_text_data():
    all_texts = (
        read_texts_from_repo(LOCAL_DATA_DIR)
        if os.path.isdir(LOCAL_DATA_DIR)
        else []
    )
    tokenized, vocab = tokenize_texts(all_texts)
    vocab_size = len(vocab) + 1
    if not tokenized:
        return torch.zeros((0, 1), dtype=torch.long), vocab_size

    max_len = max(1, max(len(tokens) for tokens in tokenized))
    text_data = torch.zeros(len(tokenized), max_len, dtype=torch.long)
    for i, tokens in enumerate(tokenized):
        if tokens:
            text_data[i, :len(tokens)] = torch.tensor(tokens)
    return text_data, vocab_size

text_data, vocab_size = build_text_data()
print(f"Text data shape: {text_data.shape}, vocab size: {vocab_size}")

# ------------------------------
# 4️⃣ Targets (self-supervised)
# ------------------------------
targets = numeric_data.clone()

# ------------------------------
# 5️⃣ Quantum-inspired scalar
# ------------------------------
def quantum_entropy_scalar(bits=2):
    if use_qiskit:
        qc = QuantumCircuit(bits, bits)
        for i in range(bits):
            qc.h(i)
        qc.measure(range(bits), range(bits))
        backend = Aer.get_backend("qasm_simulator")
        result = execute(qc, backend, shots=256).result()
        counts = result.get_counts()
        total = sum(counts.values())
        probs = [v/total for v in counts.values()]
        entropy = -sum(p * torch.log(torch.tensor(max(p,1e-12))) for p in probs)
        return 0.5 + (entropy.item()/bits)*0.5
    else:
        return 0.75 + (random.random()*0.5)

# ------------------------------
# 6️⃣ NeoMind network
# ------------------------------
class EDQBranch(nn.Module):
    def __init__(self):
        super().__init__()
        self.l1 = nn.Linear(16, 128)
        self.l2 = nn.Linear(128, 64)
        for l in (self.l1, self.l2):
            nn.init.xavier_uniform_(l.weight)
            nn.init.zeros_(l.bias)
    def forward(self, x):
        return F.gelu(self.l2(F.gelu(self.l1(x))))

class BrainBranch(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, 64, padding_idx=0)
        self.rnn = nn.GRU(64, 64, batch_first=True)
        nn.init.xavier_uniform_(self.rnn.weight_ih_l0)
        nn.init.zeros_(self.rnn.bias_ih_l0)
    def forward(self, x):
        x = self.embed(x)
        _, h = self.rnn(x)
        return F.gelu(h.squeeze(0))

class NeoMind(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.edq = EDQBranch()
        self.brain = BrainBranch(vocab_size)
        self.fuse1 = nn.Linear(64+64, 128)
        self.fuse2 = nn.Linear(128, 16)
        for l in (self.fuse1, self.fuse2):
            nn.init.kaiming_normal_(l.weight)
            nn.init.zeros_(l.bias)
    def forward(self, x_num, x_text):
        q = quantum_entropy_scalar()
        n_feat = self.edq(x_num) * q
        t_feat = self.brain(x_text)
        fused = torch.cat([n_feat, t_feat], dim=1)
        x = F.gelu(self.fuse1(fused))
        x = self.fuse2(x)
        return x

# ------------------------------
# 7️⃣ Versioned weight saving
# ------------------------------
def save_weights_versioned(model, base_name="NeoMind_weights"):
    existing = glob.glob(f"{base_name}_v*.pth")
    if existing:
        versions = [int(re.search(r'_v(\d+)\.pth', f).group(1)) for f in existing]
        new_version = max(versions) + 1
    else:
        new_version = 1
    filename = f"{base_name}_v{new_version}.pth"
    torch.save(model.state_dict(), filename)
    print(f"✅ Weights saved: {filename}")
    return filename

# ------------------------------
# 8️⃣ Training function
# ------------------------------
def train(model, X_num, X_txt, Y, epochs=20, batch_size=32, lr=1e-3):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    optimizer = optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()
    n = X_num.size(0)
    indices = list(range(n))
    for epoch in range(epochs):
        random.shuffle(indices)
        epoch_loss = 0.0
        model.train()
        for i in range(0, n, batch_size):
            batch_idx = indices[i:i+batch_size]
            xb_num = X_num[batch_idx].to(device)
            xb_txt = X_txt[batch_idx].to(device)
            yb = Y[batch_idx].to(device)
            optimizer.zero_grad()
            out = model(xb_num, xb_txt)
            loss = loss_fn(out, yb)
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item() * xb_num.size(0)
        epoch_loss /= n
        print(f"Epoch {epoch+1:03d} | Loss: {epoch_loss:.6f}")
    save_weights_versioned(model)
    return model

# ------------------------------
# 9. Entrypoint
# ------------------------------
if __name__ == "__main__":
    if numeric_data.size(0) == 0 or text_data.size(0) == 0:
        raise SystemExit(
            "No local training data found. Add supported files under "
            f"{LOCAL_DATA_DIR!r} or set NEOMIND_DATA_DIR to a local directory."
        )

    if numeric_data.size(0) != text_data.size(0):
        raise SystemExit(
            "Local numeric/text sample counts do not match; check the data directory."
        )

    model = NeoMind(vocab_size)
    model = train(model, numeric_data, text_data, targets, epochs=30, batch_size=32)
    print("NeoMind initial training complete. Remote synchronization is disabled.")
