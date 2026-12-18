import pytest

from app.core.config import Settings
from app.domain.enums import CaseStatus, RuntimeName
from app.domain.errors import InvestigationFailedError
from app.persistence.repositories import CaseRepository, InvestigationResultRepository
from app.services.investigation_service import InvestigationService
from tests.helpers import make_investigation_result


class FailingRuntime:
    def run(self, case_input):
        raise RuntimeError("simulated runtime outage")


class FailingFactory:
    def create(self, runtime):
        return FailingRuntime()


class SuccessfulRuntime:
    def run(self, case_input):
        return make_investigation_result(case_input.case_id, RuntimeName.LANGGRAPH)


class SuccessfulFactory:
    def create(self, runtime):
        return SuccessfulRuntime()


def test_failed_investigation_can_retry_to_pending_review(
    database, sample_case_request, tmp_path
):
    repository = CaseRepository(database)
    repository.create_case(sample_case_request)
    settings = Settings(
        _env_file=None,
        llm_mode="fake",
        app_db_path=tmp_path / "app.db",
        langgraph_checkpoint_db_path=tmp_path / "langgraph.db",
        chroma_path=tmp_path / "chroma",
    )

    failing = InvestigationService(
        database, settings=settings, runtime_factory=FailingFactory()
    )
    with pytest.raises(InvestigationFailedError):
        failing.run_investigation(sample_case_request.case_id, RuntimeName.LANGGRAPH)
    assert repository.get_case(sample_case_request.case_id).status is (
        CaseStatus.INVESTIGATION_FAILED
    )

    succeeding = InvestigationService(
        database, settings=settings, runtime_factory=SuccessfulFactory()
    )
    result = succeeding.run_investigation(
        sample_case_request.case_id, RuntimeName.LANGGRAPH
    )
    assert result.status is CaseStatus.PENDING_ANALYST_REVIEW
    assert repository.get_case(sample_case_request.case_id).status is (
        CaseStatus.PENDING_ANALYST_REVIEW
    )
    stored = InvestigationResultRepository(database).get_latest_result(
        sample_case_request.case_id
    )
    assert stored.runtime is RuntimeName.LANGGRAPH
    assert len(result.audit_event_ids) == 2
    assert stored.audit_event_ids == result.audit_event_ids
