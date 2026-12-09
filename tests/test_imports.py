# ruff: noqa: F401, F403
import fzf_primitives.actions as actions
from fzf_primitives import *
from fzf_primitives.actions import *
from fzf_primitives.config import Config
from fzf_primitives.extra import *
from fzf_primitives.utils import *


def test_imports():
    pass  # If the imports fail, this test will fail


def test_low_level_preview_actions_are_not_public():
    internal = ("ChangePreviewLabel", "ChangePreviewWindow", "ShowAndStorePreviewOutput")
    for name in internal:
        assert name not in actions.__all__
        assert not hasattr(actions, name)


def test_one_off_preview_action_is_public():
    assert "ShowInPreview" in actions.__all__
