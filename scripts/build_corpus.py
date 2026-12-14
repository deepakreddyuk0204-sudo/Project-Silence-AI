"""Build the disclosure corpus (filings, risk-factor units, sentences) from downloaded filings.

Usage: python scripts/build_corpus.py [--tag pilot]
Outputs: data/interim/corpus_<tag>/{filings,units,sentences}.parquet
"""
import argparse

import pandas as pd

from silence_ai.corporate_memory.corpus import build_corpus
from silence_ai.utilities.config import path

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="pilot")
a = ap.parse_args()
suffix = "" if a.tag == "pilot" else f"_{a.tag}"
meta = path("metadata")
docs = pd.read_csv(meta / f"documents_manifest{suffix}.csv")
fil = pd.read_csv(meta / f"filings_manifest{suffix}.csv")
tables = build_corpus(docs, fil, path("interim") / f"corpus_{a.tag}")
for k, v in tables.items():
    print(k, v.shape)
