from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    Principal,
    SettingsDep,
    ensure_customer_access,
    get_database,
    require_roles,
)
from app.domain.enums import Role, RuntimeName
from app.persistence.database import Database
from app.persistence.repositories import InvestigationResultRepository
from app.schemas.api import (
    CaseCreateRequest,
    CaseDetailResponse,
    CaseListItem,
    CaseSummaryResponse,
)
from app.schemas.decision import AnalystDecisionRecord, AnalystDecisionRequest
from app.schemas.result import CaseEvidenceResponse, InvestigationResult
from app.services.case_service import CaseService
from app.services.decision_service import DecisionService
from app.runtime.factory import InvestigationRuntimeFactory
from app.services.investigation_service import InvestigationService
from app.services.runtime_resume_service import RuntimeResumeService

router = APIRouter(tags=["cases"])


@router.post(
    "/cases",
    response_model=CaseDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_case(
    request: CaseCreateRequest,
    principal: Principal = Depends(require_roles(Role.CUSTOMER, Role.ANALYST)),
    database: Database = Depends(get_database),
) -> CaseDetailResponse:
    ensure_customer_access(principal, request.customer_id)
    case = CaseService(database).create_case(request, principal)
    return CaseDetailResponse.model_validate(case.model_dump())


@router.get("/cases", response_model=list[CaseListItem])
def list_cases(
    principal: Principal = Depends(
        require_roles(Role.CUSTOMER, Role.ANALYST, Role.AUDITOR)
    ),
    database: Database = Depends(get_database),
) -> list[CaseListItem]:
    return CaseService(database).list_cases(principal)


@router.get("/cases/{case_id}")
def get_case(
    case_id: str,
    principal: Principal = Depends(
        require_roles(Role.CUSTOMER, Role.ANALYST, Role.AUDITOR)
    ),
    database: Database = Depends(get_database),
) -> CaseDetailResponse | CaseSummaryResponse:
    case = CaseService(database).get_case(case_id)
    ensure_customer_access(principal, case.customer_id)
    if principal.role is Role.CUSTOMER:
        return CaseSummaryResponse.model_validate(case.model_dump())
    return CaseDetailResponse.model_validate(case.model_dump())


@router.post("/cases/{case_id}/investigate", response_model=InvestigationResult)
def investigate_case(
    case_id: str,
    settings: SettingsDep,
    runtime: RuntimeName = Query(RuntimeName.LANGGRAPH),
    principal: Principal = Depends(require_roles(Role.ANALYST)),
    database: Database = Depends(get_database),
) -> InvestigationResult:
    return InvestigationService(database, settings=settings).run_investigation(
        case_id, runtime
    )


@router.get("/cases/{case_id}/report", response_model=InvestigationResult)
def get_case_report(
    case_id: str,
    principal: Principal = Depends(require_roles(Role.ANALYST, Role.AUDITOR)),
    database: Database = Depends(get_database),
) -> InvestigationResult:
    return InvestigationResultRepository(database).get_latest_result(case_id)


@router.get("/cases/{case_id}/evidence", response_model=CaseEvidenceResponse)
def get_case_evidence(
    case_id: str,
    principal: Principal = Depends(require_roles(Role.ANALYST, Role.AUDITOR)),
    database: Database = Depends(get_database),
) -> CaseEvidenceResponse:
    result = InvestigationResultRepository(database).get_latest_result(case_id)
    report = result.report_recommendation.normalized_case_report
    return CaseEvidenceResponse(
        case_id=result.case_id,
        runtime=result.runtime,
        transaction_device_evidence=result.transaction_device_evidence,
        risk_indicator_history=result.risk_indicator_history,
        policy_retrieval=result.policy_retrieval,
        evidence_ids=report.evidence_ids,
        policy_citation_ids=report.policy_citation_ids,
        audit_event_ids=result.audit_event_ids,
        trace_ids=result.trace_ids,
    )


@router.post("/cases/{case_id}/decision", response_model=AnalystDecisionRecord)
def record_case_decision(
    case_id: str,
    request: AnalystDecisionRequest,
    settings: SettingsDep,
    principal: Principal = Depends(require_roles(Role.ANALYST)),
    database: Database = Depends(get_database),
) -> AnalystDecisionRecord:
    resume = RuntimeResumeService(
        database,
        InvestigationRuntimeFactory(settings, database),
    )
    return DecisionService(database).record_decision(
        case_id,
        request,
        principal,
        after_commit=resume.resume_after_decision,
    )
