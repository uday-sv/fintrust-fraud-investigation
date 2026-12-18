from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.domain.enums import Role
from app.persistence.database import Database


@dataclass(frozen=True)
class Principal:
    identity: str
    role: Role
    customer_id: str | None = None


SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_principal(
    settings: SettingsDep,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> Principal:
    if not x_api_key:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="missing API key")
    record = settings.api_key_map().get(x_api_key)
    if record is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid API key")
    try:
        role = Role(record["role"])
    except (KeyError, ValueError) as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid API key") from exc
    identity = record.get("identity")
    customer_id = record.get("customer_id")
    if not identity or (role is Role.CUSTOMER and not customer_id):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid API key")
    return Principal(identity=identity, role=role, customer_id=customer_id)


def require_roles(*roles: Role):
    allowed = set(roles)

    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if principal.role not in allowed:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, detail="insufficient role for this operation"
            )
        return principal

    return dependency


def get_database(request: Request) -> Database:
    return request.app.state.database


def ensure_customer_access(principal: Principal, customer_id: str) -> None:
    if principal.role is Role.CUSTOMER and principal.customer_id != customer_id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail="customers may only access their own cases",
        )
