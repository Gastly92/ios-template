# Adding a language

How an app made from this template gets
another language, with what was learned
adding Korean to One Hundo
(gastly92/one-hundo PR #117) and Hold the
EXIF. The app starts in English alone.

A language is its words and nothing else:
no workflow, script, test or project
setting names one. Every check reads the
languages from the String Catalog
(`<App>/Localizable.xcstrings`), so the
first translated string turns them all
on for that language.

## What checks a translation

On every PR, in seconds, whatever the
number of languages:

- `String catalog` (`check-strings.py`)
  fails on a key missing any language
  the catalog has, one not marked
  `translated`, or one whose `%lld` and
  `%@` don't match the key's.
- With the `compiled-strings` setting,
  `compiled-strings.py` fails after the
  build on a string the compiler found
  that the catalog lacks (it would show
  in English), and when the built app
  has no folder for a language
  (`ko.lproj`).
- `LocalizationTests` fails on text that
  can't be translated at all.

When the words change, and by hand
before a release:

- `Build & Test`'s `Translated screens`
  step (`screens.sh`) draws every
  `ScreenID` in each language, in every
  look the snapshots have, and uploads
  them as the run's `screens` artifact, a
  folder per language. They are looked
  at, not compared or committed. It runs
  in a PR that changes the String
  Catalog, and in any run of the `iOS`
  workflow started by hand (Actions,
  `iOS`, Run workflow, on `main` or a
  branch); other runs skip it, so
  ordinary pushes pay nothing. About 6
  minutes a language on the Mac the
  tests already have.
- It needs nothing in the app:
  `run-tests.sh test screens` launches
  the app's own snapshot tests in the
  language with recording on, moves the
  images they write to `build/screens`
  and puts the English ones back. So
  every app has it from the release
  that brings it, whenever it was made.
- It fails a language the built app has
  no folder for (the app would show
  English under that name), and one
  whose tests saved no picture.
- An app with `parallel` on draws them
  in its `main` shard, within that
  job's time limit (untried: no app has
  both yet).

## Steps

1. Agree on the language with the
   maintainer, and on what stays in
   English (see "Outside the catalog").
2. Add the language to every key in
   `Localizable.xcstrings`, by hand (no
   Xcode here):

   ```json
   "Start Over": {
     "localizations": {
       "ko": {
         "stringUnit": {
           "state": "translated",
           "value": "처음부터 다시"
         }
       }
     }
   }
   ```

   A key with plural forms gets the
   forms that language has (Korean and
   Japanese: `other` alone). A
   translation may reorder placeholders
   with positions (`%2$@ … %1$lld`). A
   name that stays as it is (the app's)
   is marked `"shouldTranslate": false`
   and needs none.
3. Run the check before pushing:

   ```sh
   python3 .github/scripts/check-strings.py
   ```

4. Bump the version (a new language is a
   feature: minor), and say which
   languages the app has in its product
   doc and support page.
5. Look at every picture in the PR
   run's `screens` artifact for text cut
   off, overlapping or wrapped inside a
   word, English left on screen, and a
   translation that reads oddly where it
   stands (a button, a title, a number's
   place). Fix the wording in the
   catalog or the layout in the view;
   the push that changes the catalog
   draws them again. A layout fix alone
   doesn't: run `iOS` by hand on the
   branch to see it.
6. Translations by an agent are a best
   effort: say so in the PR, and send
   anything uncertain to a native
   speaker.

Before each later release, run `iOS` by
hand on `main` and repeat step 5; each
later string needs only step 2, which CI
insists on.

## Outside the catalog

What no check here reads, so decide each
by hand:

- **Info.plist text**: the name under the
  icon and permission prompts
  (`INFOPLIST_KEY_NS…UsageDescription`)
  are translated in an
  `InfoPlist.xcstrings`, not in
  `Localizable.xcstrings`. An app with a
  permission prompt needs one, or the
  prompt stays in English.
- **The App Store listing**, its
  screenshots (`AppStoreTests` draws
  them in English) and the pages in
  `site/`. An English listing with a
  translated app is fine; the store page
  lists the app's languages from the
  build itself.
- **Text the app doesn't write**: what
  the user typed, seed data, and system
  text (the share sheet, pickers), which
  iOS translates.
- **Names in files**: a file name or
  other value that leaves the app (an
  export's name) follows the code, not
  the catalog. If the app's text quotes
  it, keep the quote as the code writes
  it.
- **An extension** that compiles the
  app's sources carries the catalog too,
  but `compiled-strings.py` reads the
  app target alone: a string only the
  extension's own files use is checked
  by `check-strings.py` (unused,
  untranslated), not against the
  compiler's list.

## Lessons

- Dates and numbers follow the phone's
  region through the system formatters;
  don't build them from words. But a
  formatted date can grow: a Korean day
  of the month is "15일", which crowded
  One Hundo's calendar grid at large
  text, so the grid shows plain numbers.
- Korean now and then breaks a line
  inside a word at large text. SwiftUI
  has no setting for it; shorten the
  text where it hurts.
- A key is the English text, so changed
  English is a new key and CI asks for
  its translation. Only a key whose
  English is given apart from the key
  (plural forms) can change without the
  check noticing: update its other
  languages in the same edit.
- Tests stay in US English (the scheme's
  arguments, `App.start`), so committed
  snapshots never depend on a
  translation.
