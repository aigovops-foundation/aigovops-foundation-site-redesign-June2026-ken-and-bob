# Legacy web Wren consent

The web Chat and Talk modes use consent version `web-wren-2026-11-1`. Bump the version whenever
any disclosure fact changes, so an updated disclosure is shown before the next live conversation.
Consent is held in page memory only and is bound to the selected mode and conversation generation.

Before Chat or Talk is used, Wren shows who receives the messages, what is shared and why, the
Foundation server's handling, the unverified Anthropic-retention fact, and the option to stop.
Talk also explains that the browser's speech service may process voice separately. Agreement opens
the composer or microphone. "Not now" returns to the chooser; quick questions and remembered next
steps remain local and are not sent to Wren.

The permission gate blocks chat requests, microphone recognition callbacks, and spoken replies
until valid agreement. Withdrawal aborts a pending request, stops recognition and speech, invalidates
stale callbacks, and clears the conversation from this page. It cannot recall messages already sent.

This is permission for the legacy web client only. It does not resolve the mobile
mediator/provider/legal/rollout gates, add backend attestation of consent to legacy requests (the
server cannot tell whether consent was given), or verify how long Anthropic keeps submitted content.
