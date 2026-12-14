"""Unit tests for XBRL helpers (SYNTHETIC facts)."""
import pandas as pd

from silence_ai.ingestion.xbrl import detect_renames, tenk_filings


def facts():
    rows = [
        # filing A (FY2019) reports OldAllowance for 2019-12-31
        ("us-gaap", "AllowanceForLoanLosses", "USD", None, "2019-12-31", 500000.0, "A", 2019, "FY", "10-K", "2020-02-20", None),
        ("us-gaap", "Assets", "USD", None, "2019-12-31", 1000000.0, "A", 2019, "FY", "10-K", "2020-02-20", None),
        # filing B (FY2020) reports NewAllowance for 2020 and the 2019 comparative with the same value
        ("us-gaap", "AllowanceForLoanLossesNet", "USD", None, "2020-12-31", 700000.0, "B", 2020, "FY", "10-K", "2021-02-20", None),
        ("us-gaap", "AllowanceForLoanLossesNet", "USD", None, "2019-12-31", 500000.0, "B", 2020, "FY", "10-K", "2021-02-20", None),
        ("us-gaap", "Assets", "USD", None, "2020-12-31", 1100000.0, "B", 2020, "FY", "10-K", "2021-02-20", None),
        ("us-gaap", "DroppedMetric", "USD", None, "2019-12-31", 420000.0, "A", 2019, "FY", "10-K", "2020-02-20", None),
    ]
    df = pd.DataFrame(rows, columns=["taxonomy", "concept", "unit", "start", "end", "val", "accn", "fy", "fp", "form", "filed", "frame"])
    for c in ("start", "end", "filed"):
        df[c] = pd.to_datetime(df[c])
    return df


def test_rename_detected_by_value_continuity_and_name_similarity():
    conf, poss = detect_renames(facts(), "A", "B", {"AllowanceForLoanLosses", "DroppedMetric"}, {"AllowanceForLoanLossesNet"})
    assert conf == {"AllowanceForLoanLosses": "AllowanceForLoanLossesNet"} and poss == {}


def test_value_match_without_name_similarity_is_only_possible_rename():
    f = facts()
    f.loc[f["concept"] == "AllowanceForLoanLossesNet", "concept"] = "UnrelatedConceptName"
    conf, poss = detect_renames(f, "A", "B", {"AllowanceForLoanLosses"}, {"UnrelatedConceptName"})
    assert conf == {} and poss == {"AllowanceForLoanLosses": "UnrelatedConceptName"}


def test_small_values_never_count_as_renames():
    f = facts()
    f["val"] = f["val"] / 1e5  # below the materiality floor
    conf, poss = detect_renames(f, "A", "B", {"AllowanceForLoanLosses"}, {"AllowanceForLoanLossesNet"})
    assert conf == {} and poss == {}


def test_tenk_filings_fiscal_year():
    t = tenk_filings(facts())
    assert list(t["fiscal_year"]) == [2019, 2020]


def test_review_round2_false_rename_pairs_are_not_confirmed():
    """Regression: pairs reported by the round-2 reviewers must not be confirmed renames."""
    from silence_ai.ingestion.xbrl import camel_tokens
    bad = [("AvailableForSaleSecuritiesContinuousUnrealizedLossPositionLessThanTwelveMonthsFairValue",
            "AvailableForSaleSecuritiesDebtMaturitiesWithinOneYearFairValue"),
           ("AvailableForSaleSecuritiesContinuousUnrealizedLossPositionTwelveMonthsOrLongerFairValue",
            "AvailableForSaleSecuritiesDebtMaturitiesAfterOneThroughFiveYearsFairValue"),
           ("ContractualObligationDueInFourthYear", "HeldToMaturitySecuritiesContinuousUnrealizedLossPositionFairValue")]
    good = [("InterestPaid", "InterestPaidNet"),
            ("NetCashProvidedByUsedInFinancingActivitiesContinuingOperations", "NetCashProvidedByUsedInFinancingActivities"),
            ("AvailableForSaleSecuritiesContinuousUnrealizedLossPositionLessThanTwelveMonthsFairValue",
             "DebtSecuritiesAvailableForSaleContinuousUnrealizedLossPositionLessThan12Months")]
    sim = lambda a, b: len(camel_tokens(a) & camel_tokens(b)) / len(camel_tokens(a) | camel_tokens(b))  # noqa: E731
    assert all(sim(a, b) < 0.5 for a, b in bad)
    assert all(sim(a, b) >= 0.6 for a, b in good)
