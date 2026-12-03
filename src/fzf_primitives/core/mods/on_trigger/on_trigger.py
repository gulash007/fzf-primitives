from __future__ import annotations

import functools
import subprocess
from abc import ABC
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Self, Literal, Unpack

from ...FzfPrompt import (
    Action,
    ActionsBuilder,
    Binding,
    ConflictResolution,
    EndStatus,
    PromptData,
    PromptEndingAction,
    ServerCall,
    ServerCallFunction,
    ShellCommand,
    Transform,
)
from ...FzfPrompt.action_menu.parametrized_actions import MovePointer, ParametrizedAction
from ...FzfPrompt.constants import SHELL_COMMAND
from ...FzfPrompt.options.actions import BaseAction, ShellCommandActionType
from ...FzfPrompt.options.triggers import Trigger
from ...monitoring import LoggedComponent
from ...FzfPrompt.previewer.Preview import Preview, apply_patch
from ...FzfPrompt.previewer.operations import MutateTransition, PreviewSequence, switch_handle_actions
from .presets import (
    FILE_EDITORS,
    EntriesGetter,
    FileEditor,
    MoveBy,
    ReloadEntries,
    Repeater,
    SelectBy,
    SelectionAction,
    ShowInPreview,
    clip_current_preview,
    clip_options,
)

if TYPE_CHECKING:
    from ...FzfPrompt.previewer.Preview import (
        PreviewDefinitionArgs,
        PreviewHandle,
        PreviewVariant,
        StateProducer,
    )


class OnTriggerBase[T, S](ABC, LoggedComponent):
    def __init__(self, trigger: Trigger, on_conflict: ConflictResolution = "raise error"):
        self._on_conflict: ConflictResolution = on_conflict
        self._trigger: Trigger = trigger
        self._binding: Binding[T, S] = Binding("")
        self._extra_bindings: list[tuple[Binding[T, S], ConflictResolution]] = []
        self._additional_mods: list[Callable[[PromptData[T, S]], Any]] = []

    @property
    def binding(self) -> Binding[T, S]:
        return self._binding

    def __call__(self, prompt_data: PromptData[T, S]) -> None:
        if self._binding.actions:
            prompt_data.action_menu.add(self._trigger, self._binding, on_conflict=self._on_conflict)
        for binding, on_conflict in self._extra_bindings:
            prompt_data.action_menu.add(self._trigger, binding, on_conflict=on_conflict)
        for mod in self._additional_mods:
            mod(prompt_data)

    def run_binding(self, binding: Binding[T, S]) -> Self:
        self._binding += binding
        return self

    def _add_preview_binding(self, binding: Binding[T, S], on_conflict: ConflictResolution | None) -> Self:
        if on_conflict is None:
            return self.run_binding(binding)
        self._extra_bindings.append((binding, on_conflict))
        return self


