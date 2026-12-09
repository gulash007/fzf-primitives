import subprocess
from typing import get_args

import pytest

from fzf_primitives.core.FzfPrompt.options.actions import BaseAction, ParametrizedActionType
from fzf_primitives.core.FzfPrompt.options.values import Border, ListBorder, Style


@pytest.mark.parametrize("style", get_args(Style))
def test_style_values_are_accepted_by_fzf(style):
    subprocess.run(
        ["fzf", "--filter=x", f"--style={style}"],
        input="x\n",
        check=True,
        capture_output=True,
        text=True,
    )


def test_style_covers_border_presets():
    assert set(get_args(Style)) == {"default", "minimal", "full"} | {
        f"full:{border}" for border in get_args(Border)
    }


@pytest.mark.parametrize("border", get_args(Border))
def test_border_values_are_accepted_by_fzf(border):
    subprocess.run(
        ["fzf", "--filter=x", f"--border={border}"],
        input="x\n",
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("border", get_args(ListBorder))
def test_list_border_values_are_accepted_by_fzf(border):
    subprocess.run(
        ["fzf", "--filter=x", f"--list-border={border}"],
        input="x\n",
        check=True,
        capture_output=True,
        text=True,
    )


def test_list_border_excludes_line():
    assert set(get_args(ListBorder)) == set(get_args(Border)) - {"line"}


@pytest.mark.parametrize("border", [*get_args(Border), "up", "down"])
def test_preview_window_border_values_are_accepted_by_fzf(border):
    subprocess.run(
        ["fzf", "--filter=x", "--preview=cat", "--preview-window", f"border-{border}"],
        input="x\n",
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("option", ["--header-border", "--header-lines-border", "--footer-border"])
def test_section_border_accepts_inline(option):
    subprocess.run(
        ["fzf", "--filter=x", f"{option}=inline"],
        input="x\n",
        check=True,
        capture_output=True,
        text=True,
    )


def test_base_actions():
    fzf_bindings = []
    for action in get_args(BaseAction):
        fzf_bindings.append(f"--bind=a:{action}")

    subprocess.check_output(["fzf", "--version", *fzf_bindings])


def test_parametrized_actions():
    fzf_bindings = []
    for action_category in get_args(ParametrizedActionType):
        for action in get_args(action_category):
            fzf_bindings.append(f"--bind=a:{action}(0)")

    subprocess.check_output(["fzf", "--version", *fzf_bindings])


if __name__ == "__main__":
    test_base_actions()
    test_parametrized_actions()
