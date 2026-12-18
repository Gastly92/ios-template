# Adding a Home Screen widget

How to add a WidgetKit widget to an app
made from this template, from an iPhone
only (no Mac). `Sample` has no widget, so
nothing here is in the template's code:
the shared CI supports one once the app
opts in. First built in Less Money
(gastly92/less-money, roadmap PR 3).

The app and its widget are two bundles,
signed separately, that share data only
through an App Group: the app writes a
small snapshot there, and the widget reads
it. Keep the snapshot narrow (only what
the widget shows) and never put tokens or
secrets in it.

## 1. Signing (owner, then a PR)
1. In the developer portal
   (https://developer.apple.com/account →
   Identifiers), register an App Group,
   `group.<bundle ID>`.
2. Open the app's ID, tick **App
   Groups**, and pick the group. Register
   the widget's ID, `<bundle ID>.widget`,
   with **App Groups** and the same group.
3. Add `<App>/<App>.entitlements` and
   `<App>Widget/<App>Widget.entitlements`,
   each with
   `com.apple.security.application-groups`
   listing the group, and point each
   target's `CODE_SIGN_ENTITLEMENTS` at
   its file in `project.yml`.
4. Name both in `testflight.yml`:
   `entitlements:` the app's file,
   `extensions:` the widget's (several
   extensions: space-separated). Each
   extension's file is named after its
   target, so the workflow finds
   `PlugIns/<App>Widget.appex`.
5. The shared workflow archives
   unsigned, so `bundles.sh` signs each
   extension ad hoc with its file, then
   the app (inside out), and checks each
   has its entitlements
   (`entitlements.sh`) and that every
   extension uses only App Groups the app
   has (`app-groups.py`). Export keeps
   them when it re-signs. Run the
   workflow with `upload` off first: it
   checks the exported `.ipa` the same
   way.

## 2. The target (`project.yml`)
- A target `<App>Widget` of type
  `app-extension`, with its own bundle ID
  (`<bundle ID>.widget`), the same
  `MARKETING_VERSION` (set for the whole
  project), `GENERATE_INFOPLIST_FILE` and
  an `<App>Widget/Info.plist` holding only
  `NSExtension` →
  `NSExtensionPointIdentifier`
  `com.apple.widgetkit-extension` (the
  generated keys merge in).
- The app depends on it (`dependencies:
  - target: <App>Widget`), which embeds it
  in `PlugIns/`, so the app's scheme
  builds it.
- Add it to the scheme's
  `coverageTargets`: the coverage gate
  fails on an extension it can't see.

## 3. Code, and the coverage policy
A widget runs in its own process, which
tests can't start. So:
- Put the logic and the widget's views in
  the app's folder (e.g.
  `<App>/Widget/`), and list those files
  in the widget target's `sources` too.
  The app's tests run them (unit tests,
  snapshots of the views), and the gate
  counts a file compiled into both where
  the app is gated, at 100%.
- Keep the widget's own folder to the
  `@main` `WidgetBundle` and the
  `TimelineProvider` calling the shared
  code: WidgetKit runs them, tests can't.
  List each such file in
  `.github/untested.txt` by its path from
  the repo's root (e.g.
  `SampleWidget/SampleWidget.swift`),
  with a reason.
  (`extension-coverage.py` fails on any
  other untested extension line, and on
  entries no longer needed).
- The widget's strings go in the app's
  String Catalog: list
  `<App>/Localizable.xcstrings` in the
  widget's sources too. Keep the target's
  code in a folder named after it:
  `check-strings.py` reads that folder's
  strings as well as the app's.
- No network client, store or token in
  the widget: it reads the snapshot.

## 4. On the phone
CI can't show a widget on a Home Screen.
After the first TestFlight build with it:
add the widget, change data in the app,
and check that the widget updates.
