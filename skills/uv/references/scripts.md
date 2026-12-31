# uv Standalone Scripts and Tools

Standalone scripts are single Python files that declare their own interpreter and dependencies with PEP 723 inline metadata. They are portable: the script carries everything needed to run with `uv run`.

## Creating and editing metadata

Use uv to manage the metadata block:

```bash
uv init --script tool.py --python 3.14    # create a script with a PEP 723 block
uv add --script tool.py httpx rich        # add dependencies to the block
uv remove --script tool.py rich           # remove a dependency
uv lock --script tool.py                  # resolve and write tool.py.lock
```

A generated block looks like:

```python
# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "httpx>=0.28",
# ]
# ///

import httpx

def main() -> None:
    response = httpx.get("https://example.com", timeout=10)
    response.raise_for_status()
    print(response.status_code)

if __name__ == "__main__":
    main()
```

- Prefer `uv init --script`, `uv add --script`, and `uv remove --script` over hand-editing dependency entries; uv validates specifiers and updates the lockfile.
- A script can also be a plain file with no block if it uses only the standard library; `uv run script.py` still selects the project or managed interpreter.

## Running scripts

```bash
uv run script.py                     # standard invocation
uv run scripts/analyze.py --help
uv run --script script.py            # explicit script mode
uv run --python 3.13 script.py       # choose the interpreter
uv run --with rich script.py         # ephemeral dependency for this run
uv run --with-requirements req.txt script.py
uv run --isolated script.py          # ignore the current project/workspace
uv run --locked script.py            # fail if script.py.lock is out of date
uv run -m package.module             # run an installed module in the project env
```

Never use `python script.py`, `python3 script.py`, `python -m <module>`, or `python3 -m <module>`. Never use `uv run python ...`; the `python` argument is a redundant prefix, and `-c` one-liners should become a small script run with `uv run script.py` or a module run with `uv run -m <module>`.

## Script lockfiles (uv 0.14+)

```bash
uv lock --script tool.py           # writes tool.py.lock next to the script
uv run --locked tool.py            # verify + use the lockfile
uv run --frozen tool.py            # use exactly what is in the lockfile
```

Commit `tool.py.lock` alongside the script when reproducibility matters. Under `UV_LOCKED=1` or `UV_FROZEN=1`, uv 0.14 enforces the script lockfile instead of silently resolving new versions. Delete the `.lock` file only when you intend to re-resolve.

## Executable shebang scripts

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = ["httpx"]
# ///
```

```bash
chmod +x tool.py
./tool.py
```

The `#!/usr/bin/env -S uv run --script` shebang lets the operating system invoke uv directly. It remains portable because uv reads the PEP 723 block. On Windows, invoke `uv run tool.py` instead.

## Ephemeral dependencies and isolated execution

```bash
uv run --with httpx script.py             # add httpx just for this run
uv run --with "httpx>=0.28" -m pytest      # extra package + module
uv run --isolated --with rich script.py   # ignore local project config
uvx ruff check .                           # one-off tool
uvx --from httpie http https://example.com
```

Use `--with` for throwaway dependencies and `--isolated` when the script must not pick up the current project's `pyproject.toml` or `.venv`. For dependencies a script needs every time, put them in the PEP 723 block with `uv add --script`.

## Scripts vs projects

| Choose | When |
| --- | --- |
| Standalone script | One file, small dependency set, copyable/portable, CLI utility, skill script |
| Project | Multiple modules/packages, test suite, dev tooling, lockfile shared across app and libraries, building/publishing a distribution |

Convert a script into a project when it gains tests, multiple modules, or a `pyproject.toml`; convert a small project tool into a script when it must remain self-contained.

## Tools

```bash
uvx ruff check .                           # run a tool without installing it
uv tool install ruff                       # install a tool persistently
uv tool install --python 3.14 ruff
uv tool upgrade ruff
uv tool upgrade --all
uv tool list
uv tool uninstall ruff
uv tool dir
```

- `uvx` (same as `uv tool run`) uses a cached isolated environment per tool; it is ideal for linters, formatters, and converters.
- `uv tool install` exposes the tool's console scripts on `PATH` in uv's tool bin directory.
- Use `uvx tool@version` to pin a tool version for one run; `uv tool install tool@version` to pin persistently.
- Never use `pip install` or `pip3 install` for either workflow.
