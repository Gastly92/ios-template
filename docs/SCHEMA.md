# CloudKit schema build

Opt in for a public SwiftData app with
one app target, no embedded extensions,
and the template's XcodeGen layout.
This workflow publishes a downloadable
ad hoc IPA. Use it only for an app you
can distribute publicly. The app's
regular release workflow is unchanged.

## Once per app

1. Use [Apple Developer](https://developer.apple.com/account/resources/identifiers/list)
   to register a separate app ID ending
   in `.schema`. Configure the original
   iCloud container, CloudKit and push.
   Register the test iPhone too.
2. Ask the tools maintainer to allow
   the app's Gastly92 repository, schema
   title and bundle ID in the shared
   [installer](https://github.com/Gastly92/ios-template/tree/main/tools/worker).
   Set the app repository's Actions
   variable `IOS_TOOLS_URL` to the HTTPS
   origin of that Worker.
3. Use the app's TestFlight signing
   secrets and entitlements file at
   `<Project>/<Project>.entitlements`.
   The project, scheme, source directory
   and product must share a name.
4. In the schema build, disable regular
   sync and call the helper at launch.
   Use your container and all current
   model types. For example,

```swift
#if CLOUDKIT_SCHEMA
Task.detached(priority: .background) {
  try CloudKitSchema.upload(
    container: "iCloud.org.example.notes",
    models: [Note.self, Folder.self]
  )
}
#endif
```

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
  contents: write
concurrency:
  group: testflight
  cancel-in-progress: false
jobs:
  build:
    uses: Gastly92/ios-template/.github/workflows/app-schema.yml@v2.3.0
    with:
      bundle: org.example.notes.schema
      title: Notes Schema
      tools-url: ${{ vars.IOS_TOOLS_URL }}
    secrets:
      APPLE_TEAM_ID: ${{ secrets.APPLE_TEAM_ID }}
      ASC_ISSUER_ID: ${{ secrets.ASC_ISSUER_ID }}
      ASC_KEY_ID: ${{ secrets.ASC_KEY_ID }}
      ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}
```

## Each schema change

Run **Schema build** on a trusted branch.
It checks the exported app's bundle,
container and Development entitlement,
then replaces the `schema-install`
prerelease with a run-specific IPA and
`schema.json`. Older `schema-build`
releases remain untouched.

Open the summary's install link in
Safari. Launch the schema app on the
registered iPhone signed in to iCloud.
Check Development record types and
fields in [CloudKit Console](https://icloud.developer.apple.com/).
Review and deploy the changes yourself.
A successful build only verifies the
IPA, not the upload or production schema.
Remove the schema app when finished.
