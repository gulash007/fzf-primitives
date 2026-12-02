# fzf_primitives

fzf_primitives turns fzf into a programmable TUI: typed entries, Python callbacks, bindings, previews, and automation attach to a single prompt run. This glossary is the canonical vocabulary for the library, its docs, and its consumers.

## LANGUAGE

### Prompt model

**`Prompt`**:
The user-facing object that owns entries, display conversion, and an optional user object; calling `run()` starts fzf once and returns a `Result`.
_Avoid_: picker, dialog

**`PromptData`**:
The mutable runtime state of one prompt run, shared with callbacks: entries, options, bindings, previews, environment, and the latest prompt state.
_Avoid_: context, session

**`Result`**:
The value returned by a prompt run: a list of target entries plus end status, trigger, query, cursor position, selections, and the user object.
_Avoid_: output, selection list

**`obj` (user object)**:
Arbitrary caller-supplied state carried through the run and returned unchanged in the `Result`.
_Avoid_: context, payload

**stage**:
The lifecycle phase of a prompt run: created, ready to run, running, finished.
_Avoid_: status, state

### Entries and state

**entry**:
One typed item in the prompt's input collection; the item type the prompt is generic over.
_Avoid_: item, row, record

**line**:
The rendered text fzf displays for an entry, produced by the converter.
_Avoid_: entry, row

**converter**:
A callable that maps each entry to the line fzf displays for it.
_Avoid_: formatter, renderer

**entries stream**:
A lazily produced sequence of entries delivered to a running prompt, as opposed to a fixed entry list.
_Avoid_: generator, feed

**current**:
The entry under the cursor.
_Avoid_: selection, target

**selection**:
An entry explicitly marked by the user.
_Avoid_: target, pick

**target**:
What a callback acts on: the selections if any, otherwise the current entry.
_Avoid_: selection

**index**:
The position of an entry in the original entry list; current, selection, and target indices refer to their respective entries.
_Avoid_: line number, offset

### Triggers and bindings

**hotkey**:
A keyboard combination that can trigger a binding.
_Avoid_: key, shortcut

**event**:
A lifecycle moment of fzf that can trigger a binding, such as start, change, focus, result, or resize.
_Avoid_: trigger, hook

**trigger**:
Either a hotkey or an event; what a binding is attached to.
_Avoid_: key, action

**binding**:
A trigger together with its actions: an ordered sequence, or a cycle of alternative actions.
_Avoid_: action, shortcut

**conflict resolution**:
The policy applied when two bindings claim the same trigger: raise an error, override, append, prepend, or cycle.
_Avoid_: merge policy

**`OnTrigger`**:
The builder that assembles one binding: actions, presets, and repetition.
_Avoid_: binding, handler

**`TriggerAdder`**:
The generated fluent namespace exposing every fzf hotkey and event as a property, used to choose a trigger.
_Avoid_: keymap

**`ActionMenu`**:
The registry mapping triggers to bindings and resolving conflicts; the name says "menu", but it is a registry.
_Avoid_: menu, palette

### Actions and callbacks

**action**:
A single operation fzf performs.
_Avoid_: binding, command, callback

**base action**:
A non-parameterized fzf action expressed as a plain string, such as `accept` or `toggle-all`.
_Avoid_: simple action

**parametrized action**:
An fzf action paired with an argument, rendered as `action(value)`.
_Avoid_: action with arguments

**shell command**:
A parametrized action whose argument is a shell command, used by fzf actions such as execute, reload, and transform.
_Avoid_: command action

**`ServerCall`**:
A shell command that invokes a Python callback through the prompt's internal server.
_Avoid_: callback, endpoint

**`ServerEndpoint`**:
The registered Python function that a server call invokes.
_Avoid_: handler, route

**`PromptState`**:
The snapshot of query, cursor index, selection count, and target indices delivered to a callback.
_Avoid_: payload, snapshot

**`Transform`**:
A server call whose Python function returns actions at runtime, so a binding can decide what to do on each invocation.
_Avoid_: dynamic binding

**`CommandOutput`**:
A callback parameter marker requesting the output of a shell command.
_Avoid_: shell injection

**`VarOutput`**:
A callback parameter marker requesting the value of an fzf environment variable.
_Avoid_: env injection

**`FzfPlaceholder`**:
A callback parameter marker requesting the value of an fzf placeholder such as `{q}` or `{+n}`.
_Avoid_: placeholder, template variable

**post-processor**:
A callback run after the prompt ends and before the `Result` is built, used to turn runtime state into what the caller should see.
_Avoid_: finalizer, callback

**`PromptEndingAction`**:
The callback action that marks a run finished and ends fzf with accept; it carries the reported end status and the post-processor.
_Avoid_: end action, finalizer

**end status**:
The package-level outcome of a run: accept, abort, or quit, distinct from fzf's exit code.
_Avoid_: exit code, status

### Previews

**preview**:
The identity and baseline of a preview: a name, content, layout, and settings; a trigger switches to it, and gating tests it.
_Avoid_: preview state, preview window

**preview state**:
A complete set of content, layout, label, and storage settings that fzf can show; every state belongs to exactly one preview.
_Avoid_: preview

**variant**:
A preview state derived from a preview's baseline by a patch.
_Avoid_: mutation, preview

**patch**:
Partial preview settings produced by a state producer and applied to a preview state.
_Avoid_: mutation, diff

**state producer**:
A callable that computes a patch from the current prompt state.
_Avoid_: mutator

**preview sequence**:
An ordered set of preview states that a trigger advances through.
_Avoid_: cycler, carousel

**current preview**:
The preview whose state is installed in fzf; the target of switching and mutation.
_Avoid_: main preview

**one-off preview**:
A transient preview shown without replacing the current preview.
_Avoid_: temporary preview

**preview content**:
The shell command or Python function that produces preview text.
_Avoid_: output generator

**preview layout**:
The window position, size, border, wrapping, and related settings of a preview state.
_Avoid_: preview window

**preview window**:
The pane in which fzf renders preview content.
_Avoid_: preview

**preview function**:
A Python callable that produces preview text for the current prompt state.
_Avoid_: preview script

**file viewer**:
A preset preview that renders files and directories with syntax highlighting or tree output.
_Avoid_: file preview

**`VectorGenerator`**:
A generator that cycles named dimensions of values and yields the combination at the current position.
_Avoid_: iterator

### Control and automation

**controller**:
The component that posts actions to fzf's control port and reads its state JSON.
_Avoid_: client, listener

**automator**:
A driver that replays queued bindings against a running prompt without a human.
_Avoid_: bot, macro

**repeater**:
A preset that posts an action repeatedly at an interval while the prompt runs, optionally gated by a predicate.
_Avoid_: loop

**control port**:
The port of fzf's own HTTP control server, used for automation and state reads.
_Avoid_: server port

### Options and configuration

**options**:
The ordered collection of fzf command-line flags attached to a prompt.
_Avoid_: flags, arguments

**run vars**:
Per-prompt Python-side data shared between callbacks; never sent to fzf.
_Avoid_: state, variables

**fzf env**:
The environment variables visible to the fzf process.
_Avoid_: environment, env vars
