from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, Unpack, overload

from ...FzfPrompt import PromptData
from ...FzfPrompt.previewer.Preview import (
    Preview,
    PreviewDefinitionArgs,
    PreviewFunction,
    PreviewVariant,
)
from ...FzfPrompt.previewer.PreviewLayout import PreviewLayoutArgs
from .presets import (
    CodeTheme,
    FileViewer,
    get_fzf_env_vars,
    get_fzf_json,
    get_fzf_placeholders,
    preview_basic,
)

if TYPE_CHECKING:
    from ..Mod import Mod


class PreviewMod[T, S]:
    """The `mod.preview` mod: definitions, initial-preview selection, and the preset chooser."""

    def __init__(self, mod: Mod[T, S]) -> None:
        self._mod = mod
        self._initial: Preview[T, S] | PreviewVariant[T, S] | None = None

    @overload
    def define(self) -> PreviewPresetChooser[T, S]: ...

    @overload
    def define(
        self,
        name: str,
        *,
        content: str | PreviewFunction[T, S] = "",
        window: str | None = None,
        label: str = "",
        store_output: bool = False,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> Preview[T, S]: ...

    def define(
        self,
        name: str | None = None,
        *,
        content: str | PreviewFunction[T, S] = "",
        window: str | None = None,
        label: str = "",
        store_output: bool = False,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> Preview[T, S] | PreviewPresetChooser[T, S]:
        """Define a preview; with no name, return the preset chooser in definition mode."""
        if name is None:
            if content or window is not None or label or store_output or layout_kwargs:
                raise TypeError("Preview definition options require a preview name")
            return PreviewPresetChooser(self, select=False)
        return Preview(
            name,
            content=content,
            window=window,
            label=label,
            store_output=store_output,
            **layout_kwargs,
        )

    @overload
    def __call__(self) -> PreviewPresetChooser[T, S]: ...

    @overload
    def __call__(
        self,
        name: str,
        *,
        content: str | PreviewFunction[T, S] = "",
        window: str | None = None,
        label: str = "",
        store_output: bool = False,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> Preview[T, S]: ...

    def __call__(
        self,
        name: str | None = None,
        **definition: Unpack[PreviewDefinitionArgs],
    ) -> Preview[T, S] | PreviewPresetChooser[T, S]:
        """Define and select the initial preview from a name; with no argument, return the preset chooser."""
        if name is None:
            if definition:
                raise TypeError("Preview definition options require a preview name")
            return PreviewPresetChooser(self, select=True)
        if not isinstance(name, str):
            raise TypeError(
                "Use mod.preview.select(preview) to make an existing preview handle the initial preview"
            )
        preview = self.define(name, **definition)
        self.select(preview)
        return preview

    def select(self, preview: Preview[T, S] | PreviewVariant[T, S]) -> Preview[T, S] | PreviewVariant[T, S]:
        """Select an existing preview or variant as the initial preview; a second selection is an error."""
        if self._initial is not None:
            raise ValueError("The initial preview is already set; a second triggerless preview is not allowed")
        self._initial = preview
        self._mod.add(lambda prompt_data: prompt_data.previewer.set_initial(preview))
        return preview

    # presets are defined here and exposed through PreviewPresetChooser
    def _basic(self) -> Preview[T, S]:
        """Preset for viewing PromptData state"""
        return self.define("Basic", content=preview_basic, label="PromptData state")

    def _fzf_json(self) -> Preview[T, S]:
        """Preset for viewing fzf JSON"""
        self._mod.add(lambda prompt_data: prompt_data.options.listen())
        return self.define("fzf json", content=get_fzf_json, label="fzf JSON")

    def _fzf_env_vars(self) -> Preview[T, S]:
        """Preset for viewing fzf env vars"""
        return self.define("fzf env vars", content=get_fzf_env_vars, label="fzf env vars")

    def _fzf_placeholders(self) -> Preview[T, S]:
        """Preset for viewing fzf placeholders"""
        return self.define("fzf placeholders", content=get_fzf_placeholders, label="fzf placeholders")

    def _file(
        self,
        language: str | None = None,
        theme: CodeTheme = "dracula",
        plain: bool = True,
        converter: Callable[[T], str | Path] | None = None,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> Preview[T, S]:
        """Preset for viewing files"""

        def view_file(prompt_data: PromptData[T, S], FZF_PREVIEW_COLUMNS: str):
            converter_ = converter or prompt_data.converter
            if not (files := [converter_(f) for f in prompt_data.targets]):
                return "No file selected"
            return FileViewer(language, theme, plain=plain).view(*files, width=int(FZF_PREVIEW_COLUMNS))

        return self.define("View File", content=view_file, label="View file", **layout_kwargs)


class PreviewPresetChooser[T, S]:
    """Preset chooser returned by `mod.preview()` or `mod.preview.define()`.

    Choosing a preset defines it. In selection mode the chosen preview also becomes the
    initial preview; in definition mode it is only returned as a handle.
    """

    def __init__(self, preview_mod: PreviewMod[T, S], *, select: bool) -> None:
        self._preview_mod = preview_mod
        self._select = select

    def _finish(self, preview: Preview[T, S]) -> Preview[T, S]:
        if self._select:
            self._preview_mod.select(preview)
        return preview

    @property
    def basic(self) -> Preview[T, S]:
        """Preset for viewing PromptData state"""
        return self._finish(self._preview_mod._basic())  # noqa: SLF001

    @property
    def fzf_json(self) -> Preview[T, S]:
        """Preset for viewing fzf JSON"""
        return self._finish(self._preview_mod._fzf_json())  # noqa: SLF001

    @property
    def fzf_env_vars(self) -> Preview[T, S]:
        """Preset for viewing fzf env vars"""
        return self._finish(self._preview_mod._fzf_env_vars())  # noqa: SLF001

    @property
    def fzf_placeholders(self) -> Preview[T, S]:
        """Preset for viewing fzf placeholders"""
        return self._finish(self._preview_mod._fzf_placeholders())  # noqa: SLF001

    def file(
        self,
        language: str | None = None,
        theme: CodeTheme = "dracula",
        plain: bool = True,
        converter: Callable[[T], str | Path] | None = None,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> Preview[T, S]:
        """Preset for viewing files"""
        return self._finish(self._preview_mod._file(language, theme, plain, converter, **layout_kwargs))  # noqa: SLF001
