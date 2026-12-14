# Model Training Guide
| Model | Trained here? | Data and split | How | Where |
|---|---|---|---|---|
| all-MiniLM-L6-v2 | No — pretrained, frozen | — | inference only, revision 1110a243… | `embeddings.py` |
| TF-IDF | IDF learned | pilot sentences, FY ≤ 2019 | `TfidfModel.fit` | `run_detection.py` |
| L2 logistic regression | Yes | panel train (filed & labelled before 2021) | C ∈ {0.001…10} chosen on validation ROC-AUC | `panel_models.py` |
| HistGradientBoosting | Yes | panel train | depth {2,3} × lr {0.03,0.1}, chosen on validation | `run_panel_experiments.py` |
| PyTorch MLP | Yes, from random init | panel train | AdamW lr 1e-3, wd 1e-3, dropout 0.2, batch 256, ≤ 400 epochs, early stop (patience 30) on validation loss, positive-class weight | `models/mlp.py` |

Reproduce: `make experiments`. Seeds: `configs/default.yaml` (`project.random_seed = 20261212`). Weights and
loss histories: `models/mlp_panel_*`. Training is seconds on CPU; nothing requires a GPU except embedding
(MPS ~2.5 min for 428,950 sentences).

Pitfalls seen in this project: validation with very few events (4) makes selection noisy (fixed-C
sensitivity reported); class weighting distorts probabilities (MLP Brier); fitting any transform on all
years leaks information (all transforms are fitted on training data).
