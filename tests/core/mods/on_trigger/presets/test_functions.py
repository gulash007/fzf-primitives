import pyperclip
import pytest

from fzf_primitives import PromptData
from fzf_primitives.core.FzfPrompt.previewer import Preview
from fzf_primitives.core.mods.on_trigger.presets.functions import clip_current_preview


@pytest.fixture
def copied(monkeypatch) -> list[str]:
    copied: list[str] = []
    monkeypatch.setattr(pyperclip, "copy", lambda text: copied.append(text))
    return copied


class _RecordingLogger:
    def __init__(self) -> None:
        self.warnings: list[str] = []
        self.debugs: list[str] = []

    def warning(self, message: str, **kwargs) -> None:
        self.warnings.append(message)

    def debug(self, message: str, **kwargs) -> None:
        self.debugs.append(message)


def test_clip_current_preview_noops_without_a_current_preview(copied):
    prompt_data = PromptData()

    clip_current_preview(prompt_data)

    assert copied == []


def test_clip_current_preview_noops_when_output_is_not_stored(copied):
    prompt_data = PromptData()
    preview = Preview("shell preview", content="printf hello")
    prompt_data.previewer.set_current(preview, preview.baseline_state)

    clip_current_preview(prompt_data)

    assert copied == []


def test_clip_current_preview_warns_when_output_is_not_stored(copied, monkeypatch):
    prompt_data = PromptData()
    preview = Preview("shell preview", content="printf hello")
    prompt_data.previewer.set_current(preview, preview.baseline_state)
    logger = _RecordingLogger()
    monkeypatch.setattr(PromptData, "logger", property(lambda self: logger))

    clip_current_preview(prompt_data)

    assert copied == []
    assert len(logger.warnings) == 1
    assert "not stored" in logger.warnings[0]


def test_clip_current_preview_copies_stored_output(copied):
    prompt_data = PromptData()
    preview = Preview("python preview", content=lambda pd: "hello")
    state = preview.baseline_state
    state.output = "hello"
    prompt_data.previewer.set_current(preview, state)

    clip_current_preview(prompt_data, converter=str.upper)

    assert copied == ["HELLO"]


def test_clip_current_preview_copies_stored_shell_output(copied):
    prompt_data = PromptData()
    preview = Preview("shell preview", content="printf hello", store_output=True)
    state = preview.baseline_state
    state.output = "hello"
    prompt_data.previewer.set_current(preview, state)

    clip_current_preview(prompt_data)

    assert copied == ["hello"]
