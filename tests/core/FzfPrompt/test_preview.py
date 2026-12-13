import itertools

import pytest

from fzf_primitives import FileViewer, LoggingSetup, Prompt, PromptData
from fzf_primitives.config import Config
from fzf_primitives.core.FzfPrompt.previewer import Preview
from fzf_primitives.core.FzfPrompt.previewer.operations import PreviewSequence, UpdateTransition
from fzf_primitives.core.FzfPrompt.previewer.PreviewLayout import PreviewLayout
from fzf_primitives.core.FzfPrompt.server import CommandOutput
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
    prompt.mod.preview.select(preview)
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
    prompt.mod.preview.select(first)
    prompt.mod.on_hotkey("ctrl-x").preview("second", content=record_preview_name("second"))

    prompt.mod.automate("ctrl-x")
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert prompt.obj == ["first", "second"]


@logging_setup.attach
def test_preset_can_be_initial():
    prompt = Prompt([1, 2, 3], obj="")
    prompt.mod.preview().basic
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()

    assert '"query":' in prompt.current_preview


def test_preview_preset_chooser_selects_initial():
    prompt = Prompt()
    preview = prompt.mod.preview().basic
    assert prompt.mod.preview._initial is preview  # noqa: SLF001


def test_define_preset_chooser_does_not_select_initial():
    prompt = Prompt()
    preview = prompt.mod.preview.define().basic
    assert preview.name == "Basic"
    assert prompt.mod.preview._initial is None  # noqa: SLF001


def test_preview_chooser_rejects_definition_options_without_a_name():
    prompt = Prompt()
    with pytest.raises(TypeError):
        prompt.mod.preview(content="x")
    with pytest.raises(TypeError):
        prompt.mod.preview.define(content="x")


