"""GRU sur les six mois d'historique, avec un seul score par client."""

from pathlib import Path

import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models" / "gru"
REPORTS = ROOT / "reports"


class ChurnGRU(nn.Module):
    def __init__(self, input_size, hidden_size, months=6):
        super().__init__()
        self.months = months
        self.gru = nn.GRU(input_size, hidden_size, batch_first=True)
        self.output = nn.Linear(hidden_size, 1)

    def forward(self, x):
        if x.ndim != 3 or x.shape[1:] != (self.months, self.gru.input_size):
            raise ValueError(f"Forme attendue (clients, {self.months}, {self.gru.input_size}).")
        # Le dernier état résume les mois lus dans l'ordre chronologique.
        _, hidden = self.gru(x)
        return self.output(hidden[-1]).squeeze(-1)


@torch.inference_mode()
def predict_proba(model, x):
    """Seules les séquences préparées entrent dans le réseau."""
    model.eval()
    inputs = torch.as_tensor(x, dtype=torch.float32)
    if not torch.isfinite(inputs).all():
        raise ValueError("Entrées non finies.")
    scores = torch.sigmoid(model(inputs)).numpy()
    if not np.isfinite(scores).all():
        raise ValueError("Scores non finis.")
    return scores


def load_model(directory=MODEL_DIR):
    checkpoint = torch.load(directory / "model.pt", map_location="cpu", weights_only=True)
    model = ChurnGRU(**checkpoint["architecture"])
    model.load_state_dict(checkpoint["state_dict"])
    return model.eval()
