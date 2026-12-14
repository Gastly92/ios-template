# CloudKit schema build

Opt in for a SwiftData app with
one app target, no embedded extensions,
and the template's XcodeGen layout.
This workflow only validates signing.
Ad hoc profiles can contain registered
device IDs. Never publish the IPA in
a public release or Actions artifact.
Delivery stays disabled until private
storage and short-lived, scoped access
to both manifest and IPA are verified
on a registered iPhone.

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
