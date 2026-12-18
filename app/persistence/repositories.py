from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
import json
import sqlite3

from app.domain.enums import CaseStatus
from app.domain.errors import CaseNotFoundError, DuplicateCaseError
from app.domain.state_machine import assert_transition
from app.persistence.database import Database
from app.schemas.api import CaseCreateRequest, CaseRecord
from app.schemas.result import InvestigationResult


class CaseRepository:
    def __init__(self, database: Database):
        self.database = database

    def create_case(self, request: CaseCreateRequest) -> CaseRecord:
        now = datetime.now(timezone.utc).isoformat()
        try:
            with self.database.transaction() as connection:
                connection.execute(
                    """
                    INSERT INTO cases (
                        case_id, customer_id, transaction_id, allegation_type,
                        complaint_text, amount, currency, channel,
                        merchant_or_beneficiary, transaction_timestamp,
                        transaction_status, customer_reported_location,
                        transaction_associated_location, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        request.case_id,
                        request.customer_id,
                        request.transaction_id,
                        request.allegation_type.value,
                        request.complaint_text,
                        str(request.amount),
                        request.currency,
                        request.channel,
                        request.merchant_or_beneficiary,
                        request.transaction_timestamp.isoformat(),
                        request.transaction_status,
                        request.customer_reported_location,
                        request.transaction_associated_location,
                        CaseStatus.CASE_CREATED.value,
                        now,
                        now,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise DuplicateCaseError(f"case already exists: {request.case_id}") from exc
        return self.get_case(request.case_id)

    def get_case(self, case_id: str) -> CaseRecord:
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT * FROM cases WHERE case_id = ?", (case_id,)
            ).fetchone()
        if row is None:
            raise CaseNotFoundError(case_id)
        return self._row_to_case(row)

    def update_status(
        self, case_id: str, expected: CaseStatus, target: CaseStatus
    ) -> CaseRecord:
        assert_transition(expected, target)
        now = datetime.now(timezone.utc).isoformat()
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "UPDATE cases SET status = ?, updated_at = ? WHERE case_id = ? AND status = ?",
                (target.value, now, case_id, expected.value),
            )
        if cursor.rowcount == 0:
            current = self.get_case(case_id)
            assert_transition(current.status, target)
            raise CaseNotFoundError(f"case not in expected state: {case_id}")
        return self.get_case(case_id)

    def list_cases(
        self,
        customer_id: str | None = None,
        status: CaseStatus | None = None,
    ) -> list[CaseRecord]:
        query = "SELECT * FROM cases"
        clauses = []
        params: list[str] = []
        if customer_id is not None:
            clauses.append("customer_id = ?")
            params.append(customer_id)
        if status is not None:
            clauses.append("status = ?")
            params.append(status.value)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY created_at DESC"
        with closing(self.database.connect()) as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [self._row_to_case(row) for row in rows]

    def _row_to_case(self, row) -> CaseRecord:
        return CaseRecord(
            case_id=row["case_id"],
            customer_id=row["customer_id"],
            transaction_id=row["transaction_id"],
            allegation_type=row["allegation_type"],
            complaint_text=row["complaint_text"],
            amount=Decimal(row["amount"]),
            currency=row["currency"],
            channel=row["channel"],
            merchant_or_beneficiary=row["merchant_or_beneficiary"],
            transaction_timestamp=datetime.fromisoformat(row["transaction_timestamp"]),
            transaction_status=row["transaction_status"],
            customer_reported_location=row["customer_reported_location"],
            transaction_associated_location=row["transaction_associated_location"],
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )


class InvestigationResultRepository:
    def __init__(self, database: Database):
        self.database = database

    def save_result(self, result: InvestigationResult) -> None:
        now = datetime.now(timezone.utc).isoformat()
        result_json = json.dumps(result.model_dump(mode="json"), sort_keys=True)
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO investigation_results (case_id, runtime, result_json, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(case_id, runtime) DO UPDATE SET
                    result_json = excluded.result_json,
                    created_at = excluded.created_at
                """,
                (
                    result.case_id,
                    result.runtime.value,
                    result_json,
                    now,
                ),
            )

    def get_result(self, case_id: str, runtime: str) -> InvestigationResult:
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT result_json FROM investigation_results WHERE case_id = ? AND runtime = ?",
                (case_id, runtime),
            ).fetchone()
        if row is None:
            raise CaseNotFoundError(f"investigation result not found: {case_id}/{runtime}")
        return InvestigationResult.model_validate(json.loads(row["result_json"]))

    def get_latest_result(self, case_id: str) -> InvestigationResult:
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT result_json FROM investigation_results
                WHERE case_id = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (case_id,),
            ).fetchone()
        if row is None:
            raise CaseNotFoundError(f"investigation result not found: {case_id}")
        return InvestigationResult.model_validate(json.loads(row["result_json"]))