# TODO: run should accept a binding instead of actions (create run_actions method?)
class OnTrigger[T, S](OnTriggerBase[T, S]):
    def run(self, name: str, *actions: Action[T, S]) -> Self:
        return self.run_binding(Binding(name, *actions))

    def add(self, other: Self) -> Self:
        actions = []
        for action in other.binding.actions:
            if isinstance(action, ServerCall):
                action = action.copy()
            actions.append(action)
        return self.run_binding(Binding(other.binding.name, *actions))

    def run_function(
        self,
        name: str,
        function: ServerCallFunction[T, S],
        *base_actions: BaseAction,
        silent: bool = False,
        bg: bool = False,
    ) -> Self:
        return self.run(
            name,
            ServerCall(function, command_type="execute-silent" if silent else "execute", bg=bg),
            *base_actions,
        )

    def run_shell_command(
        self, name: str, command: str, *base_actions: BaseAction, command_type: ShellCommandActionType = "execute"
    ) -> Self:
        return self.run(name, ShellCommand(command, command_type=command_type), *base_actions)

    def run_transform(
        self, name: str, get_actions: ActionsBuilder[T, S], *base_actions: BaseAction, bg: bool = False
    ) -> Self:
        return self.run(name, Transform(get_actions, bg=bg), *base_actions)

    # previews
    def preview(
        self,
        preview: Preview[T, S] | PreviewVariant[T, S] | str,
        *,
        on_conflict: ConflictResolution | None = None,
        **definition: Unpack[PreviewDefinitionArgs],
    ) -> Self:
        """Switch to the preview's last state; a name defines the preview first."""
        if isinstance(preview, str):
            preview = Preview(preview, **definition)
        elif definition:
            raise TypeError("Preview definition options can only be passed together with a preview name")

        binding = Binding(f"Switch preview to {preview.name}", Transform(lambda pd: switch_handle_actions(pd, preview)))
        return self._add_preview_binding(binding, on_conflict)

    def mutate(
        self,
        preview: Preview[T, S],
        producer: StateProducer[T, S],
        *,
        name: str = "",
        auto_apply_first: bool = False,
        only_when_active: bool = True,
        focus: bool = True,
        on_conflict: ConflictResolution | None = None,
    ) -> Self:
        """Advance the preview's state with a patch producer; focus the stored state when inactive"""
        operation = MutateTransition(preview, producer, only_when_active=only_when_active, focus=focus)
        binding = Binding(f"[{preview.name}] {name or 'mutate'}", Transform(operation.get_actions))
        if auto_apply_first:
            self._additional_mods.append(
                lambda pd: preview.set_last_state(apply_patch(preview.last_state, producer(pd)))
            )
        return self._add_preview_binding(binding, on_conflict)

    def cycle_previews(
        self,
        previews: list[PreviewHandle[T, S]],
        *,
        name: str = "",
        only_when_active: bool = True,
        focus: bool = True,
        on_conflict: ConflictResolution | None = None,
    ) -> Self:
        """Advance through preview states; focus the stored state when the sequence is inactive"""
        sequence = PreviewSequence(previews, only_when_active=only_when_active, focus=focus)
        binding = Binding(name or f"Cycle previews {sequence.name}", Transform(sequence.get_actions))
        return self._add_preview_binding(binding, on_conflict)

    def move_by(
        self,
        name: str,
        predicate: Callable[[PromptData[T, S], T], bool],
        direction: Literal["up", "down"],
        fallback: Literal["stay", "last checked", "top", "bottom"] = "stay",
    ) -> Self:
        """Moves the pointer by the given predicate acting on an entry"""
        return self.run(name, MoveBy(predicate, direction=direction, fallback=fallback))

    def select_by(
        self, name: str, predicate: Callable[[PromptData[T, S], T], bool], action: SelectionAction = "select"
    ) -> Self:
        """Selects (or deselects or toggles) items by the given predicate acting on an entry"""
        return self.run(name, SelectBy(predicate, action=action))

    def reload_entries(
        self,
        entries_getter: EntriesGetter[T, S],
        name: str = "reload entries",
        *,
        sync: bool = False,
        preserve_selections_by_key: Callable[[T], Any] | None = None,
        repeat_interval: float | None = None,
        repeat_when: Callable[[PromptData[T, S]], bool] = lambda pd: True,
    ):
        """
        Reload the entries list.

        Args:
            preserve_selections_by_key: Try to match previous selections with new entries on given key function.
                If not provided, all previous selections will be cleared after reload.
            repeat_interval: If provided, will auto-repeat the reload action every `repeat_interval` seconds. Must be at least 0.2.
        """
        name = f"{name}{' (sync)' if sync else ''}"

        if preserve_selections_by_key is not None:
            condition_key = "running_reload_and_preserve_selections"
            saved_selection_keys_key = "running_reload_and_preserve_selections_saved_selections"
            saved_query_key = "running_reload_and_preserve_selections_saved_query"

            def save_selection_keys(pd: PromptData[T, S]):
                pd.run_vars[saved_selection_keys_key] = set()
                for item in pd.selections:
                    try:
                        key = preserve_selections_by_key(item)
                    except Exception as e:
                        self.logger.warning(
                            f"{e.__class__.__name__}: {e}", trace_point="error_in_preserve_selections_key_function"
                        )
                        continue
                    pd.run_vars[saved_selection_keys_key].add(key)
                pd.run_vars[saved_query_key] = pd.query
                pd.run_vars[condition_key] = True

            self.run_function("save selections", save_selection_keys, "clear-query", silent=True)

            def add_conditional_result_action(pd: PromptData[T, S]):
                def reselect_conditionally(pd: PromptData[T, S]) -> list[Action]:
                    if pd.run_vars.pop(condition_key, None):
                        saved_keys = pd.run_vars.pop(saved_selection_keys_key, None)
                        if saved_keys is not None:
                            return [
                                SelectBy[T, S](lambda pd, item: preserve_selections_by_key(item) in saved_keys),
                                ParametrizedAction(pd.run_vars[saved_query_key], "put"),
                            ]
                    return []

                binding_name = "reselect if 'reload and preserve selections' was invoked"
                if binding := pd.action_menu.bindings.get("result"):
                    if binding_name in binding.name:
                        return
                pd.action_menu.add(
                    "result", Binding(binding_name, Transform(reselect_conditionally)), on_conflict="append"
                )

            self._additional_mods.append(add_conditional_result_action)

        action = ReloadEntries(entries_getter, sync=sync)
        if repeat_interval is None:
            return self.run(name, action)
        if repeat_interval < 0.2:
            raise ValueError("repeat_interval must be at least 0.2")
        return self.auto_repeat_run(name, action, repeat_interval=repeat_interval, repeat_when=repeat_when)

    def auto_repeat_run(
        self,
        name: str,
        *actions: Action[T, S],
        repeat_interval: float = 0.5,
        repeat_when: Callable[[PromptData[T, S]], bool] = lambda pd: True,
    ) -> Self:
        """Automatically adds Options.listen()"""
        repeater = Repeater(*actions, repeat_interval=repeat_interval, repeat_when=repeat_when)
        self._additional_mods.append(lambda pd: pd.options.listen())
        return self.run_function(f"Every {repeat_interval:.2f}s {name}", repeater)

    def end_prompt(
        self,
        name: str,
        end_status: EndStatus,
        post_processor: Callable[[PromptData[T, S]], None] | None = None,
        *,
        allow_empty: bool = True,
    ):
        """Post-processor is called after the prompt has ended and before common post-processors are applied"""
        self.run(name, PromptEndingAction(end_status, post_processor, allow_empty=allow_empty))

    # presets
    def accept(self):
        """Ends prompt with status 'accept'"""
        return self.end_prompt("accept", "accept")

    def accept_non_empty(self):
        """Ends prompt with status 'accept' if there are any selections"""
        return self.end_prompt("accept non-empty", "accept", allow_empty=False)

    def abort(self):
        """Ends prompt with status 'abort'"""
        return self.end_prompt("abort", "abort")

    def quit(self):
        """Ends prompt with status 'quit'"""
        return self.end_prompt("quit", "quit")

    def pos(self, pos: int):
        """fzf action pos(i) is 1-based, not 0-based, though it accepts negative values similar to Python.
        Also 0 is the same as 1. This means that pos(0) or pos(1) is the first item, pos(-1) is the last item."""
        return self.run("pos", ParametrizedAction(str(pos), "pos"))

    def move_to(self, index: int):
        """Moves the pointer to the specified index in the filtered list.

        ❗ This conveniently converts indexing to 0-based like in Python.
        """
        return self.run("move to", MovePointer(index))

    def clear_query(self):
        return self.run("clear query", "clear-query")

    def clip(self):
        return self.run_shell_command("clip", SHELL_COMMAND.clip_selections)

    def select(self):
        return self.run("select", "select")

    def select_all(self):
        return self.run("select all", "select-all")

    def deselect(self):
        return self.run("deselect", "deselect")

    def deselect_all(self):
        return self.run("deselect all", "deselect-all")

    def toggle(self):
        return self.run("toggle", "toggle")

    def toggle_all(self):
        return self.run("toggle all", "toggle-all")

    def refresh_preview(self):
        return self.run("refresh preview", "refresh-preview")

    def toggle_preview(self):
        return self.run("toggle preview", "toggle-preview")

    def jump(self):
        return self.run("jump", "jump")

    def jump_accept(self):
        return self.run("jump and accept", "jump-accept")

    # TODO: Add .after_event or something
    # FIXME: This can break if 'result' event doesn't trigger e.g. when clear-query doesn't change filtered list
    ## It can break by run_vars being modified without immediately triggering 'result' event so when
    ## it triggers it can lead to unexpected behavior
    def clear_and_refocus(self, offset_middle: bool = True) -> Self:
        """clear query and move pointer to current entry"""

        def add_conditional_result_action(pd: PromptData[T, S]):
            def refocus_conditionally(pd: PromptData[T, S]) -> list[Action]:
                if pd.run_vars.pop("running_clear_and_refocus", None):
                    i = pd.run_vars.pop("saved_current_index", None)
                    if i is not None:
                        return [MovePointer(i), "offset-middle"] if offset_middle else [MovePointer(i)]
                return []

            pd.action_menu.add(
                "result",
                Binding("refocus if 'clear and refocus' was invoked", Transform(refocus_conditionally)),
                on_conflict="append",
            )

        self._additional_mods.append(add_conditional_result_action)

        def save_current_index(pd: PromptData[T, S]):
            pd.run_vars["saved_current_index"] = pd.current_index
            pd.run_vars["running_clear_and_refocus"] = True

        return self.run_transform(
            "clear and refocus",
            lambda pd: (
                [ServerCall(save_current_index, command_type="execute-silent"), "clear-query"]
                if pd.current_index is not None and pd.query != ""
                else ["offset-middle"]
            ),
        )

    def copy_entry_into_query(self):
        return self.run_transform(
            "copy entry into query",
            lambda pd: ["clear-query", ParametrizedAction(pd.converter(pd.current), "put")] if pd.current else [],
        )

    def clip_current_preview(self, converter: Callable[[str], str] | None = None):
        return self.run_function("clip current preview", functools.partial(clip_current_preview, converter=converter))

    def clip_options(self):
        return self.run_function("clip options", clip_options)

    def show_bindings_help_in_preview(self):
        return self.run_binding(
            Binding("Show bindings help in preview", ShowInPreview(lambda pd: pd.action_menu.get_bindings_help()))
            | Binding("", "refresh-preview")
        )

    def view_logs_in_terminal(self, log_file_path: str | Path):
        import pyperclip

        command = f"less +F '{log_file_path}'"
        return self.run_function("copy command to view logs in terminal", lambda pd: pyperclip.copy(command))

    def open_files(
        self, file_getter: Callable[[PromptData[T, S]], list[str]] | None = None, app: FileEditor = "VS Code"
    ):
        """❗ VS Code doesn't handle files with leading or trailing spaces/tabs/newlines (it strips them). NeoVim opens them all."""
        file_getter = file_getter or (lambda pd: [pd.converter(f) for f in pd.targets])
        command = FILE_EDITORS[app]
        return self.run_function(
            f"open files in {app}",
            lambda pd: subprocess.run([*command, "--", *[Path(f).absolute() for f in file_getter(pd)]]),
        )

    def ring_bell(self):
        """Rings the terminal bell"""
        return self.run("ring bell", "bell")
