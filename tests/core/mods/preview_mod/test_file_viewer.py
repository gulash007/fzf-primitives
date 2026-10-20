from fzf_primitives.core.mods.preview_mod.presets import FileViewer


def test_file_viewer_pygmentize_language_excludes_guessing():
    viewer = FileViewer(language="python")
    command = viewer.build_pygmentize_command("some/path")
    assert "-g" not in command


def test_guessing_option_used_without_language():
    viewer = FileViewer()
    command = viewer.build_pygmentize_command("some/path")

    assert "-g" in command
    assert "-l" not in command
