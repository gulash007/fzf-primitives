# Project Conventions

## COMMIT MESSAGES

Format: `<type>: [<scope>: ]<Capitalized imperative subject>` with no trailing period.

- **Types:** `feat`, `fix`, `ref`, `chore`, `test`, `docs`, `perf`, `style`, `log`, `rm`. `ref` covers behavior-preserving restructuring and renames; `rm` marks removals and usually appears in a compound type. Join types with `+` when a commit spans concerns, primary first: `feat+test:`, `fix+test:`, `feat+ref:`.
- **Scope:** Optional; omit it for cross-cutting changes. Use the module (`server`, `previewer`, `options`, `on_trigger`, `mods`), class (`FileViewer`, `MoveBy`), or file (`.gitignore`, `Options.py`) as spelled in code. Join modules with `+` (`prompt_data+execute_fzf`) and nest scopes with `:` (`mods: SelectBy`).
- **Subject:** Imperative mood, capitalized after the colon. Keep it concise; recent subjects are typically under 80 characters.
- **Body:** Optional and separated from the subject by one blank line. Add one when the subject does not convey the motivation: a short paragraph explaining what the change accomplishes and why, in full sentences. Most commits have no body.
- Older commits may use a bare module prefix (`mods: ...`) or no prefix; follow the format above for new commits.

Examples:

```text
feat: mods: Add the preview preset chooser
fix: previewer: Validate layouts when previews and variants are created
ref: mods: Rename preview namespace to PreviewBuilder
fix+test: server: Fix missing last field in payload if the field is empty
chore: Bump version to 0.14.3
```

Example body (from `fix: mods: Bind the Mod.default hotkeys`):

```text
The preset methods were referenced without call parentheses, so default() registered no actions.
```

## DOCUMENTATION

- `GLOSSARY.md` — canonical domain vocabulary; keep definitions free of implementation details.
- `docs/adr/` — recorded architectural decisions, one file per decision.
- `docs/IMPROVEMENTS.md` — prioritized backlog.
