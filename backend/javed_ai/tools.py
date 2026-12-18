"""Safe starter tool catalog; integrations are intentionally not auto-executed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    read_only: bool
    requires_confirmation: bool = False


TOOL_CATALOG = (
    ToolSpec("web_search", "Search the web (integration placeholder).", True),
    ToolSpec("notes", "Read or draft notes; saving changes requires confirmation.", False, True),
    ToolSpec(
        "file_helper",
        "Summarize or inspect user-provided files without executing them.",
        True,
    ),
    ToolSpec("code_helper", "Explain or review code; never execute untrusted code.", True),
    ToolSpec(
        "calendar_tasks",
        "Read calendar/task data; creating or deleting entries requires confirmation.",
        False,
        True,
    ),
)


def list_tools() -> list[dict[str, str | bool]]:
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "read_only": tool.read_only,
            "requires_confirmation": tool.requires_confirmation,
        }
        for tool in TOOL_CATALOG
    ]


def require_confirmation(tool_name: str, confirmed: bool) -> None:
    tool = next((item for item in TOOL_CATALOG if item.name == tool_name), None)
    if tool is None:
        raise ValueError(f"Unknown tool: {tool_name}")
    if tool.requires_confirmation and not confirmed:
        raise PermissionError(f"Explicit confirmation is required before using {tool_name}")
