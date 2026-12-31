# uv Projects

Project workflows for uv 0.14.0+. A project is a directory with `pyproject.toml`; `uv` creates and manages `.venv` and `uv.lock` for it.

## Initializing

```bash
uv init                 # initialize the current directory (application layout)
uv init my-project      # create and initialize a directory
uv init --app my-app    # application with a runnable entry point
uv init --lib my-lib    # library with a src/ layout
uv init --package my-pkg
uv init --bare          # pyproject.toml only, no sample files
uv init --no-readme
uv init --python 3.14   # choose the interpreter requirement
```

`uv init` writes `pyproject.toml`, `.python-version` (managed interpreter), `.gitignore`, and a sample module for app/package layouts. It also stages a git repository when none exists.

## Running code

```bash
uv run main.py                  # run a script
uv run -m pytest                # run a module
uv run my-cli --help            # run a console script/entry point
uv run ruff check .             # run a dev dependency tool
uv run --python 3.13 main.py    # override interpreter for one run
uv run --directory ../other -m pytest
uv run --env-file .env.test main.py
```

`uv run` syncs the project environment first, then executes. Do not call `python` or `python3` directly; never write `uv run python ...`.

## Dependencies

```bash
uv add httpx                          # runtime dependency
uv add "httpx>=0.28" "pydantic>=2.10"
uv add --dev pytest pytest-cov       # [dependency-groups] dev
uv add --group lint ruff             # custom group
uv add --optional docs mkdocs        # [project.optional-dependencies]
uv add --editable ../shared-lib      # editable local path
uv add -r requirements.txt           # import requirements into project deps
uv add --bounds compatible           # choose version constraint style
uv remove httpx
uv tree                              # show the resolved dependency graph
```

Rules:

- Use `uv add <package>` instead of `pip install`. Use `uv add --script <script> <package>` for standalone scripts.
- `uv add` updates `pyproject.toml`, resolves `uv.lock`, and syncs the environment.
- Keep `uv.lock` committed for applications, services, tools, and reproducible development environments. Never edit it by hand.
- To pin or upgrade deliberately:

```bash
uv lock                       # resolve/update the lockfile
uv lock --check               # fail if uv.lock is out of date
uv lock --upgrade             # upgrade all dependencies within constraints
uv lock --upgrade-package httpx
uv lock --dry-run
```

## Syncing and lockfile modes

```bash
uv sync                      # make .venv match uv.lock (updates the lock if needed)
uv sync --locked             # fail if uv.lock would change (CI)
uv sync --frozen             # use uv.lock as-is, never update it
uv sync --no-dev             # skip the default dev group
uv sync --all-groups --all-extras
uv sync --extra docs
uv sync --reinstall
```

| Mode | Reads lockfile | Updates lockfile | Use when |
| --- | --- | --- | --- |
| `uv sync` | yes | yes, if inputs changed | local development |
| `uv sync --locked` | yes | no; fails if out of date | CI, release gates |
| `uv sync --frozen` | yes | no; does not check freshness | reproducible environments where inputs are already known-good |
| `uv run --locked ...` | yes | no | CI commands |
| `uv run --frozen ...` | yes | no | offline/controlled environments |

`uv.lock` records the exact resolved versions and hashes for every platform. uv 0.14 requires a lockfile revision it understands and refuses a downgrade without `--refresh`.

## Dependency groups and extras

```toml
[dependency-groups]
dev = ["pytest", "pytest-cov"]
lint = ["ruff", "ty"]

[project.optional-dependencies]
docs = ["mkdocs"]
```

```bash
uv run -m pytest                    # default groups include dev
uv run --group lint ruff check .    # include a custom group
uv run --only-group lint ruff check .
uv run --extra docs mkdocs build
uv sync --all-groups --all-extras
```

## Python versions

