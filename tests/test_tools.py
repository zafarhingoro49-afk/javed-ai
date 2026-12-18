import pytest
from javed_ai.tools import require_confirmation


def test_destructive_tool_requires_explicit_confirmation():
    with pytest.raises(PermissionError, match="Explicit confirmation"):
        require_confirmation("notes", confirmed=False)
    require_confirmation("notes", confirmed=True)


def test_unknown_tool_fails_closed():
    with pytest.raises(ValueError, match="Unknown tool"):
        require_confirmation("shell", confirmed=True)
