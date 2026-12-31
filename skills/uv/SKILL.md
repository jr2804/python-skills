---
name: uv
description: Use when running Python scripts or modules, managing Python projects, dependencies, lockfiles, virtual environments, Python versions, or CLI tools with uv (0.14+). Enforces uv run instead of python/python3, uv run -m instead of python -m, never uv run python, and uv add instead of pip install.
license: MIT
---

# uv

Use `uv` as the single entry point for Python: running code, resolving dependencies, selecting interpreters, and managing projects, scripts, and tools. This skill targets **uv 0.14.0+**.

## Non-negotiable rules

These rules are absolute. When documentation, a README, or a habit shows a bare `python`, `python3`, or `pip` command, translate it before running or writing it.

| Never use | Always use | Why |
| --- | --- | --- |
| `python <script.py>` or `python3 <script.py>` | `uv run <script.py>` | `uv` selects the project interpreter, syncs the environment, and resolves script dependencies |
| `python -m <module>` or `python3 -m <module>` | `uv run -m <module>` | Runs the module in the uv-managed environment without a bare interpreter |
| `uv run python ...` | `uv run ...` | `python` is a redundant dummy prefix in `uv run`; `uv run python -c` is forbidden — put the code in a script or module and run `uv run <script.py>` / `uv run -m <module>` |
| `pip install <package>` or `pip3 install <package>` | `uv add <package>` | Dependencies belong in `pyproject.toml` and `uv.lock`; use `uv add --script <script> <package>` for scripts and `uv run --with <package> ...` for ephemeral one-offs |
| `python -m venv .venv` | `uv venv` or `uv sync` | `uv` creates and manages `.venv` itself |
| `pip freeze`, `pip list` | `uv tree`, `uv pip list` (low-level only) | uv has first-class inspection commands |

Examples of the forbidden forms and their correct replacements:

```bash
# WRONG
python scripts/build.py
python3 -m pytest
uv run python scripts/build.py
uv run python -m http.server 8000
pip install httpx

# RIGHT
uv run scripts/build.py
uv run -m pytest
uv run -m http.server 8000
uv add httpx
```

> There is no `uv run -c <code>` flag. For a one-off snippet, write a temporary script and run it with `uv run /tmp/check.py`, or add a module and run `uv run -m <module>`.

## Choose the right workflow

| Situation | Use | Start with |
| --- | --- | --- |
| Multi-file application or library with `pyproject.toml` | Project | `uv init my-project` then `uv add <package>` |
| Single-file tool with inline dependencies | Standalone script (PEP 723) | `uv init --script tool.py` then `uv add --script tool.py <package>` |
| One-off command from a package you don't want installed | Ephemeral run or tool | `uv run --with <package> <script.py>` or `uvx <tool>` |
| CLI tool you use repeatedly | `uv tool install` | `uv tool install ruff` |
| Pin an interpreter for a project or script | Python version management | `uv python pin 3.14` |

## Projects

```bash
uv init my-project              # app with pyproject.toml, .python-version, main.py
uv init --lib my-library        # importable package with src/ layout
cd my-project
uv add httpx pydantic           # runtime dependencies -> pyproject.toml + uv.lock
uv add --dev pytest pytest-cov  # development dependency group
uv remove httpx                 # remove a dependency
uv sync                         # create/update .venv from the lockfile
uv run my-project               # entry point or tool in the project environment
uv run -m pytest                # run a module available to the project
```

- Commit `pyproject.toml`, `uv.lock`, and `.python-version` (when pinned). Never hand-edit `uv.lock`; change dependencies and let `uv lock`/`uv add` rewrite it.
- `uv sync` is the only command needed to make `.venv` match the lockfile. Do not activate it manually just to run code — `uv run` uses the project environment automatically.
- Add dependency groups with `uv add --group lint ruff` or optional extras with `uv add --optional docs mkdocs`; run with `uv run --group docs ...` or `uv run --extra docs ...`.
- Use `uv format` and `uv check` (uv 0.14+) for Ruff formatting and ty type checking: `uv format --check .`, `uv check`, `uv check --fix`.
- Detailed project workflows, workspaces, publishing, and lockfile semantics: [references/projects.md](references/projects.md).

## Standalone scripts

A standalone script declares its interpreter and dependencies in a PEP 723 block and remains portable:

