"""Stage-1 automated relevance pre-screen of literature candidates (transparent keyword rules).

Writes research/screening/stage1_screen.csv with a relevance score and an automatic decision.
Stage 2 (title/abstract screening by the AI assistant, decisions + reasons) is recorded separately in
research/screening/stage2_decisions.csv and summarised in research/systematic_search_protocol.md.
"""

import pandas as pd

from silence_ai.utilities.config import ROOT

DOMAIN = [r"disclos", r"10-k", r"annual report", r"risk factor", r"textual", r"md&a", r"management discussion",
          r"voluntary", r"omission", r"omit", r"silence", r"guidance", r"xbrl", r"bank failure", r"bankruptcy",
          r"distress", r"finbert", r"financial sentiment", r"sentence embed", r"semantic similar", r"information asymmetr",
          r"natural language inference", r"readability", r"boilerplate", r"lazy prices", r"text as data", r"financial report",
          r"earnings call", r"10-q", r"sec filing", r"bank", r"credit risk", r"default predict", r"language model",
          r"transparen", r"withhold", r"proprietary cost", r"signal", r"agency"]
FIN = [r"firm", r"compan", r"corporat", r"financ", r"account", r"bank", r"invest", r"market", r"sec\b", r"stock",
       r"audit", r"earn", r"annual report"]
NLP = [r"text", r"language", r"semantic", r"nlp", r"embedding", r"transformer", r"bert", r"sentence"]
OFF = [r"\bpatient", r"clinical", r"cancer", r"tumou?r", r"protein", r"gene\b", r"covid-19 vaccine", r"species",
       r"\bsoil", r"medical", r"nurs", r"surg", r"hospital", r"school", r"student", r"pupil"]

c = pd.read_csv(ROOT / "research/search_logs/candidates.csv")
txt = (c["title"].fillna("") + " " + c["abstract"].fillna("")).str.lower()
c["score_domain"] = sum(txt.str.contains(p, regex=True).astype(int) for p in DOMAIN)
c["is_fin"] = sum(txt.str.contains(p, regex=True).astype(int) for p in FIN) > 0
c["is_nlp"] = sum(txt.str.contains(p, regex=True).astype(int) for p in NLP) > 0
c["is_off"] = sum(c["title"].fillna("").str.lower().str.contains(p, regex=True).astype(int) for p in OFF) > 0
c["auto_decision"] = "pass"
c.loc[c["is_off"], "auto_decision"] = "exclude_E1_off_domain"
c.loc[(c["auto_decision"] == "pass") & ~(c["is_fin"] | c["is_nlp"]), "auto_decision"] = "exclude_E1_off_domain"
c.loc[(c["auto_decision"] == "pass") & (c["score_domain"] == 0), "auto_decision"] = "exclude_E5_no_domain_terms"
c.loc[c["title"].isna() | (c["title"].str.len() < 8), "auto_decision"] = "exclude_E2_no_metadata"
c["priority"] = c["score_domain"] * 2 + c["n_hits"] + (c["citations"].fillna(0).clip(upper=2000) / 400)
c = c.sort_values("priority", ascending=False)
c.to_csv(ROOT / "research/screening/stage1_screen.csv", index=False)
print(c["auto_decision"].value_counts().to_string())
