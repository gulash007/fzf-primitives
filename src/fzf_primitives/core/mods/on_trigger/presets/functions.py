# clip current preview
from __future__ import annotations

from typing import Callable

from ....FzfPrompt import PromptData


def clip_current_preview(prompt_data: PromptData, converter: Callable[[str], str] | None = None):
    previewer = prompt_data.previewer
    if previewer.current_preview_or_none is None:
        prompt_data.logger.debug("No current preview to clip", trace_point="clip_current_preview_no_preview")
        return

    preview_str = previewer.current_state.output
    if preview_str is None:
        prompt_data.logger.warning(
            "Preview output is not stored; shell previews need store_output=True",
            trace_point="clip_current_preview_not_stored",
        )
        return

    import pyperclip

    if converter:
        preview_str = converter(preview_str)
    pyperclip.copy(preview_str)


# clip options
def clip_options(prompt_data: PromptData):
    import pyperclip

    pyperclip.copy(str(prompt_data.options))
