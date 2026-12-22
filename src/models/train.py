"""Entraînement CPU et sélection par validation. Aucun accès au jeu de test."""

import argparse
import copy
import hashlib
import json
import shutil

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score, precision_recall_curve
from torch import nn

from .gru import DATA, MODEL_DIR, REPORTS, ROOT, ChurnGRU, load_model, predict_proba


def read_split(name):
    with np.load(DATA / f"{name}.npz", allow_pickle=False) as data:
        x = torch.from_numpy(data["X"]).float()
        y = torch.from_numpy(data["y"]).float()
        ids = data["customer_ids"]
    if x.shape != (len(ids), 6, 12) or y.shape != (len(ids),):
        raise ValueError(f"Dimensions incorrectes dans {name}.")
    if not torch.isfinite(x).all() or set(y.tolist()) != {0, 1} or len(set(ids)) != len(ids):
        raise ValueError(f"Entrées, identifiants ou cibles invalides dans {name}.")
    return x, y, ids


def train_epoch(model, optimizer, loss_fn, x, y, batch_size, generator):
    model.train()
    total = 0.0
    for indices in torch.randperm(len(x), generator=generator).split(batch_size):
        optimizer.zero_grad()
        logits = model(x[indices])
        # La réponse sert à mesurer l'erreur après le passage dans le GRU.
        loss = loss_fn(logits, y[indices])
        if not torch.isfinite(loss):
            raise ValueError("Perte non finie.")
        loss.backward()
        optimizer.step()
        total += loss.item() * len(indices)
    return total / len(x)


def smoke_test(x, y, config):
    """Deux mises à jour sur 64 clients, sans conserver leurs poids."""
    model = ChurnGRU(x.shape[2], config["hidden_sizes"][0])
    optimizer = torch.optim.Adam(model.parameters(), lr=config["learning_rate"])
    before = model.gru.weight_ih_l0.detach().clone()
    loss = train_epoch(model, optimizer, nn.BCEWithLogitsLoss(), x[:64], y[:64], 32,
                       torch.Generator().manual_seed(config["seed"]))
    scores = predict_proba(model, x[:64])
    if scores.shape != (64,) or torch.equal(before, model.gru.weight_ih_l0):
        raise RuntimeError("Le contrôle du GRU a échoué.")
    print(f"Contrôle sur {tuple(x[:64].shape)} -> {scores.shape}, "
          f"perte {loss:.6f}, poids du GRU modifiés.")


def select_threshold(labels, scores):
    """F1 maximal en validation. À égalité, préférer le seuil le plus élevé."""
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    p, r = precision[:-1], recall[:-1]
    f1 = np.divide(2 * p * r, p + r, out=np.zeros_like(p), where=(p + r) > 0)
    index = np.flatnonzero(f1 == f1.max())[-1]
    return float(thresholds[index]), float(f1[index])


def train(config, x, y, val_x, val_y):
    history = []
    best_ap = -1
    loss_fn = nn.BCEWithLogitsLoss()
    for size in config["hidden_sizes"]:
        torch.manual_seed(config["seed"])
        generator = torch.Generator().manual_seed(config["seed"])
        model = ChurnGRU(x.shape[2], size)
        optimizer = torch.optim.Adam(model.parameters(), lr=config["learning_rate"])
        for epoch in range(1, config["epochs"] + 1):
            loss = train_epoch(model, optimizer, loss_fn, x, y, config["batch_size"], generator)
            model.eval()
            with torch.inference_mode():
                logits = model(val_x)
                val_loss = loss_fn(logits, val_y).item()
                scores = torch.sigmoid(logits).numpy()
            ap = float(average_precision_score(val_y.numpy(), scores))
            history.append({"hidden_size": size, "epoch": epoch, "train_loss": loss,
                            "validation_loss": val_loss, "validation_ap": ap})
            if epoch == 1 or epoch % 5 == 0:
                print(f"GRU {size} | époque {epoch:2} | perte {loss:.5f} | "
                      f"perte validation {val_loss:.5f} | AP validation {ap:.5f}")
            # Une copie indépendante évite de modifier le meilleur modèle aux époques suivantes.
            if ap > best_ap:
                best_ap = ap
                best_model = copy.deepcopy(model)
                best_epoch = epoch

    threshold, f1 = select_threshold(val_y.numpy(), predict_proba(best_model, val_x))
    result = {
        "architecture": {"input_size": x.shape[2], "hidden_size": best_model.gru.hidden_size,
                         "months": x.shape[1]},
        "epoch": best_epoch, "validation_ap": best_ap, "threshold": threshold,
        "validation_f1": f1,
    }
    return best_model, result, pd.DataFrame(history)


def save_and_verify(model, config, result, history, val_x):
    MODEL_DIR.mkdir(exist_ok=True, parents=True)
    REPORTS.mkdir(exist_ok=True, parents=True)
    metadata = json.loads((DATA / "metadata.json").read_text(encoding="utf-8"))
    for filename in ["metadata.json", "preprocessor.joblib"]:
        shutil.copyfile(DATA / filename, MODEL_DIR / filename)
    preprocessor = joblib.load(MODEL_DIR / "preprocessor.joblib")
    if preprocessor.get_feature_names_out().tolist() != metadata["feature_names"]:
        raise ValueError("Ordre des variables incompatible avec le prétraitement.")

    weights = MODEL_DIR / "model.pt"
    torch.save({"architecture": result["architecture"], "state_dict": model.state_dict()}, weights)
    original = predict_proba(model, val_x)
    reloaded = predict_proba(load_model(), val_x)
    np.testing.assert_array_equal(original, reloaded)
    result.update({
        "model_version": "gru-" + hashlib.sha256(weights.read_bytes()).hexdigest()[:12],
        "training": config, "torch_version": str(torch.__version__), "device": "cpu",
        "optimizer": "Adam", "loss": "BCEWithLogitsLoss",
        "reload_max_difference": float(np.max(np.abs(original - reloaded))),
    })
    summary = json.dumps(result, indent=2, allow_nan=False) + "\n"
    (MODEL_DIR / "config.json").write_text(summary, encoding="utf-8")
    (REPORTS / "selection_gru.json").write_text(summary, encoding="utf-8")
    history.to_csv(REPORTS / "entrainement_gru.csv", index=False)
    print(f"Choix sur validation, GRU {model.gru.hidden_size}, époque {result['epoch']}, "
          f"AP {result['validation_ap']:.5f}, seuil {result['threshold']:.6f}, "
          f"F1 {result['validation_f1']:.5f}. Rechargement identique ({len(val_x)} scores).")


def run(smoke_only=False):
    config = json.loads((ROOT / "config" / "gru.json").read_text(encoding="utf-8"))
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(config["seed"])
    x, y, ids = read_split("train")
    smoke_test(x, y, config)
    if smoke_only:
        return
    val_x, val_y, val_ids = read_split("validation")
    if not set(ids).isdisjoint(val_ids):
        raise ValueError("Un client apparaît dans les deux ensembles.")
    model, result, history = train(config, x, y, val_x, val_y)
    save_and_verify(model, config, result, history, val_x)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Contrôle court uniquement")
    run(parser.parse_args().smoke)
