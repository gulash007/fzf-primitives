from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

if TYPE_CHECKING:
    from ..prompt_data import PromptData
    from .Preview import Preview, PreviewState
from ...monitoring import LoggedComponent
from ..action_menu import ParametrizedAction, ShellCommand
from ..server import CommandOutput, ServerCall, ServerCallFunctionGeneric
from .PreviewLayout import PreviewLayout

type PreviewFunction[T, S] = ServerCallFunctionGeneric[T, S, str]


class PreviewServerCall[T, S](ServerCall[T, S], LoggedComponent):
    def __init__(
        self,
        preview_function: PreviewFunction[T, S],
        preview: Preview[T, S],
        state: PreviewState,
        *,
        bg: bool = False,
    ) -> None:
        LoggedComponent.__init__(self)
        self.preview = preview
        self.state = state
        super().__init__(preview_function, f"PreviewServerCall of {preview.name}", command_type="change-preview", bg=bg)

        def preview_call(prompt_data: PromptData[T, S], **kwargs):
            output = preview_function(prompt_data, **kwargs)
            self.state.output = output
            self.logger.trace(
                f"Showing preview '{self.preview.name}'", trace_point="showing_preview", preview=self.preview.name
            )
            return output

        self.function = preview_call

    @property
    @override
    def id(self) -> str:
        return f"{super().id} (preview_id={self.preview.id})"

    def __str__(self) -> str:
        return f"[PSC]({self.id})"


class ShowAndStorePreviewOutput(ServerCall, LoggedComponent):
    def __init__(self, command: str, preview: Preview, state: PreviewState) -> None:
        LoggedComponent.__init__(self)
        name = f"Store preview output of {preview.name}"
        self._id = f"{name}#{id(self)} (preview_id={preview.id}) (command hash {hash(command)})"

        def store_preview_output(
            prompt_data: PromptData, preview_output: str = CommandOutput("echo $preview_output")
        ):
            state.output = preview_output
            self.logger.trace(
                f"Storing preview output of '{preview.name}'",
                trace_point="storing_preview_output",
                preview=preview.name,
            )

        super().__init__(store_preview_output, name, "change-preview")
        self.action_value = f'preview_output="$({command})"; printf "%s" $preview_output && {self.command}'

    @property
    @override
    def id(self) -> str:
        return self._id

    def __str__(self) -> str:
        return f"[SASPO]({self.id})"


class ChangePreviewWindow(ParametrizedAction):
    def __init__(self, layout: PreviewLayout | None = None, **kwargs: Any) -> None:
        layout = layout or PreviewLayout.from_kwargs(**kwargs)
        super().__init__(layout.action_string(), "change-preview-window")

    def __str__(self) -> str:
        return f"[CPW]({self.action_value})"


class ChangePreviewLabel(ParametrizedAction):
    def __init__(self, label: str) -> None:
        super().__init__(label, "change-preview-label")

    def __str__(self) -> str:
        return f"[CPL]({self.action_value})"


def build_output_action[T, S](preview: Preview[T, S], state: PreviewState) -> ShellCommand[T, S] | ServerCall[T, S]:
    if callable(state.content):
        return PreviewServerCall(state.content, preview, state)
    if state.store_output:
        return ShowAndStorePreviewOutput(state.content, preview, state)
    return ShellCommand(state.content, command_type="change-preview")
