# Validation review resolutions

Agent Zero's built-in plugin validator performed a read-only review of the initial candidate on 2026-11-28. Its initial result was **NEEDS WORK**. The following changes address its findings; this record does not relabel that initial report as a pass.

| Finding | Resolution and evidence |
| --- | --- |
| Disable helper was not called by framework toggling | A supported `_functions/helpers/plugins/toggle_plugin/start/` extension calls the lifecycle helper. Global disable invalidates all sessions; project disable invalidates only that scope. Focused tests cover preservation of other scopes and music data. |
| Asynchronous close could destroy a newly reopened frame | Teardown clears ownership synchronously, retains the old frame locally, and is awaited by mounting. The gated element has destruction cleanup, and canvas mounted state is updated. |
| WebSocket push hook used the wrong signature | The receiver now accepts `(eventType, envelope)`, validates the session epoch, and calls synchronization. The authenticated HTTP poll remains a fallback. |
| Empty context selected an unintended chat | The API requires a nonempty string and uses exact, noncreating `AgentContext.get`. |
| Replacement size counted removed text | Admission constructs and validates the resulting UTF-16 patch. A focused test covers a large replacement and rejects split surrogate pairs. |
| Duplicate inline error box | Removed; general feedback uses framework notifications. Runtime error state remains available to agent readback. |
| Audio import decoded all inputs before enforcing the aggregate limit | Encoded lengths are checked before decoding; validated bytes are reused. Local tool imports check cumulative sizes before collecting bytes. A focused test verifies rejection before decoding. A request-size guard complements these limits; it is not a claim that Flask never receives an oversized request body. |
| Source closure missed a prebundled dependency | Both main and AudioWorklet builds now use SuperDough source. The source packager inventories both build graphs; the archive contains 90 dependency packages. |
| KabelSalat inherited license was unclear | The optional engine is excluded from the runtime and source archive. An original adapter returns an explicit unavailable-feature error. See [dependency scope](dependency-scope.md). |
| Public repository URL missing | The standalone publication target is [TerminallyLazy/a0-strudel-studio](https://github.com/TerminallyLazy/a0-strudel-studio). The submission process checks the current Plugin Index for both folder-name and repository-URL uniqueness, validates the public root manifest and image URLs, and submits only discovery metadata and the thumbnail. Maintainer acceptance remains separate from publication. |

The package includes focused test source, reproducible frontend build inputs, dependency inventory and license notices. Runtime observations and remaining feature limits are recorded in [acceptance.md](acceptance.md).

## Follow-up static review

A scoped follow-up review identified three backend reliability cases and one documentation overstatement. Local-file sample imports now retain their starting piece ID and reject a switch before writing; non-object project JSON returns a structured format error; command completion rechecks terminal receipts after the polling deadline, with a bounded best-effort WebSocket wakeup. Three focused regression tests pass for these cases. The sample-library guide now states the actual hostname checks and does not claim DNS resolution is a complete private-network boundary.

The frontend follow-up identified asynchronous import ownership, unbounded Panic readiness, and silent Help loading errors. UI file/bank imports and recording retention now capture context, session token and piece before work, check ownership before writing, and recheck before updating the frame. Startup and Panic share a cancellable 20-second frame handshake, including bundle fetch and boot errors. Help validates HTTP/JSON responses and offers a retry action after a notification. Live fault-injection checks are recorded in acceptance.md.
