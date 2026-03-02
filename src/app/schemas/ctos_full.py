from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Literal


# -------------------------
# Meta
# -------------------------
class ReportMeta(BaseModel):
    report_no: Optional[str] = None
    report_datetime: Optional[str] = None
    attention: Optional[str] = None
    account: Optional[str] = None


# -------------------------
# Identity
# -------------------------
class PreviousNameChange(BaseModel):
    name: str
    date_changed: Optional[str] = None


class CompanyIdentity(BaseModel):
    company_name: Optional[str] = None
    ssm_number: Optional[str] = None
    registration_date: Optional[str] = None
    company_status: Optional[str] = None
    business_sector: Optional[str] = None
    registered_address: Optional[str] = None
    business_address: Optional[str] = None
    ref_no: Optional[str] = None

    previous_name_changes: List[PreviousNameChange] = Field(default_factory=list)

    financial_year_end: Optional[str] = None
    auditor_name: Optional[str] = None
    auditor_address: Optional[str] = None
    unqualified_reports: Optional[str] = None  # "Y"/"N"
    consolidated_accounts: Optional[str] = None  # "Y"/"N"


# -------------------------
# Ownership & Governance
# -------------------------
class ShareType(BaseModel):
    type: str
    number_of_shares: Optional[float] = None
    nominal_value_sen: Optional[float] = None
    other_than_cash: Optional[float] = None
    total_issue_capital_rm: Optional[float] = None


class ShareCapital(BaseModel):
    authorised_capital_rm: Optional[float] = None
    paid_up_capital_rm: Optional[float] = None
    share_types: List[ShareType] = Field(default_factory=list)


class Director(BaseModel):
    name: str
    id_no: Optional[str] = None
    designation: Optional[str] = None
    appointment_date: Optional[str] = None
    resignation_date: Optional[str] = None


class Shareholder(BaseModel):
    name: str
    id_no: Optional[str] = None
    shares: Optional[float] = None
    percent: Optional[float] = None


class CompanyCharge(BaseModel):
    amount_rm: Optional[float] = None
    created_date: Optional[str] = None
    status: Optional[str] = None  # e.g. "S", "U", "R", "P"
    chargee: Optional[str] = None


class RelatedCompany(BaseModel):
    name: str
    cr_br_no: Optional[str] = None
    paid_up_capital_rm: Optional[float] = None
    shareholding_percent: Optional[float] = None


class OwnershipAndGovernance(BaseModel):
    share_capital: ShareCapital = Field(default_factory=ShareCapital)
    directors: List[Director] = Field(default_factory=list)
    shareholders: List[Shareholder] = Field(default_factory=list)

    company_charges: List[CompanyCharge] = Field(default_factory=list)
    total_company_charges_rm: Optional[float] = None

    related_companies: List[RelatedCompany] = Field(default_factory=list)


# -------------------------
# Financials
# -------------------------
class BalanceSheet(BaseModel):
    non_current_assets: Optional[float] = None
    fixed_assets: Optional[float] = None
    other_assets: Optional[float] = None
    current_assets: Optional[float] = None
    total_assets: Optional[float] = None

    non_current_liabilities: Optional[float] = None
    current_liabilities: Optional[float] = None
    long_term_liabilities: Optional[float] = None
    total_liabilities: Optional[float] = None

    share_capital: Optional[float] = None
    reserves: Optional[float] = None
    net_worth: Optional[float] = None


class IncomeStatement(BaseModel):
    revenue: Optional[float] = None
    profit_before_tax: Optional[float] = None
    profit_after_tax: Optional[float] = None
    net_dividend: Optional[float] = None


class RatiosGiven(BaseModel):
    current_ratio: Optional[float] = None
    working_capital_days: Optional[float] = None
    roa_percent: Optional[float] = None
    roe_percent: Optional[float] = None
    pbt_margin_percent: Optional[float] = None
    pat_margin_percent: Optional[float] = None
    asset_turnover: Optional[float] = None
    gearing_ratio: Optional[float] = None
    dividend_payout_ratio: Optional[float] = None
    eps: Optional[float] = None


class FinancialYearHighlight(BaseModel):
    financial_year_end: str
    balance_sheet: BalanceSheet = Field(default_factory=BalanceSheet)
    income_statement: IncomeStatement = Field(default_factory=IncomeStatement)
    ratios_given: RatiosGiven = Field(default_factory=RatiosGiven)


class FinancialSnapshot(BaseModel):
    revenue_rm: Optional[float] = None
    profit_after_tax_rm: Optional[float] = None
    total_assets_rm: Optional[float] = None


class Financials(BaseModel):
    highlights_by_year: List[FinancialYearHighlight] = Field(default_factory=list)
    snapshot: FinancialSnapshot = Field(default_factory=FinancialSnapshot)


# -------------------------
# Credit Risk Signals
# -------------------------
class SnapshotFlags(BaseModel):
    winding_up_or_bankruptcy_entity: Optional[bool] = None
    winding_up_or_bankruptcy_related_parties: Optional[bool] = None
    availability_legal_records_bnm_entity: Optional[bool] = None
    dishonoured_cheques_bnm_entity: Optional[bool] = None
    special_attention_accounts_bnm_entity: Optional[bool] = None


class BNMSummary(BaseModel):
    outstanding_facilities_count: Optional[float] = None
    outstanding_facilities_value_rm: Optional[float] = None
    credit_applications_12m_total: Optional[float] = None
    credit_applications_12m_approved: Optional[float] = None
    credit_applications_12m_pending: Optional[float] = None