@logging_setup.attach
def test_preview_with_preview_function_that_has_command_output():
    prompt = Prompt(obj="")
    command = "printf 'hello'"

    def preview_function_with_command_output(
        prompt_data: PromptData, command_output: str = CommandOutput(command)
    ):
        return command_output

    preview = prompt.mod.preview.define("first", content=preview_function_with_command_output)
    prompt.mod.preview.select(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    assert prompt.current_preview == "hello"


@logging_setup.attach
def test_storing_shell_preview_output():
    prompt = Prompt(obj="")
    preview = prompt.mod.preview.define("first", content="printf 'hello'", store_output=True)
    prompt.mod.preview.select(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    assert prompt.current_preview == "hello"


@logging_setup.attach
def test_python_preview_output_preserves_multiline_text():
    prompt = Prompt(obj="")
    preview = prompt.mod.preview.define("first", content=lambda pd: "hello\nworld")
    prompt.mod.preview.select(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    assert prompt.current_preview == "hello\nworld"


@logging_setup.attach
def test_shell_preview_output_is_not_stored_by_default():
    prompt = Prompt(obj="")
    preview = prompt.mod.preview.define("first", content="printf 'hello'")
    prompt.mod.preview.select(preview)
    prompt.mod.automate(Config.default_accept_hotkey)
    prompt.run()
    with pytest.raises(RuntimeError):
        prompt.current_preview


@logging_setup.attach
def test_switch_preview():
    prompt = Prompt(obj=[])
    first = prompt.mod.preview.define("first", content=record_preview_name("first"))
    second = prompt.mod.preview.define("second", content=record_preview_name("second"))
    prompt.mod.preview.select(first)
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
    prompt.mod.preview.select(first)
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
    prompt.mod.preview.select(base)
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
def test_conflict_cycling_between_previews():
    prompt = Prompt(obj=[])
    first = prompt.mod.preview.define("first", content=record_preview_name("first"))
    second = prompt.mod.preview.define("second", content=record_preview_name("second"))
    prompt.mod.preview.select(first)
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
    prompt.mod.preview.select(first)
    with pytest.raises(ValueError):
        prompt.mod.preview.select(second)


def test_select_existing_variant_as_initial():
    prompt = Prompt()
    base = prompt.mod.preview.define("base", content="x")
    side = base.variant(label="side", window_position="right")

    assert prompt.mod.preview.select(side) is side
    assert prompt.mod.preview._initial is side  # noqa: SLF001


def test_call_rejects_existing_handles():
    prompt = Prompt()
    preview = prompt.mod.preview.define("first")

    with pytest.raises(TypeError, match="select"):
        prompt.mod.preview(preview)  # type: ignore[call-overload]


def test_window_layout_compiles_full_spec():
    layout = PreviewLayout(window_position="up", window_size="60%", line_wrap=False, border="rounded", hidden=True)
    assert layout.action_string() == "up,60%,border-rounded,nowrap,hidden"


def test_zero_percent_window_size_is_accepted():
    assert PreviewLayout(window_size="0%").action_string() == "right,0%,wrap"


def test_window_layout_raw_escape_hatch():
    assert PreviewLayout.from_kwargs(window="up:60%").action_string() == "up:60%"


def test_raw_window_cannot_be_combined_with_structured_layout():
    with pytest.raises(TypeError, match="window"):
        PreviewLayout.from_kwargs(window="up:60%", window_position="up")

    with pytest.raises(TypeError, match="window"):
        Preview("mixed", content="x", window="up:60%", border="rounded")


def test_raw_window_patch_cannot_be_combined_with_layout_fields():
    layout = PreviewLayout(window_position="up")
    with pytest.raises(TypeError, match="window"):
        layout.patched({"window": "down:60%", "window_position": "down"})


def test_structured_patch_replaces_raw_window():
    layout = PreviewLayout.from_kwargs(window="up:60%")
    assert layout.patched({"window_position": "down"}).action_string() == "down,50%,wrap"


def test_raw_patch_replaces_structured_window():
    layout = PreviewLayout(window_position="up")
    assert layout.patched({"window": "down:60%"}).action_string() == "down:60%"


def test_non_layout_patch_preserves_raw_window():
    layout = PreviewLayout.from_kwargs(window="up:60%")
    assert layout.patched({}).raw == "up:60%"


def test_variant_cannot_mix_raw_window_with_layout_fields():
    preview = Preview("base", content="x")
    with pytest.raises(TypeError, match="window"):
        preview.variant(window="up:60%", window_position="up")


def test_variant_structured_patch_replaces_raw_window():
    preview = Preview("base", content="x", window="up:60%")
    variant = preview.variant(window_position="down")
    assert variant.state(None).layout.action_string() == "down,50%,wrap"


def test_invalid_border_fails_at_preview_definition():
    with pytest.raises(ValueError, match="border"):
        Preview("bad border", content="x", border="bogus")


def test_invalid_window_size_fails_at_preview_definition():
    with pytest.raises(ValueError, match="window_size"):
        Preview("bad size", content="x", window_size="100%")

    with pytest.raises(ValueError, match="window_size"):
        Preview("bad size", content="x", window_size="60")


def test_negative_scroll_fails_at_preview_definition():
    with pytest.raises(ValueError, match="scroll"):
        Preview("bad scroll", content="x", scroll=-1)


def test_scroll_offsets_without_scroll_fail_at_preview_definition():
    with pytest.raises(ValueError, match="require scroll"):
        Preview("bad scroll", content="x", scroll_offsets=(1,))


def test_size_threshold_without_alternative_layout_fails_at_preview_definition():
    with pytest.raises(ValueError, match="alternative_layout is required"):
        Preview("bad threshold", content="x", size_threshold=30)


def test_valid_alternative_layout_is_accepted():
    preview = Preview("responsive", content="x", size_threshold=30, alternative_layout="up,30%")
    assert preview.baseline_state.layout.action_string().endswith("<30(up,30%)")


def test_invalid_layout_patch_fails_at_variant_creation():
    preview = Preview("base", content="x")

    with pytest.raises(ValueError, match="border"):
        preview.variant(border="bogus")

    with pytest.raises(ValueError, match="window_size"):
        preview.variant(window_size="60")


def test_threshold_patch_without_alternative_fails_at_variant_creation():
    preview = Preview("base", content="x")
    with pytest.raises(ValueError, match="alternative_layout is required"):
        preview.variant(size_threshold=30)


def test_scroll_patch_validates_against_the_merged_layout():
    without_scroll = Preview("base", content="x")
    with pytest.raises(ValueError, match="require scroll"):
        without_scroll.variant(scroll_offsets=(1,))

    with_scroll = Preview("scrolled", content="x", scroll=1)
    variant = with_scroll.variant(scroll_offsets=(2,))
    assert variant.state(None).layout.action_string() == "right,50%,wrap,+1+2"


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


def test_sequence_advances_without_a_current_preview():
    prompt_data = PromptData()
    first = Preview("first", content=lambda pd: "first")
    second = Preview("second", content=lambda pd: "second")
    sequence = PreviewSequence([first, second], only_when_active=False)

    sequence.get_actions(prompt_data)

    assert prompt_data.previewer.current_preview is second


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
    prompt.mod.preview().file()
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
