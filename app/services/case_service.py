from app.api.deps import Principal
from app.domain.enums import CaseStatus, Role
from app.domain.errors import CaseNotFoundError
from app.persistence.audit import AuditStore
from app.persistence.database import Database
from app.persistence.repositories import CaseRepository, InvestigationResultRepository
from app.schemas.api import CaseCreateRequest, CaseListItem, CaseRecord, ReviewQueueItem


class CaseService:
    def __init__(self, database: Database):
        self.database = database
        self.cases = CaseRepository(database)
        self.results = InvestigationResultRepository(database)
        self.audit = AuditStore(database)

    def create_case(self, request: CaseCreateRequest, actor: Principal) -> CaseRecord:
        case = self.cases.create_case(request)
        self.audit.append_event(
            case.case_id,
            actor=actor.identity,
            action="CASE_CREATED",
            payload={
                "customer_id": case.customer_id,
                "transaction_id": case.transaction_id,
                "allegation_type": case.allegation_type.value,
                "actor_role": actor.role.value,
            },
        )
        return case

    def get_case(self, case_id: str) -> CaseRecord:
        return self.cases.get_case(case_id)

    def list_cases(self, principal: Principal) -> list[CaseListItem]:
        customer_id = (
            principal.customer_id if principal.role is Role.CUSTOMER else None
        )
        items: list[CaseListItem] = []
        for case in self.cases.list_cases(customer_id=customer_id):
            try:
                recommendation = self.results.get_latest_result(
                    case.case_id
                ).report_recommendation
                priority = recommendation.evidence_backed_review_priority
                route = recommendation.recommended_route
            except CaseNotFoundError:
                priority = None
                route = None
            items.append(
                CaseListItem(
                    case_id=case.case_id,
                    status=case.status,
                    created_at=case.created_at,
                    review_priority=priority,
                    recommended_route=route,
                )
            )
        return items

    def list_review_queue(self) -> list[ReviewQueueItem]:
        queue: list[ReviewQueueItem] = []
        for case in self.cases.list_cases(status=CaseStatus.PENDING_ANALYST_REVIEW):
            try:
                result = self.results.get_latest_result(case.case_id)
                priority = result.report_recommendation.evidence_backed_review_priority
                route = result.report_recommendation.recommended_route
            except CaseNotFoundError:
                priority = None
                route = None
            queue.append(
                ReviewQueueItem(
                    case_id=case.case_id,
                    customer_id=case.customer_id,
                    transaction_id=case.transaction_id,
                    allegation_type=case.allegation_type,
                    status=case.status,
                    review_priority=priority,
                    recommended_route=route,
                    updated_at=case.updated_at,
                )
            )
        return queue
