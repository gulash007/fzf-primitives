# Enumerable option values are literal enumerations

A finite set of string values defined by fzf is expressed as a `typing.Literal` in `options/values.py`, and the alias is used in every public signature that accepts the value. In this repository the convention is called a literal enumeration: the editor completes the allowed values, and a type checker rejects anything outside the set. Where the library also validates at runtime, as the preview layout compiler does, membership is derived from the alias with `get_args()` instead of repeating the strings. Values whose grammar is open (field expressions, raw `--preview-window` specs, `alternative_layout`, color mappings) stay `str`.

## CONSIDERED OPTIONS

- Plain `str` for every option value: rejected because valid values are discoverable only from fzf's man page, and mistakes surface only when fzf parses the generated command.
- Python `Enum` classes: rejected because the values cross the process boundary as CLI strings; an enum adds conversion noise to every signature without improving completion.
- One `Border` alias for every border option: rejected because fzf's parsers differ by context. `--preview-window` accepts `up`/`down`, header and footer borders accept `inline`, and `--list-border` rejects `line`; `PreviewWindowBorder`, `SectionBorder`, and `ListBorder` keep suggestions valid.
- Enumerating `--style` as its three presets only: rejected because `full:<BORDER_STYLE>` is part of the grammar, so `Style` enumerates the 18 preset-plus-border combinations.

## CONSEQUENCES

- `Literal` guards at editor and type-check time only; it is not runtime validation. The preview layout compiler validates against the same aliases via `get_args()`.
- The lists must track the supported fzf release. The declared floor (`fzf >= 0.65.0`) is lower than values already offered: `next` needs 0.73, `dashed` and section `inline` need 0.72, and preview `wrap-word` needs 0.68. The floor and the lists need to converge.
- Cross-product aliases must not drift. `Style` is the three presets plus `full:<Border>`, and `ListBorder` is `Border` without `line`; both have guard tests.
