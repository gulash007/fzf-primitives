from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Callable, Unpack, cast

from ..options import PreviewWindowBorder, RelativeWindowSize, WindowPosition
from ..server import ServerCallFunctionGeneric
from .PreviewLayout import LAYOUT_FIELDS, PATCH_FIELDS, PreviewLayout, PreviewLayoutArgs

if TYPE_CHECKING:
    from ..prompt_data import PromptData

type PreviewFunction[T, S] = ServerCallFunctionGeneric[T, S, str]
type StateProducer[T, S] = Callable[[PromptData[T, S]], PreviewPatch]
type PreviewHandle[T, S] = Preview[T, S] | PreviewVariant[T, S]


class PreviewPatch(PreviewLayoutArgs, total=False):
    content: str | Callable[..., str]
    label: str
    store_output: bool
    window: str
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


class PreviewDefinitionArgs(PreviewLayoutArgs, total=False):
    content: str | Callable[..., str]
    window: str | None
    label: str
    store_output: bool


@dataclass
class PreviewState:
    content: str | Callable
    layout: PreviewLayout
    label: str = ""
    store_output: bool = False
    output: str | None = None


class Preview[T, S]:
    def __init__(
        self,
        name: str,
        *,
        content: str | PreviewFunction[T, S] = "",
        window: str | None = None,
        label: str = "",
        store_output: bool = False,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> None:
        self.name = name
        self.id = f"{name}#{id(self)}"
        self._baseline_state = PreviewState(
            content=content,
            layout=PreviewLayout.from_kwargs(window, **layout_kwargs),
            label=label,
            store_output=store_output,
        )
        self._last_state = self._baseline_state

    @property
    def baseline_state(self) -> PreviewState:
        return self._baseline_state

    @property
    def last_state(self) -> PreviewState:
        return self._last_state

    def set_last_state(self, state: PreviewState) -> None:
        self._last_state = state

    def variant(self, patch: PreviewPatch | StateProducer[T, S] | None = None, **kwargs) -> PreviewVariant[T, S]:
        if callable(patch):
            if kwargs:
                raise TypeError("Pass either a patch callable or keyword patches, not both")
            return PreviewVariant(self, patch)

        merged: dict[str, Any] = dict(patch) if patch is not None else {}
        merged.update(kwargs)
        _validate_patch(merged)
        return PreviewVariant(self, cast(PreviewPatch, merged))

    def __str__(self) -> str:
        return f"[Preview]({self.id})"


class PreviewVariant[T, S]:
    def __init__(self, preview: Preview[T, S], patch: PreviewPatch | StateProducer[T, S]) -> None:
        self.preview = preview
        self._patch = patch
        self._cached_state: PreviewState | None = None
        if not callable(patch):
            # Apply static patches eagerly so invalid layout values fail at variant creation.
            self._cached_state = apply_patch(preview.baseline_state, cast(PreviewPatch, patch))

    @property
    def name(self) -> str:
        label = self._patch.get("label") if isinstance(self._patch, dict) else None
        return f"{self.preview.name}: {label}" if label else f"{self.preview.name} variant"

    @property
    def cached_state(self) -> PreviewState | None:
        return self._cached_state

    def state(self, prompt_data: PromptData[T, S]) -> PreviewState:
        if callable(self._patch):
            return apply_patch(self.preview.baseline_state, self._patch(prompt_data))
        if self._cached_state is None:
            self._cached_state = apply_patch(self.preview.baseline_state, self._patch)
        return self._cached_state

    def __str__(self) -> str:
        return f"[PreviewVariant]({self.name})"


def _validate_patch(patch: Mapping[str, Any]) -> None:
    unknown = set(patch) - PATCH_FIELDS
    if unknown:
        raise TypeError(f"Unknown preview patch option(s): {', '.join(sorted(unknown))}")


def apply_patch(state: PreviewState, patch: PreviewPatch) -> PreviewState:
    _validate_patch(patch)
    layout_patch = {key: value for key, value in patch.items() if key in LAYOUT_FIELDS or key == "window"}
    result = replace(state, layout=state.layout.patched(layout_patch), output=None)
    if "content" in patch:
        result.content = patch["content"]
    if "label" in patch:
        result.label = patch["label"]
    if "store_output" in patch:
        result.store_output = patch["store_output"]
    return result


def preview_of[T, S](handle: PreviewHandle[T, S]) -> Preview[T, S]:
    return handle.preview if isinstance(handle, PreviewVariant) else handle


def resolve_handle[T, S](handle: PreviewHandle[T, S], prompt_data: PromptData[T, S]) -> tuple[Preview[T, S], PreviewState]:
    """Resolve a handle for a direct switch: a preview restores its last state."""
    if isinstance(handle, PreviewVariant):
        return handle.preview, handle.state(prompt_data)
    return handle, handle.last_state


def resolve_sequence_handle[T, S](
    handle: PreviewHandle[T, S], prompt_data: PromptData[T, S]
) -> tuple[Preview[T, S], PreviewState]:
    """Resolve a sequence entry: a preview contributes its baseline state, a variant its derived state."""
    if isinstance(handle, PreviewVariant):
        return handle.preview, handle.state(prompt_data)
    return handle, handle.baseline_state
