from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, cast


@dataclass(frozen=True)
class DemoUser:
    username: str
    role: Literal["customer", "analyst", "auditor"]
    display_name: str
    api_key: str


CUSTOMER_USERS = {
    "CUST-1024": {
        "pin": "1234",
        "display_name": "Customer CUST-1024",
        "api_key": "demo-customer-key",
    }
}

STAFF_USERS = {
    "analyst1": {
        "password": "Analyst@123",
        "role": "analyst",
        "display_name": "Analyst 1",
        "api_key": "demo-analyst-key",
    },
    "auditor1": {
        "password": "Auditor@123",
        "role": "auditor",
        "display_name": "Auditor 1",
        "api_key": "demo-auditor-key",
    },
}


def authenticate(
    account_type: Literal["Customer", "Staff"], identifier: str, secret: str
) -> DemoUser | None:
    identifier = identifier.strip()
    if account_type == "Customer":
        record = CUSTOMER_USERS.get(identifier)
        if not record or record["pin"] != secret:
            return None
        return DemoUser(
            username=identifier,
            role="customer",
            display_name=record["display_name"],
            api_key=record["api_key"],
        )

    record = STAFF_USERS.get(identifier)
    if not record or record["password"] != secret:
        return None
    return DemoUser(
        username=identifier,
        role=cast(Literal["analyst", "auditor"], record["role"]),
        display_name=record["display_name"],
        api_key=record["api_key"],
    )
