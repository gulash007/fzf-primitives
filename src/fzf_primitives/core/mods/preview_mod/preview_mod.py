from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, Unpack

from ...FzfPrompt import PromptData
from ...FzfPrompt.previewer.Preview import (
    Preview,
    PreviewChangePreProcessor,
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


class PreviewNamespace[T, S]:
    """The `mod.preview` entry point: definitions, the initial preview, and presets."""

    def __init__(self, mod: Mod[T, S]) -> None:
        self._mod = mod
        self._initial: Preview[T, S] | PreviewVariant[T, S] | None = None

    def define(
        self,
        name: str,
        *,
        content: str | PreviewFunction[T, S] = "",
        window: str | None = None,
        label: str = "",
        store_output: bool = False,
        before_change_do: PreviewChangePreProcessor[T, S] | None = None,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> Preview[T, S]:
        return Preview(
            name,
            content=content,
            window=window,
            label=label,
            store_output=store_output,
            before_change_do=before_change_do,
            **layout_kwargs,
        )

    def __call__(
        self,
        preview: Preview[T, S] | PreviewVariant[T, S] | str,
        **definition: Unpack[PreviewDefinitionArgs],
    ) -> Preview[T, S] | PreviewVariant[T, S]:
        """Set the initial preview; a name defines it first, so the common case is one call."""
        if isinstance(preview, str):
            preview = self.define(preview, **definition)
        elif definition:
            raise TypeError("Preview definition options can only be passed together with a preview name")

        if self._initial is not None:
            raise ValueError("The initial preview is already set; a second triggerless preview is not allowed")
        self._initial = preview
        self._mod.add(lambda prompt_data: prompt_data.previewer.set_initial(preview))
        return preview

    def _use_if_initial(self, preview: Preview[T, S], initial: bool) -> Preview[T, S]:
        if initial:
            self(preview)
        return preview

    # presets
    def basic(self, *, initial: bool = False) -> Preview[T, S]:
        """Preset for viewing PromptData state"""
        return self._use_if_initial(
            self.define("Basic", content=preview_basic, label="PromptData state"), initial
        )

    def fzf_json(self, *, initial: bool = False) -> Preview[T, S]:
        """Preset for viewing fzf JSON"""
        self._mod.add(lambda prompt_data: prompt_data.options.listen())
        return self._use_if_initial(self.define("fzf json", content=get_fzf_json, label="fzf JSON"), initial)

    def fzf_env_vars(self, *, initial: bool = False) -> Preview[T, S]:
        """Preset for viewing fzf env vars"""
        return self._use_if_initial(
            self.define("fzf env vars", content=get_fzf_env_vars, label="fzf env vars"), initial
        )

    def fzf_placeholders(self, *, initial: bool = False) -> Preview[T, S]:
        """Preset for viewing fzf placeholders"""
        return self._use_if_initial(
            self.define("fzf placeholders", content=get_fzf_placeholders, label="fzf placeholders"), initial
        )

    def file(
        self,
        language: str | None = None,
        theme: CodeTheme = "dracula",
        plain: bool = True,
        converter: Callable[[T], str | Path] | None = None,
        *,
        initial: bool = False,
        **layout_kwargs: Unpack[PreviewLayoutArgs],
    ) -> Preview[T, S]:
        """Preset for viewing files"""

        def view_file(prompt_data: PromptData[T, S], FZF_PREVIEW_COLUMNS: str):
            converter_ = converter or prompt_data.converter
            if not (files := [converter_(f) for f in prompt_data.targets]):
                return "No file selected"
            return FileViewer(language, theme, plain=plain).view(*files, width=int(FZF_PREVIEW_COLUMNS))

        return self._use_if_initial(
            self.define("View File", content=view_file, label="View file", **layout_kwargs), initial
        )
