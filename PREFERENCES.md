# Maintainer preferences

> Master copy: Gastly92/agent-city. Copy
> unchanged after a reviewed change here.

- Use the maintainer's local time when known,
  otherwise Pacific time
  (America/Los_Angeles, PST or PDT). Label
  the zone.
- Notify the maintainer only for actionable
  input or blockers, review sign-off/ready to
  merge or submit, or verified TestFlight
  upload. Use push when supported; otherwise
  the available conversation channel. Include
  PR/run link, relevant SHA, check status,
  remaining limitations and the action
  needed.
- A signed readiness comment is the review
  handoff, not a reason to send a separate
  notification. Avoid duplicate sign-off
  notices, routine progress and hourly
  runner-retry alerts. If a reviewer cannot
  be reached automatically, tell the
  maintainer what is needed.
- Prefer hourly capacity-only macOS retries,
  including authorized TestFlight uploads, as
  defined in WORKFLOW.md. Reviewers never
  retry CI or uploads.
