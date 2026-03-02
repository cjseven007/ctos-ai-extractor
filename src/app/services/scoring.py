from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple, List, Dict

from app.schemas.ctos_full import CTOSReport
from app.schemas.scoring import ScoringResult, ScoreBreakdown


def _safe_div(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b == 0:
        return None
    return a / b


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _latest_year_financials(report: CTOSReport):
    """Pick the most recent year entry (assumes highlights_by_year contains multiple years)."""
    items = report.financials.highlights_by_year
    if not items:
        return None
    # Try to sort by year in the string "31-07-2016" / "31/07/2016" / etc.
    def year_key(s: str) -> int:
        # Best effort: last 4-digit year
        import re
        m = re.findall(r"(19|20)\d{2}", s)
        return int(m[-1]) if m else 0

    return sorted(items, key=lambda x: year_key(x.financial_year_end))[-1]


def _yoy_growth(curr: Optional[float], prev: Optional[float]) -> Optional[float]:
    if curr is None or prev is None or prev == 0:
        return None
    return (curr - prev) / prev  # e.g. 0.10 = +10%


def _get_revenue_pat_series(report: CTOSReport) -> Tuple[List[float], List[float]]:
    revs, pats = [], []
    for yr in report.financials.highlights_by_year:
        r = yr.income_statement.revenue
        p = yr.income_statement.profit_after_tax
        if r is not None:
            revs.append(r)
        if p is not None:
            pats.append(p)
    return revs, pats


def _trade_overdue_ratio(report: CTOSReport) -> Optional[float]:
    b = report.trade_reference.outstanding_by_bucket_rm
    vals = {k: (b.get(k) or 0.0) for k in b.keys()}
    total = sum(vals.values())
    if total <= 0:
        return None
    overdue_90 = vals["d91_120"] + vals["d121_150"] + vals["d151_180"] + vals["d180_plus"]
    return overdue_90 / total


def _arrears_severity(report: CTOSReport) -> Optional[float]:
    """
    Convert conduct_last_12m into a severity score:
    - average arrears code across all facilities & months
    """
    values = []
    for fac in report.credit_risk_signals.ccris_facilities:
        for x in fac.conduct_last_12m:
            if x is None:
                continue
            values.append(float(x))
    if not values:
        return None
    return sum(values) / len(values)


def _utilization(report: CTOSReport) -> Optional[float]:
    s = report.credit_risk_signals.ccris_summary
    return _safe_div(s.outstanding_as_borrower_rm, s.total_limit_as_borrower_rm)


def _legal_amount_total(report: CTOSReport) -> float:
    total = 0.0
    for c in report.legal_and_compliance.cases_defendant:
        if c.amount_rm:
            total += float(c.amount_rm)
    return total


def _company_age_years(reg_date: Optional[str]) -> Optional[float]:
    if not reg_date:
        return None
    import re
    from datetime import datetime

    # Try to find year
    m = re.findall(r"(19|20)\d{2}", reg_date)
    if not m:
        return None
    year = int(m[-1])
    now_year = datetime.now().year
    return float(max(0, now_year - year))


# -------------------------
# Score components
# -------------------------
def _score_financial_strength(report: CTOSReport, features: Dict[str, Optional[float]], reasons: List[str]) -> float:
    """
    40 pts:
    - Revenue trend (10)
    - Profitability & PAT trend (15)
    - Liquidity (7)
    - Leverage/charges (8)
    """
    pts = 0.0

    # Latest year for ratios and raw numbers
    latest = _latest_year_financials(report)
    if not latest:
        reasons.append("Missing financial highlights table → Financial Strength score reduced.")
        return 10.0  # partial baseline

    bs = latest.balance_sheet
    is_ = latest.income_statement

    # Liquidity
    current_ratio = _safe_div(bs.current_assets, bs.current_liabilities)
    features["current_ratio_calc"] = current_ratio
    if current_ratio is None and latest.ratios_given.current_ratio is not None:
        current_ratio = latest.ratios_given.current_ratio
        features["current_ratio_used"] = current_ratio

    if current_ratio is not None:
        if current_ratio >= 1.5:
            pts += 7
        elif current_ratio >= 1.2:
            pts += 5
        elif current_ratio >= 1.0:
            pts += 3
        else:
            pts += 1
            reasons.append(f"Low liquidity (current ratio {current_ratio:.2f}).")
    else:
        pts += 2
        reasons.append("Liquidity ratio unavailable.")

    # Profitability: net margin
    net_margin = _safe_div(is_.profit_after_tax, is_.revenue)
    features["net_margin"] = net_margin
    if net_margin is not None:
        if net_margin >= 0.08:
            pts += 10
        elif net_margin >= 0.04:
            pts += 7
        elif net_margin >= 0.01:
            pts += 4
        else:
            pts += 1
            reasons.append("Very low profit margin.")
    else:
        pts += 3

    # PAT trend (YoY if possible)
    years = report.financials.highlights_by_year
    pat_growth = None
    if len(years) >= 2:
        # sort by detected year
        import re

        def year_key(s: str) -> int:
            m = re.findall(r"(19|20)\d{2}", s)
            return int(m[-1]) if m else 0

        ys = sorted(years, key=lambda x: year_key(x.financial_year_end))
        p0 = ys[-2].income_statement.profit_after_tax
        p1 = ys[-1].income_statement.profit_after_tax
        pat_growth = _yoy_growth(p1, p0)
    features["pat_yoy"] = pat_growth

    if pat_growth is not None:
        if pat_growth >= 0.10:
            pts += 5
        elif pat_growth >= 0.0:
            pts += 3
        else:
            pts += 1
            reasons.append("Profit after tax declining YoY.")
    else:
        pts += 2

    # Revenue trend (YoY)
    rev_growth = None
    if len(years) >= 2:
        import re

        def year_key(s: str) -> int:
            m = re.findall(r"(19|20)\d{2}", s)
            return int(m[-1]) if m else 0

        ys = sorted(years, key=lambda x: year_key(x.financial_year_end))
        r0 = ys[-2].income_statement.revenue
        r1 = ys[-1].income_statement.revenue
        rev_growth = _yoy_growth(r1, r0)
    features["revenue_yoy"] = rev_growth

    if rev_growth is not None:
        if rev_growth >= 0.10:
            pts += 10
        elif rev_growth >= 0.0:
            pts += 7
        elif rev_growth >= -0.10:
            pts += 4
        else:
            pts += 1
            reasons.append("Revenue declining significantly YoY.")
    else:
        pts += 5

    # Leverage (Debt/Equity) + Charges/Assets
    debt_to_equity = _safe_div(bs.total_liabilities, bs.net_worth)
    features["debt_to_equity"] = debt_to_equity
    if debt_to_equity is not None:
        if debt_to_equity <= 1.0:
            pts += 6
        elif debt_to_equity <= 2.0:
            pts += 4
        elif debt_to_equity <= 3.0:
            pts += 2
            reasons.append("High leverage (Debt/Equity above 2).")
        else:
            pts += 1
            reasons.append("Very high leverage (Debt/Equity above 3).")
    else:
        pts += 2

    charges = report.ownership_and_governance.total_company_charges_rm
    charges_to_assets = _safe_div(charges, bs.total_assets)
    features["charges_to_assets"] = charges_to_assets
    if charges_to_assets is not None and charges_to_assets > 0.6:
        reasons.append("High encumbrance: company charges are large relative to assets.")

    # Ensure within 0..40
    return _clamp(pts, 0, 40)


def _score_banking_behaviour(report: CTOSReport, features: Dict[str, Optional[float]], reasons: List[str]) -> float:
    """
    25 pts:
    - Utilization (10)
    - Arrears severity (10)
    - Credit application pressure (5)
    """
    pts = 0.0

    util = _utilization(report)
    features["utilization"] = util
    if util is not None:
        if util <= 0.4:
            pts += 10
        elif util <= 0.6:
            pts += 8
        elif util <= 0.8:
            pts += 5
            reasons.append("Moderate credit utilization (above 60%).")
        else:
            pts += 2
            reasons.append("High credit utilization (above 80%).")
    else:
        pts += 4

    arrears = _arrears_severity(report)
    features["arrears_severity_avg"] = arrears
    if arrears is not None:
        if arrears <= 0.2:
            pts += 10
        elif arrears <= 1.0:
            pts += 7
        elif arrears <= 2.0:
            pts += 4
            reasons.append("Some arrears signals in CCRIS conduct.")
        else:
            pts += 1
            reasons.append("Frequent arrears signals in CCRIS conduct.")
    else:
        pts += 4

    # Credit applications pressure
    apps_total = report.credit_risk_signals.bnm_summary.credit_applications_12m_total
    features["credit_apps_12m_total"] = apps_total
    if apps_total is not None:
        if apps_total <= 1:
            pts += 5
        elif apps_total <= 3:
            pts += 3
        else:
            pts += 1
            reasons.append("High recent credit application activity.")
    else:
        pts += 2

    return _clamp(pts, 0, 25)


def _score_legal_negative_events(report: CTOSReport, features: Dict[str, Optional[float]], reasons: List[str]) -> float:
    """
    25 pts:
    - Legal action + cases (10)
    - Litigation amount (7)
    - Dishonoured cheques (8)
    """
    pts = 25.0  # start full and deduct (easier for negatives)

    # Legal action taken flag (Y/N)
    legal_action = (report.credit_risk_signals.ccris_summary.legal_action_taken or "").strip().upper()
    features["legal_action_taken_flag"] = 1.0 if legal_action == "Y" else 0.0
    if legal_action == "Y":
        pts -= 6
        reasons.append("Legal action taken flag present in CCRIS summary.")

    # Cases count & amount
    case_count = len(report.legal_and_compliance.cases_defendant)
    features["legal_cases_defendant_count"] = float(case_count)
    if case_count >= 3:
        pts -= 6
        reasons.append("Multiple legal cases as defendant.")
    elif case_count == 2:
        pts -= 4
    elif case_count == 1:
        pts -= 2

    lit_amt = _legal_amount_total(report)
    features["legal_cases_total_amount_rm"] = float(lit_amt)
    if lit_amt >= 500_000:
        pts -= 6
        reasons.append("High total litigation amount.")
    elif lit_amt >= 100_000:
        pts -= 4
    elif lit_amt >= 10_000:
        pts -= 2

    # Dishonoured cheques
    dcheqs = report.credit_risk_signals.dishonoured_cheques
    dcount = len(dcheqs)
    features["dishonoured_cheque_count"] = float(dcount)
    if dcount >= 3:
        pts -= 8
        reasons.append("Multiple dishonoured cheque records.")
    elif dcount == 2:
        pts -= 6
        reasons.append("Dishonoured cheque records present.")
    elif dcount == 1:
        pts -= 4
        reasons.append("Dishonoured cheque record present.")

    # Trade overdue >90 ratio as extra penalty inside this category
    overdue_ratio = _trade_overdue_ratio(report)
    features["trade_overdue_over_90_ratio"] = overdue_ratio
    if overdue_ratio is not None and overdue_ratio > 0.30:
        pts -= 3
        reasons.append("Trade reference shows significant overdue amounts (>90 days).")

    return _clamp(pts, 0, 25)


def _score_governance(report: CTOSReport, features: Dict[str, Optional[float]], reasons: List[str]) -> float:
    """
    10 pts:
    - Company age + status (5)
    - Ownership concentration + board size/stability (5)
    """
    pts = 0.0

    age = _company_age_years(report.company_identity.registration_date)
    features["company_age_years"] = age
    if age is not None:
        if age >= 10:
            pts += 4
        elif age >= 5:
            pts += 3
        elif age >= 2:
            pts += 2
        else:
            pts += 1
            reasons.append("Very young company (higher uncertainty).")
    else:
        pts += 2

    status = (report.company_identity.company_status or "").lower()
    if status:
        if "exist" in status or "active" in status:
            pts += 1
        elif "exit" in status or "winding" in status or "dorm" in status:
            pts += 0
            reasons.append(f"Company status indicates potential risk ({report.company_identity.company_status}).")
        else:
            pts += 0.5

    # Ownership concentration (top 1)
    top1 = 0.0
    for sh in report.ownership_and_governance.shareholders:
        if sh.percent is not None:
            top1 = max(top1, float(sh.percent))
    features["top1_shareholder_percent"] = top1 if top1 > 0 else None

    if top1 >= 60:
        pts += 0.5
        reasons.append("High ownership concentration (top shareholder ≥60%).")
    elif top1 >= 40:
        pts += 1.0
    elif top1 > 0:
        pts += 1.5
    else:
        pts += 1.0

    # Directors count
    dcount = len(report.ownership_and_governance.directors)
    features["director_count"] = float(dcount)
    if dcount >= 3:
        pts += 3.0
    elif dcount == 2:
        pts += 2.0
    elif dcount == 1:
        pts += 1.0
        reasons.append("Only 1 director listed (governance concentration).")
    else:
        pts += 1.0

    return _clamp(pts, 0, 10)


# -------------------------
# Credit limit recommendation
# -------------------------
def _credit_limit_rm(
    report: CTOSReport,
    score: float,
    features: Dict[str, Optional[float]],
    reasons: List[str],
) -> float:
    """
    BaseLimit = min(0.02*Revenue, 0.15*NetWorth)
    multipliers based on score & risk flags
    caps based on leverage/charges
    """
    latest = _latest_year_financials(report)
    revenue = None
    net_worth = None
    total_assets = None
    total_liab = None

    if latest:
        revenue = latest.income_statement.revenue
        net_worth = latest.balance_sheet.net_worth
        total_assets = latest.balance_sheet.total_assets
        total_liab = latest.balance_sheet.total_liabilities

    features["revenue_latest"] = revenue
    features["net_worth_latest"] = net_worth

    if revenue is None or net_worth is None:
        # fallback to snapshot if available
        if revenue is None:
            revenue = report.financials.snapshot.revenue_rm
        if net_worth is None and latest:
            net_worth = latest.balance_sheet.net_worth

    if revenue is None or net_worth is None:
        reasons.append("Insufficient financial data for limit model → defaulting to conservative credit limit.")
        return 10_000.0

    base = min(0.02 * revenue, 0.15 * net_worth)
    features["base_limit_rm"] = base

    # Score multiplier
    if score >= 85:
        mult = 1.0
    elif score >= 70:
        mult = 0.7
    elif score >= 55:
        mult = 0.4
    else:
        mult = 0.1
    features["mult_score"] = mult

    # Stress penalties
    # Dishonoured cheques
    if len(report.credit_risk_signals.dishonoured_cheques) > 0:
        mult *= 0.6
        features["mult_dcheq"] = 0.6

    # Legal action flag or cases
    legal_action = (report.credit_risk_signals.ccris_summary.legal_action_taken or "").strip().upper() == "Y"
    if legal_action or len(report.legal_and_compliance.cases_defendant) > 0:
        mult *= 0.7
        features["mult_legal"] = 0.7

    # Utilization > 80%
    util = _utilization(report)
    if util is not None and util > 0.8:
        mult *= 0.8
        features["mult_util"] = 0.8

    # Trade overdue >90 >30%
    overdue_ratio = _trade_overdue_ratio(report)
    if overdue_ratio is not None and overdue_ratio > 0.30:
        mult *= 0.7
        features["mult_trade_overdue"] = 0.7

    proposed = base * mult
    features["limit_after_mult_rm"] = proposed

    # Hard caps
    # leverage cap if Debt/Equity > 2.5 -> limit <= 0.05*NetWorth
    debt_to_equity = None
    if latest:
        debt_to_equity = _safe_div(total_liab, net_worth)
    if debt_to_equity is not None and debt_to_equity > 2.5:
        cap = 0.05 * net_worth
        proposed = min(proposed, cap)
        features["cap_leverage_rm"] = cap

    # charges cap if Charges/Assets > 0.6 -> limit <= 0.01*Revenue
    charges = report.ownership_and_governance.total_company_charges_rm
    charges_to_assets = _safe_div(charges, total_assets) if latest else None
    if charges_to_assets is not None and charges_to_assets > 0.6:
        cap = 0.01 * revenue
        proposed = min(proposed, cap)
        features["cap_charges_rm"] = cap

    # Never negative
    return max(0.0, proposed)


# -------------------------
# Public API
# -------------------------
def score_ctos_report(report: CTOSReport) -> ScoringResult:
    reasons: List[str] = []
    features: Dict[str, Optional[float]] = {}

    fin = _score_financial_strength(report, features, reasons)
    bank = _score_banking_behaviour(report, features, reasons)
    legal = _score_legal_negative_events(report, features, reasons)
    gov = _score_governance(report, features, reasons)

    total = float(_clamp(fin + bank + legal + gov, 0, 100))

    # band
    if total >= 85:
        band = "APPROVE"
    elif total >= 70:
        band = "APPROVE_WITH_CONDITIONS"
    elif total >= 55:
        band = "REVIEW"
    else:
        band = "REJECT"

    limit_rm = float(_credit_limit_rm(report, total, features, reasons))

    breakdown = ScoreBreakdown(
        financial_strength=float(fin),
        banking_behaviour=float(bank),
        legal_negative_events=float(legal),
        governance=float(gov),
    )

    # keep top reasons (avoid spam)
    reasons_clean = []
    seen = set()
    for r in reasons:
        r = r.strip()
        if not r or r in seen:
            continue
        seen.add(r)
        reasons_clean.append(r)
    reasons_clean = reasons_clean[:10]

    return ScoringResult(
        score=total,
        band=band,  # type: ignore
        credit_limit_rm=limit_rm,
        breakdown=breakdown,
        reasons=reasons_clean,
        features=features,
    )