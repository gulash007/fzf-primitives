import itertools

import pytest

from fzf_primitives import LoggingSetup, Prompt, PromptData
from fzf_primitives.config import Config
from fzf_primitives.core.FzfPrompt.previewer import Preview
from fzf_primitives.core.FzfPrompt.previewer.operations import PreviewSequence, UpdateTransition
from fzf_primitives.core.FzfPrompt.previewer.PreviewLayout import PreviewLayout
from fzf_primitives.core.FzfPrompt.server import CommandOutput
from fzf_primitives.core.mods.preview_mod import FileViewer
from fzf_primitives.core.monitoring import INTERNAL_LOG_DIR

logging_setup = LoggingSetup(INTERNAL_LOG_DIR / "test_preview")


class record_preview_name:
    def __init__(self, name: str):
        self.name = name

    def __call__(self, prompt_data: PromptData):
        prompt_data.obj.append(self.name)
        return self.name

    def __str__(self):
        return f"{self.__class__.__name__}({self.name})"


@logging_setup.attach
def test_initial_preview_with_python_content():
    prompt = Prompt(obj=[])
    preview = prompt.mod.preview.define("Check success", content=record_preview_name("Check success"))
    prompt.mod.preview(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["Check success"]


@logging_setup.attach
def test_one_call_initial_preview():
    prompt = Prompt(obj=[])
    prompt.mod.preview("Check success", content=record_preview_name("Check success"))
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["Check success"]


@logging_setup.attach
def test_one_call_triggered_preview():
    prompt = Prompt(obj=[])
    first = prompt.mod.preview.define("first", content=record_preview_name("first"))
    prompt.mod.preview(first)
    prompt.mod.on_hotkey("ctrl-x").preview("second", content=record_preview_name("second"))

    prompt.mod.automate("ctrl-x")
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["first", "second"]


@logging_setup.attach
def test_preset_can_be_initial():
    prompt = Prompt([1, 2, 3], obj="")
    prompt.mod.preview.basic(initial=True)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert '"query":' in prompt.current_preview


@logging_setup.attach
def test_preview_with_preview_function_that_has_command_output():
    prompt = Prompt(obj="")
    command = "printf 'hello'"

    def preview_function_with_command_output(
        prompt_data: PromptData, command_output: str = CommandOutput(command)
    ):
        return command_output

    preview = prompt.mod.preview.define("first", content=preview_function_with_command_output)
    prompt.mod.preview(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    assert prompt.current_preview == "hello"


@logging_setup.attach
def test_storing_shell_preview_output():
    prompt = Prompt(obj="")
    preview = prompt.mod.preview.define("first", content="printf 'hello'", store_output=True)
    prompt.mod.preview(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    assert prompt.current_preview == "hello"


@logging_setup.attach
def test_python_preview_output_preserves_multiline_text():
    prompt = Prompt(obj="")
    preview = prompt.mod.preview.define("first", content=lambda pd: "hello\nworld")
    prompt.mod.preview(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    assert prompt.current_preview == "hello\nworld"


@logging_setup.attach
def test_shell_preview_output_is_not_stored_by_default():
    prompt = Prompt(obj="")
    preview = prompt.mod.preview.define("first", content="printf 'hello'")
    prompt.mod.preview(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    with pytest.raises(RuntimeError):
        prompt.current_preview


@logging_setup.attach
def test_switch_preview():
    prompt = Prompt(obj=[])
    first = prompt.mod.preview.define("first", content=record_preview_name("first"))
    second = prompt.mod.preview.define("second", content=record_preview_name("second"))
    prompt.mod.preview(first)
    prompt.mod.on_hotkey("ctrl-x").preview(second)

    prompt.mod.automate("ctrl-x")
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["first", "second"]


@logging_setup.attach
def test_sequence_focuses_stored_state_then_advances():
    prompt = Prompt(obj=[])
    first = prompt.mod.preview.define("first", content=record_preview_name("first"))
    second = prompt.mod.preview.define(
        "second", content=record_preview_name("second"), window_size="10%", window_position="up"
    )
    third = prompt.mod.preview.define("third", content=record_preview_name("third"))
    prompt.mod.preview(first)
    prompt.mod.on_hotkey("ctrl-y").cycle_previews([first, second])
    prompt.mod.on_hotkey("ctrl-x").preview(third)

    prompt.mod.automate("ctrl-y")
    prompt.mod.automate("ctrl-y")
    prompt.mod.automate("ctrl-x")
    prompt.mod.automate("ctrl-y")
    prompt.mod.automate("ctrl-y")
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["first", "second", "first", "third", "first", "second"]


@logging_setup.attach
def test_update_preview():
    prompt = Prompt(obj=[])
    base = prompt.mod.preview.define("base", content=lambda pd: "")
    third = prompt.mod.preview.define("third", content=record_preview_name("third"))
    patches = itertools.cycle(
        [
            {"content": record_preview_name("first")},
            {"content": record_preview_name("second")},
        ]
    )
    prompt.mod.preview(base)
    prompt.mod.on_hotkey("ctrl-y").update_preview(base, lambda pd: next(patches))
    prompt.mod.on_hotkey("ctrl-x").preview(third)

    prompt.mod.automate("ctrl-y")
    prompt.mod.automate("ctrl-y")
    prompt.mod.automate("ctrl-x")
    prompt.mod.automate("ctrl-y")
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["first", "second", "third", "second"]


@logging_setup.attach
def test_before_change_do_runs_when_switching_preview():
    calls = []
    prompt = Prompt(obj=[])
    first = prompt.mod.preview.define("first", content=record_preview_name("first"))
    second = prompt.mod.preview.define(
        "second",
        content=record_preview_name("second"),
        before_change_do=lambda pd, preview: calls.append(preview.name),
    )
    prompt.mod.preview(first)
    prompt.mod.on_hotkey("ctrl-x").preview(second)

    prompt.mod.automate("ctrl-x")
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert calls == ["second"]


@logging_setup.attach
def test_conflict_cycling_between_previews():
    prompt = Prompt(obj=[])
    first = prompt.mod.preview.define("first", content=record_preview_name("first"))
    second = prompt.mod.preview.define("second", content=record_preview_name("second"))
    prompt.mod.preview(first)
    prompt.mod.on_hotkey("ctrl-x", on_conflict="cycle with").preview(second)
    prompt.mod.on_hotkey("ctrl-x", on_conflict="cycle with").preview(first)

    prompt.mod.automate("ctrl-x")
    prompt.mod.automate("ctrl-x")
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["first", "second", "first"]


def test_second_initial_preview_is_rejected():
    prompt = Prompt()
    first = prompt.mod.preview.define("first")
    second = prompt.mod.preview.define("second")
    prompt.mod.preview(first)
    with pytest.raises(ValueError):
        prompt.mod.preview(second)


def test_window_layout_compiles_full_spec():
    layout = PreviewLayout(window_position="up", window_size="60%", line_wrap=False, border="rounded", hidden=True)
    assert layout.action_string() == "up,60%,border-rounded,nowrap,hidden"


def test_window_layout_raw_escape_hatch():
    assert PreviewLayout.from_kwargs(window="up:60%").action_string() == "up:60%"


def test_variant_derives_from_baseline():
    preview = Preview("diff", content="base", window_position="up", window_size="60%", label="full")
    variant = preview.variant(window_position="right")
    state = variant.state(None)
    assert state.content == "base"
    assert state.layout.window_position == "right"
    assert state.layout.window_size == "60%"
    assert state.label == "full"


def test_sequence_advances_through_baseline_states():
    prompt_data = PromptData()
    first = Preview("first", content=lambda pd: "first")
    second = Preview("second", content=lambda pd: "second")
    sequence = PreviewSequence([first, second])
    prompt_data.previewer.set_current(first, first.baseline_state)

    sequence.get_actions(prompt_data)
    assert prompt_data.previewer.current_preview is second

    sequence.get_actions(prompt_data)
    assert prompt_data.previewer.current_preview is first


def test_sequence_focuses_stored_state_without_advancing_when_inactive():
    prompt_data = PromptData()
    first = Preview("first", content=lambda pd: "first")
    second = Preview("second", content=lambda pd: "second")
    other = Preview("other", content=lambda pd: "other")
    sequence = PreviewSequence([first, second])
    prompt_data.previewer.set_current(first, first.baseline_state)

    sequence.get_actions(prompt_data)
    prompt_data.previewer.set_current(other, other.baseline_state)
    sequence.get_actions(prompt_data)
    assert prompt_data.previewer.current_preview is second

    sequence.get_actions(prompt_data)
    assert prompt_data.previewer.current_preview is first


def test_sequence_advances_from_directly_switched_state():
    prompt_data = PromptData()
    first = Preview("first", content=lambda pd: "first")
    second = Preview("second", content=lambda pd: "second")
    sequence = PreviewSequence([first, second])
    prompt_data.previewer.set_current(second, second.baseline_state)

    sequence.get_actions(prompt_data)
    assert prompt_data.previewer.current_preview is first


def test_sequence_returns_to_preview_baseline_after_variant():
    prompt_data = PromptData()
    base = Preview("base", content=lambda pd: "base", window_position="up", window_size="60%", label="base")
    side = base.variant(label="side", window_position="right", window_size="50%")
    sequence = PreviewSequence([base, side])
    prompt_data.previewer.set_current(base, base.baseline_state)

    sequence.get_actions(prompt_data)
    assert prompt_data.previewer.current_preview is base
    assert prompt_data.previewer.current_state is not base.baseline_state

    sequence.get_actions(prompt_data)
    assert prompt_data.previewer.current_state is base.baseline_state


def test_update_applies_only_when_active_and_focuses_last_state():
    prompt_data = PromptData()
    preview = Preview("preview", content=lambda pd: "base")
    other = Preview("other", content=lambda pd: "other")
    calls = []

    def producer(pd):
        calls.append(1)
        return {"label": f"v{len(calls)}"}

    transition = UpdateTransition(preview, producer)
    prompt_data.previewer.set_current(preview, preview.baseline_state)
    transition.get_actions(prompt_data)
    assert calls == [1]
    assert preview.last_state.label == "v1"

    prompt_data.previewer.set_current(other, other.baseline_state)
    transition.get_actions(prompt_data)
    assert calls == [1]
    assert prompt_data.previewer.current_preview is preview
    assert preview.last_state.label == "v1"


@logging_setup.attach
def get_file_preview_prompt():
    prompt = Prompt([__file__], obj=[])
    preview = prompt.mod.preview.file()
    prompt.mod.preview(preview)
    prompt.mod.on_event().LOAD.run_function(
        "record preview width", lambda pd, FZF_PREVIEW_COLUMNS: pd.obj.append(int(FZF_PREVIEW_COLUMNS))
    )
    return prompt


@logging_setup.attach
def test_file_preview():
    prompt = get_file_preview_prompt()
    prompt.mod.automate(Config.default_accept_hotkey)
    result = prompt.run()
    width = result.obj[0]
    assert prompt.current_preview == FileViewer().view(__file__, width=width)


if __name__ == "__main__":
    pass
