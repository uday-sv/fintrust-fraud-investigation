from collections.abc import Callable
from datetime import datetime, timezone
import sqlite3

from app.api.deps import Principal
from app.domain.enums import AnalystDecision, CaseStatus
from app.domain.errors import InvalidStateTransitionError
from app.domain.state_machine import assert_transition
from app.persistence.audit import AuditStore
from app.persistence.database import Database
from app.persistence.repositories import CaseRepository
from app.schemas.decision import AnalystDecisionRecord, AnalystDecisionRequest


class DecisionService:
    def __init__(self, database: Database):
        self.database = database
        self.cases = CaseRepository(database)
        self.audit = AuditStore(database)

    def record_decision(
        self,
        case_id: str,
        request: AnalystDecisionRequest,
        analyst: Principal,
        after_commit: Callable[[AnalystDecisionRecord], None] | None = None,
    ) -> AnalystDecisionRecord:
        current = self.cases.get_case(case_id)
        target = (
            CaseStatus.ANALYST_APPROVED
            if request.decision is AnalystDecision.APPROVE
            else CaseStatus.ANALYST_REJECTED
        )
        assert_transition(current.status, target)
        timestamp = datetime.now(timezone.utc)
        event_ids: list[str] = []
        try:
            with self.database.transaction() as connection:
                connection.execute(
                    """
                    INSERT INTO decisions (
                        case_id, analyst_identity, decision, rationale,
                        final_route, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        case_id,
                        analyst.identity,
                        request.decision.value,
                        request.rationale,
                        request.final_route.value,
                        timestamp.isoformat(),
                    ),
                )
                cursor = connection.execute(
                    "UPDATE cases SET status = ?, updated_at = ? WHERE case_id = ? AND status = ?",
                    (target.value, timestamp.isoformat(), case_id, current.status.value),
                )
                if cursor.rowcount != 1:
                    raise InvalidStateTransitionError(
                        f"case is no longer pending review: {case_id}"
                    )
                first = self.audit.append_event_in_transaction(
                    connection,
                    case_id,
                    actor=analyst.identity,
                    action="ANALYST_DECISION_RECORDED",
                    payload={
                        "decision": request.decision.value,
                        "final_route": request.final_route.value,
                        "analyst_identity": analyst.identity,
                    },
                    timestamp=timestamp,
                )
                second = self.audit.append_event_in_transaction(
                    connection,
                    case_id,
                    actor=analyst.identity,
                    action="CASE_STATUS_CHANGED",
                    payload={
                        "from_status": current.status.value,
                        "to_status": target.value,
                    },
                    timestamp=timestamp,
                )
                event_ids = [first.event_id, second.event_id]
        except sqlite3.IntegrityError as exc:
            raise InvalidStateTransitionError(
                f"decision already recorded or invalid transition for case: {case_id}"
            ) from exc
        record = AnalystDecisionRecord(
            case_id=case_id,
            analyst_identity=analyst.identity,
            decision=request.decision,
            rationale=request.rationale,
            final_route=request.final_route,
            timestamp=timestamp,
            audit_event_ids=event_ids,
        )
        if after_commit is not None:
            after_commit(record)
        return record
