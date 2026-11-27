# Python callbacks run through an internal TCP server

fzf bindings can only execute shell commands, while the library exposes Python callbacks. Every callback is therefore encoded as a shell action that pipes the callback id and current prompt state into a TCP server started by the library; the server calls the registered Python function and writes any return value back to the shell action's stdout. The reply path also carries preview text and dynamically generated actions, keeping one uniform bridge between fzf and Python.

## CONSIDERED OPTIONS

Earlier iterations bridged the same gap with Unix domain sockets, `multiprocessing.connection`, and intercom files (repository tags `UnixSockets`, `WP-multiprocessing.connection`, `intercom-filesystem-v1.0`). The TCP listener replaced them.

## CONSEQUENCES

- Every callback costs a shell invocation plus a process round-trip; the repository tags `❗ServerCallSpeedDrop` and `❗StartupSpeedDrop` mark known performance regressions on this path.
- `nc` is required at runtime and is not declared as a dependency.
- Benchmarking and possible transport evolution are tracked in `IMPROVEMENTS.md`.
