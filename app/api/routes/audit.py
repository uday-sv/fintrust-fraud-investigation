from fastapi import APIRouter, Depends

from app.api.deps import Principal, get_database, require_roles
from app.domain.enums import Role
from app.persistence.database import Database
from app.schemas.audit import AuditEvent, AuditVerificationResult
from app.services.audit_service import AuditService
from app.services.case_service import CaseService

router = APIRouter(tags=["audit"])


@router.get("/cases/{case_id}/audit", response_model=list[AuditEvent])
def get_case_audit(
    case_id: str,
    principal: Principal = Depends(require_roles(Role.ANALYST, Role.AUDITOR)),
    database: Database = Depends(get_database),
) -> list[AuditEvent]:
    CaseService(database).get_case(case_id)
    return AuditService(database).list_case_events(case_id)


@router.get("/audit/verify", response_model=AuditVerificationResult)
def verify_audit(
    principal: Principal = Depends(require_roles(Role.AUDITOR)),
    database: Database = Depends(get_database),
) -> AuditVerificationResult:
    return AuditService(database).verify()
