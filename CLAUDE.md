# Project Conventions

## COMMIT MESSAGES

Inferred from history: `type: [scope:] Capitalized subject`, imperative, no trailing period. Types seen: `feat`, `fix`, `test`, `chore`, `style`, `docs`; compound types join with `+` (for example `fix+test:`). Scopes name the module or behavior (for example `server`, `options`, `FileViewer`). Bodies are rare; add one only when the why is not evident.

Explicit sources in the repo (`CONTRIBUTING.md`, commit templates, commitlint config) take precedence if they ever appear.

## DOCUMENTATION

- `GLOSSARY.md` — canonical domain vocabulary; keep definitions free of implementation details.
- `docs/adr/` — recorded architectural decisions, one file per decision.
- `docs/IMPROVEMENTS.md` — prioritized backlog.
