import inspect
from collections.abc import Callable

from app.domain.errors import ToolNotAllowedError
from app.schemas.evidence import ToolResponse
from app.tools.evidence_tools import EvidenceTools

APPROVED_TOOL_NAMES = frozenset(
    {
        "get_transaction",
        "get_device_auth_evidence",
        "get_customer_history",
        "search_policy",
    }
)


class ToolRegistry:
    def __init__(self, tools: EvidenceTools):
        self._tools: dict[str, Callable[..., ToolResponse]] = {
            "get_transaction": tools.get_transaction,
            "get_device_auth_evidence": tools.get_device_auth_evidence,
            "get_customer_history": tools.get_customer_history,
            "search_policy": tools.search_policy,
        }
        if set(self._tools) != APPROVED_TOOL_NAMES:
            raise ToolNotAllowedError("tool registry does not match approved allowlist")

    @property
    def tool_names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

    def call(self, tool_name: str, **kwargs) -> ToolResponse:
        tool = self._tools.get(tool_name)
        if tool is None:
            raise ToolNotAllowedError(f"tool is not allowlisted: {tool_name}")
        parameters = set(inspect.signature(tool).parameters)
        unexpected = set(kwargs) - parameters
        if unexpected:
            raise ToolNotAllowedError(
                f"tool {tool_name} does not accept arguments: {sorted(unexpected)}"
            )
        return tool(**kwargs)
