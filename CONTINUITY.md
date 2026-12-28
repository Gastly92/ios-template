# Decisions and session handoffs

> Master copy: `Gastly92/agent-city`. Copy
> this file unchanged into each repo that
> uses it, after a reviewed change here.

These rules apply to every agent, not
only to pull request authors. The goal
is to make the next session useful even
if the old conversation is unavailable.

## Keep one record in the project

- Use the repo's existing status,
  roadmap, iteration or ideas docs.
  Keep one authoritative place for each
  item; link to it instead of making
  competing lists. If there is no
  suitable place, use docs/HANDOFF.md
  for that project's open decisions and
  next steps. This master file is policy,
  not the project's live task list.
- Record durable decisions, ideas and
  lessons as they come up, including
  what the maintainer liked, rejected
  or deferred, why it matters, and what
  is not yet agreed. Do not treat an
  idea as permission to implement it.
- Never put personal or sensitive
  information, credentials or private
  conversation content in public repos.
  Record only project-relevant facts.
  Keep a private item in an authorized
  private tracker if necessary.

## Decisions needing the maintainer

- Whenever a decision needs the
  maintainer, record it in the project's
  open decisions before asking. Use a
  stable heading or ID and an unchecked
  item, with the question, relevant
  options, recommendation with reason,
  what it blocks and a link to the PR
  or evidence if there is one. If needed
  open a docs PR or use an authorized
  tracker so the decision isn't lost.
- Make routine implementation choices
  within delegated scope yourself. But
  if you ask the maintainer to choose,
  this process applies regardless of
  the size of the decision.
- Begin any message that asks the
  maintainer to decide with a short,
  prominent section titled
  "Decision needed" (or "Decisions
  needed"). Number each question and
  use its recorded ID. Link each record.
  Give the options and recommendation
  with a brief reason, and say what
  depends on the answer. Put progress
  and technical detail after this block.
  Ask all relevant questions together
  when useful; no one-question limit.
  Follow PREFERENCES.md for notification.
- Treat a reply as a decision only when
  it clearly answers that specific
  question. A reply about another item,
  silence or an ambiguous reply is not
  approval. Ask again clearly before
  doing work that depends on an open
  decision. Continue independent work
  within the agreed scope, but do not
  implement an unconfirmed choice.
  Don't make the maintainer reread a
  long report to find the question.
- When the maintainer decides, record
  the answer and rationale (if given),
  mark it resolved, and update the next
  action. Keep unresolved items visible
  until decided, rejected or superseded.
  Don't repeatedly ask the same question
  just because a session changed.

## Keep the handoff current

- Capture material ideas and decisions
  during the work, not only at the end.
  Record what changed, what was actually
  verified (including device checks),
  limitations, known pitfalls and the
  next actionable step. Don't turn a
  session transcript into a project log.
- Before wrapping up, starting a new
  conversation or handing off ownership,
  proactively check for undocumented
  ideas, decisions, feedback, changes,
  tests, pitfalls, and outstanding work
  in the conversation and latest PRs.
  Reconcile these with the project docs.
  Do not wait for the maintainer to ask.
- Track each remaining action, decision,
  or needed docs follow-up with its
  status, owner or next step, and PR
  link when available. Make the record
  durable in a PR or other authorized
  tracker, not an unpushed working copy.
  Mark completed work as done; don't
  leave a resolved decision in the open
  list.
- Prefer documenting a change in its
  own PR. If that PR is already under
  review or signed off, avoid a trivial
  push that invalidates the review.
  Bundle remaining docs in a follow-up
  docs-only PR when appropriate. Keep
  it tracked until merged; don't leave
  the only record in a conversation.
- At handoff, give a short summary of
  outstanding items and their links,
  including any docs that are not yet
  merged. The next agent reads the
  current project docs and open PRs,
  then resumes the outstanding work.
  Do not claim a handoff is complete
  if an item remains unrecorded.