```python
# /// script
# requires-python = ">=3.14"
# dependencies = ["httpx>=0.28"]
# ///

import httpx

print(httpx.get("https://example.com").status_code)
```

```bash
uv init --script tool.py --python 3.14   # create a script with the PEP 723 block
uv add --script tool.py httpx           # add a dependency to the block and lockfile
uv run tool.py                          # run it with its declared environment
uv lock --script tool.py                # write tool.py.lock (commit it)
uv run --locked tool.py                 # CI/reproducible runs fail if the script lockfile drifts
```

- `uv run script.py` is valid for scripts with a PEP 723 block, a shebang, or the current project.
- A script with a `#!/usr/bin/env -S uv run --script` shebang can be executed directly after `chmod +x`; `uv run --script script.py` makes the script mode explicit.
- Prefer managing the PEP 723 block through `uv init --script`, `uv add --script`, and `uv remove --script` instead of hand-editing dependency tables.
- uv 0.14+ enforces script lockfiles under `UV_LOCKED`/`UV_FROZEN`; commit `script.py.lock` for reproducible scripts.
- More on script modes, shebangs, and ephemeral dependencies: [references/scripts.md](references/scripts.md).

## Python versions and environments

```bash
uv python install 3.14              # install a managed interpreter
uv python pin 3.14                  # write .python-version for this project
uv venv --python 3.14               # explicit environment if you need one without a project
uv run --python 3.13 script.py      # one-off interpreter override
```

- `uv` discovers `requires-python`, `.python-version`, and existing `.venv`; prefer letting it manage interpreters. Never call `python` to discover a version — use `uv run --version` on a script or `uv python find`.
- For an existing requirements file, `uv add -r requirements.txt` converts it into project dependencies instead of installing into the environment directly.
- For environments constrained by tooling (Docker, CI, IDE), see [references/ci.md](references/ci.md).

## Tools

```bash
uvx ruff check .                    # run a tool once in an isolated environment
uvx --from httpie http https://example.com
uv tool install ruff                # install a persistent CLI tool
uv tool run ruff check .
uv tool list
uv tool upgrade --all
```

- Use `uvx` for one-off tools; use `uv tool install` for tools you invoke repeatedly. Do not `pip install` either category.
- Project-local tools belong in dev dependencies (`uv add --dev ruff`) and run via `uv run ruff ...`.

## CI and reproducibility

- Install uv in CI with `astral-sh/setup-uv` and run `uv sync --locked`; run code through `uv run`. Never add a `pip install` step.
- `--locked` asserts the lockfile is up to date and fails if it would change; `--frozen` uses the lockfile as-is without updating it. Use `--locked` in CI, `--frozen` when the lockfile must not be modified.
- Check a lockfile with `uv lock --check`; update deliberately with `uv lock --upgrade` or `uv lock --upgrade-package <package>`.
- uv 0.14 uses a content-addressed cache by default; for certificate or cache issues use `--tls-ca-store system|bundled` and `uv cache clean`/`uv cache prune`.
- Full GitHub Actions, Docker, and migration recipes: [references/ci.md](references/ci.md).

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Running `python script.py` after `uv sync` | `uv run script.py` — sync alone does not make bare `python` safe |
| `uv run python script.py` or `uv run python -m pytest` | `uv run script.py`, `uv run -m pytest` |
| `pip install` inside a uv project | `uv add <package>` |
| Activating `.venv` manually | Let `uv run` manage the environment; activation is optional |
| Editing `uv.lock` or a PEP 723 dependency list by hand | Use `uv lock`, `uv add`, `uv add --script` |
| `uv sync --locked` without a committed lockfile | Commit `uv.lock` (or run `uv lock` first) |
| Global `uv tool install` for project dependencies | Add them to the project with `uv add --dev` and run with `uv run` |
| Forgetting `uv run` in subprocesses or Makefiles | Every Python invocation must go through `uv run` |

## References

- [references/projects.md](references/projects.md) — project setup, dependency groups, workspaces, lockfiles, build/publish, migration.
- [references/scripts.md](references/scripts.md) — PEP 723 scripts, shebangs, script lockfiles, ephemeral runs, and tools.
- [references/ci.md](references/ci.md) — GitHub Actions, Docker, caching, reproducibility, and troubleshooting.
