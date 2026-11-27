# Configuration is deferred to a single prompt run

Prompt behavior is described by chaining a `Mod` DSL before `run()`, with nothing applied while the chain is built. Deferring application to the start of the single `run()` lets bindings, options, and previews merge and resolve conflicts with full knowledge of each other; single-use keeps that lifecycle tractable, with exactly one application order and no rerun semantics to define.

## CONSEQUENCES

- A prompt cannot be reconfigured or run twice; callers build a new `Prompt` instead.
- Errors in a mod chain surface only when the prompt runs.
