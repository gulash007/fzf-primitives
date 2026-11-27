# Improvements

Prioritized work for `fzf_primitives`, from a repository inventory on 2026-11-27 at commit `10c298e`. Phases are ordered; each assumes the previous one is done. See `GLOSSARY.md` for vocabulary and `docs/adr/` for recorded decisions.

## PARKED WORK

The former `stash@{0}` and the untracked pile were triaged on 2026-11-27. Landed on main: the stored-preview `printf` fix and the `open_in` absolute-path fix. Everything else is preserved on the local branch `wip/pending-2026-11-27` (not pushed): the preview "main preview" refactor, scaffolding, manual test scenarios, orphan drafts, personal scripts, and experiments. Review or cherry-pick from there.

## NOW

1. **Docs truth pass**: the README is a 16-line stub with an empty Installation section, `CHANGELOG.md` is empty, and the pyproject description is the placeholder "Add your description here". Write real install/quickstart content, seed the changelog, and settle one fzf version policy (README says 0.74.3+, pyproject says `>=0.65.0`).
2. **Dependency truth**: `requests` is declared but unused (the controller uses `urllib`), while `nc` is required for every callback but undeclared. Drop the former; declare or replace the latter.
3. **Test triage**: manual demos and empty stubs live under `tests/`, and the integration tests need a real fzf binary and a TTY with no skip guards. Move demos out (or convert them to `examples/`), add skip guards and a marker to split unit tests from real-fzf integration, remove interactive assertion-free tests, and take a coverage baseline.
4. **CI**: no workflow exists. Add GitHub Actions running uv, ruff, and pytest against a pinned fzf.

## NEXT

5. **Types, formatting, linting**: there is no type checker or formatter, and ruff runs a minimal rule set. Add mypy or pyright, `ruff format`, expanded rules, and pre-commit.
6. **Release and consumer alignment**: the `production` and `ssd` mirrors are two commits behind main at v0.14.3, 7 of 9 consumers still pin `<0.14.0`, and editable installs point at `/opt/python-toolbox/src/fzf_primitives`. Fast-forward or retire the mirrors and bring consumer pins forward.
7. **Generated-artifact check**: `TriggerAdder.py` is 2,233 generated lines. Keep it checked in, but add a CI check that regeneration from the pinned fzf manual produces no diff.
8. **Small cleanups**: empty `exceptions.py`, duplicate `VerboseCalledProcessError`, the stale 2023 `actions` branch, and any dead scaffolding that survives the stash phase.
9. **Result and end contract review**: `Result` never uses fzf stdout, ending is signaled through a callback, fallback state can be stale, and streaming mode disables reload actions. Design a cleaner contract; if it changes hard-to-reverse behavior, record it in an ADR that supersedes or updates ADR 0004.

## LATER

10. **Performance dossiers**: the tags `❗StartupSpeedDrop` and `❗ServerCallSpeedDrop` mark known regressions. Benchmark startup and callback round-trip, then decide whether the transport should evolve (feeds ADR 0001). The parked work also notes that fzf's `{*}` matched placeholder is too slow to track visible matches, and asks for custom placeholder support.
11. **API and naming cleanup**: the public import surface leaks `core.FzfPrompt`, `ActionMenu` is a registry rather than a menu, and `Mod` coexists with an empty `plugins/` package. Align names with `GLOSSARY.md` when the cleanup lands.
12. **Options generation**: `Options.py` is a ~708-line hand-written fluent API over fzf flags; the draft `value_adder.py` and `env_vars.py` suggest generating it the way `TriggerAdder` is generated.
13. **Control-plane simplification**: revisit the dual channel only if performance evidence justifies it (see ADR 0002).
