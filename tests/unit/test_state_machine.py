import pytest

from app.domain.enums import CaseStatus
from app.domain.errors import InvalidStateTransitionError
from app.domain.state_machine import assert_transition


def test_allowed_case_transitions():
    assert_transition(CaseStatus.CASE_CREATED, CaseStatus.INVESTIGATING)
    assert_transition(CaseStatus.INVESTIGATING, CaseStatus.PENDING_ANALYST_REVIEW)
    assert_transition(CaseStatus.PENDING_ANALYST_REVIEW, CaseStatus.ANALYST_APPROVED)
    assert_transition(CaseStatus.PENDING_ANALYST_REVIEW, CaseStatus.ANALYST_REJECTED)
    assert_transition(CaseStatus.INVESTIGATION_FAILED, CaseStatus.INVESTIGATING)


@pytest.mark.parametrize(
    "current,target",
    [
        (CaseStatus.CASE_CREATED, CaseStatus.PENDING_ANALYST_REVIEW),
        (CaseStatus.CASE_CREATED, CaseStatus.ANALYST_APPROVED),
        (CaseStatus.PENDING_ANALYST_REVIEW, CaseStatus.INVESTIGATING),
        (CaseStatus.ANALYST_APPROVED, CaseStatus.PENDING_ANALYST_REVIEW),
    ],
)
def test_forbidden_case_transitions(current, target):
    with pytest.raises(InvalidStateTransitionError):
        assert_transition(current, target)
