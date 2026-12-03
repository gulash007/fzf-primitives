from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..prompt_data import PromptData
    from .Preview import Preview, PreviewHandle, PreviewState
from ...monitoring import LoggedComponent
from ..server import ServerCall
from .actions import build_output_action
from .Preview import resolve_handle


class Previewer[T, S](LoggedComponent):
    """Tracks the current preview and its installed state, and seeds the initial preview into fzf flags."""

    def __init__(self) -> None:
        super().__init__()
        self._initial_entry: PreviewHandle | None = None
        self._current_preview: Preview | None = None
        self._current_state: PreviewState | None = None

    def set_initial(self, entry: PreviewHandle) -> None:
        self._initial_entry = entry

    @property
    def current_preview_or_none(self) -> Preview | None:
        return self._current_preview

    @property
    def current_preview(self) -> Preview:
        if self._current_preview is None:
            raise RuntimeError("No current preview set")
        return self._current_preview

    @property
    def current_state(self) -> PreviewState:
        if self._current_state is None:
            raise RuntimeError("No current preview state set")
        return self._current_state

    def set_current(self, preview: Preview, state: PreviewState) -> None:
        self._current_preview = preview
        self._current_state = state
        preview.set_last_state(state)

    def get_output(self) -> str:
        state = self.current_state
        if state.output is None:
            raise RuntimeError(
                "Preview output is not stored for the current preview "
                "(set store_output=True for shell previews; Python previews always store)"
            )
        return state.output

    def resolve_initial_preview(self, prompt_data: PromptData) -> None:
        if self._initial_entry is None:
            return

        preview, state = resolve_handle(self._initial_entry, prompt_data)
        if preview.before_change_do:
            preview.before_change_do(prompt_data, preview)
        self.set_current(preview, state)

        output_action = build_output_action(preview, state)
        if isinstance(output_action, ServerCall):
            # The endpoint is invoked by fzf's initial --preview command, not by a binding.
            prompt_data.server.add_endpoint(output_action, "start")

        prompt_data.options.preview(output_action.action_value)
        prompt_data.options.add("--preview-window", state.layout.action_string())
        prompt_data.options.preview_label(state.label)
        self.logger.debug(
            f"📺 Resolved initial preview '{preview.name}'", trace_point="resolved_initial_preview", preview=preview.name
        )