```bash
uv python install 3.14          # install a uv-managed interpreter
uv python pin 3.14              # write .python-version
uv python list                  # installed and available interpreters
uv python find                  # path of the selected interpreter
uv python upgrade               # upgrade managed interpreters
uv venv --python 3.14           # create a venv explicitly (for tools that need one)
uv run --python 3.14 script.py
```

`requires-python` in `pyproject.toml` and `.python-version` drive selection; `uv run` chooses the right interpreter automatically. Set `requires-python` honestly (for example `>=3.14`) instead of relying on whatever interpreter is on `PATH`.

## Formatting and type checking (uv 0.14+)

```bash
uv format                       # format the project with Ruff
uv format --check               # check formatting without changing files
uv format --diff                # show a formatting diff
uv check                        # run ty type checking
uv check --fix                  # apply safe fixes
uv check --script tool.py       # check a PEP 723 script
uv check --all-groups
```

Both commands use the project environment and honour `--no-project`, `--locked`, `--frozen`, and `--no-sync`.

## Workspaces

A workspace is a root `pyproject.toml` with `[tool.uv.workspace]` and member packages:

```toml
[tool.uv.workspace]
members = ["packages/*"]
```

```bash
uv sync --all-packages
uv run --package api -m pytest
uv add --package api fastapi
uv lock --upgrade-package pydantic
```

One `uv.lock` at the workspace root covers all members; run commands from the root with `--package <name>` when targeting a member.

## Building and publishing

```bash
uv build                       # sdist + wheel into dist/
uv build --sdist --wheel
uv build --python 3.14
uv publish                     # upload to PyPI (uses UV_PUBLISH_TOKEN or keyring)
uv publish --index pypi
uv publish --trusted-publishing always
```

For libraries, set `[build-system]` (for example `hatchling` or `uv_build`) and version metadata in `pyproject.toml`; do not install `build` with pip — use `uv build`.

## Tools vs dependencies

| Need | Command |
| --- | --- |
| Tool used by the project (formatter, test runner, linter) | `uv add --dev ruff` then `uv run ruff ...` |
| One-off CLI tool | `uvx ruff check .` |
| Tool you use across projects | `uv tool install ruff` |
| Run a tool from a package without installing it | `uvx --from httpie http https://example.com` |
| Upgrade installed tools | `uv tool upgrade --all` |

```bash
uvx ruff check .
uv tool install ruff
uv tool upgrade ruff
uv tool list
uv tool uninstall ruff
```

`uvx` is shorthand for `uv tool run`: it runs the tool in an isolated ephemeral environment and does not modify the project. Never `pip install` a CLI tool.

## Migrating from pip/requirements

```bash
uv init --bare                          # inside an existing project
uv add -r requirements.txt              # convert dependencies
uv add --dev -r requirements-dev.txt
uv venv                                 # if a .venv is needed
uv sync
uv export --format requirements-txt > requirements.lock   # if a pip consumer needs one
```

For a legacy `requirements.in` workflow, replace `pip-compile` with `uv lock` and `uv export`; replace `pip install -r` with `uv sync`. Keep `uv pip` only for low-level compatibility when an external tool explicitly requires it; normal project work uses `uv add` and `uv sync`.

## Environment variables worth knowing

| Variable | Effect |
| --- | --- |
| `UV_CACHE_DIR` | Override cache location (useful in sandboxes/read-only homes) |
| `UV_PYTHON` | Default interpreter |
| `UV_PYTHON_DOWNLOADS=never` | Disable automatic Python downloads |
| `UV_LOCKED=1` | Force `--locked` behaviour |
| `UV_FROZEN=1` | Force `--frozen` behaviour |
| `UV_OFFLINE=1` | Disable network access |
| `UV_NO_SYNC=1` | Skip environment syncing in `uv run` |
| `UV_TLS_CA_STORE=system|bundled` | Select CA certificates (0.14+) |
| `UV_EXCLUDE_NEWER` | Limit candidate versions by date (0.14+ strict validation) |
