# Agent guide

This repo is a Robot Framework library that drives Locust. It is not the
Locust project.

Install: `uv sync`. Python 3.11 or newer; Locust 2.48.0 or newer.
Build: `uv build`.

Layout: `src/LocustLibrary` (library; `k6/` is the rflocust-k6 converter,
`studio/` the Qt app), `tests`, `atest` (Robot suites), `docs`, `samples`,
`evals`.

Read these before changing code:

- `.skills/checking-locust-library/SKILL.md`
- `.skills/changing-locust-library/SKILL.md`

To write or run a load suite with the library: `.skills/using-locust-library/SKILL.md`.

`evals/hooks/mr_guard.py` is the check an external merge request must pass.

## Hard rules

- No comments in code; docstrings only, and none with dates or history.
- Plain ASCII in every file you write.
- Run `pyright` and the checks above; both must be clean.
- Never push without the owner's yes. Show the repo, branch, remote and the
  exact commits first.

## Release

1. Move the Unreleased lines in `CHANGELOG.md` under the new version and bump
   `version` in `pyproject.toml`.
2. Run the checks above, then `uv build`.
3. The owner publishes a GitHub release; CI then runs the checks and uploads
   to PyPI with trusted publishing.
