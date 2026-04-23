"""Tests for tool-registry-skill."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_registry_discover_and_list(tmp_path, monkeypatch):
    # Create fake scripts
    for domain in ("cpu", "ram"):
        s = tmp_path / f"collect_{domain}.sh"
        s.write_text("#!/bin/bash\necho hello")
        s.chmod(0o755)

    import skills.tool_registry_skill.skill as registry_mod
    registry_mod._REGISTRY.clear()

    from config import settings
    monkeypatch.setattr(settings, "scripts_dir", tmp_path)

    from skills.tool_registry_skill.skill import ToolRegistrySkill
    reg = ToolRegistrySkill()

    result = reg.run({"action": "list"})
    assert result["status"] == "ok"
    names = [t["name"] for t in result["data"]["tools"]]
    assert "collect_cpu" in names
    assert "collect_ram" in names


def test_registry_lookup_existing(tmp_path, monkeypatch):
    import skills.tool_registry_skill.skill as registry_mod
    registry_mod._REGISTRY.clear()

    from config import settings
    monkeypatch.setattr(settings, "scripts_dir", tmp_path)

    from skills.tool_registry_skill.skill import ToolRegistrySkill
    reg = ToolRegistrySkill()
    reg.run({"action": "register", "tool_name": "my_tool", "tool_spec": {
        "type": "bash_script",
        "description": "Test tool",
    }})

    result = reg.run({"action": "lookup", "tool_name": "my_tool"})
    assert result["status"] == "ok"
    assert result["data"]["tool"]["name"] == "my_tool"


def test_registry_lookup_missing(tmp_path, monkeypatch):
    import skills.tool_registry_skill.skill as registry_mod
    registry_mod._REGISTRY.clear()

    from config import settings
    monkeypatch.setattr(settings, "scripts_dir", tmp_path)

    from skills.tool_registry_skill.skill import ToolRegistrySkill
    reg = ToolRegistrySkill()
    result = reg.run({"action": "lookup", "tool_name": "does_not_exist"})
    assert result["status"] == "error"
    assert result["error"]["code"] == "TOOL_NOT_FOUND"
