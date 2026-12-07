# Preview API uses opaque handles and one state-transition primitive

A preview is created by a builder method and passed around as an opaque handle: users never import or construct the type, and all settings — content, layout, label, storage, before-change hook — live on the handle. Everything a trigger does to a preview goes through one state-transition primitive: switching installs a state, updating applies a patch producer, and cycling advances a sequence of states; an update is a one-element sequence, so the "advance only when active, otherwise focus the last state" rule is shared rather than reimplemented.

## CONSIDERED OPTIONS

- Importing a `Preview` class, constructing plain dicts, or referencing registered names: rejected because each either costs an import, loses identity and IDE completion, or turns typos into runtime errors.
- Keeping state updates and cycling as separate mechanisms with separate gating options (`mutate_only_when_already_focused` vs `advance_only_when_active`): rejected as two names for one concept.
- Extending conflict cycling (`on_conflict="cycle with"`) to cover variants: rejected because it cycles whole bindings and cannot express per-preview state.

## CONSEQUENCES

- Conflict cycling remains the generic binding-level axis; preview sequences are the preview-level axis.
- `.update_preview(...)` is sugar over the same primitive with `only_when_active` and `focus` options.
- The old `Preview`, `PreviewMod`, `PreviewMutationArgs`, and `PreviewMutator` surface is retired; migration is a clean break.
- Window settings are kwargs compiled to a complete fzf window spec, with a raw string escape hatch; Python preview content stores output automatically, shell content opts in.

See `docs/design/previews.md` for the full model and API.
