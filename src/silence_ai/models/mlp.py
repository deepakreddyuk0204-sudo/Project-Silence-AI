"""A small custom PyTorch multilayer perceptron for firm-year adverse-outcome risk (exploratory).

Trained from random initialisation (no pretrained weights). Architecture is intentionally small
because the panel has a few thousand firm-years and few positive outcomes; a large network would
overfit. Class imbalance is handled with a positive-class weight in the BCE loss computed from the
training data. Early stopping uses the validation loss; the test period is never seen in training.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass
class MLPConfig:
    hidden: tuple[int, ...] = (16, 8)
    dropout: float = 0.2
    lr: float = 1e-3
    weight_decay: float = 1e-3
    max_epochs: int = 400
    patience: int = 30
    batch_size: int = 256
    seed: int = 20261212


def _build(n_in: int, cfg: MLPConfig):
    from torch import nn

    layers, d = [], n_in
    for h in cfg.hidden:
        layers += [nn.Linear(d, h), nn.ReLU(), nn.Dropout(cfg.dropout)]
        d = h
    layers.append(nn.Linear(d, 1))
    return nn.Sequential(*layers)


def train_mlp(Xtr, ytr, Xva, yva, cfg: MLPConfig, device: str = "cpu", out_dir: Path | None = None) -> dict:
    import torch

    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    Xtr_t = torch.tensor(np.asarray(Xtr, np.float32), device=device)
    ytr_t = torch.tensor(np.asarray(ytr, np.float32).reshape(-1, 1), device=device)
    Xva_t = torch.tensor(np.asarray(Xva, np.float32), device=device)
    yva_t = torch.tensor(np.asarray(yva, np.float32).reshape(-1, 1), device=device)
    model = _build(Xtr_t.shape[1], cfg).to(device)
    pos = float(ytr_t.sum().item())
    pos_weight = torch.tensor([(len(ytr_t) - pos) / max(pos, 1.0)], device=device)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    g = torch.Generator(device="cpu").manual_seed(cfg.seed)
    best, best_state, wait, hist = np.inf, None, 0, []
    t0 = time.time()
    for epoch in range(cfg.max_epochs):
        model.train()
        perm = torch.randperm(len(Xtr_t), generator=g)
        tl = 0.0
        for i in range(0, len(perm), cfg.batch_size):
            ix = perm[i:i + cfg.batch_size].to(device)
            opt.zero_grad()
            loss = loss_fn(model(Xtr_t[ix]), ytr_t[ix])
            loss.backward()
            opt.step()
            tl += loss.item() * len(ix)
        model.eval()
        with torch.no_grad():
            vl = loss_fn(model(Xva_t), yva_t).item()
        hist.append({"epoch": epoch, "train_loss": tl / len(Xtr_t), "val_loss": vl})
        if vl < best - 1e-5:
            best, wait = vl, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            wait += 1
            if wait >= cfg.patience:
                break
    model.load_state_dict(best_state)
    res = {"model": model, "history": hist, "best_val_loss": best, "epochs_run": len(hist),
           "train_seconds": round(time.time() - t0, 2), "config": asdict(cfg), "n_params": sum(p.numel() for p in model.parameters())}
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        torch.save(best_state, out_dir / "mlp_state_dict.pt")
        (out_dir / "mlp_config.json").write_text(json.dumps({**asdict(cfg), "n_in": int(Xtr_t.shape[1]),
                                                             "n_params": res["n_params"]}, indent=1))
        (out_dir / "mlp_history.json").write_text(json.dumps(hist))
    return res


def predict_mlp(model, X, device: str = "cpu") -> np.ndarray:
    import torch

    model.eval()
    with torch.no_grad():
        z = model(torch.tensor(np.asarray(X, np.float32), device=device))
        return torch.sigmoid(z).cpu().numpy().ravel()
