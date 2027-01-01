"""Tests for the dev-feature installer script."""

from __future__ import annotations

import importlib.util
import shlex
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / ".config" / "mise" / "scripts" / "install_dev_features.py"


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Load the installer script as an isolated module."""
    name = "install_dev_features_test"
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("agent", "relative"),
    [
        ("claude-code", ".mcp.json"),
        ("codex", ".codex/config.toml"),
        ("opencode", "opencode.jsonc"),
        ("pi", ".pi/mcp.json"),
        ("cursor", ".cursor/mcp.json"),
        ("vscode", ".vscode/mcp.json"),
        ("gemini-cli", ".gemini/settings.json"),
        ("amp", ".amp/settings.json"),
        ("kiro-cli", ".kiro/settings/mcp.json"),
        ("junie", ".junie/mcp/mcp.json"),
        ("kilo-code", "kilo.json"),
    ],
)
def test_present_mcp_names_reads_agent_config(script: ModuleType, tmp_path: Path, agent: str, relative: str) -> None:
    """Each supported agent's project config is scanned for MCP server names."""
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if relative.endswith(".toml"):
        path.write_text(
            '[mcp_servers.codex-server]\ncommand = "x"\n[mcp_servers."quoted-server"]\ncommand = "y"\n',
            encoding="utf-8",
        )
        expected = {"codex-server", "quoted-server"}
    else:
        path.write_text(
            '{"mcpServers": {"json-server": {"command": "x"}}} // trailing comment\n',
            encoding="utf-8",
        )
        expected = {"json-server"}
    assert expected <= script.present_mcp_names(agent, root=tmp_path)


def test_present_mcp_names_reads_both_opencode_files(script: ModuleType, tmp_path: Path) -> None:
    """OpenCode can use either opencode.jsonc or opencode.json."""
    (tmp_path / "opencode.jsonc").write_text('{"mcpServers": {"from-jsonc": {}}}', encoding="utf-8")
    (tmp_path / "opencode.json").write_text('{"mcpServers": {"from-json": {}}}', encoding="utf-8")
    names = script.present_mcp_names("opencode", root=tmp_path)
    assert names is not None
    assert {"from-jsonc", "from-json"} <= names


def test_present_mcp_names_missing_and_unknown_agents(script: ModuleType, tmp_path: Path) -> None:
    """Missing config means nothing is present; unknown agents return None."""
    assert script.present_mcp_names("claude-code", root=tmp_path) == set()
    assert script.present_mcp_names("unknown-agent", root=tmp_path) is None


