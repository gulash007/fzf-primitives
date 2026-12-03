from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TypedDict, Unpack

from ..options import RelativeWindowSize, WindowPosition


class PreviewLayoutArgs(TypedDict, total=False):
    window_position: WindowPosition
    window_size: int | RelativeWindowSize
    line_wrap: bool
    border: str
    wrap_word: bool
    follow: bool
    cycle: bool
    info: bool
    hidden: bool
    scroll: str | int
    scroll_offsets: tuple[int, ...]
    scroll_denominator: int
    header_lines: int
    default: bool
    alternative_layout: str
    size_threshold: int


LAYOUT_FIELDS = frozenset(PreviewLayoutArgs.__annotations__)
PATCH_FIELDS = LAYOUT_FIELDS | {"content", "label", "store_output", "window"}


@dataclass(frozen=True)
class PreviewLayout:
    """Full fzf preview window spec. Unset fields are omitted; fzf resets omitted fields to the baseline.

    A raw ``window`` string overrides every structured field.
    """

    window_position: WindowPosition | None = "right"
    window_size: int | RelativeWindowSize | None = "50%"
    line_wrap: bool | None = True
    border: str | None = None
    wrap_word: bool | None = None
    follow: bool | None = None
    cycle: bool | None = None
    info: bool | None = None
    hidden: bool | None = None
    scroll: str | int | None = None
    scroll_offsets: tuple[int, ...] = ()
    scroll_denominator: int | None = None
    header_lines: int | None = None
    default: bool = False
    alternative_layout: str | None = None
    size_threshold: int | None = None
    raw: str | None = None

    @classmethod
    def from_kwargs(cls, window: str | None = None, **kwargs: Unpack[PreviewLayoutArgs]) -> PreviewLayout:
        unknown = set(kwargs) - LAYOUT_FIELDS
        if unknown:
            raise TypeError(f"Unknown preview layout option(s): {', '.join(sorted(unknown))}")
        values: dict = dict(kwargs)
        if window is not None:
            values["raw"] = window
        return cls(**values)

    def patched(self, patch: dict) -> PreviewLayout:
        values: dict = {}
        for key, value in patch.items():
            if key == "window":
                values["raw"] = value
            elif key in LAYOUT_FIELDS:
                values[key] = value
            else:
                raise TypeError(f"Unknown preview layout option: {key}")
        return replace(self, **values)

    def action_string(self) -> str:
        if self.raw is not None:
            return self.raw
        if self.scroll is None and (self.scroll_offsets or self.scroll_denominator is not None):
            raise ValueError("scroll_offsets and scroll_denominator require scroll")

        parts: list[str] = []
        if self.window_position is not None:
            parts.append(self.window_position)
        if self.window_size is not None:
            parts.append(str(self.window_size))
        if self.border is not None:
            parts.append(f"border-{self.border}")

        self._append_bool(parts, "wrap", self.line_wrap)
        self._append_bool(parts, "wrap-word", self.wrap_word)
        self._append_bool(parts, "follow", self.follow)
        self._append_bool(parts, "cycle", self.cycle)
        self._append_bool(parts, "info", self.info)
        self._append_bool(parts, "hidden", self.hidden)

        if self.scroll is not None:
            scroll = str(self.scroll)
            for offset in self.scroll_offsets:
                sign = "+" if offset >= 0 else ""
                scroll += f"{sign}{offset}"
            if self.scroll_denominator is not None:
                scroll += f"/{self.scroll_denominator}"
            parts.append(f"+{scroll}")

        if self.header_lines is not None:
            parts.append(f"~{self.header_lines}")
        if self.default:
            parts.append("default")
        if self.size_threshold is not None:
            if self.alternative_layout is None:
                raise ValueError("alternative_layout is required when size_threshold is set")
            parts.append(f"<{self.size_threshold}({self.alternative_layout})")
        elif self.alternative_layout is not None:
            raise ValueError("size_threshold is required when alternative_layout is set")

        return ",".join(parts)

    @staticmethod
    def _append_bool(parts: list[str], name: str, value: bool | None) -> None:
        if value is not None:
            parts.append(name if value else f"no{name}")
