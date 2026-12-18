from app.domain.enums import CaseStatus
from app.domain.errors import InvalidStateTransitionError

ALLOWED_TRANSITIONS: dict[CaseStatus, set[CaseStatus]] = {
    CaseStatus.CASE_CREATED: {CaseStatus.INVESTIGATING},
    CaseStatus.INVESTIGATING: {
        CaseStatus.PENDING_ANALYST_REVIEW,
        CaseStatus.INVESTIGATION_FAILED,
    },
    CaseStatus.PENDING_ANALYST_REVIEW: {
        CaseStatus.ANALYST_APPROVED,
        CaseStatus.ANALYST_REJECTED,
    },
    CaseStatus.INVESTIGATION_FAILED: {CaseStatus.INVESTIGATING},
    CaseStatus.ANALYST_APPROVED: set(),
    CaseStatus.ANALYST_REJECTED: set(),
}


def assert_transition(current: CaseStatus, target: CaseStatus) -> None:
    if target not in ALLOWED_TRANSITIONS[current]:
        raise InvalidStateTransitionError(
            f"invalid case status transition: {current.value} -> {target.value}"
        )