def test_installed_mise_tools_parses_single_scan(script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """One ``mise ls --installed`` call yields the installed tool specs."""
    calls: list[list[str]] = []

    def fake_run(argv: list[str], **kwargs: object) -> SimpleNamespace:
        calls.append(argv)
        return SimpleNamespace(returncode=0, stdout="pypi:installed-tool   1.2.3\nbun  1.3.0\n\n", stderr="")

    monkeypatch.setattr(script.subprocess, "run", fake_run)
    assert script.installed_mise_tools() == {"pypi:installed-tool", "bun"}
    assert calls == [["mise", "ls", "--installed"]]


def test_installed_mise_tools_handles_failure(script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """A failed or unavailable mise scan reports no installed tools."""
    monkeypatch.setattr(
        script.subprocess,
        "run",
        lambda argv, **kwargs: SimpleNamespace(returncode=1, stdout="", stderr="error"),
    )
    assert script.installed_mise_tools() == set()

    def raise_os_error(argv: list[str], **kwargs: object) -> SimpleNamespace:
        raise FileNotFoundError

    monkeypatch.setattr(script.subprocess, "run", raise_os_error)
    assert script.installed_mise_tools() == set()


def test_add_mcp_servers_skips_absent_dormant_items(script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """Dormant tools/servers are only removed when installed or present."""
    present = script.DevFeature(
        category="dev",
        tool="pypi:installed-tool",
        mcp_command="cmd",
        mcp_name="present-server",
        enabled=False,
    )
    absent = script.DevFeature(
        category="dev",
        tool="pypi:missing-tool",
        mcp_command="cmd",
        mcp_name="absent-server",
        enabled=False,
    )
    monkeypatch.setattr(script, "_features", lambda: [present, absent])
    monkeypatch.setattr(script, "installed_mise_tools", lambda: {"pypi:installed-tool"})
    monkeypatch.setattr(script, "present_mcp_names", lambda agent: {"present-server"})
    monkeypatch.setattr(script.shutil, "which", lambda command: None)
    calls: list[list[str]] = []
    monkeypatch.setattr(
        script.subprocess,
        "run",
        lambda argv, **kwargs: calls.append(list(argv)) or SimpleNamespace(returncode=0),
    )

    assert script.add_mcp_servers("claude-code") == 0
    assert calls == [
        ["mise", "uninstall", "--all", "pypi:installed-tool"],
        ["bun", "x", "add-mcp", "remove", "present-server", "-a", "claude-code", "-y"],
    ]


def test_add_mcp_servers_unknown_agent_keeps_remove_behavior(script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """Agents without a known config path still ask add-mcp to remove dormant servers."""
    dormant = script.DevFeature(category="dev", mcp_name="some-server", enabled=False)
    monkeypatch.setattr(script, "_features", lambda: [dormant])
    monkeypatch.setattr(script, "installed_mise_tools", set)
    monkeypatch.setattr(script.shutil, "which", lambda command: None)
    calls: list[list[str]] = []
    monkeypatch.setattr(
        script.subprocess,
        "run",
        lambda argv, **kwargs: calls.append(list(argv)) or SimpleNamespace(returncode=0),
    )

    assert script.add_mcp_servers("unknown-agent") == 0
    assert calls == [["bun", "x", "add-mcp", "remove", "some-server", "-a", "unknown-agent", "-y"]]


def test_add_mcp_servers_single_scan_and_present_config_untouched(script: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One installed-tool scan serves every row, and config files are read-only."""
    config = tmp_path / ".mcp.json"
    original = '{"mcpServers": {"present-server": {"command": "x"}, "other": {"command": "y"}}}\n'
    config.write_text(original, encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    features = [
        script.DevFeature(category="dev", tool="pypi:installed-tool", enabled=False),
        script.DevFeature(category="dev", tool="pypi:missing-tool", enabled=False),
        script.DevFeature(category="dev", mcp_name="present-server", enabled=False),
        script.DevFeature(category="dev", mcp_name="absent-server", enabled=False),
    ]
    monkeypatch.setattr(script, "_features", lambda: features)
    monkeypatch.setattr(script.shutil, "which", lambda command: None)
    calls: list[list[str]] = []

    def fake_run(argv: list[str], **kwargs: object) -> SimpleNamespace:
        calls.append(list(argv))
        if argv[:3] == ["mise", "ls", "--installed"]:
            return SimpleNamespace(returncode=0, stdout="pypi:installed-tool 1.0\n", stderr="")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(script.subprocess, "run", fake_run)

    assert script.add_mcp_servers("claude-code") == 0
    assert calls.count(["mise", "ls", "--installed"]) == 1
    assert ["mise", "uninstall", "--all", "pypi:installed-tool"] in calls
    assert ["mise", "uninstall", "--all", "pypi:missing-tool"] not in calls
    assert ["bun", "x", "add-mcp", "remove", "present-server", "-a", "claude-code", "-y"] in calls
    assert ["bun", "x", "add-mcp", "remove", "absent-server", "-a", "claude-code", "-y"] not in calls
    assert config.read_text(encoding="utf-8") == original


@pytest.mark.parametrize("local_binary", ["/usr/local/bin/add-mcp", None])
def test_add_mcp_servers_prefers_local_add_mcp(script: ModuleType, monkeypatch: pytest.MonkeyPatch, local_binary: str | None) -> None:
    """Installed add-mcp is used directly; otherwise fall back to ``bun x add-mcp``."""
    feature = script.DevFeature(
        category="dev",
        tool="pypi:foo",
        mcp_command="cmd",
        mcp_name="server",
        enabled=True,
    )
    monkeypatch.setattr(script, "_features", lambda: [feature])
    monkeypatch.setattr(script, "installed_mise_tools", set)
    monkeypatch.setattr(script, "present_mcp_names", set)
    monkeypatch.setattr(script.shutil, "which", lambda command: local_binary)
    calls: list[list[str]] = []
    monkeypatch.setattr(
        script.subprocess,
        "run",
        lambda argv, **kwargs: calls.append(list(argv)) or SimpleNamespace(returncode=0),
    )

    assert script.add_mcp_servers("codex", mise_env="local") == 0
    prefix = ["add-mcp"] if local_binary else ["bun", "x", "add-mcp"]
    assert calls == [
        ["mise", "use", "pypi:foo@latest", "--env", "local"],
        [*prefix, "cmd", "-y", "-a", "codex", "-n", "server"],
    ]


def test_add_skillsets_prefers_local_add_mcp(script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """Skillset registration uses the same local-binary preference."""
    monkeypatch.setattr(script, "skillsets", lambda: ["docs"])
    monkeypatch.setattr(script.shutil, "which", lambda command: "/usr/local/bin/add-mcp")
    calls: list[list[str]] = []
    monkeypatch.setattr(
        script.subprocess,
        "run",
        lambda argv, **kwargs: calls.append(list(argv)) or SimpleNamespace(returncode=0),
    )
    serve = shlex.join(["uvx", "skillsets-mcp", "serve", "--config", ".config/skillsets", "--skillset", "docs"])

    assert script.add_skillsets("pi") == 0
    assert calls == [["add-mcp", serve, "-y", "-a", "pi", "-n", "skillsets-docs"]]
