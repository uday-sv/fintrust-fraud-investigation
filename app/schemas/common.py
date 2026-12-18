from datetime import datetime, timezone
from typing import Annotated

from pydantic import StringConstraints

CaseId = Annotated[str, StringConstraints(pattern=r"^BFS-FRD-\d{4}$")]
CustomerId = Annotated[str, StringConstraints(pattern=r"^CUST-\d{4}$")]
TransactionId = Annotated[str, StringConstraints(pattern=r"^TXN-\d{5}$")]
CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
ComplaintText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=5, max_length=4000)
]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def isoformat_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()
