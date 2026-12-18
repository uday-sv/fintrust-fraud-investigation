class ToolOutageSimulator:
    def __init__(self, unavailable_tools: set[str] | None = None):
        self._unavailable_tools = set(unavailable_tools or set())

    def enable(self, tool_name: str) -> None:
        self._unavailable_tools.add(tool_name)

    def disable(self, tool_name: str) -> None:
        self._unavailable_tools.discard(tool_name)

    def is_unavailable(self, tool_name: str) -> bool:
        return tool_name in self._unavailable_tools
