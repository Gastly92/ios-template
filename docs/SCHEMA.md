# CloudKit schema build

Opt in for a SwiftData app with
one app target, no embedded extensions,
and the template's XcodeGen layout.
By default it only validates signing.
Ad hoc profiles can contain registered
device IDs. Never publish the IPA in
a public release or Actions artifact.
The optional private install below is
experimental until tested on an iPhone.

## Once per app

1. Use [Apple Developer](https://developer.apple.com/account/resources/identifiers/list)
   to register a separate app ID ending
   in `.schema`. Configure the original
   iCloud container, CloudKit and push.
   Register the test iPhone too.
2. Use the app's TestFlight signing
   secrets and entitlements file at
   `<Project>/<Project>.entitlements`.
   The project, scheme, source directory
   and product must share a name.
3. In the schema build, disable regular
   sync and call the helper at launch.
   Pass all current model types.

```swift
#if CLOUDKIT_SCHEMA
Task.detached(priority: .background) {
  try CloudKitSchema.upload(
    models: [Note.self, Folder.self]
  )
}
#endif
```

Set `container` in the workflow below to
the original app's iCloud container ID.
The workflow embeds that ID in the Swift
helper and requires an exact match in
the signed app's list of containers.

The workflow adds the Swift helper to
the source folder before XcodeGen and
defines `CLOUDKIT_SCHEMA` for the archive.
Keep the call inside that condition.
Show any error to the tester. Never use
the normal data store for the upload.

## Manual workflow

Put this in the app's
`.github/workflows/schema-build.yml`.
Pin the published template release that
contains the schema workflow.

```yaml
name: Schema build
on: workflow_dispatch
permissions:
  contents: read
concurrency:
  group: testflight
  cancel-in-progress: false
jobs:
  build:
    uses: Gastly92/ios-template/.github/workflows/app-schema.yml@v2.3.0
    with:
      bundle: org.example.notes.schema
      container: iCloud.org.example.notes
      title: Notes Schema
    secrets:
      APPLE_TEAM_ID: ${{ secrets.APPLE_TEAM_ID }}
      ASC_ISSUER_ID: ${{ secrets.ASC_ISSUER_ID }}
      ASC_KEY_ID: ${{ secrets.ASC_KEY_ID }}
      ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}
```

## Verify signing

Run **Schema build** on a trusted branch.
It checks the exported app's bundle,
container and Development entitlement,
then deletes the build on the runner.
It cannot install an app or change the
CloudKit schema.

## Private install test

Keep signing alone for normal runs.
For an owner test, pin an audited commit
of the shared workflow with `deliver`.
The v2.3.0 release above has no delivery.
Never use an unreviewed branch with
signing or storage credentials.

1. In [R2](https://dash.cloudflare.com/?to=/:account/r2/overview)
   create a dedicated Standard bucket.
   Keep public access off, including
   r2.dev and custom domains. Under
   Settings → Object Lifecycle Rules,
   delete all objects after one day.
   Deletion can lag. Anyone with bucket
   read access can download signed IPAs
   until deleted. Use a separate bucket
   per trust boundary.
2. Under R2 → Manage API Tokens, give
   Object Read & Write to this bucket
   only. Save the S3 ID and key as
   Actions secrets in the calling app
   under the two names below. Add repo
   variables `R2_ACCOUNT_ID` (32 hex
   digits) and `R2_BUCKET_NAME`.
3. Deploy the trusted [Worker](https://github.com/Gastly92/ios-template/tree/main/tools/worker).
   It needs no bucket access. Add a
   boolean input to the manual workflow
   and extend the existing job as shown.
   Retain the Apple inputs and secrets.

```yaml
on:
  workflow_dispatch:
    inputs:
      install:
        description: Prepare private install
        type: boolean
        default: false
jobs:
  build:
    uses: Gastly92/ios-template/.github/workflows/app-schema.yml@<reviewed-commit-SHA>
    # Retain the existing settings too.
    with:
      deliver: ${{ inputs.install }}
    secrets:
      R2_ACCESS_KEY_ID: ${{ secrets.R2_ACCESS_KEY_ID }}
      R2_SECRET_ACCESS_KEY: ${{ secrets.R2_SECRET_ACCESS_KEY }}
```

4. Run manually with install enabled.
   The runner uses the AWS CLI against
   R2. It checks unsigned and signed
   reads at the S3 endpoint only. Check
   public access separately in Settings.
   The public summary shows a filename
   prefix. It contains no install link.
5. In Safari, download the matching
   `install-…txt` from the private R2
   bucket to On My iPhone. Open the
   trusted Worker's `/schema` page.
   Select that file, confirm the bucket
   and tap **Install schema app**.
   Check the app name on the iOS prompt.
   The file gives its holder access.
   Keep it out of logs, chats and issues.
   Both GET links last 15 minutes from
   signing. Finish promptly or run again.
6. Delete the local text file. Remove
   the ticket and build folder in R2
   after use or let the lifecycle rule
   clean them up. A failed upload tries
   to remove its own objects. Verify
   cleanup after a cancellation.
7. Confirm installation on a registered
   phone and rejection of an expired
   file before rolling out. Follow the
   [iCloud guide](ICLOUD.md) to check
   Development. Deploying to Production
   is a separate owner decision.
