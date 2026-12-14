"""XBRL numerical disclosures from the SEC company-facts API.

``https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`` lists every XBRL fact a
registrant has filed. Each filing's report of a fact appears as a separate entry carrying that
filing's accession number (``accn``), so the set of concepts *reported in a given 10-K* — and the
values *as originally reported* in it — can be reconstructed point-in-time without using later
restatements.

This module provides
* ``load_facts``           long DataFrame of us-gaap facts (+dei for metadata);
* ``tenk_filings``         10-K accessions with fiscal year and filing date, from the facts;
* ``concept_sets``         concepts reported per 10-K accession;
* ``detect_renames``       dropped concepts whose values continue under a newly added concept;
* ``filing_values``        financial values for a filing's own fiscal period, as reported.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

FACT_COLS = ["taxonomy", "concept", "unit", "start", "end", "val", "accn", "fy", "fp", "form", "filed", "frame"]


def load_facts(p: Path, taxonomies: tuple[str, ...] = ("us-gaap",)) -> pd.DataFrame:
    js = json.loads(Path(p).read_bytes())
    rows = []
    for tax in taxonomies:
        for concept, d in (js.get("facts", {}).get(tax) or {}).items():
            for unit, facts in d.get("units", {}).items():
                for f in facts:
                    rows.append((tax, concept, unit, f.get("start"), f.get("end"), f.get("val"), f.get("accn"),
                                 f.get("fy"), f.get("fp"), f.get("form"), f.get("filed"), f.get("frame")))
    df = pd.DataFrame(rows, columns=FACT_COLS)
    if df.empty:
        return df
    df["end"] = pd.to_datetime(df["end"], errors="coerce")
    df["start"] = pd.to_datetime(df["start"], errors="coerce")
    df["filed"] = pd.to_datetime(df["filed"], errors="coerce")
    df["cik"] = int(js.get("cik", 0))
    return df


def tenk_filings(facts: pd.DataFrame) -> pd.DataFrame:
    """Original 10-K filings present in the facts, with fiscal year (= year of the latest period end
    reported in the filing) and filing date."""
    f = facts[facts["form"].isin(["10-K", "10-KT"])]
    if f.empty:
        return pd.DataFrame(columns=["accn", "filed", "period_end", "fiscal_year", "n_concepts"])
    g = f.groupby("accn").agg(filed=("filed", "min"), period_end=("end", "max"),
                              n_concepts=("concept", "nunique")).reset_index()
    g["fiscal_year"] = g["period_end"].dt.year
    # If a fiscal year appears twice (rare: re-filed 10-K), keep the earliest filing (point-in-time).
    g = g.sort_values(["fiscal_year", "filed"]).drop_duplicates("fiscal_year", keep="first")
    return g.reset_index(drop=True)


def concept_sets(facts: pd.DataFrame, accns: list[str]) -> dict[str, set[str]]:
    sub = facts[facts["accn"].isin(accns)]
    return {a: set(g["concept"]) for a, g in sub.groupby("accn")} | {a: set() for a in accns if a not in set(sub["accn"])}


def camel_tokens(name: str) -> set[str]:
    """Split an XBRL concept name into lowercase camel-case tokens."""
    return {t.lower() for t in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)}


def detect_renames(facts: pd.DataFrame, acc_prev: str, acc_cur: str, dropped: set[str], added: set[str],
                   rel_tol: float = 0.005, min_abs: float = 1e5, min_name_sim: float = 0.60,
                   min_name_sim_multi: float = 0.50) -> tuple[dict, dict]:
    """Identify dropped concepts that continue under a newly added concept (v2, strict).

    Evidence required (all): same unit (USD-denominated monetary values only), same period
    (identical start and end, i.e. same period type), |value| >= ``min_abs`` and values equal within
    ``rel_tol``. Then a pair is a *confirmed* rename if the concept names are similar (camel-case token
    Jaccard >= ``min_name_sim``, or >= ``min_name_sim_multi`` when values match for >= 2 distinct
    periods); otherwise it is only a *possible* rename and stays counted as a drop. (v3 thresholds after
    review round 2: v2's 0.25 admitted different measures, e.g. unrealised-loss age buckets matched to
    maturity buckets with an equal comparative value.) Assignment is one-to-one (greedy by evidence).

    Returns (confirmed: {old: new}, possible: {old: new}).
    """
    if not dropped or not added:
        return {}, {}
    prev = facts[(facts["accn"] == acc_prev) & facts["concept"].isin(dropped)]
    cur = facts[(facts["accn"] == acc_cur) & facts["concept"].isin(added)]
    if prev.empty or cur.empty:
        return {}, {}
    key_cols = ["unit", "end", "start_key"]
    prev = prev.assign(start_key=prev["start"].astype(str))
    cur = cur.assign(start_key=cur["start"].astype(str))
    prev = prev[prev["unit"].eq("USD")]
    cur = cur[cur["unit"].eq("USD")]
    m = prev.merge(cur, on=key_cols, suffixes=("_p", "_c"))
    if m.empty:
        return {}, {}
    vp, vc = m["val_p"].astype(float), m["val_c"].astype(float)
    m = m[(vp.abs() >= min_abs) & ((vp - vc).abs() <= rel_tol * vp.abs())]
    if m.empty:
        return {}, {}
    cand = m.groupby(["concept_p", "concept_c"]).apply(lambda g: g[["end", "start_key"]].drop_duplicates().shape[0],
                                                     include_groups=False).rename("n_periods").reset_index()
    cand["name_sim"] = [len(camel_tokens(a) & camel_tokens(b)) / max(len(camel_tokens(a) | camel_tokens(b)), 1)
                        for a, b in zip(cand["concept_p"], cand["concept_c"])]
    cand["confirmed"] = (cand["name_sim"] >= min_name_sim) | ((cand["n_periods"] >= 2) & (cand["name_sim"] >= min_name_sim_multi))
    cand = cand.sort_values(["confirmed", "n_periods", "name_sim"], ascending=False)
    used_old, used_new, confirmed, possible = set(), set(), {}, {}
    for r in cand.itertuples():
        if r.concept_p in used_old or r.concept_c in used_new:
            continue
        used_old.add(r.concept_p)
        used_new.add(r.concept_c)
        (confirmed if r.confirmed else possible)[r.concept_p] = r.concept_c
    return confirmed, possible


DURATION = {"NetIncomeLoss", "InterestExpense", "Revenues", "ProvisionForLoanLeaseAndOtherLosses",
            "ProvisionForLoanAndLeaseLosses", "InterestAndDividendIncomeOperating", "NoninterestIncome",
            "NoninterestExpense", "CommonStockDividendsPerShareDeclared", "InterestIncomeExpenseNet"}
INSTANT = {"Assets", "Liabilities", "StockholdersEquity", "Deposits", "LoansAndLeasesReceivableNetReportedAmount",
           "LoansAndLeasesReceivableNetOfDeferredIncome", "FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss",
           "NotesReceivableNet", "Goodwill", "CashAndCashEquivalentsAtCarryingValue", "AvailableForSaleSecuritiesDebtSecurities",
           "HeldToMaturitySecurities", "LongTermDebt"}


def filing_values(facts: pd.DataFrame, accn: str, period_end: pd.Timestamp, concepts: list[str]) -> dict[str, float]:
    """Values for the filing's own fiscal period, as reported in that filing (no restatements).

    Instant concepts: value at ``period_end``. Duration concepts: the ~12-month period ending at
    ``period_end``. Returns NaN when not reported.
    """
    sub = facts[(facts["accn"] == accn) & facts["concept"].isin(concepts) & (facts["end"] == period_end)]
    out = {}
    for c in concepts:
        g = sub[sub["concept"] == c]
        if c in DURATION or (not g.empty and g["start"].notna().any() and c not in INSTANT):
            g = g[g["start"].notna()]
            if not g.empty:
                days = (g["end"] - g["start"]).dt.days
                g = g[(days > 330) & (days < 400)]
        else:
            g = g[g["start"].isna()]
        if g.empty:
            out[c] = np.nan
        else:
            # Prefer the USD (or USD/shares) unit; take the first (facts are de-duplicated per filing).
            usd = g[g["unit"].str.startswith("USD")]
            out[c] = float((usd if not usd.empty else g)["val"].iloc[0])
    return out
