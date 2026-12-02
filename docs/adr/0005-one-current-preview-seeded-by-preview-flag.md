# One current preview, seeded by --preview

fzf has a single persistent preview: `--preview` seeds the command and layout, `change-preview*` replaces them, and cursor movement re-runs the stored command; a separate transient `preview(...)` action shows a one-off. The library models exactly that: one current preview per prompt, with the initial preview emitted as `--preview*` flags and every switch emitted as `change-preview*`, so "main preview" disappears as a concept. The initial preview is seeded with flags rather than a `start:change-preview` binding because fzf's `--height` auto-fit and preview activation ordering both depend on the command being known at startup.

## CONSIDERED OPTIONS

- `start:change-preview(...)` for the initial preview (the parked refactor): rejected because the preview is excluded from startup auto-fit and can race activation without `--sync`.
- Keeping the main/change split: rejected because fzf has no such distinction; it is an artifact of how the library emitted flags.
- Treating the transient `preview(...)` as a second way to define previews: rejected; it is a one-off action, not persistent state.

## CONSEQUENCES

- A triggerless preview definition sets the initial current preview; a second triggerless registration is an error rather than an ordering rule.
- Switches replace the current preview; `refresh-preview` remains the way to force a re-run of an unchanged command.
- Window layout must be emitted as a complete spec because fzf resets unstated fields to the `--preview-window` baseline.

See `docs/design/previews.md` for the full model and API.
