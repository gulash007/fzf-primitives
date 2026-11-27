# Automation drives fzf through its own control port

Prompts can be driven without a human by posting action strings to the HTTP server fzf exposes with `--listen` and reading its state JSON back. The library's own TCP server is inbound-only — fzf calls into it — so it cannot inject actions into a running fzf; `--listen` is the only documented interface for external action injection.

## CONSIDERED OPTIONS

Routing automation through the library's custom server was considered and rejected: that server would still have to forward to `--listen`, so fzf's control port cannot be avoided. `transform` can turn external output into actions, but only when fzf solicits it, which an autonomous driver cannot trigger.

## CONSEQUENCES

- Automation requires `--listen`, port discovery through `FZF_PORT`, and a `Controller` separate from the Python server.
- Two control channels coexist with different payloads and failure modes.
- Simplifying the control plane is tracked in `IMPROVEMENTS.md`, pending performance evidence.
