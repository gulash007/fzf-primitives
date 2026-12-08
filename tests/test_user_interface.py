import pytest

from fzf_primitives import Prompt
from fzf_primitives.core.FzfPrompt import BindingConflict
from fzf_primitives.core.FzfPrompt.options import Options
from fzf_primitives.core.FzfPrompt.previewer import Preview
from fzf_primitives.core.mods import Mod, OnTrigger
from fzf_primitives.core.mods.preview import PreviewBuilder
from fzf_primitives.core.mods.trigger_adder.TriggerAdder import EventAdder, HotkeyAdder

# ruff: noqa: SLF001


def test_mod_return_value_types():
    prompt = Prompt()

    # test chaining on_triggers
    assert type(prompt.mod.on_hotkey().CTRL_A) is OnTrigger
    assert type(prompt.mod.on_event().LOAD.run("toggle-all", "toggle-all")) is OnTrigger
    assert type(prompt.mod.on_hotkey().CTRL_O.open_files()) is OnTrigger
    ## except for .end_prompt
    assert prompt.mod.on_hotkey().CTRL_Q.end_prompt("accept", "accept") is None
    assert prompt.mod.on_hotkey().CTRL_C.accept() is None

    # test preview modding
    assert type(prompt.mod.preview) is PreviewBuilder
    preview = prompt.mod.preview.define("some preview", content="echo hello")
    assert type(preview) is Preview
    assert type(prompt.mod.on_hotkey().CTRL_A.preview(preview)) is OnTrigger
    assert type(prompt.mod.on_hotkey().CTRL_B.update_preview(preview, lambda pd: {})) is OnTrigger
    assert type(prompt.mod.on_hotkey().CTRL_C.cycle_previews([preview])) is OnTrigger

    # test chaining options
    assert type(prompt.mod.options) is Options
    assert type(prompt.mod.options.multi()) is Options
    assert type(prompt.mod.options.multi().add_header("")) is Options

    # test mod presets
    assert type(prompt.mod.default()) is Mod


def test_default_preset_binds_clip_hotkeys():
    prompt = Prompt()
    prompt.mod.default()
    prompt.mod.apply(prompt._prompt_data)

    bindings = prompt._prompt_data.action_menu.bindings
    assert bindings["ctrl-c"].name == "clip"
    assert bindings["ctrl-x"].name == "clip current preview"
    assert bindings["ctrl-y"].name == "clip options"


def test_checking_for_trigger_conflicts():
    prompt = Prompt()
    with pytest.raises(BindingConflict):
        prompt.mod.on_hotkey().CTRL_A.accept()
        prompt.mod.on_hotkey().CTRL_A.abort()
        prompt.mod.apply(prompt._prompt_data)

    # clear mod
    prompt.mod.clear()
    assert len(prompt.mod._mods) == 0

    # no conflict
    ## override previous binding
    prompt.mod.on_hotkey().CTRL_Y.toggle_all().accept()
    prompt.mod.on_hotkey(on_conflict="override").CTRL_Y.abort()
    prompt.mod.on_hotkey().CTRL_Z.abort()
    prompt.mod.apply(prompt._prompt_data)
    assert (
        prompt._prompt_data.action_menu.bindings["ctrl-y"].name
        == prompt._prompt_data.action_menu.bindings["ctrl-z"].name
    )

    ## append binding
    prompt.mod.on_hotkey().CTRL_R.toggle()
    prompt.mod.on_hotkey(on_conflict="append").CTRL_R.select_all().accept()
    prompt.mod.on_hotkey().CTRL_S.toggle().select_all().accept()
    prompt.mod.apply(prompt._prompt_data)
    assert (
        prompt._prompt_data.action_menu.bindings["ctrl-r"].name
        == prompt._prompt_data.action_menu.bindings["ctrl-s"].name
    )

    ## prepend binding
    prompt.mod.on_hotkey().CTRL_B.accept()
    prompt.mod.on_hotkey(on_conflict="prepend").CTRL_B.toggle_preview().toggle_all()
    prompt.mod.on_hotkey().CTRL_N.toggle_preview().toggle_all().accept()
    prompt.mod.apply(prompt._prompt_data)
    assert (
        prompt._prompt_data.action_menu.bindings["ctrl-b"].name
        == prompt._prompt_data.action_menu.bindings["ctrl-n"].name
    )


def test_trigger_adder_usage():
    prompt = Prompt()

    assert type(prompt.mod.on_hotkey()) is HotkeyAdder
    assert type(prompt.mod.on_event()) is EventAdder
    assert type(prompt.mod.on_hotkey("ctrl-c")) is OnTrigger
    assert type(prompt.mod.on_event("one")) is OnTrigger

    preview = prompt.mod.preview.define("some preview", content="echo hello")
    assert type(prompt.mod.on_hotkey("ctrl-c").preview(preview)) is OnTrigger
    assert type(prompt.mod.on_event("one").preview(preview)) is OnTrigger
