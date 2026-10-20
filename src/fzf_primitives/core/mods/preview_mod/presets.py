from __future__ import annotations

import itertools
import json
import subprocess
from pathlib import Path

from ....utils import CodeTheme, render_to_string
from ...FzfPrompt import Binding, Preview, PromptData
from ...FzfPrompt.action_menu.transform import Transform
from ...FzfPrompt.options import Event, Hotkey
from ...FzfPrompt.server import FzfPlaceholder
from ...monitoring import LoggedComponent


class FileViewer:
    def __init__(
        self,
        language: str | None = None,
        theme: CodeTheme = "dracula",
        plain: bool = True,
        max_size: int | None = 1024**2,
    ):
        """View file with syntax highlighting

        Args:
            language: The programming language of the file (used for syntax highlighting).
            theme: The color theme to use for the preview.
            plain: Whether to view without line numbers.
            max_size: The maximum size of the file to preview in bytes.
        """
        self.language = language
        self.theme: CodeTheme = theme
        self.plain = plain
        self.max_size = max_size

    def view(self, *paths: str | Path, width: int | None = None):
        if not paths:
            return "No file selected"
        outputs = []
        proper_paths = [Path(p) if not isinstance(p, Path) else p for p in paths]
        for path in proper_paths:
            if path.is_file():
                if self.max_size and path.stat().st_size > self.max_size:
                    outputs.append("File is too large to preview...")
                    continue
                try:
                    path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    outputs.append("Cannot preview binary file...")
                else:
                    command = self.build_pygmentize_command(path)
                    proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
                    outputs.append(proc.stdout or proc.stderr)
            elif path.is_dir():
                proc = subprocess.run(["tree", "-aC", str(path)], capture_output=True, text=True, encoding="utf-8")
                if proc.returncode == 0:
                    outputs.append(proc.stdout)
                else:
                    outputs.append("Cannot preview directory...")
            else:
                return f"Cannot preview: {path} (not a file or directory)"

        if len(outputs) > 1:
            for output, path in zip(outputs, proper_paths, strict=True):
                from rich import box
                from rich.panel import Panel

                header = f"{'Directory' if path.is_dir() else 'File'}: {str(path)}"
                outputs[outputs.index(output)] = (
                    f"{render_to_string(Panel(header, style='bold cyan', box=box.HEAVY))}\n{output}"
                )
        return "\n".join(outputs)

    def build_pygmentize_command(self, path: str | Path) -> list[str]:
        command = ["pygmentize", "-O", f"style={self.theme}", "-f", "terminal256", str(path), "-g"]
        if self.language:
            command.remove("-g")
            command.extend(["-l", self.language])
        else:
            command.extend(["-O", f"path={str(path)}"])
        if not self.plain:
            command.extend(["-P", "linenos=1"])
        return command


# HACK: ❗This object pretends to be a preview but when transform is invoked it injects its previews cyclically
# into Previewer as current previews (it's never itself a current preview except when made main preview, then it's there only until first replaced).
class CyclicalPreview[T, S](Preview[T, S], LoggedComponent):
    def __init__(self, name: str, previews: list[Preview[T, S]], trigger: Hotkey | Event | None = None):
        LoggedComponent.__init__(self)
        self._previews = itertools.cycle(previews)
        initial_preview = next(self._previews)
        super().__init__(name, **initial_preview.mutation_args)
        self.preview_change_binding = Binding(name, Transform(self.next))
        self._current_preview = initial_preview

    def next(self, prompt_data: PromptData[T, S]):
        if prompt_data.previewer.current_preview.id in (self._current_preview.id, self.id):
            next_preview = next(self._previews)
            self.logger.debug(
                f"Changing preview to next in cycle: {next_preview}",
                trace_point="cycle_preview_next",
                current_preview=self._current_preview.name,
                next_preview=next_preview.name,
            )
            self._current_preview = next_preview
        return self._current_preview.preview_change_binding.actions


def preview_basic(prompt_data: PromptData):
    return json.dumps(
        {
            "query": prompt_data.query,
            "current_index": prompt_data.current_index,
            "current": prompt_data.current,
            "selected_indices": prompt_data.selected_indices,
            "selections": prompt_data.selections,
            "target_indices": prompt_data.target_indices,
            "targets": prompt_data.targets,
        },
        indent=4,
        default=str,
    )


def get_fzf_json(prompt_data: PromptData, FZF_PORT: str):
    import json

    return json.dumps(prompt_data.get_state_json(), indent=2)


def get_fzf_env_vars(
    prompt_data: PromptData,
    FZF_LINES,
    FZF_COLUMNS,
    FZF_DIRECTION,
    FZF_TOTAL_COUNT,
    FZF_MATCH_COUNT,
    FZF_SELECT_COUNT,
    FZF_POS,
    FZF_CURRENT_ITEM,
    FZF_QUERY,
    FZF_INPUT_STATE,
    FZF_NTH,
    FZF_WITH_NTH,
    FZF_PROMPT,
    FZF_GHOST,
    FZF_POINTER,
    FZF_PREVIEW_LABEL,
    FZF_BORDER_LABEL,
    FZF_LIST_LABEL,
    FZF_INPUT_LABEL,
    FZF_HEADER_LABEL,
    FZF_ACTION,
    FZF_KEY,
    FZF_IDLE_TIME,
    FZF_IDLE_TIME_MS,
    FZF_PORT,
    FZF_SOCK,
    FZF_PREVIEW_TOP,
    FZF_PREVIEW_LEFT,
    FZF_PREVIEW_LINES,
    FZF_PREVIEW_COLUMNS,
    FZF_RAW,
):
    local_variables = locals().copy()
    local_variables.pop("prompt_data", None)
    return json.dumps(local_variables, indent=4, ensure_ascii=False, sort_keys=True)


def get_fzf_placeholders(
    prompt_data: PromptData,
    query: FzfPlaceholder = FzfPlaceholder.preset.QUERY,
    current_item: FzfPlaceholder = FzfPlaceholder.preset.CURRENT_ITEM,
    current_index: FzfPlaceholder = FzfPlaceholder.preset.CURRENT_INDEX,
    target_items: FzfPlaceholder = FzfPlaceholder.preset.TARGET_ITEMS,
    target_indices: FzfPlaceholder = FzfPlaceholder.preset.TARGET_INDICES,
    matched_items: FzfPlaceholder = FzfPlaceholder.preset.MATCHED_ITEMS,
    matched_indices: FzfPlaceholder = FzfPlaceholder.preset.MATCHED_INDICES,
):
    local_variables = locals().copy()
    local_variables.pop("prompt_data", None)
    return json.dumps(local_variables, indent=4, ensure_ascii=False, sort_keys=True)
