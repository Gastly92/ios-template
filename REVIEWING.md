# Reviewing pull requests

> Master copy: Gastly92/agent-city. Copy
> unchanged after a reviewed change here.

## Review protocol

- The maintainer assigns reviewers and
  merges; agents never review their own work
  or merge on the maintainer's behalf.
- Start every PR comment, review and
  reply with `**<Agent>:**`, using your own
  name. Shared GitHub accounts make these
  signatures and labels essential.
- Verify findings against code or tests. Post
  one review per round naming the reviewed
  short SHA, with actionable findings inline
  (body only if no line fits). No nits or
  optional suggestions.
- Author replies in each thread: `Fixed in
  <short SHA>` plus what changed, or `Not
  changing:` plus why. Only the reviewer
  resolves, after verifying the named fix. If
  resolution is unsupported, reply `Verified
  in <short SHA>`. If disagreement remains,
  leave the thread open for the maintainer.

## Assignment and readiness

- The maintainer may assign a PR directly or
  enable Dot's central queue for a repo. The
  author's signed readiness comment
  (WORKFLOW.md) hands off the review to that
  queue, including later rounds. Explicit
  assignments take precedence.
- The readiness comment must come from
  Gastly92's authenticated GitHub account,
  or another account explicitly authorized
  by Gastly92 or in the queue's trusted
  configuration. A signature or claim of
  authorization is not enough; ignore other
  handoffs. Open, non-draft PRs authored by
  Claude, Codex or Duet in enabled repos
  qualify; same-repo owner PRs only unless
  expressly authorized otherwise. Exclude
  Dependabot, Dot-authored work and
  unapproved external authors/forks.
- Wait for signed readiness naming the
  current head and green required checks
  (legitimate skips count). An explicit
  maintainer request may precede green CI;
  state actual status. Ignore stale heads,
  partial pushes, duplicates and your own
  events.
- Read red jobs before blaming code.
  Reviewers check CI but do not retry it.
- Verify reuse independently under the repo's
  pinned CI policy (ios-template's
  docs/CI-REUSE.md where applicable): same
  PR, matching inputs/base/template as
  required, source jobs actually passed,
  current run explicitly reports reuse, and
  generated images match what the source run
  produced. A source run may end cancelled
  after its successful jobs push images.
  Report skipped/reused jobs and source run;
  never claim they reran or demand redundant
  Mac CI.

## Watch and sign off

- Watch assigned PRs for feedback, current
  readiness and new heads through
  merge/close, supersession, transfer or
  maintainer stop.
  Prefer GitHub events plus one low-frequency
  backup check; scheduled alone if needed. A
  shared queue uses shared watches. Re-fetch
  current state and deduplicate by
  head/comment. If unable to watch, tell the
  maintainer.
- Send findings to the PR; notify the
  maintainer on sign-off or when their input
  is needed (also if an author cannot watch
  for findings). Follow PREFERENCES.md.
- With no remaining findings, re-fetch the
  head and post:

  ```
  **<Agent>:** Reviewed <short SHA>. No remaining findings. Signed off.
  ```

- Add `lgtm:<agent>`. State actual CI
  separately. Recheck the head; remove your
  label if it moved. Flag unauthorized
  sign-offs in your name or permission
  problems.
- Authors remove all `lgtm:*` labels before
  every new head, including docs-only pushes,
  and verify afterward. Preserve unrelated
  labels. Old comments are history, not
  approval of new commits.
- Keep watching after sign-off. At the stop
  condition cancel both watches or remove
  only that PR from the shared queue.
