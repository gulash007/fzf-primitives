from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..prompt_data import PromptData
from .actions import ChangePreviewLabel, ChangePreviewWindow, build_output_action
from .Preview import (
    Preview,
    PreviewHandle,
    PreviewState,
    PreviewVariant,
    StateProducer,
    apply_patch,
    preview_of,
    resolve_handle,
    resolve_sequence_handle,
)


def switch_state_actions(prompt_data: PromptData, preview: Preview, state: PreviewState) -> list:
    previewer = prompt_data.previewer
    if previewer.current_preview_or_none is not preview and preview.before_change_do:
        preview.before_change_do(prompt_data, preview)

    previewer.set_current(preview, state)

    # ❗ The window change must happen before the output action: Python preview functions read FZF_PREVIEW_* sizes.
    return [
        ChangePreviewWindow(state.layout),
        build_output_action(preview, state),
        ChangePreviewLabel(state.label),
    ]


def switch_handle_actions(prompt_data: PromptData, handle: PreviewHandle) -> list:
    preview, state = resolve_handle(handle, prompt_data)
    return switch_state_actions(prompt_data, preview, state)


class PreviewTransition:
    """Shared transition rule for preview mutations and sequences."""

    def __init__(self, *, only_when_active: bool = True, focus: bool = True) -> None:
        self.only_when_active = only_when_active
        self.focus = focus

    def get_actions(self, prompt_data: PromptData) -> list:
        active = self.is_active(prompt_data)
        if active or not self.only_when_active:
            self.advance(prompt_data)
        if not (self.focus or active):
            return []
        preview, state = self.target(prompt_data)
        return switch_state_actions(prompt_data, preview, state)

    def is_active(self, prompt_data: PromptData) -> bool:
        raise NotImplementedError

    def advance(self, prompt_data: PromptData) -> None:
        raise NotImplementedError

    def target(self, prompt_data: PromptData) -> tuple[Preview, PreviewState]:
        raise NotImplementedError


class MutateTransition(PreviewTransition):
    def __init__(
        self,
        preview: Preview,
        producer: StateProducer,
        *,
        only_when_active: bool = True,
        focus: bool = True,
    ) -> None:
        super().__init__(only_when_active=only_when_active, focus=focus)
        self.preview = preview
        self.producer = producer

    def is_active(self, prompt_data: PromptData) -> bool:
        return prompt_data.previewer.current_preview_or_none is self.preview

    def advance(self, prompt_data: PromptData) -> None:
        self.preview.set_last_state(apply_patch(self.preview.last_state, self.producer(prompt_data)))

    def target(self, prompt_data: PromptData) -> tuple[Preview, PreviewState]:
        return self.preview, self.preview.last_state


class PreviewSequence(PreviewTransition):
    def __init__(
        self,
        entries: list[PreviewHandle],
        *,
        only_when_active: bool = True,
        focus: bool = True,
    ) -> None:
        super().__init__(only_when_active=only_when_active, focus=focus)
        if not entries:
            raise ValueError("A preview sequence needs at least one preview state")
        self.entries = list(entries)
        self._pointer = 0
        self._resolved: dict[int, PreviewState] = {}

    @property
    def name(self) -> str:
        return "[" + "|".join(preview_of(handle).name for handle in self.entries) + "]"

    def is_active(self, prompt_data: PromptData) -> bool:
        current = prompt_data.previewer.current_preview_or_none
        return current is not None and current in {preview_of(handle) for handle in self.entries}

    def advance(self, prompt_data: PromptData) -> None:
        self._pointer = self._next_index(prompt_data)

    def target(self, prompt_data: PromptData) -> tuple[Preview, PreviewState]:
        preview, state = resolve_sequence_handle(self.entries[self._pointer], prompt_data)
        self._resolved[self._pointer] = state
        return preview, state

    def _next_index(self, prompt_data: PromptData) -> int:
        current_state = prompt_data.previewer.current_state
        for index in range(len(self.entries)):
            state = self._resolved.get(index)
            if state is None:
                handle = self.entries[index]
                state = handle.cached_state if isinstance(handle, PreviewVariant) else handle.baseline_state
            if state is current_state:
                return (index + 1) % len(self.entries)
        return (self._pointer + 1) % len(self.entries)
