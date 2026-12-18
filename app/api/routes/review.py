from fastapi import APIRouter, Depends

from app.api.deps import Principal, get_database, require_roles
from app.domain.enums import Role
from app.persistence.database import Database
from app.schemas.api import ReviewQueueItem
from app.services.case_service import CaseService

router = APIRouter(tags=["review"])


@router.get("/review-queue", response_model=list[ReviewQueueItem])
def review_queue(
    principal: Principal = Depends(require_roles(Role.ANALYST)),
    database: Database = Depends(get_database),
) -> list[ReviewQueueItem]:
    return CaseService(database).list_review_queue()
