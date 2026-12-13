# Preview redesign

Status: implemented 2026-12-03 (slices 1-4). This design supersedes the parked preview refactor on `wip/pending-2026-11-27`; that branch stays as an archive and must not be merged as-is.

## PROBLEMS WITH THE CURRENT MODEL

- The library invents a "main preview" resolved into `--preview*` flags and treats every other preview as an after-change trigger, but fzf has one current preview: `--preview` seeds it, `change-preview*` replaces it.
- `Preview`, `Previewer`, `PreviewMod`, `PreviewMutationArgs`, and `PreviewMutator` expose implementation plumbing; production code uses only a small surface: `mod.preview(...).custom(...)`, conflict cycling, `mutate`, `cycle_previews`, and `clip_current_preview`.
- Three cycling idioms exist, and the focus/advance gating is implemented twice under two different option names.
- Shell stored-output capture runs by default; partial preview-window specs reset unstated fzf fields to the baseline; `resolve_main_preview` registers a fake `start` endpoint.

## MODEL

- One current preview per prompt: a preview state consisting of content, layout, label, and settings.
- A **preview** is the identity and baseline; a **preview state** is a complete settings value; a **variant** is a state derived by a **patch**; a **preview sequence** is an ordered set of states advanced by a trigger.
- The initial current preview is seeded with `--preview*` flags, so it participates in `--height` auto-fit and preview activation ordering.
- Switching to a preview restores its last state, which is what makes "activate the last used variant" work.
- `mod.preview("name", ...)` defines and selects the initial preview in one call, and `mod.preview.select(preview)` selects an existing handle or variant; a second selection is an error.
- `mod.preview()` returns a preset chooser that defines and selects; `mod.preview.define()` returns the same chooser in definition-only mode. Presets are reachable only through the chooser.
- The transient one-off `preview(...)` action remains available as a lower-level action (`ShowInPreview`); it is not a second definition route.
- The switch compiler's window, label, and stored-output actions are internal and are not exported from `fzf_primitives.actions`; `ShowInPreview` is the only public preview action.

## API

Definitions are opaque handles; users import nothing. The simple case stays one call:

```python
prompt.mod.preview(
    "diff",
    content=lambda pd: render_diff(pd.current),
    window_position="up",
    window_size="60%",
)
prompt.mod.on_hotkey("ctrl-x").preview("side", content=lambda pd: render_side(pd.current))
prompt.mod.preview().basic  # an empty call picks a preset and uses it
```

Reusable definitions use handles:

```python
base = prompt.mod.preview.define(
    "diff",
    content=lambda pd: render_diff(pd.current),
    window_position="up",
    window_size="60%",
    border="rounded",
    store_output=True,          # opt-in for shell content
)
side = base.variant(label="side", window_position="right", window_size="50%")

# Raw escape hatch for the full fzf grammar:
# window="up:60%,border-rounded,wrap"
```

Presets are chosen through `mod.preview()` (define and select) or `mod.preview.define()` (define only):

```python
prompt.mod.preview().basic                    # define and select
prompt.mod.preview().file(language="python")  # define and select with preset options
prompt.mod.on_hotkey("ctrl-y").preview(prompt.mod.preview.define().file())
```

Initial and switching:

```python
prompt.mod.preview.select(base)                   # initial current preview
prompt.mod.on_hotkey("ctrl-x").preview(side)      # switch on a trigger
```

State changes:

```python
prompt.mod.on_hotkey("ctrl-n").update_preview(base, lambda pd: {"content": render_next(pd)})

prompt.mod.on_hotkey("ctrl-y").cycle_previews([
    base,
    side,
    base.variant(lambda pd: {"label": f"q={pd.query}"}),
])
```

Conflict cycling stays on registration:

```python
prompt.mod.on_hotkey("ctrl-6", on_conflict="cycle with").preview(a)
prompt.mod.on_hotkey("ctrl-6", on_conflict="cycle with").preview(b)
```

## SEMANTICS

- Conflict policy belongs to the trigger declaration (`on_hotkey(..., on_conflict=...)`), never to a preview action; chaining on a trigger composes actions for one invocation only.
- Sequence and `update_preview`: if the current preview is part of the sequence (or is the preview being updated), advance from the state being shown; otherwise focus the stored state without advancing.
- Options: `only_when_active=True`, `focus=True`; `auto_apply_first` remains an `.update_preview(...)` option.
- Gating tests preview identity, not exact state equality; two variants of one preview are the same preview for focus purposes.
- Switching to a preview installs its last state. In a sequence, a plain preview entry contributes its baseline state — so the sequence can return to it after a variant — while a variant entry contributes the derived state.
- Window kwargs compile to a complete fzf window spec on every emission; structured values are validated when a preview or variant is created. Raw `window` strings are an exclusive alternative and pass through to fzf unvalidated; a structured patch replaces a raw spec.
- `store_output` is per state; Python content always stores, shell content stores only when the flag is set. `get_current_preview()` returns the installed state's output; clip helpers require stored output.
- Labels default to empty; the name is Python-side identity, the label is text on the preview border.

## MIGRATION

- Retire `Previewer`, `PreviewMutationArgs`, `PreviewMutator`, `cycle_mutators`, the `main` argument, and "output generator" language.
- The new class behind `mod.preview` keeps the `PreviewMod` name but not the old surface: `define`, `select`, and the preset chooser replace `mutate` and `cycle_mutators`.
- Clean break; update consumers after the library lands. Consumers pin versions, so there is no dual API.
- The parked refactor is superseded; it may supply small pieces (the full-spec window grammar, the `printf` fix already landed on main) but its start-binding initial-preview approach is rejected.

## IMPLEMENTATION SLICES

1. Preview definition handles and full-spec layout compilation (pure unit tests).
2. Preview state, variant derivation, sequence pointer, and the focus/advance gate (pure unit tests).
3. Initial preview seeding and switch compilation into fzf flags and actions (integration tests with the real fzf binary).
4. Rewrite `test_preview.py` against the new surface; remove tests of retired classes.

## OPEN DETAILS

- Method spellings may still shift.
- Implementation lives in `previewer/` (Preview, PreviewLayout, operations, actions) and `mods/preview/`.
