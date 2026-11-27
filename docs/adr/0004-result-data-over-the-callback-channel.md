# Result data travels through the callback channel

fzf's stdout and exit code are not the result contract: stdout is captured but unused (a `# TODO: use stdout and returncode?` remains), and `Result` is assembled from prompt state delivered by callbacks. Ending a prompt is itself a callback (`PromptEndingAction`), which marks the run finished and appends fzf's `accept` or `accept-non-empty`. The channel carries state that stdout cannot express (query, cursor, selections) and works whenever callbacks run, including under automation.

## CONSEQUENCES

- Fallback data is weak: without a `PromptEndingAction`, only the exit code determines the end status, the trigger is lost, post-processors are skipped, and the reported state can be stale from the last callback.
- `EndStatus` ("accept", "abort", "quit") is control-flow metadata only; every ending emits `accept` to fzf regardless of status.
- Streaming entries use a pipe on fzf's stdin, which the code notes prevents reload actions.
- Whether a better result and end-signaling contract exists is an open question; see `IMPROVEMENTS.md`.
