# Plan: support Locust 2.48.0

Status: done except the pin decision. No library code changed; tests, lock and CHANGELOG updated. Last verified Locust version in the repo: 2.47.0 (`uv.lock` line 1116). Pin today: `locust>=2.30,<3` (`pyproject.toml` line 15).

## Result of the check

- Locust 2.48.0 was uploaded 2026-12-02, `requires_python >=3.11` (PyPI JSON, https://pypi.org/pypi/locust/2.48.0/json). Same Python floor as this library.
- Measured: in a throwaway venv with locust 2.48.0, gevent 26.9.0, geventhttpclient 2.6.2, pyzmq 27.3.0, requests 2.34.2, urllib3 2.8.0, the suite ran with 378 passed, 6 skipped, 1 failed. Command: `pytest tests` with `PYTHONPATH=src`, ignoring `tests/e2e_distributed` and `tests/test_studio_typing.py` (PySide6 not installed). The one failure, `tests/test_k6_emit.py::test_project_passes_dryrun_and_robocop`, is the missing `robocop` in that venv, not Locust.
- Measured: a file diff of the 2.47.0 and 2.48.0 wheels shows `env.py`, `html.py` and `exception.py` unchanged; `stats.py`, `runners.py`, `main.py`, `argument_parser.py`, `clients.py`, `event.py`, `web.py`, `user/task.py` and `user/users.py` changed.
- Verdict: no code change is needed for the library to work. The work is a pin and lock bump, three added tests, docs and a CHANGELOG line.

## What the library touches

| Locust API | Library use | Source line |
|---|---|---|
| `locust.env.Environment` | in-process run | `src/LocustLibrary/runner.py` 10, 68 |
| `locust.stats.stats_history` | history greenlet | `runner.py` 11 |
| `locust.stats.StatsCSV` | one-shot CSV export via `requests_csv`, `failures_csv`, `exceptions_csv` | `reporting.py` 10, 41-44 |
| `locust.html.get_html_report` | HTML report | `reporting.py` 9, 54 |
| `stats.total.get_current_response_time_percentile` | stop rules | `stoprules.py` 91 |
| `HttpUser` (requests based), `catch_response=True`, `StopUser` | tasks | `users.py` 8-9, 41-42, 78 |
| `request.measure("RF", name)` | RF keyword timing | `users.py` 33 |
| `LoadTestShape` | stages | `shape.py` 3 |
| `python -m locust --master / --worker` subprocess | distributed | `distributed.py` 18-27 |

The library never uses `FastHttpUser`, `--csv`, `--json`, `--show-task-ratio` or MQTT/Postgres contrib users.

## What changed in 2.48.0 and what it means here

Source for every PR: https://github.com/locustio/locust/releases/tag/2.48.0 (release dated 02 Dec; year 2026 from the PyPI upload time).

| PR | Change | Touches library | Risk |
|---|---|---|---|
| #3592, #3601 | percentiles kept between min and max; also for the current-window percentile when the window has requests | Yes: `stoprules.py` 91 reads the current percentile. Measured in the wheel diff: `get_response_time_percentile` and `get_current_response_time_percentile` now clamp via `_within_min_max_response_time` | Low. A p95 stop rule can read a lower value than before in a run with few slow requests. Verified in source, not by a run |
| #3604 | percentile labels like `55.0%` become `55%` | Only if a consumer parses CSV headers | Low. The library writes headers `50%`..`99.9%`; verify by a header assertion |
| #3575, #3606 | CSV files written as UTF-8 with `newline=""`; final stats written on shutdown | The library writes its own CSV with the same settings (`reporting.py` 27, 103). `StatsCSV.requests_csv` is unchanged in shape (stats.py 1045-1048) | Low |
| #3612 | `--json` output keeps per-endpoint stats, no longer resets entries | No: library does not use `--json` | None |
| #3593 | `--show-task-ratio` uses dispatcher distribution | No | None |
| #3617, #3595 | worker spawn args built once; locustfile read as UTF-8 before sending to workers | Yes in `distributed.py`: workers get the locustfile from disk (`-f`), and generated locustfiles may hold non-ASCII text | Low. Verify with `tests/e2e_distributed` (not run here) |
| #3583 | previous request name restored after temporary grouping | Only if tasks use `client.request_name` grouping; library passes `name=` (`users.py` 42) | None |
| #3589, #3590 | task-control exceptions pass through measured requests and `rest()` | `request.measure` (`users.py` 33) wraps RF keywords; `StopUser` raised in a task (`users.py` 78) is outside the `with` | Low. Add a test that a keyword raising StopUser or RescheduleTask is not counted as a failure (unverified) |
| #3608, #3607, #3605, #3603, #3602, #3588 | FastHttpUser and HttpSession fixes | No: not used | None |
| #3579 | bumped dependencies | PyPI 2.48.0 now requires `certifi>=2026.10.19`, `requests>=2.33.1`, `urllib3>=2.8.0`, `gevent>=24.11.1`, `geventhttpclient>=2.5.1`, `pytest<10,>=8.3.3`, `python-engineio>=4.12.2`, `python-socketio[client]>=5.13.0`, `dnspython>=2.9.2` (extra) | Medium for users with pinned old `requests` or `urllib3`; resolver raises the floor. Compare against the 2.47.0 metadata: not done |
| (wheel diff only, no release note) | `RequestStatsAdditionError` removed from `locust/stats.py` (present in 2.47.0 line 145, absent in 2.48.0) | Library and tests do not import it (grep of `src` and `tests`) | Low; no release-note entry found, so cause unverified |
| #3577, #3580, #3581, #3582, #3584 | URL locustfile, Postgres, MQTT, `rest()` fixes | No | None |
| #3594 | CI prerelease setting for Python 3.15 | No | None |

## Ordered steps

1. Step: record the baseline. Files: none. Change: run `pytest tests` on 2.47.0 in a throwaway venv and keep the count. Check: 378 passed on 2.48.0 is the comparison. Risk: none. Verified: 2.48.0 side measured, 2.47.0 side not.
2. Step: run the distributed end-to-end tests on 2.48.0. Files: `tests/e2e_distributed`. Change: none. Check: all pass; look at the UTF-8 and worker-spawn paths (#3595, #3617). Risk: medium, the only Locust-changed path not run. Verified: no, not run.
3. Step: bump the lock. Files: `uv.lock`. Change: `uv lock --upgrade-package locust` so 2.48.0 and its new dependency floors are locked. Check: `git diff uv.lock` shows locust 2.47.0 to 2.48.0 plus the dependency bumps and nothing else. Risk: low. Verified: no.
4. Step: decide the pin (open decision 1). Files: `pyproject.toml` line 15, `README.md` line 28. Change: keep `locust>=2.30,<3` or raise the floor to `>=2.48`. Check: `uv lock` resolves; README text matches the pin. Risk: low. Verified: no.
5. Step: add the percentile-clamp test. Files: new case in `tests/test_stop_rules.py`. Change: build a real `StatsEntry` with a few requests, assert `get_current_response_time_percentile(0.95)` lies between min and max, and that a p95 stop rule reads it. Check: fails on 2.47.0, passes on 2.48.0 (or note it as 2.48-only with a skip below that version). Risk: low. Verified: no.
6. Step: add the CSV header and encoding test. Files: `tests/test_gaps.py` near line 83. Change: use a request name with non-ASCII text, call `write_csv_report`, read back as UTF-8, assert no `\r\r\n` and headers `50%`,`90%`,`95%`,`99%`,`99.9%`. Check: passes on both versions. Risk: low. Verified: no. Note: my probe wrote a header row only, because an Environment with no runner records no events; use the runner path the existing test uses.
7. Step: add the task-control test. Files: `tests/test_python_tasks.py` or `tests/test_edge_cases.py`. Change: a keyword that raises `StopUser` or `RescheduleTask` under `request.measure`; assert no failure row. Check: matches 2.48.0 behavior (#3589). Risk: low. Verified: no.
8. Step: smoke a real run on 2.48.0. Files: none. Change: run one sample suite from `samples/` with `run_load_test`, then export CSV and HTML. Check: report opens; stats rows present. Risk: low. Verified: no (HTML export needs a runner; `get_html_report` read `environment.runner.stats` in my probe, which had none).
9. Step: update the CHANGELOG under Unreleased. Files: `CHANGELOG.md`. Change: one line, "Tested with Locust 2.48.0." Check: line sits above `## 2.0.0`. Risk: none. Verified: no.
10. Step: update the skill note if it states a Locust version. Files: `.skills/using-locust-library`. Change: only if a version appears there; the copy read here (`~/.claude/skills/using-locust-library/SKILL.md`) names none. Risk: none. Verified: no.

## Open decisions

1. Raise the floor from 2.30 to 2.48? Keeping 2.30 means the percentile clamp and UTF-8 CSV fixes are absent for some users, and the 2.30 to 2.46 range has not been run. Best case of raising: one tested range. Cost: users on older Locust must upgrade. Lean (Recommended): keep `>=2.30,<3`, test in CI on 2.30 and 2.48, add a skip marker to the percentile test below 2.48.
2. Should the percentile clamp test be version gated, or assert only the new behavior?
3. Releases between 2.47.0 and 2.48.0: none found; the lock shows 2.47.0 dated 2026-10-21 and 2.48.0 dated 2026-12-02. Releases between 2.30 and 2.47 were not read.

## Results of the run

- Full suite (`pytest tests`, Studio typing test ignored): green on locust 2.30.0, 2.47.0 and 2.48.0. `tests/e2e_distributed`: 6 passed, 1 skipped on 2.30.0 and 2.48.0.
- `tests/test_pacing.py` patched a clock that 2.30 lacks; it now patches whichever of `perf_counter` or `time` exists. `tests/test_stats_rows.py` read a zero failure rate on 2.48 because both timestamps matched; it now sets a 10 s window.
- Dependency delta 2.47.0 to 2.48.0 (PyPI metadata): adds `certifi>=2026.10.19` and `urllib3>=2.8.0`; every other floor is unchanged.
- `RequestStatsAdditionError` was removed by PR #3586 (chore: remove unused code), which is in the 2.48.0 release list; the library does not import it.
- Smoke run on 2.48.0 against a local server: 112 requests, 0 failures, UTF-8 CSV with a non-ASCII request name, HTML report written.
- New tests in `tests/test_locust_upgrade.py`; the percentile and task-control tests skip below 2.48.

## Not researched

- Locust docs and CHANGELOG pages for the range; the GitHub compare view (the wheel diff stood in for it).
- Each PR page and diff; only the release list and the wheel diff were read.
- Dependency versions of 2.47.0 for the exact dependency delta.
- Releases 2.30 to 2.46.
- `tests/e2e_distributed` and the Studio tests (PySide6) on 2.48.0.

## Pin decision

The floor is raised to `locust>=2.48.0,<3` (owner, 2026-12-06). 2.48.0 closes the percentile, CSV and task-control gaps; 2.47.0 made `/stop` and `/stats/reset` POST-only, which the library never calls. Full suite green on 2.48.0.
