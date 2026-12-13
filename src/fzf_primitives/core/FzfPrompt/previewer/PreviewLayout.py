from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import TypedDict, Unpack, get_args

from ..options import Border, PreviewWindowBorder, RelativeWindowSize, WindowPosition

PREVIEW_BORDER_STYLES = frozenset(get_args(Border)) | {"up", "down"}
WINDOW_POSITIONS = frozenset(get_args(WindowPosition))
_PERCENT_WINDOW_SIZE = re.compile(r"^(\d+)%$")


class PreviewLayoutArgs(TypedDict, total=False):
    window_position: WindowPosition
    window_size: int | RelativeWindowSize
    line_wrap: bool
    border: PreviewWindowBorder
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

    Structured fields are validated when the layout is constructed. A raw ``window`` string is an
    exclusive alternative to structured fields and is passed to fzf unvalidated; a structured patch
    replaces the raw spec.
    """

    window_position: WindowPosition | None = "right"
    window_size: int | RelativeWindowSize | None = "50%"
    line_wrap: bool | None = True
    border: PreviewWindowBorder | None = None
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

    def __post_init__(self) -> None:
        if self.raw is not None:
            if not isinstance(self.raw, str):
                raise TypeError("window must be a string")
            return
        self._validate()

    def _validate(self) -> None:
        if self.window_position is not None and self.window_position not in WINDOW_POSITIONS:
            raise ValueError(f"Invalid window_position: {self.window_position!r}")
        if self.window_size is not None:
            self._validate_window_size(self.window_size)
        if self.border is not None and self.border not in PREVIEW_BORDER_STYLES:
            raise ValueError(f"Invalid border style: {self.border!r}")
        for name in ("line_wrap", "wrap_word", "follow", "cycle", "info", "hidden"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, bool):
                raise TypeError(f"{name} must be a bool")
        if not isinstance(self.default, bool):
            raise TypeError("default must be a bool")
        self._validate_scroll()
        self._validate_int("header_lines", self.header_lines, minimum=0)
        self._validate_int("size_threshold", self.size_threshold, minimum=1)
        if self.alternative_layout is not None:
            if not isinstance(self.alternative_layout, str):
                raise TypeError("alternative_layout must be a string")
            if not self.alternative_layout:
                raise ValueError("alternative_layout must not be empty")

        if self.scroll is None and (self.scroll_offsets or self.scroll_denominator is not None):
            raise ValueError("scroll_offsets and scroll_denominator require scroll")
        if self.size_threshold is not None and self.alternative_layout is None:
            raise ValueError("alternative_layout is required when size_threshold is set")
        if self.alternative_layout is not None and self.size_threshold is None:
            raise ValueError("size_threshold is required when alternative_layout is set")

    def _validate_scroll(self) -> None:
        if self.scroll is not None:
            if isinstance(self.scroll, bool) or not isinstance(self.scroll, (int, str)):
                raise TypeError("scroll must be an int or a field expression string")
            if isinstance(self.scroll, int):
                if self.scroll < 0:
                    raise ValueError("scroll must be non-negative")
            elif not self.scroll or self.scroll[0] in "+-":
                raise ValueError("scroll strings must be fzf field expressions")
        if not isinstance(self.scroll_offsets, tuple) or any(
            isinstance(offset, bool) or not isinstance(offset, int) for offset in self.scroll_offsets
        ):
            raise TypeError("scroll_offsets must be a tuple of ints")
        self._validate_int("scroll_denominator", self.scroll_denominator, minimum=1)

    @staticmethod
    def _validate_window_size(value: int | str) -> None:
        if isinstance(value, bool):
            raise TypeError("window_size must be an int or a percentage string")
        if isinstance(value, int):
            return
        if not isinstance(value, str):
            raise TypeError("window_size must be an int or a percentage string")
        match = _PERCENT_WINDOW_SIZE.fullmatch(value)
        if match is None or int(match.group(1)) > 99:
            raise ValueError(f"Invalid window_size: {value!r}; use an int or a percentage up to 99%")

    @staticmethod
    def _validate_int(name: str, value: int | None, *, minimum: int) -> None:
        if value is None:
            return
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an int")
        if value < minimum:
            raise ValueError(f"{name} must be at least {minimum}")

    @classmethod
    def from_kwargs(cls, window: str | None = None, **kwargs: Unpack[PreviewLayoutArgs]) -> PreviewLayout:
        unknown = set(kwargs) - LAYOUT_FIELDS
        if unknown:
            raise TypeError(f"Unknown preview layout option(s): {', '.join(sorted(unknown))}")
        values: dict = dict(kwargs)
        if window is not None:
            if set(kwargs) & LAYOUT_FIELDS:
                raise TypeError("window cannot be combined with structured layout options")
            values["raw"] = window
        return cls(**values)

    def patched(self, patch: dict) -> PreviewLayout:
        unknown = set(patch) - LAYOUT_FIELDS - {"window"}
        if unknown:
            raise TypeError(f"Unknown preview layout option: {', '.join(sorted(unknown))}")
        if "window" in patch:
            if len(patch) > 1:
                raise TypeError("window cannot be combined with structured layout options")
            return replace(self, raw=patch["window"])
        if not patch:
            return self
        return replace(self, raw=None, **patch)

    def action_string(self) -> str:
        if self.raw is not None:
            return self.raw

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
            parts.append(f"<{self.size_threshold}({self.alternative_layout})")

        return ",".join(parts)

    @staticmethod
    def _append_bool(parts: list[str], name: str, value: bool | None) -> None:
        if value is not None:
            parts.append(name if value else f"no{name}")
