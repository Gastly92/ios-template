# Starting a new app

Everything here works on an iPhone: GitHub
in Safari or the GitHub app, App Store
Connect in Safari, and Claude Code.

`QuestLog` stands for your app's name below:
one word, starting with a capital letter.
Its bundle ID is `com.gastly92.questlog`
(the name in lower case).

## 1. Make the repo from the template
1. In Safari, open
   https://github.com/gastly92/ios-template
2. Tap **Use this template** → **Create a
   new repository**. (If it's missing, the
   template's Settings → General →
   **Template repository** isn't ticked.)
3. Name it (e.g. `quest-log`), pick Public
   or Private, and tap **Create
   repository**.

## 2. Ask an agent
Start a Claude Code session on the new repo
and send: "Help me set this repo up using
the template." Claude sets up the app, walks
you through the GitHub settings (step 3)
one at a time, mostly before opening the
setup PR, then opens it; the steps are
here for reference.
After merge and Pages verification,
the agent must offer steps 4–8. You can
explicitly defer device testing.

## 3. GitHub settings
Setup fills in the repo links below.
When reading the template, substitute
the new owner and repo in those URLs.

### Before the first push
Run setup-app.sh for both paths. Its
first checkpoint reads GitHub via gh
and stops before renaming on failure.
Repeat it with the same app name and
import option after each fix. To run
just the checkpoint at any time:

```
python3 .github/bootstrap.py OWNER/REPO
```

Show the user every pending item and
link in chat. A known miss must be
fixed and checked again. For fields the
agent cannot read, use the Safari steps
below. Wait for the owner to verify each
one. Pass only the corresponding printed
`--confirm FIELD` options on the next
run. Record owner evidence separately
from API results. Never assume consent
or mark a skipped step complete.
The user's All repositories confirmation
covers `--confirm installation` for
Gastly92. No new selection needed.
Only secret names are read. If hidden,
ask whether each name appears in the
repo, never for its value. CI tests the
key and installation after the push.

### Preview and apply
Both phases default to read-only. From
a trusted checkout, show the owner the
repo, exact proposed changes and impact.
Only on explicit approval, repeat the
same command with the printed
`--approve DIGEST`. It binds the repo,
PR head if applicable and request list.
The command recomputes the plan, applies
it using existing gh access and rechecks.
A changed plan needs new approval. After
a partial failure inspect the links and
remaining changes before proceeding.

Before push this can enable both merge
switches and create Pages or switch its
source. Pages may publish content. After
CI it can add a default-branch ruleset.
It never edits existing rules. A conflict
or stronger review policy needs owner
review. Never weaken protection to get
green. With insufficient permissions,
use the direct links below.

GitHub doesn't copy a template's settings,
so each new repo needs these once. Do the
first three before the setup PR is pushed:
they don't need CI, and missing them shows
up on that PR (an "Approve and run" button,
a failed Pages publish when it merges). The
last needs the setup PR's CI to have run
once: its check only shows in the list
after that.

First, so snapshot images CI records start
CI by themselves (no "Approve and run"):
confirm installation access and set both
repository secrets
([SNAPSHOT-APP.md](SNAPSHOT-APP.md)).
Without it CI still works, but every
recording holds a run behind "Approve and
run" (it needs no approval).

For Gastly92, **All repositories** covers
new repos. Go straight to the key and
[repository secrets](https://github.com/OWNER/REPO/settings/secrets/actions/new).

Then have merged PRs' branches deleted and
allow auto-merge:
1. [Settings → General](https://github.com/OWNER/REPO/settings) → the **Pull
   Requests** section (Find on page:
   "delete head").
2. Tick **Automatically delete head
   branches** and **Allow auto-merge**
   (each saves at once). Auto-merge lets
   a PR merge by itself once CI passes.

Then turn on the support pages (the App
Store asks for a support and a privacy
policy link):
1. [Settings → Pages](https://github.com/OWNER/REPO/settings/pages) → Source:
   **GitHub Actions**.
2. Once the setup PR is merged, the pages
   are at `https://gastly92.github.io/quest-log/`
   and `.../privacy.html` (your repo's
   name in place of `quest-log`). If
   Pages was off when it merged, the
   publish failed: run it once by hand
   (**Actions** → **Pages** → **Run
   workflow**).

Last, once the setup PR's CI has run,
protect the main branch. Wait for both
**CI Gate** and **Snapshots** on the
latest setup PR commit. The separate
**Repository setup** run can be red
until this step. For existing repos,
inspect current rules first. Keep
stronger policies and discuss differences
with the maintainer before any changes.
Confirm the default branch is main.
1. [Settings → Rules → Rulesets](https://github.com/OWNER/REPO/settings/rules)
   → **New ruleset** → **New branch
   ruleset**.
2. Name: `main`. Enforcement status:
   **Active**.
3. Target branches: **Add target** →
   **Include default branch**.
4. Under Rules, keep **Restrict
   deletions** and **Block force pushes**
   ticked, and tick:
   - **Require a pull request before
     merging** (required approvals: 0).
   - **Require status checks to pass** →
     **Add checks** → type `Gate` and pick
     **CI Gate**. Then type `Snapshots`
     and pick **Snapshots**, or **Add
     manually: Snapshots** if it isn't
     suggested (not **Set Snapshots
     status**, the job that posts it). It
     holds the merge while snapshots are
     recorded. Set both checks' source to
     **GitHub Actions**, so only a
     workflow can pass them.
5. Tap **Create**.

Every change to `main` then goes through a
PR, and a PR merges only when CI passes.

### Verify before sign-off
Run this on the open PR (replace N).
The first run can preview protection
once both required checks pass. Apply
as above or use Safari. After changes,
rerun the workflow and this command.

```
python3 .github/bootstrap.py OWNER/REPO --pr N
```

Link the current head and setup run.
Check the newest run of each expected
workflow for that SHA, including the
latest attempt. A newer pending or
failed run supersedes an earlier pass.
A snapshot commit changes the head.
Check again on every new SHA. Require
the successful authentication step on
that head as well as the audit. If gh
lacks access, check the same evidence
in the Actions UI and report any gaps.


Open [Repository setup](https://github.com/OWNER/REPO/actions/workflows/repository-setup.yml)
(or the PR check before merge) → run →
Summary. Fix outstanding items. In
Safari use **Re-run all jobs** on this
workflow after settings or secrets
change. No new commit required.

- **MISSING or incorrect** means fix the
  linked setting. An absent secret in
  this trusted run means unavailable to
  the workflow. See SNAPSHOT-APP.md.
- **UNVERIFIED** means no proof. A 403,
  ambiguous 404, hidden field or missing
  gh login needs a maintainer check or
  a retry with working access. Never
  infer success from CI Gate or the
  snapshot fallback.
- Require a passing setup run for the
  current head. If GitHub hides settings,
  record each maintainer-confirmed value
  separately and keep the automated
  result marked unverified. Report any
  missing, skipped or unverified result
  as **setup incomplete**. Link the run,
  name each blocker and give its link.
  Never require this workflow in the
  ruleset. It runs only on changes to
  its own workflow or validator (PR and
  main), or manual dispatch after merge.
  Fork and Dependabot PRs skip the job.
  For a skipped path filter (large
  import), touch the workflow in a small
  follow-up PR or dispatch after merge.

### Permissions and migration
The workflow uses read-only contents,
metadata and Pages. It checks effective
main rules (including inherited rules),
zero approvals, deletion and force-push
blocks, and both exact contexts with
GitHub Actions ID 15368. Check default
branch targeting and bypass lists in the
ruleset UI too. Other branch protection
mechanisms are outside this check.
The App token test requests only the
existing permissions for this repo.
No admin token goes in Actions.

### After the maintainer merges
On a new setup-progress branch from
main, run this for the merged setup PR.
Use the original PR number throughout.

```
python3 .github/bootstrap.py OWNER/REPO --pr N --published
```

It checks the Pages workflow at the
merge SHA and compares both live pages
to the files at that commit. Link the
run and both URLs or report the blocker.
For a custom domain or newer deployment,
[open Pages runs](https://github.com/OWNER/REPO/actions/workflows/pages.yml)
and inspect the latest main deployment.
Have the maintainer open both pages,
verify their content against that run,
and explicitly confirm both public URLs
and its numeric run ID. Then run:

```
python3 .github/bootstrap.py OWNER/REPO --pr N --published --confirmed-pages RUN_ID SUPPORT_URL PRIVACY_URL
```

Use full HTTPS URLs with paths and no
query strings, credentials or fragments.
Keep the same options when recording
the TestFlight decision. This replaces
only the byte comparison. The command
checks the latest successful main run
is the named run at the merge commit
or a descendant. Missing or ambiguous
evidence stops verification. Never
confirm a page the owner did not check.

The setup PR must have introduced the
state file. Its original head must have
passed both checks and the setup audit
including App authentication. The state
records the PR, head and merge SHAs,
audit and Pages run IDs, deployment SHA
and any manually confirmed URLs. Review
this evidence in the progress PR. Then
give the TestFlight handoff below,
including on imports.

### TestFlight handoff
An iPhone-only developer needs an
installed build to test features. Before
suggesting feature work, ask in chat:

> Would you like me to guide you through
> TestFlight now, from registering the
> bundle ID and creating the App Store
> Connect app through API credentials,
> GitHub secrets, the first upload,
> internal testing and installation on
> your iPhone? You can defer explicitly.

Wait for the answer. If accepted, follow
steps 4–8 one at a time. Authorization
to guide is separate from permission to
register identifiers, set credentials
or upload. Never take those actions
without explicit authorization. The
owner enters secrets directly. An
upload alone does not prove the user
can test on the device.

Always include both final statuses:

- **Repository readiness** — report
  verified only after all GitHub checks
  and both pages pass. Include tag, SHA,
  setup and Pages runs and both URLs.
  Otherwise link the remaining blockers.
- **Device testing readiness** — pending
  with next step or blocker, explicitly
  deferred by the user (unavailable),
  or ready with the build number the
  user installed and launched. Record
  the decision in the handoff so the
  next agent can resume.

After successful publication the command
returns 2 for a pending handoff. It
returns 1 for unverified publication.
Repeat the publication command with
`--defer-testflight` only for explicit
deferral or `--installed-build N` only
after the user confirms that build
opens. These update the local state and
return 0. They cannot perform Apple
actions. Deferral leaves testing
unavailable.

### Saving progress
Both setup paths create
`.github/setup-state.json` with repository
and TestFlight pending. After the Pages
check, the agent checks settings and
the merged PR's original head again.
Only success records repository verified.
If access fails, leave it pending and
report the blocker. No credential values
belong in the state or the PR.

Run this at session start. The shared
session setup prints it automatically
when present. Other agents must read it
as directed by AGENTS.md.

```
python3 .github/setup_state.py status
```

Check main and any open progress PR.
Resume that progress before starting a
new branch. Record each step only after
the user or a successful run confirms it.
Each command writes locally. Use these
in order, replacing N with the actual
TestFlight build number.

```
python3 .github/setup_state.py bundle-id
python3 .github/setup_state.py connect-app
python3 .github/setup_state.py api-key
python3 .github/setup_state.py github-secrets
python3 .github/setup_state.py upload --build N
python3 .github/setup_state.py internal
```

Use the publication command with
`--installed-build N` after launch.
An upload retry can record a newer
successful build before installation.
It resets internal testing. Confirm the
new build is available to the group and
record internal again before installing.
The state ties group access to a build.
To resume after deferral, continue with
the next missing step. An explicit
deferral keeps any completed steps.

Save this file alone in a PR such as
`codex/setup-progress`. Push progress
before pausing so another session can
continue. Record the owner's explicit
decision in the PR. Give the PR link and
the two statuses in the final handoff.
The maintainer reviews and merges it.
CI checks consistency and separation.
Only the owner can attest to consent
and a working installation.

### Feature gate
New apps add a step to CI Gate for PRs
and manual runs, including the snapshot
fallback. The first PR must initialize
pending state. Thereafter CI reads the
policy and state from origin/main.
Feature work requires a verified repo
and either installation or explicit
deferral on main. A PR changing state
and code together fails. After the
decision merges, update the feature PR
or rerun its workflow.

While pending the gate allows:
- State-only updates from the app repo.
- Dependabot PRs with no state changes.
- Markdown, static site HTML, CSS and
  images, and setup repairs limited to
  bootstrap.py and repository.py under
  .github and the Pages, TestFlight and
  Repository setup workflows.
- In project.yml only replacements of
  existing simple signing values for
  DEVELOPMENT_TEAM, CODE_SIGN_STYLE or
  PRODUCT_BUNDLE_IDENTIFIER. Targets,
  sources and other changes stay blocked.

**Maintainer review is required** for
policy edits and setup evidence. The
PR controls its workflow, including
whether it calls the gate. The personal
repo setup does not enforce this review
in GitHub. No auto-merge for these PRs.
Before merging, the maintainer must
inspect the diff in Files changed and
confirm it in the PR. Check CI Gate,
conditions, pins, scripts, permissions
and exceptions against main. Verify
the state evidence and device decision.
An agent must flag policy changes and
get this confirmation before merge.
Existing checks still run.

### Access and adoption
Admin writes are needed for settings and
rules. Pages creation needs Pages and
admin access. Never add admin credentials
to Actions. Installation and key handling
stay with the maintainer.

Existing apps keep their current CI.
To opt in, copy .github/bootstrap.py,
.github/repository.py and
.github/setup_state.py. Then copy
the template's
.github/repository-setup.yml into
.github/workflows/ in one PR. Copy this
guide and the setup instructions from
AGENTS.md too. For progress enforcement
also run `python3 .github/setup_state.py
init` and port the CI Gate checkout
options and Setup progress step from
setup-app.sh into ios-build.yml. Include
the status hook from .github/setup-ci.sh.
Use a dedicated adoption PR and verify
its Pages run before recording progress.
Review local changes on
future upgrades. A pin bump alone does
not install or update this workflow.

Renaming the repo later: GitHub redirects
the old name, but the support pages move
to the new one, so update the issue links
in `site/` and the URLs in App Store
Connect. A Claude Code cloud session
started under the old name can only push
through the old name.

## 4. Register the bundle ID
1. Open
   https://developer.apple.com/account/resources/identifiers/list
2. Tap **+** → **App IDs** → Continue →
   **App** → Continue.
3. Description: `QuestLog`. Bundle ID:
   **Explicit**, `com.gastly92.questlog`.
   Check the spelling: it can never
   change once the app exists.
4. Tap Continue → **Register**.

## 5. Create the app in App Store Connect
1. Open https://appstoreconnect.apple.com/apps
   and tap **+** → **New App**.
2. Platform **iOS**; name it (if the name
   is taken, add a word; you can change it
   later); pick the bundle ID from step 4;
   SKU: `questlog`; **Full Access**.
3. Tap **Create**.

## 6. Create an API key
GitHub can't copy secrets between repos,
and Apple lets you download a key only
once, so each app gets its own key. (That
also means one app's key can be revoked
without touching the others.)
1. Open
   https://appstoreconnect.apple.com/access/integrations/api
   → **Team Keys** → **+**.
2. Name: the app's name. Access:
   **Admin**. Tap **Generate**.
3. Tap **Download** next to the new key
   (only once). In the **Files** app →
   Downloads, rename `AuthKey_….p8` to
   end in `.txt`.

Nothing to copy yet: each value is copied
in step 7, just before it's pasted. Keep
this page open.

## 7. Add the four GitHub secrets
Add each one at
`https://github.com/<owner>/<repo>/settings/secrets/actions/new`
(Settings → Secrets and variables →
Actions → New repository secret): copy the
name below, then the value from where it
says, and tap **Add secret**. Don't paste
them anywhere else, a chat included.

Name:
```
APPLE_TEAM_ID
```
Value: the **Team ID**, from
https://developer.apple.com/account →
**Membership details** (10 characters,
like `AB12CD34EF`).

Name:
```
ASC_ISSUER_ID
```
Value: the **Issuer ID**, above the list
on the API keys page (step 6; the same
for every key).

Name:
```
ASC_KEY_ID
```
Value: the new key's **Key ID**, in its
row on that page.

Name:
```
ASC_KEY_P8
```
Value: all the text of the key file
(step 6), including the `-----BEGIN` and
`-----END` lines.

Then delete the key file from Files.

## 8. Build and install
1. Ask Claude to ship to TestFlight (or in
   the GitHub app: repo → **Actions** →
   **TestFlight** → **Run workflow**).
   About 5 minutes for the run.
2. Wait for Apple to process the build
   (5–15 minutes). Apple may email when
   it's done, but not always: check the
   app's **TestFlight** tab in App Store
   Connect
   (https://appstoreconnect.apple.com/apps)
   instead. **Build Uploads** there
   shows whether processing finished.
   Then the build's own status says
   whether it can be tested:
   - **Ready to Submit**: internal
     testing can go ahead (it needs no
     review).
   - **Missing Compliance**: tap it and
     answer the export compliance
     question (the template declares no
     non-exempt encryption, so this
     shouldn't show).

   The Apps list shows the App Store
   version's status (e.g. "1.0 Prepare
   for Submission"), not the build's.
   TestFlight's **Internal Testing**
   options only appear once the app has
   a build.
3. On the app's **TestFlight** tab, tap
   **Create Group** (or **Internal
   Testing** → **+**), pick an internal
   group, name it `Me`, add yourself, and
   make sure the build is in the group.
4. The first time, Apple emails you a
   TestFlight invitation: open its link on
   the iPhone to accept it (the build may
   not show in the TestFlight app until
   you do). Then install it from the
   **TestFlight** app.

Later builds: just step 8.1; the group
gets each new build.

## Setting up a new repo (for any agent)
When a repo made with "Use this template"
still holds the sample (the session start
hook says so):
1. Name the app from the repo name in
   UpperCamelCase (`quest-log` →
   `QuestLog`) and say what you chose; ask
   only if the repo name doesn't make a
   good app name. Ask in one line what the
   app is for.
2. On a new branch, run
   `.github/scripts/setup-app.sh QuestLog`.
   Stop at the preflight in step 3
   above. Resolve it before continuing.
   The script then renames the app,
   removes what only the template needs,
   pins CI to the template's latest
   release (its shared workflows, and its
   scripts in `.ci`), and
   draws an icon from the name's first
   letter.
3. Fill in AGENTS.md's "This app" section
   and the support page (`site/`) with
   what the app is for. Offer to redraw
   the icon (`app-icon.sh`). Run
   `.github/scripts/swiftlint.sh` and
   commit.
4. Before pushing, walk the user through
   the first three parts of step 3 (the
   snapshot app, branch deletion and
   auto-merge, Pages) in the chat, one at
   a time, waiting for each to be done.
   Listing them in the PR description is
   not walking through them. Recheck
   preflight before the first push. If
   the owner defers, pause the push.
5. Push and open a PR. CI records the
   starting snapshots in a bot commit
   (with the snapshot app, its push
   starts CI; without it, the duplicate
   run held behind "Approve and run"
   needs no approval). Get CI Gate green.
6. Once CI has run, walk the user through
   the main-branch ruleset. Repeat the
   verification in step 3 and report
   its result before the user merges.
   Verify both pages after merge as
   described in step 3.
7. Give the TestFlight handoff in step 3
   after merge and Pages verification.
   Ask whether to set up TestFlight now.
   If so, walk the user through steps 4–8
   above one at a time, waiting for each
   to be done; never ask for the secrets'
   values. As in the guide: give each
   page's direct link, ask the user to
   copy a value only in the step that
   pastes it, and put every name or value
   they copy in its own code block (a
   table cell can't be copied on its
   own). Only with explicit upload
   approval, trigger TestFlight. Check
   the log for "Upload
   succeeded", and walk the user through
   the group and the invitation (step 8)
   once Apple has processed the build.
   Confirm installation and launch.
   Report both readiness statuses.

## Into an existing repo (for any agent)
When the app's repo already exists (notes,
an earlier idea) instead of coming from
"Use this template":
1. On a new branch, copy the template's
   files in with `git archive` from a
   clone of `gastly92/ios-template`, and
   commit them unchanged, so the next
   commit's renaming reads on its own.
2. With that import still at HEAD, run:

   ```
   .github/scripts/setup-app.sh QuestLog --import
   ```

   Use the same checkpoints as a copy.
   The rename restores earlier Markdown
   from the import's parent. It appends
   prior instructions and README text,
   and keeps colliding setup guides in
   docs/prior. Check the diff for other
   conflicts before pushing. Report the
   tag and SHA printed by the script.
3. Every tracked `*.md` file must fit the
   45-character lines (CI's `Line
   length`), the repo's own notes
   included. Rewrap them first, words
   unchanged, ideally in a PR of their
   own before the setup PR.
4. Follow steps 3–7 of "Setting up a new
   repo" above, including pre-push
   settings and post-CI verification.
   Preserve existing instructions and
   docs when resolving import conflicts.
   Keep the setup section of AGENTS.md.

## Replacing the sample (for any agent)
The app's first real PR usually swaps the
sample (items, reminders, settings) for
the app's own first screen. Keep the
pipeline (`ScreenID`, `ScreenHost`,
`AppLaunch`, the snapshot, App Store and
localization tests) and remove the rest
cleanly, since CI fails on leftovers:
- **Unused code** (Periphery): delete the
  sample's models, stores, notifier, seed
  data and screens, their tests, and test
  helpers only they used (`menuItem`, some
  `App` helpers). A test helper that stops
  throwing needs its callers' `try`s
  removed (warnings are errors).
- **Snapshots**: delete the sample's
  images but keep `__Snapshots__/iOS.txt`;
  CI records the new ones.
- **String catalog**: delete keys only the
  sample used.
- **`.github/unpictured.txt`**: remove
  entries for deleted views.
- **Privacy**: without `@AppStorage`, drop
  the `UserDefaults` reason from the
  manifest, `PrivacyInfoTests` and
  `site/privacy.html`.
- **AGENTS.md and `site/`**: drop what
  described the sample, and say where to
  get each piece back from the template
  (SwiftData, notifications, settings,
  long-press) when the app needs it.
- **Version**: the first TestFlight build
  is 0.0.1.
