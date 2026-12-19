# Snapshot app

When CI records new snapshot images, it
pushes them to the PR branch. A push made
with CI's own token (`GITHUB_TOKEN`) starts
no CI run; since June 2026 GitHub instead
holds one behind "Approve and run". So CI
pushes with a token from a small GitHub App
installed on the repo: that push starts CI
like any other. Each run gets a one-hour
token from the app's key
(`actions/create-github-app-token`).

Without the app's secrets (or on Dependabot
PRs, which can't read them),
`save-snapshots.sh` pushes with CI's own
token and starts the run itself, and
GitHub's held run shows "Approve and run":
check the head SHA, actor, workflows and
diff. Never approve automatically. Only
the owner should approve a trusted run
if required. Recheck the latest CI Gate,
Snapshots and the merge box.

One app serves every repo: create it once,
then give each repo its own secrets.

**Gastly92** already has
`gastly92-snapshots`
installed for **All repositories**.
Future repos are covered too. Go straight
to the key and secrets below. Access
doesn't copy the secrets.

```
https://github.com/settings/apps/gastly92-snapshots
```

## Creating the app (once)
1. Open the app creation page.

   ```
   https://github.com/settings/apps/new
   ```
2. Name: your username and what it does,
   e.g. `gastly92-snapshots` (names are
   unique across GitHub). Homepage URL:
   your GitHub profile.
3. Webhook: untick **Active**.
4. Repository permissions → **Contents**:
   **Read and write**, and **Pull
   requests**: **Read and write** (to open
   the iOS update PRs,
   docs/IOS-UPDATES.md). Leave the rest.
5. Where can it be installed: **Only on
   this account**. Tap **Create GitHub
   App**.

## Installation access
For other accounts or troubleshooting,
open installations → app → **Configure**.

```
https://github.com/settings/installations
```
- **All repositories** covers this and
  future repos. No selection needed.
- **Only select repositories** and
  already listed? Leave it alone.
- Only if **Only select repositories**
  omits this repo, use **Select
  repositories** → the repo → **Save**.
- No installation on the account? From
  your apps
  → the app → **Install App**, install
  on that account with the intended
  repository access.

```
https://github.com/settings/apps
```

## Per-repo secrets
On iPhone, give each URL in its own
plain-text code block. Copy it into
Safari for .pem downloads and secret
entry. Never paste a key into chat.
1. Make the repo its own key: on the app's
   page select **Credentials** → **Key
   pairs** → **New key** (a `.pem` file
   downloads). In Files, rename it to end
   in `.txt`. Each repo gets its own key,
   so one can be deleted without touching
   the others. Any key can act as the
   app across its installations. Only
   store one in a trusted repo.
2. Add two secrets at
   **New repository secret**. Copy each
   value just before pasting it.

   ```
   https://github.com/OWNER/REPO/settings/secrets/actions/new
   ```

   Name:
   ```
   SNAPSHOT_APP_ID
   ```
   Value: the **App ID**, on the app's
   page under **General**.

   Name:
   ```
   SNAPSHOT_APP_KEY
   ```
   Value: all the text of the `.pem` file,
   including the `-----BEGIN` and
   `-----END` lines.
3. Delete the `.pem` file from Files.

## Verify on the setup PR
Open **Repository setup** → Summary.
Each secret has its own presence check.
A successful repository-scoped token
request proves authentication with both
write permissions. The installation ID
and app slug from that request confirm
access (Gastly92 also checks the slug).
No need to record an image to test this.
If the request fails, check the key and
App ID match, the installation above
and any pending permission changes.
Missing secrets leave access unverified.
A fallback push cannot prove access.

## Adding a permission later
On the app's page
(your apps above → the app →
**Permissions & events**),
change the permission and tap **Save
changes**. Then open
installations above, tap
**Configure** next to the app and accept
the new permissions: until then, the app's
tokens don't have them.

If a key is ever lost or leaked, make a
new one (**Credentials** → **Key pairs**
on the app's page), update that
repo's `SNAPSHOT_APP_KEY`, and delete the
old key.
