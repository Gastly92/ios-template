# Maintainer preferences

> Master copy: `Gastly92/agent-city`. Copy
> this file unchanged into each repo that
> uses it, after a reviewed change here.

These preferences apply to every agent.
Follow REVIEWING.md and WORKFLOW.md for
the corresponding PR responsibilities.
Follow CONTINUITY.md for recording
questions and handoffs.

## Time

- Give the maintainer dates and times in
  their current local time, when known.
  Otherwise use America/Los_Angeles
  (Pacific time, PST or PDT as applicable).
- Label times with the correct zone. For
  cross-zone logs or technical records,
  retain UTC or the original timestamp
  when it is useful, but give the local
  equivalent in the message.

## Notifications

- Use push notifications through the
  agent's supported channel for meaningful
  PR milestones: ready for review or
  re-review (author), signed off
  (reviewer), or when the maintainer's
  input or decision is needed (either).
- Include a PR link, current or reviewed
  SHA, required-check status, and anything
  still unverified that matters. Say what
  action is needed, if any. For a
  decision include its recorded location,
  not just the question in chat.
- Avoid routine progress, intermediate
  pushes, hourly allocation retry updates
  and duplicate alerts for the same event.
  A PR comment is not a substitute for
  the maintainer notification.
- If push notifications aren't supported,
  use the available conversation channel
  and state the limitation. Do not promise
  notifications the platform cannot send.

## CI capacity

The maintainer prefers patient hourly
retries for macOS runner shortages rather
than manual intervention, including an
explicitly requested TestFlight upload.
WORKFLOW.md defines eligibility, ownership,
timing and stop conditions. Reviewers do
not rerun CI or uploads.
