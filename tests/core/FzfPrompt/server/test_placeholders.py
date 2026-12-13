import pytest

from fzf_primitives import Prompt
from fzf_primitives.core.FzfPrompt.server import CommandOutput, FzfPlaceholder, VarOutput


def test_command_output():
    def function_with_command_output(prompt_data, command_output=CommandOutput("echo test")):
        prompt_data.obj = command_output

    prompt = Prompt(obj=[])
    prompt.mod.on_event().START.run_function("set command output", function_with_command_output, silent=True).accept()
    result = prompt.run()
    assert result.obj == "test"


@pytest.mark.parametrize(
    "fn,expected",
    [
        (
            lambda prompt_data, action=VarOutput.preset.FZF_ACTION: prompt_data.obj.append(action),
            ["start", "up", "down", "down", "select"],
        ),
        (
            lambda prompt_data, FZF_ACTION: prompt_data.obj.append(FZF_ACTION),
            ["start", "up", "down", "down", "select"],
        ),
        (
            lambda prompt_data, NON_EXISTENT: prompt_data.obj.append(NON_EXISTENT),
            ["", "", "", "", ""],
        ),
    ],
)
def test_var_output(fn, expected):
    prompt = Prompt([1, 2, 3], obj=[])
    prompt.mod.options.multi()
    prompt.mod.preview.select(prompt.mod.preview.define("set var output", content=fn))
    prompt.mod.on_hotkey().CTRL_Q.accept()
    prompt.mod.automate_actions("up")
    prompt.mod.automate_actions("down")
    prompt.mod.automate_actions("down")
    prompt.mod.automate_actions("select")
    prompt.mod.automate("ctrl-q")
    result = prompt.run()
    assert result.obj == expected, f"Got {result.obj}"


def test_fzf_placeholders():
    def function_with_fzf_placeholders(
        prompt_data,
        matched_items_file=FzfPlaceholder.preset.MATCHED_ITEMS_FILE,
        current_index=FzfPlaceholder.preset.CURRENT_INDEX,
    ):
        with open(matched_items_file, "r") as f:
            placeholders = f.read().splitlines()
        prompt_data.obj["matched_items"] = placeholders
        prompt_data.obj["current_index"] = current_index

    prompt = Prompt([1, 2, 3], obj={})
    prompt.mod.on_hotkey().CTRL_6.run_function("set placeholders", function_with_fzf_placeholders, silent=True).accept()
    prompt.mod.automate("ctrl-6")
    result = prompt.run()
    assert result.obj["current_index"] == str(result.current_index)
    assert result.obj["matched_items"] == ["1", "2", "3"]


def get_placeholder_prompt():
    prompt = Prompt([1, 2, 3])
    mod = prompt.mod
    mod.preview().fzf_env_vars
    mod.on_hotkey("ctrl-n", on_conflict="cycle with").preview(mod.preview.define().fzf_placeholders)
    mod.on_hotkey("ctrl-n", on_conflict="cycle with").preview(mod.preview.define().fzf_env_vars)

    return prompt


if __name__ == "__main__":
    get_placeholder_prompt().run()