class CCRISSummary(BaseModel):
    approved_apps_12m_count: Optional[float] = None
    pending_apps_12m_count: Optional[float] = None
    pending_apps_amount_rm: Optional[float] = None

    outstanding_as_borrower_rm: Optional[float] = None
    total_limit_as_borrower_rm: Optional[float] = None

    legal_action_taken: Optional[str] = None  # "Y"/"N"
    special_attention_account: Optional[str] = None  # "Y"/"N"


class CCRISFacility(BaseModel):
    facility_type: Optional[str] = None
    lender_type: Optional[str] = None
    outstanding_balance_rm: Optional[float] = None
    limit_or_instalment_rm: Optional[float] = None
    conduct_last_12m: List[Optional[float]] = Field(default_factory=list)  # list of 12 numbers (arrears codes)


class CCRISDerivatives(BaseModel):
    earliest_known_facility_date: Optional[str] = None

    secured_facilities_count: Optional[float] = None
    secured_outstanding_rm: Optional[float] = None
    secured_outstanding_pct: Optional[float] = None
    secured_avg_arrears: Optional[float] = None

    unsecured_facilities_count: Optional[float] = None
    unsecured_outstanding_rm: Optional[float] = None
    unsecured_outstanding_pct: Optional[float] = None
    unsecured_avg_arrears: Optional[float] = None


class DishonouredCheque(BaseModel):
    bank: Optional[str] = None
    account_no: Optional[str] = None
    issuance_date: Optional[str] = None
    remark: Optional[str] = None


class CreditRiskSignals(BaseModel):
    snapshot_flags: SnapshotFlags = Field(default_factory=SnapshotFlags)
    bnm_summary: BNMSummary = Field(default_factory=BNMSummary)
    ccris_summary: CCRISSummary = Field(default_factory=CCRISSummary)
    ccris_facilities: List[CCRISFacility] = Field(default_factory=list)
    ccris_derivatives: CCRISDerivatives = Field(default_factory=CCRISDerivatives)
    dishonoured_cheques: List[DishonouredCheque] = Field(default_factory=list)


# -------------------------
# Legal / Compliance
# -------------------------
class LegalCaseDefendant(BaseModel):
    case_type: Optional[str] = None
    amount_rm: Optional[float] = None
    plaintiff: Optional[str] = None
    status: Optional[str] = None
    case_no: Optional[str] = None
    court: Optional[str] = None
    action_date: Optional[str] = None
    settled_date: Optional[str] = None


class LegalCasePlaintiff(BaseModel):
    defendant: Optional[str] = None
    case_no: Optional[str] = None
    petition_date: Optional[str] = None
    hearing_date: Optional[str] = None
    solicitor: Optional[str] = None


class AMLAInfo(BaseModel):
    has_info: Optional[bool] = None
    details: Optional[str] = None


class LegalAndCompliance(BaseModel):
    cases_defendant: List[LegalCaseDefendant] = Field(default_factory=list)
    cases_plaintiff: List[LegalCasePlaintiff] = Field(default_factory=list)
    amla: AMLAInfo = Field(default_factory=AMLAInfo)


# -------------------------
# Trade reference
# -------------------------
class TradeRelationship(BaseModel):
    relationship_type: Optional[str] = None
    start_date: Optional[str] = None


class TradeReference(BaseModel):
    relationship: TradeRelationship = Field(default_factory=TradeRelationship)
    aging_statement_date: Optional[str] = None
    debtor_name: Optional[str] = None
    credit_terms: Optional[str] = None
    credit_limit: Optional[str] = None  # sometimes "-" in report

    outstanding_by_bucket_rm: Dict[str, Optional[float]] = Field(
        default_factory=lambda: {
            "d0_31": None,
            "d31_60": None,
            "d61_90": None,
            "d91_120": None,
            "d121_150": None,
            "d151_180": None,
            "d180_plus": None,
        }
    )
    account_conduct: Optional[str] = None  # Excellent/Good/Satisfactory/Unsatisfactory/Not Provided


# -------------------------
# Enquiry history
# -------------------------
class EnquiryMonth(BaseModel):
    year: int
    month: str  # "Jan", "Feb" etc.
    fi: Optional[float] = None
    non_fi: Optional[float] = None
    lawyer: Optional[float] = None
    total: Optional[float] = None


class EnquiryHistory(BaseModel):
    by_year_month: List[EnquiryMonth] = Field(default_factory=list)


# -------------------------
# CTOS indicators
# -------------------------
class CTOSIndicators(BaseModel):
    sme_financial_health_grade: Optional[str] = None  # A-E
    potential_credit_line_range: Optional[str] = None
    litigation_index_value: Optional[str] = None


# -------------------------
# Root
# -------------------------
class CTOSReport(BaseModel):
    report_meta: ReportMeta = Field(default_factory=ReportMeta)
    company_identity: CompanyIdentity = Field(default_factory=CompanyIdentity)
    ownership_and_governance: OwnershipAndGovernance = Field(default_factory=OwnershipAndGovernance)
    financials: Financials = Field(default_factory=Financials)
    credit_risk_signals: CreditRiskSignals = Field(default_factory=CreditRiskSignals)
    legal_and_compliance: LegalAndCompliance = Field(default_factory=LegalAndCompliance)
    trade_reference: TradeReference = Field(default_factory=TradeReference)
    enquiry_history: EnquiryHistory = Field(default_factory=EnquiryHistory)
    ctos_indicators: CTOSIndicators = Field(default_factory=CTOSIndicators)