# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Calendar Versioning](https://calver.org/) (`YYYY.MM.N`).

Release tags (`YYYY.MM.N`, e.g. `2027.01.0`) are the version users pin with
`npx skills add <owner>/<repo>@YYYY.MM.N`, so keep this file honest — an entry per
tag, newest first, and nothing under `Unreleased` that is already released.

## [Unreleased]

### Added

- `python-ultimate` skill with comprehensive Python development guidance and
  aligned `uv run`/`uv add` rules.
- `uv` skill for uv 0.14+: non-negotiable execution rules, project, script,
  tool, and CI/Docker workflows.
- `[skillsets.python]` declaration serving local skills plus the pinned
  external `jr2804/pyreorder` skill over MCP.
- Initial scaffold: skill validator, bundler, and the documentation set.

[unreleased]: https://github.com/jr2804/python-skills/compare
