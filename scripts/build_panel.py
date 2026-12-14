"""Build the P2 XBRL bank panel (v3: v2 corrections after review round 1 plus round-2 fixes).

Usage: python scripts/build_panel.py

Corrections relative to v1 (see DECISIONS.md PROTOCOL-CHANGE-1..):
  * fiscal period of a 10-K = the SEC submissions `reportDate` of that accession (fallback: latest
    `Assets` instant not after filing; filings whose fallback year conflicts with the XBRL `fy` field
    are quarantined);
  * concept sets use ALL facts of the accession (no end-date filter);
  * 10-K only (10-KT transition reports excluded); monetary values restricted to unit USD;
  * Y1 uses NetIncomeLoss only (fallback concepts kept only for a sensitivity label y1_alt_concepts);
  * failure window truncated at the next 10-K filing date when a next 10-K exists;
  * label_observed_date recorded (next 10-K filing date or failure date);
  * eligibility is point-in-time: Deposits > 0 reported in the firm's own 10-K for t, and a 10-K for t−1;
  * renames: strict one-to-one value continuity + name similarity (possible renames stay drops);
  * peer-common drops and peer deviation use only peers whose 10-K for t was filed BEFORE the focal filing;
  * persistence: idiosyncratic drops at t−1 still absent at t (v2); the v1 raw definition is kept as
    `xbrl_persistent_drop_rate_raw` for sensitivity;
  * attrition audit for firm-years without a next 10-K.
Outputs: data/processed/panel_{concepts,drops,firm_years}.parquet, results/panel/attrition_audit.csv
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from silence_ai.ingestion.filings import get_submissions
from silence_ai.ingestion.sec_client import SECClient
from silence_ai.ingestion.xbrl import detect_renames, load_facts
from silence_ai.utilities.config import path

t0 = time.time()
CF = path("raw") / "sec" / "data.sec.gov" / "api" / "xbrl" / "companyfacts"
universe = pd.read_csv(path("metadata") / "panel_universe.csv")
universe = universe[universe["included"]]
links = pd.read_csv(path("metadata") / "failure_links.csv", parse_dates=["fail_date"])
fail_date = dict(zip(links["cik"], links["fail_date"]))
client = SECClient()

VARS = {  # variable -> (kind, candidate concepts in priority order); Y1 uses net_income_strict separately
    "assets": ("instant", ["Assets"]),
    "equity": ("instant", ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]),
    "deposits": ("instant", ["Deposits"]),
    "loans": ("instant", ["LoansAndLeasesReceivableNetReportedAmount",
                          "FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss",
                          "LoansAndLeasesReceivableNetOfDeferredIncome", "NotesReceivableNet",
                          "FinancingReceivableExcludingAccruedInterestBeforeAllowanceForCreditLoss",
                          "LoansAndLeasesReceivableGrossCarryingAmount"]),
    "net_income_strict": ("duration", ["NetIncomeLoss"]),
    "net_income": ("duration", ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]),
    "dps": ("duration", ["CommonStockDividendsPerShareDeclared", "CommonStockDividendsPerShareCashPaid"]),
}


def value(fa: pd.DataFrame, kind: str, concepts: list[str], period_end: pd.Timestamp) -> tuple[float, str]:
    for c in concepts:
        g = fa[(fa["concept"] == c) & (fa["end"] == period_end)]
        g = g[g["unit"].str.startswith("USD")]
        if kind == "instant":
            g = g[g["start"].isna()]
        else:
            g = g[g["start"].notna()]
            d = (g["end"] - g["start"]).dt.days
            g = g[(d > 330) & (d < 400)]
        if not g.empty:
            return float(g["val"].iloc[0]), c
    return np.nan, ""


concept_rows, drop_rows, fy_rows, quarantine = [], [], [], []
for n, cik in enumerate(universe["cik"].astype(int)):
    p = CF / f"CIK{cik:010d}.json"
    if not p.exists():
        continue
    facts = load_facts(p)
    if facts.empty:
        continue
    tk = facts[facts["form"] == "10-K"].copy()
    if tk.empty:
        continue
    try:
        _, subs = get_submissions(client, cik)
        rep = subs[subs["form"] == "10-K"].set_index("accessionNumber")
    except Exception:  # noqa: BLE001 - submissions unavailable: fall back to XBRL-derived period ends
        rep = pd.DataFrame(columns=["reportDate", "filingDate"])
    rows = []
    for accn, fa in tk.groupby("accn"):
        filed = fa["filed"].min()
        if accn in rep.index and pd.notna(rep.loc[accn, "reportDate"]):
            period_end, src = pd.Timestamp(rep.loc[accn, "reportDate"]), "submissions_reportDate"
            filed = pd.Timestamp(rep.loc[accn, "filingDate"]) if pd.notna(rep.loc[accn, "filingDate"]) else filed
        else:
            a = fa[(fa["concept"] == "Assets") & fa["start"].isna() & (fa["end"] <= filed)]
            if a.empty:
                quarantine.append({"cik": cik, "accn": accn, "reason": "no reportDate and no Assets instant"})
                continue
            period_end, src = a["end"].max(), "xbrl_assets_fallback"
            fy_field = fa["fy"].mode()
            if len(fy_field) and int(fy_field.iloc[0]) != period_end.year:
                quarantine.append({"cik": cik, "accn": accn, "reason": f"fallback year {period_end.year} != fy {int(fy_field.iloc[0])}"})
                continue
        rows.append({"cik": cik, "accn": accn, "filed": filed, "period_end": period_end, "period_source": src,
                     "fiscal_year": int(period_end.year), "fa": fa})
    if not rows:
        continue
    g = pd.DataFrame(rows).sort_values(["fiscal_year", "filed"]).drop_duplicates("fiscal_year", keep="first")
    sets = {r.accn: set(r.fa["concept"]) for r in g.itertuples()}
    recs = []
    for r in g.itertuples():
        rec = {"cik": cik, "fiscal_year": r.fiscal_year, "accn": r.accn, "filed": r.filed, "period_end": r.period_end,
               "period_source": r.period_source, "n_concepts": len(sets[r.accn])}
        for v, (kind, cands) in VARS.items():
            rec[v], rec[f"{v}_concept"] = value(r.fa, kind, cands, r.period_end)
        # v3 (review round 2): declared dividends per share only, plus the PRIOR fiscal year's declared
        # DPS as re-reported (split-adjusted) in this filing, used as the baseline for the dividend-cut label
        rec["dps_declared"], _ = value(r.fa, "duration", ["CommonStockDividendsPerShareDeclared"], r.period_end)
        dd = r.fa[(r.fa["concept"] == "CommonStockDividendsPerShareDeclared") & r.fa["start"].notna()
                  & r.fa["unit"].str.startswith("USD")]
        dur = (dd["end"] - dd["start"]).dt.days
        lag = (r.period_end - dd["end"]).dt.days
        prior = dd[(dur > 330) & (dur < 400) & (lag > 330) & (lag < 400)]
        rec["dps_declared_prior_restated"] = float(prior["val"].iloc[0]) if not prior.empty else np.nan
        recs.append(rec)
        for c in sets[r.accn]:
            concept_rows.append((cik, r.fiscal_year, r.accn, c))
    fy = pd.DataFrame(recs).sort_values("fiscal_year").reset_index(drop=True)
    by_year = {int(x.fiscal_year): x for x in fy.itertuples()}
    for x in fy.itertuples():
        prev = by_year.get(x.fiscal_year - 1)
        if prev is None:
            continue
        S0, S1 = sets[prev.accn], sets[x.accn]
        dropped, added = S0 - S1, S1 - S0
        conf, poss = detect_renames(tk, prev.accn, x.accn, dropped, added)
        for c in dropped:
            drop_rows.append((cik, x.fiscal_year, c, conf.get(c, ""), poss.get(c, "")))
    fy_rows.append(fy)
    if n % 100 == 0:
        print(f"{n}/{len(universe)} firms processed ({time.time()-t0:.0f}s)")

concepts = pd.DataFrame(concept_rows, columns=["cik", "fiscal_year", "accn", "concept"])
drops = pd.DataFrame(drop_rows, columns=["cik", "fiscal_year", "concept", "renamed_to", "possible_rename_to"])
fy = pd.concat(fy_rows, ignore_index=True).sort_values(["cik", "fiscal_year"]).reset_index(drop=True)
print(f"firm-years {len(fy)}, quarantined filings {len(quarantine)}, drops {len(drops)}")

# ---- eligibility FIRST (point-in-time): prior 10-K exists and own Deposits > 0 ----
prev_n = fy.assign(fiscal_year=fy["fiscal_year"] + 1).set_index(["cik", "fiscal_year"])["n_concepts"]
fy["n_concepts_prev"] = [prev_n.get((c, y), np.nan) for c, y in zip(fy["cik"], fy["fiscal_year"])]
fy["eligible"] = fy["n_concepts_prev"].notna() & (fy["deposits"] > 0)

# ---- peer-common drops (v3): rolling 365-day window of ELIGIBLE peers' latest filing transitions ----
# For a focal filing filed on date d, each other eligible firm contributes its most recent transition
# (t-1 -> t of that firm) whose 10-K was filed in [d - 365 days, d). This uses only information public
# before the focal filing, gives early filers a full peer set (previous season's transitions) and avoids
# the filing-lag asymmetry of a same-fiscal-year "earlier filers" rule (review round 2).
drops["is_renamed"] = drops["renamed_to"] != ""
cs = concepts.groupby(["cik", "fiscal_year"])["concept"].apply(set).to_dict()
real_drop = drops[~drops["is_renamed"]].groupby(["cik", "fiscal_year"])["concept"].apply(set).to_dict()
trans = fy[fy["eligible"]][["cik", "fiscal_year", "filed"]].sort_values("filed").reset_index(drop=True)
t_filed = trans["filed"].to_numpy()
WINDOW = np.timedelta64(365, "D")


def peer_transitions(cik: int, d) -> pd.DataFrame:
    lo, hi = np.searchsorted(t_filed, np.datetime64(d) - WINDOW, "left"), np.searchsorted(t_filed, np.datetime64(d), "left")
    w = trans.iloc[lo:hi]
    w = w[w["cik"] != cik]
    return w.drop_duplicates("cik", keep="last")  # latest transition per peer firm


filed_at = fy.set_index(["cik", "fiscal_year"])["filed"].to_dict()
peer_n, peer_share, peer_cache = [], [], {}
for r in drops.itertuples():
    key = (r.cik, r.fiscal_year)
    if key not in peer_cache:
        pt = peer_transitions(r.cik, filed_at[key])
        peer_cache[key] = [(cs.get((c, y - 1), set()), real_drop.get((c, y), set())) for c, y in zip(pt["cik"], pt["fiscal_year"])]
    peers = peer_cache[key]
    rep = [dset for prev_set, dset in peers if r.concept in prev_set]
    peer_n.append(len(rep))
    peer_share.append(sum(r.concept in dset for dset in rep) / len(rep) if rep else np.nan)
drops["peer_n_reporters_window"] = peer_n
drops["peer_share_dropped_window"] = peer_share
drops["is_peer_common"] = (~drops["is_renamed"]) & (drops["peer_n_reporters_window"] >= 3) & (drops["peer_share_dropped_window"] >= 0.5)
drops["is_idiosyncratic"] = (~drops["is_renamed"]) & (~drops["is_peer_common"])
drops["is_possible_rename"] = drops["possible_rename_to"] != ""

# ---- firm-year features ----
agg = drops.groupby(["cik", "fiscal_year"]).agg(n_dropped=("concept", "size"), n_renamed=("is_renamed", "sum"),
                                               n_peer_common=("is_peer_common", "sum"), n_idiosyncratic=("is_idiosyncratic", "sum"),
                                               n_possible_rename=("is_possible_rename", "sum"))
fy = fy.merge(agg, on=["cik", "fiscal_year"], how="left")
has_prev = fy["n_concepts_prev"].notna()
for col in ["n_dropped", "n_renamed", "n_peer_common", "n_idiosyncratic", "n_possible_rename"]:
    fy.loc[has_prev, col] = fy.loc[has_prev, col].fillna(0)
for k, col in [("xbrl_drop_rate", "n_dropped"), ("xbrl_renamed_rate", "n_renamed"), ("xbrl_peer_common_rate", "n_peer_common"),
               ("xbrl_idiosyncratic_drop_rate", "n_idiosyncratic")]:
    fy[k] = fy[col] / fy["n_concepts_prev"]
idio = drops[drops["is_idiosyncratic"]].groupby(["cik", "fiscal_year"])["concept"].apply(set).to_dict()
add_rate, pers_v2, pers_raw = [], [], []
for c, y in zip(fy["cik"], fy["fiscal_year"]):
    s0, s1, s_2 = cs.get((c, y - 1)), cs.get((c, y)), cs.get((c, y - 2))
    add_rate.append(len(s1 - s0) / len(s0) if (s0 and s1 is not None) else np.nan)
    if s_2 and s0 is not None and s1 is not None:
        pers_raw.append(len((s_2 - s0) - s1) / len(s_2))
        prev_idio = idio.get((c, y - 1), set())
        pers_v2.append(len(prev_idio - s1) / len(s_2))  # idiosyncratic drop at t-1 still absent at t
    else:
        pers_raw.append(np.nan)
        pers_v2.append(np.nan)
fy["xbrl_add_rate"] = add_rate
fy["xbrl_persistent_drop_rate"] = pers_v2
fy["xbrl_persistent_drop_rate_raw"] = pers_raw
# peer deviation (v3): idiosyncratic rate minus the median of eligible peers' latest transitions filed
# in the 365 days before the focal filing (>= 5 peers)
idio_rate = fy.set_index(["cik", "fiscal_year"])["xbrl_idiosyncratic_drop_rate"].to_dict()
dev = []
for r in fy.itertuples():
    if not r.eligible or pd.isna(r.xbrl_idiosyncratic_drop_rate):
        dev.append(np.nan)
        continue
    pt = peer_transitions(r.cik, r.filed)
    vals = [idio_rate.get((c, y)) for c, y in zip(pt["cik"], pt["fiscal_year"])]
    vals = [v for v in vals if v is not None and not pd.isna(v)]
    dev.append(max(0.0, r.xbrl_idiosyncratic_drop_rate - float(np.median(vals))) if len(vals) >= 5 else np.nan)
fy["xbrl_peer_deviation"] = dev

# ---- controls ----
fy["ln_assets"] = np.log(fy["assets"].where(fy["assets"] > 0))
fy["equity_to_assets"] = fy["equity"] / fy["assets"]
fy["roa"] = fy["net_income"] / fy["assets"]
fy["loans_to_deposits"] = fy["loans"] / fy["deposits"]
fy["filing_lag_days"] = (fy["filed"] - fy["period_end"]).dt.days
fy["history_ge_2"] = [float((c, y - 2) in filed_at) for c, y in zip(fy["cik"], fy["fiscal_year"])]
fy["loss_t"] = (fy["net_income"] < 0).astype(float).where(fy["net_income"].notna())
prev_assets = fy.assign(fiscal_year=fy["fiscal_year"] + 1).set_index(["cik", "fiscal_year"])["assets"]
fy["asset_growth"] = [a / prev_assets.get((c, y), np.nan) - 1 if pd.notna(a) else np.nan
                      for c, y, a in zip(fy["cik"], fy["fiscal_year"], fy["assets"])]

# ---- outcomes (labels only) ----
nxt = fy.set_index(["cik", "fiscal_year"])
y1, y1_alt, y2, has_next, failed, observed, y2_base_src, y2_obs = [], [], [], [], [], [], [], []
for r in fy.itertuples():
    k = (r.cik, r.fiscal_year + 1)
    nx = nxt.loc[k] if k in nxt.index else None
    fd = fail_date.get(r.cik)
    end = r.filed + pd.DateOffset(months=15)
    if nx is not None:
        end = min(end, nx["filed"])  # truncate at the next 10-K: no double counting across years
    fail = bool(fd is not None and pd.notna(r.filed) and r.filed < fd <= end)
    failed.append(fail)
    has_next.append(nx is not None)
    if fail:
        y1.append(1.0)
        y1_alt.append(1.0)
        observed.append(fd)
    else:
        y1.append(float(nx["net_income_strict"] < 0) if (nx is not None and pd.notna(nx["net_income_strict"])) else np.nan)
        y1_alt.append(float(nx["net_income"] < 0) if (nx is not None and pd.notna(nx["net_income"])) else np.nan)
        observed.append(nx["filed"] if nx is not None else pd.NaT)
    # v3 dividend cut: declared DPS only; baseline = year-t DPS as re-reported (split-adjusted) in the t+1
    # filing, falling back to the as-reported year-t value when the comparative is not tagged
    base = nx["dps_declared_prior_restated"] if (nx is not None and pd.notna(nx["dps_declared_prior_restated"])) else r.dps_declared
    y2.append(float(nx["dps_declared"] < 0.75 * base) if (nx is not None and pd.notna(base) and base > 0
                                                          and pd.notna(nx["dps_declared"])) else np.nan)
    y2_base_src.append("t+1 comparative" if (nx is not None and pd.notna(nx["dps_declared_prior_restated"])) else "year-t as reported")
    y2_obs.append(nx["filed"] if nx is not None else pd.NaT)
fy["y1_adverse"] = y1
fy["y1_alt_concepts"] = y1_alt
fy["y2_div_cut"] = y2
fy["y2_baseline_source"] = y2_base_src
fy["y2_label_observed_date"] = y2_obs
fy["has_next_10k"] = has_next
fy["failure_within_window"] = failed
fy["label_observed_date"] = observed
# ---- attrition audit: why is there no next 10-K? (submissions forms after the filing) ----
aud = []
miss = fy[fy["eligible"] & fy["fiscal_year"].between(2015, 2024) & ~fy["has_next_10k"] & ~fy["failure_within_window"]]
for cik, g in miss.groupby("cik"):
    try:
        _, subs = get_submissions(client, int(cik))
    except Exception:  # noqa: BLE001
        subs = pd.DataFrame(columns=["form", "filingDate"])
    for r in g.itertuples():
        later = subs[subs["filingDate"] > r.filed]
        forms = set(later["form"])
        if forms & {"DEFM14A", "DEFM14C", "PREM14A"}:
            reason = "merger proxy filed (likely acquisition)"
        elif forms & {"15-12B", "15-12G", "15-15D", "15F-12B"}:
            reason = "deregistered (Form 15)"
        elif forms & {"25-NSE", "25"}:
            reason = "delisted (Form 25)"
        elif "10-K" in forms:
            reason = "later 10-K exists (gap / fiscal-year mapping)"
        elif later.empty:
            reason = "no later filings"
        else:
            reason = "other / undetermined"
        aud.append({"cik": int(cik), "fiscal_year": int(r.fiscal_year), "filed": r.filed, "reason": reason})
nini = fy[fy["eligible"] & fy["fiscal_year"].between(2015, 2024) & fy["has_next_10k"] & fy["y1_adverse"].isna()]
for r in nini.itertuples():
    aud.append({"cik": int(r.cik), "fiscal_year": int(r.fiscal_year), "filed": r.filed,
                "reason": "next 10-K exists but does not tag annual NetIncomeLoss (Y1 missing; y1_alt_concepts may exist)"})
audit = pd.DataFrame(aud)
R = path("results") / "panel"
R.mkdir(parents=True, exist_ok=True)
audit.to_csv(R / "attrition_audit.csv", index=False)
pd.DataFrame(quarantine).to_csv(R / "quarantined_filings.csv", index=False)

out = path("processed")
concepts.to_parquet(out / "panel_concepts.parquet", index=False)
drops.to_parquet(out / "panel_drops.parquet", index=False)
fy.to_parquet(out / "panel_firm_years.parquet", index=False)
e = fy[fy["eligible"] & fy["fiscal_year"].between(2015, 2024)]
print(f"eligible 2015-2024: {len(e)} firm-years, {e['cik'].nunique()} firms; period source: {fy['period_source'].value_counts().to_dict()}")
print(f"drops {len(drops)} | renamed {drops['is_renamed'].mean():.1%} | possible renames {drops['is_possible_rename'].mean():.1%} | "
      f"peer-common {drops['is_peer_common'].mean():.1%} | idiosyncratic {drops['is_idiosyncratic'].mean():.1%}")
print("attrition reasons:", audit["reason"].value_counts().to_dict() if len(audit) else {})
print(f"done in {time.time()-t0:.0f}s")
