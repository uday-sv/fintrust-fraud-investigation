from app.persistence.audit import AuditStore
from app.persistence.database import Database
from app.schemas.audit import AuditEvent, AuditVerificationResult


class AuditService:
    def __init__(self, database: Database):
        self.audit = AuditStore(database)

    def list_case_events(self, case_id: str) -> list[AuditEvent]:
        return self.audit.list_events(case_id)

    def verify(self) -> AuditVerificationResult:
        return self.audit.verify()
