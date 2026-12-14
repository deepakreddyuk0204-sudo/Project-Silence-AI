"""PyTorch device selection: Apple MPS, CUDA, or CPU fallback."""

from __future__ import annotations


def select_device(preference: str = "auto") -> str:
    """Return a torch device string.

    preference: "auto" (MPS > CUDA > CPU), or an explicit "mps" / "cuda" / "cpu".
    An explicit choice that is unavailable falls back to CPU with a warning rather than failing.
    """
    import torch

    pref = (preference or "auto").lower()
    if pref == "cpu":
        return "cpu"
    if pref in ("auto", "mps") and torch.backends.mps.is_available():
        return "mps"
    if pref in ("auto", "cuda") and torch.cuda.is_available():
        return "cuda"
    if pref not in ("auto", "cpu"):
        import warnings

        warnings.warn(f"Requested device {pref!r} unavailable; using CPU.", stacklevel=2)
    return "cpu"
