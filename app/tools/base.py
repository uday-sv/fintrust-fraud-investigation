from typing import Protocol

from app.schemas.evidence import ToolResponse


class ReadOnlyTool(Protocol):
    def __call__(self, **kwargs) -> ToolResponse:
        ...
