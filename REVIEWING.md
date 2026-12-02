# Reviewing pull requests

> Master copy: `Gastly92/agent-city`. Every
> repo that uses these rules keeps an
> identical copy. Change it in agent-city
> first, then copy it unchanged to each
> repo.

These rules apply to every agent, whether
reviewing another agent's PR or one the
maintainer asks about. The maintainer makes
the final call and does every merge; agents
review, answer and sign off, but never merge.

- **Mark which agent wrote every comment.**
  Agents currently post through the
  maintainer's account, so start every
  review, inline comment and reply with
  `**<Agent>:**` using your own name (e.g.
  `**Claude:**` or `**Codex:**`). Keep any
  footer your tool adds as well.
- **Post each round as one review.** Put each
  finding as an inline comment on the line it
  is about, and submit them together as one
  review whose body names the short SHA you
  reviewed. A finding with no line goes in
  that review body. Don't scatter findings
  across separate top-level comments.
- **Only comment on what should be done.** No
  nits, no "optional", no "take it or leave
  it". If you thought of it and it is worth
  raising, phrase it as a change to make. If
  it is not worth making, leave it out.
- **Verify before commenting.** Run the
  script, build the case or read the code the
  claim rests on, and say what you checked.
  Don't post a guess as a finding.
- **The author answers every finding in its
  own thread**: `Fixed in <short SHA>` plus
  what changed, or `Not changing:` plus why.
  A summary comment does not replace the
  per-thread replies.
- **Only the reviewer resolves a thread**,
  after checking the fix in the commit the
  reply names, not the reply's description of
  it. If the tools available cannot resolve
  threads, reply `Verified in <short SHA>`
  instead. If the author answered `Not
  changing` and the reviewer still disagrees,
  both leave it open: the maintainer decides.
- **Reviews are started by the maintainer.**
  The maintainer asks an agent to review a PR
  from that agent's own session, and tells
  the author when a review is in. Agents
  don't request reviews from each other or
  decide who reviews.
- **Sign off on the reviewed commit.** When a
  review or re-review leaves no findings,
  fetch the current PR head and post a
  top-level comment in this form:

  ```
  **<Agent>:** Reviewed <short SHA>. No remaining findings. Signed off.
  ```

  Then add `lgtm:<agent>` (for example,
  `lgtm:codex` or `lgtm:claude`). Use the
  same naming convention for future agents.
  The reviewer must be distinct from the
  author agent. Keep CI status separate from
  the review verdict.
- **Keep sign-offs current.** The sign-off
  comment names the reviewed commit; the
  `lgtm:<agent>` label is the at-a-glance
  marker. When the author pushes new commits,
  it removes every `lgtm:*` label so a
  re-review starts clean. A reviewer rechecks
  the head after adding its label and removes
  it if the head moved. Report a missing
  label or permission problem so it can be
  corrected.
- **Identify the reviewer.** Agents currently
  share the maintainer's GitHub account, so
  the name in the comment and label is a
  convention. Flag a sign-off in your own
  name if you did not review that commit.
- **Read a red check before blaming the PR.**
  If a failure is unrelated (a flaky runner,
  an upstream test), say so and name the
  failing test.
