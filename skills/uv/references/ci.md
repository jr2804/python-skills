# uv in CI, Docker, and Migration

Recipes for uv 0.14.0+ that keep every Python invocation behind `uv run` and every dependency behind `uv add`/`uv sync`.

## GitHub Actions

```yaml
name: CI

on:
  push:
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.14"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v10.4.2
        with:
          python-version: ${{ matrix.python-version }}
          enable-cache: true
      - run: uv sync --locked
      - run: uv run -m pytest
      - run: uv run ruff check .
      - run: uv format --check
      - run: uv check
```

- `setup-uv` installs uv and can install the matrix interpreter; no `actions/setup-python` is needed when `python-version` is supplied there.
- Use `uv sync --locked` so CI fails when `uv.lock` is stale instead of silently re-resolving.
- Run commands with `uv run`, including `uv run -m pytest` and `uv run scripts/check.py`.
- Cache the uv cache, not `~/.cache/pip`; `enable-cache: true` handles it. Use `cache-dependency-glob` if the default (`uv.lock`) does not cover your inputs.

### Matrix over several Python versions

```yaml
      - uses: astral-sh/setup-uv@v10.4.2
        with:
          python-version: ${{ matrix.python-version }}
      - run: uv sync --locked
      - run: uv run -m pytest
```

For an installed uv binary, `uv python install 3.13 3.14` works too; let `setup-uv` manage the matrix for cleanliness.

### Release / build job

```yaml
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv build
      - run: uv publish
        env:
          UV_PUBLISH_TOKEN: ${{ secrets.PYPI_TOKEN }}
```

Use trusted publishing where possible (`uv publish --trusted-publishing always`) instead of a long-lived token.

## Docker

```dockerfile
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.14-slim
COPY --from=uv /uv /uvx /bin/

WORKDIR /app

# Install dependencies first for layer caching
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY . .
RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH"
CMD ["uv", "run", "-m", "my_app"]
```

- Copy `uv` from the official image (or `COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/`).
- Set `UV_COMPILE_BYTECODE=1` and `UV_LINK_MODE=copy` when building images to avoid hardlink/cache surprises.
- `--no-install-project` before copying source maximizes cache reuse; the second `uv sync` installs the project.
- `uv sync --locked --no-dev` avoids dev dependencies in production.
- Do not run `pip install` in the image; everything comes from `uv sync`.
- `ENV PATH="/app/.venv/bin:$PATH"` makes console scripts available while `uv run` still remains the canonical entry point.

## Migrating an existing repository

```bash
uv init --bare
uv add -r requirements.txt
uv add --dev -r requirements-dev.txt
uv lock
uv sync
uv run -m pytest
```

- Replace every `python ...` / `python3 ...` in scripts, Makefiles, docs, and CI with `uv run <script.py>` or `uv run -m <module>`.
- Replace every `pip install ...` with `uv add <package>` (or `uv add --dev`), and `pip install -r` with `uv sync`.
- Replace `uv run python ...` with `uv run ...`, `uv run <script.py>`, or `uv run -m <module>`.
- Convert `requirements.in` + pip-compile flows to `uv lock` + `uv export --format requirements-txt` if a non-uv consumer still needs a requirements file.
- Remove manual `python -m venv .venv` and activation steps; `uv sync`/`uv run` manage `.venv`.
- If a Makefile or Taskfile invokes Python, route it through uv too (`uv run -m ...`); set `UV` as a variable if needed for overrides.

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `error: No virtual environment found` | Run `uv sync` or any `uv run` command; don't call `python` directly |
| `The lockfile at uv.lock is out of date` with `--locked` | Run `uv lock` (or `uv add`/`uv remove`) locally and commit `uv.lock` |
| Script resolves unexpected packages | Check for a project `pyproject.toml`; use `uv run --isolated script.py` or explicit `--with` |
| `UV_LOCKED` fails for a script | Run `uv lock --script script.py`, commit `script.py.lock` |
| Certificate/TLS failures behind a corporate proxy | Try `uv --tls-ca-store system ...` (or `bundled`); set `UV_CERT` only if a custom path is required |
| Cache permission errors in sandbox | Set `UV_CACHE_DIR` to a writable temporary directory |
| Offline environment | Run with `--offline` after the cache is populated; use `--frozen` with an existing lockfile |
| uv refuses to downgrade lockfile revision | uv 0.14 requires `--refresh` to deliberately downgrade; normally upgrade uv instead |
| Invalid `exclude-newer` date | uv 0.14 validates strictly; use an RFC 3339 date/timestamp such as `2026-12-17T00:00:00Z` |
| Wrong interpreter selected | `uv python pin 3.14` or `uv run --python 3.14 <script.py>`; inspect with `uv python find` |

## Reproducibility checklist

- `uv.lock` committed and up to date (`uv lock --check`).
- Script lockfiles committed for scripts with PEP 723 dependencies (`uv lock --script tool.py`).
- CI uses `uv sync --locked` and `uv run ...`.
- `.python-version` or `requires-python` states the intended interpreter.
- No bare `python`, `python3`, `pip`, `pip3`, or `uv run python` anywhere in automation or docs.
- `uv format --check` and `uv check` pass in CI (uv 0.14+).
