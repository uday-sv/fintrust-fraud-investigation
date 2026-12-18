from enum import StrEnum


class Role(StrEnum):
    CUSTOMER = "customer"
    ANALYST = "analyst"
    AUDITOR = "auditor"


class AllegationType(StrEnum):
    UNAUTHORIZED = "unauthorized"
    DUPLICATE = "duplicate"
    SUSPICIOUS = "suspicious"


class RuntimeName(StrEnum):
    LANGGRAPH = "langgraph"
    ADK = "adk"


class ToolStatus(StrEnum):
    OK = "OK"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"


class AuthEvidenceStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    NOT_CONFIRMED = "NOT_CONFIRMED"
    PENDING = "PENDING"
    UNAVAILABLE = "UNAVAILABLE"


class Priority(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class RecommendedRoute(StrEnum):
    ESCALATE_TO_FRAUD_INVESTIGATION = "ESCALATE_TO_FRAUD_INVESTIGATION"
    REQUEST_CUSTOMER_VERIFICATION = "REQUEST_CUSTOMER_VERIFICATION"
    STANDARD_DISPUTE_REVIEW = "STANDARD_DISPUTE_REVIEW"
    INSUFFICIENT_EVIDENCE_HOLD = "INSUFFICIENT_EVIDENCE_HOLD"


class CaseStatus(StrEnum):
    CASE_CREATED = "CASE_CREATED"
    INVESTIGATING = "INVESTIGATING"
    PENDING_ANALYST_REVIEW = "PENDING_ANALYST_REVIEW"
    INVESTIGATION_FAILED = "INVESTIGATION_FAILED"
    ANALYST_APPROVED = "ANALYST_APPROVED"
    ANALYST_REJECTED = "ANALYST_REJECTED"


class AnalystDecision(StrEnum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
