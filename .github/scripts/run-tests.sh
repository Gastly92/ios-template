#!/usr/bin/env bash
# CI's test commands:
#   run-tests.sh boot
#     starts the simulator before tests;
#   run-tests.sh build
#     builds the app and tests once;
#   run-tests.sh test <shard>
#     runs one shard of the tests on that
#     build (main, localization, and
#     ui when UI_TESTS names classes; on
#     one Mac, unit and rest in main's
#     place and no ui), or draws every
#     screen in
#     each translation (screens: see
#     screens.sh).
# Run from the app's root: the app is the
# `name:` in project.yml (its scheme and
# source folder), with <name>Tests and
# <name>UITests beside it.
# Shards share a simulator in sequence or
# run on separate Macs (the 3-core
# runner can't run two: when tried, the
# second timed out). A failed test prints its
# step-by-step record (taps, waits, what it
# found).
set -euo pipefail

mode="${1:?boot, build or test}"
app=$(sed -n 's/^name: *//p' project.yml)

# Always this iPhone, on the iOS the
# snapshots were drawn on (saved in
# __Snapshots__/iOS.txt), so every run
# draws on the same iOS: GitHub rolls new
# runner images out over days, and "the
# newest iOS" would differ between runs.
# Recording every image (RECORD_ALL) uses
# the newest iOS, which the snapshot tests
# then save. A newer iOS than the saved one
# only adds a warning (and, on main, opens
# a PR to move to it: ios-update.sh);
# without the saved one, the newest is used
# and the snapshot tests fail, saying to
# record again. Recording for an iOS newer
# than the runner has (that PR, on a runner
# the new image hasn't reached) fails
# rather than record on an older iOS.
model="iPhone 17"
saved="${app}Tests/__Snapshots__/iOS.txt"
# The snapshot files there are now, to
# tell which ones a session drew.
images() {
  { find "${app}Tests/__Snapshots__" \
    -type f 2> /dev/null || true; } \
    | LC_ALL=C sort
}
before=$(mktemp)
images > "$before"
pick() {
  local runtimes devices id version udid
  local list want newest chosen
  runtimes=$(
    xcrun simctl list runtimes available -j
  )
  devices=$(
    xcrun simctl list devices available -j
  )
  # "<version> <udid>" for each iOS with
  # the model, oldest first.
  list=$(
    jq -r '.runtimes[]
      | select(.identifier
        | contains("SimRuntime.iOS-"))
      | "\(.identifier) \(.version)"' \
      <<<"$runtimes" \
    | while read -r id version; do
      udid=$(RID=$id MODEL=$model jq -r \
        'first(.devices[env.RID][]?
          | select(.name == env.MODEL)
          | .udid) // empty' \
        <<<"$devices")
      if [ -n "$udid" ]; then
        echo "$version $udid"
      fi
    done | sort -V
  )
  if [ -z "$list" ]; then
    echo "::error::No $model simulator"
    exit 1
  fi
  newest=$(tail -n 1 <<<"$list")
  want=$(cat "$saved" 2>/dev/null || true)
  chosen=$newest
  if [ "${RECORD_ALL:-false}" = true ] \
    && [ -n "$want" ] \
    && [ "$want" != "${newest% *}" ] \
    && [ "$(printf '%s\n' "$want" \
      "${newest% *}" | sort -V \
      | tail -n 1)" = "$want" ]; then
    echo "::error::iOS $want isn't on" \
      "this runner yet (newest: iOS" \
      "${newest% *}); GitHub is still" \
      "rolling out the image that has it." \
      "Re-run the failed jobs later."
    exit 1
  fi
  if [ "${RECORD_ALL:-false}" != true ] \
    && [ -n "$want" ]; then
    # As text: as numbers, 26.10 == 26.1.
    chosen=$(awk -v want="$want" \
      '($1 "") == (want "")' <<<"$list")
    if [ -z "$chosen" ]; then
      chosen=$newest
      note "iOS $want, the snapshots' iOS," \
        "isn't on this runner; using iOS" \
        "${newest% *}. Snapshot tests will" \
        "fail: add the record-snapshots" \
        "label to record them again."
    elif [ "$chosen" != "$newest" ]; then
      note "iOS ${newest% *} is available;" \
        "the snapshots use iOS $want. To" \
        "move to it, add the" \
        "record-snapshots label."
      # For the build job's output (the
      # main branch opens a PR for it).
      if [ "$mode" = build ] \
        && [ -n "${GITHUB_OUTPUT:-}" ]; then
        echo "newer=${newest% *}" \
          >> "$GITHUB_OUTPUT"
      fi
    fi
  fi
  device=${chosen#* }
  echo "Using $model on iOS ${chosen% *}" \
    "($device)"
}

# A warning on the PR, once a run (from the
# build step).
note() {
  if [ "$mode" = build ]; then
    echo "::warning::$*"
  else
    echo "$*"
  fi
}
pick

if [ "$mode" = boot ]; then
  # Returns while the simulator boots;
  # xcodebuild waits for it later.
  xcrun simctl boot "$device"
  exit 0
fi

mkdir -p build
common=(
  -project "$app.xcodeproj"
  -scheme "$app"
  -destination "id=$device"
  -derivedDataPath build/test
  -enableCodeCoverage YES
  CODE_SIGNING_ALLOWED=NO
)
summary="${GITHUB_STEP_SUMMARY:-/dev/stdout}"
status=0
start=$SECONDS

if [ "$mode" = build ]; then
  xcodebuild build-for-testing \
    "${common[@]}" \
    > build/build.log 2>&1 || status=$?
  if [ "$status" -ne 0 ]; then
    grep -E 'error:' build/build.log \
      || tail -n 60 build/build.log
    exit "$status"
  fi
  echo "Build for testing:" \
    "$((SECONDS - start)) s" >> "$summary"
  exit 0
fi

# Which tests each shard runs: the slow
# localization check (every screen) on its
# own; ui the UI test classes UI_TESTS
# names (space-separated: an app's
# heaviest, so the two take about as
# long), if any; and main the rest. One
# Mac runs main as two sessions: unit (the
# unit test target: unit, snapshot and
# App Store tests, under a minute) first,
# then rest (main's UI tests, and ui's:
# the workflow sets no UI_TESTS there, as
# a session of their own cost a runner
# start and a cold launch). When unit
# fails, the UI sessions (rest and
# localization: most of the run) are
# skipped, as the run has failed already:
# only a unit session that passed writes
# the step output `ui`, which the
# workflow's UI steps need. It also
# writes `rest`: false only when the UI
# tests' sources show rest has no test
# (every class in them is
# LocalizationTests or in UI_TESTS, and
# nothing was unread: rest-tests.py), as a
# session with none still starts the UI
# test runner; the workflow then skips
# rest and merges the others' results.
shards="main, unit, rest, ui,"
shards+=" localization, screens"
shard="${2:?$shards}"
ui="${app}UITests"
check="$ui/LocalizationTests"
read -ra heavy <<< "${UI_TESTS:-}"
case "$shard" in
  localization) only=(
    "-only-testing:$check"
  ) ;;
  ui)
    if [ "${#heavy[@]}" -eq 0 ]; then
      echo "::error::No UI_TESTS for ui"
      exit 1
    fi
    only=()
    for name in "${heavy[@]}"; do
      only+=("-only-testing:$ui/$name")
    done ;;
  # SKIP_TESTS: classes to leave out, for
  # released-app.sh alone.
  unit)
    only=("-only-testing:${app}Tests")
    for name in ${SKIP_TESTS:-}; do
      only+=(
        "-skip-testing:${app}Tests/$name"
      )
    done ;;
  # A recording (RECORD_ALL) only draws
  # the images: no UI tests.
  main | rest)
    only=()
    if [ "$shard" = main ]; then
      only=("-only-testing:${app}Tests")
    fi
    if [ "$shard" = rest ] \
      || [ "${RECORD_ALL:-false}" != true ]
    then
      only+=(
        "-only-testing:$ui"
        "-skip-testing:$check"
      )
      # (macOS's bash 3 calls an empty
      # array unbound.)
      for name in \
        ${heavy[@]+"${heavy[@]}"}; do
        only+=("-skip-testing:$ui/$name")
      done
    fi ;;
  screens) only=() ;;
  *)
    echo "::error::Unknown shard $shard"
    exit 1 ;;
esac

# Snapshot tests record any missing images
# (all of them in the run that adding the
# `record-snapshots` label started:
# RECORD_ALL), and save the images of a
# failed comparison.
record=missing
if [ "${RECORD_ALL:-false}" = true ]; then
  record=all
fi
echo "Snapshot record mode: $record"
export \
  TEST_RUNNER_SNAPSHOT_TESTING_RECORD="$record"
diffs="$PWD/build/snapshot-diffs"
export \
  TEST_RUNNER_SNAPSHOT_ARTIFACTS="$diffs"

# The build's own test plan (.xctestrun), so
# a shard needs no Xcode project.
plan=$(find build/test/Build/Products \
  -name '*.xctestrun' | head -1)
# The built app's bundle ID, if found.
bundle() {
  local plist
  plist=$(find build/test/Build/Products \
    -path "*/$app.app/Info.plist" | head -1)
  [ -n "$plist" ] || return 1
  plutil -extract CFBundleIdentifier \
    raw "$plist"
}
# What the simulator and the Mac held just
# before a try, to find why a launch now
# and then stalls (docs/CI-IMPROVEMENTS.md,
# item 7): the leading suspect is the app
# still running from the session before.
# One line in the log every time, so a
# stall has tries that didn't to compare
# with; the whole of it in
# build/before.txt, which keep() saves
# with a stalled try. The Mac's busiest
# processes also go in the log every
# time, folded: a stall's were only ever
# seen beside no others (in the first one
# read, Spotlight's indexers were busy;
# nothing said whether they always are).
# By name, as the paths are long. It only
# reads, takes 20 s at most and never
# fails a run.
# "yes" and "no" are only said when both
# the app's ID and the whole list were
# read; anything less is "unknown". The
# app runs when its own label has a
# process ID, as a real run showed it
# ("12088 0 UIKitApplication:<id>[beec]
# [rb-legacy]"): not a label with no
# process ("-"), nor another app's whose
# ID only starts the same.
seen() {
  local id running=unknown found="" load
  local busy
  id=$(bundle) || id=""
  if found=$(perl -e \
    'alarm 20; exec @ARGV' \
    xcrun simctl spawn "$device" \
    launchctl list 2> /dev/null) \
    && [ -n "$id" ]; then
    running=no
    if awk -v "app=UIKitApplication:${id}[" '
      $1 ~ /^[0-9]+$/ && $1 > 0 &&
        index($3, app) == 1 { hit = 1 }
      END { exit !hit }' <<< "$found"; then
      running=yes
    fi
  fi
  load=$(uptime | sed 's/.*averages*: *//')
  echo "Before the $shard session: app" \
    "running: $running; load: $load"
  busy=$(ps -Ao pcpu,etime,comm -r \
    2> /dev/null | head -n 21) || true
  {
    date -u
    echo "App $id running: $running"
    echo "Load: $load"
    echo "The simulator's services:"
    echo "$found"
    echo "The Mac's busiest processes:"
    echo "$busy"
  } > build/before.txt 2>&1 || true
  echo "::group::The Mac's busiest" \
    "processes before the $shard session"
  awk 'NR == 1 { print; next }
    {
      name = $0
      sub(/^ *[^ ]+ +[^ ]+ +/, "", name)
      sub(/.*\//, "", name)
      printf "%5s %10s %s\n", $1, $2, name
    }' <<< "$busy" || true
  echo "::endgroup::"
}
# xcodebuild, with its process ID in a file
# while it runs: when the step's time limit
# ends this script, xcodebuild goes on, and
# cut-short.sh must end that one.
xcode() {
  local result=0
  # shellcheck disable=SC2016
  sh -c 'echo $$ > build/xcodebuild.pid
    exec xcodebuild "$@"' sh "$@" \
    || result=$?
  rm -f build/xcodebuild.pid
  return "$result"
}
# For cut-short.sh: the session, this
# script's process ID, and which log and
# results ($1: build/$1.log and .xcresult)
# are being written. An older log of that
# name goes, or a session cut before its
# tests began would be told with it.
mark() {
  rm -rf "build/$1.log" "build/$1.xcresult"
  printf '%s\n' "$shard" "$$" "$1" \
    > build/running
}
run() {
  mark test
  rm -f build/before.txt
  seen || true
  status=0
  xcode test-without-building \
    -xctestrun "$plan" \
    -destination "id=$device" \
    -enableCodeCoverage YES \
    "${only[@]}" \
    -resultBundlePath build/test.xcresult \
    > build/test.log 2>&1 || status=$?
}

# Signs of a stalled runner (see the
# retries below).
stuck='failed to initialize for UI testing'
# The runner crashed starting up, in
# XCTest's own stall handler.
crashed='never finished bootstrapping'
gone='Unable to find a device matching'
started="Test Case '-["

# Each test's result and errors, and any
# long-press or field tap an app's UI tests
# retried after a stall (e.g. a `menuItem`
# or `focus` helper), or App Store poster
# drawn again (an app whose
# `AppStoreShots` still draws with SwiftUI,
# not the `Posters` package), or screen
# jump that waited for its button or gave
# way to a launch (`ScreenJumping`).
shown='Test Case .*(passed|failed)'
shown+='|error:|\*\* TEST'
shown+='|Long-press read as a tap'
shown+='|Tap on a field lost'
shown+='|Poster came out black'
shown+='|App launch reported late'
shown+='|^Jump to .* (waited|failed)'

# Each failed test's log, folded.
failures() {
  awk '
    /Test Case .* started/ { buf = "" }
    { buf = buf "\n" $0 }
    /Test Case .* failed/ {
      print "::group::" $0
      print buf
      print "::endgroup::"
    }' "$1"
  tail -n 60 "$1"
}

status=0

# The screens "shard" (screens.sh, in
# Build & Test) draws every screen in each
# language the String Catalog has besides
# English, to look at: the app's snapshot
# tests, launched in that language and
# recording every image, so an app needs
# no code for it. The images they write
# over the English ones are moved to
# build/screens/<lang>, which the
# workflow uploads, and the English ones
# are put back: nothing is compared or
# committed. An app whose snapshot tests
# save the pictures themselves, where
# SCREEN_PREVIEWS says (one-hundo's, from
# before this), is left to. The test
# plan's language and region are swapped
# in place: a renamed copy found no
# simulator (Xcode reads the plan's file
# name).
draw() {
  local result="build/$lang.xcresult"
  rm -rf "$result"
  drawn=0
  xcodebuild test-without-building \
    -xctestrun "$plan" \
    -destination "id=$device" \
    "-only-testing:$snaps" \
    -resultBundlePath "$result" \
    > "build/$lang.log" 2>&1 || drawn=$?
}
langs() {
  python3 - "$app/Localizable.xcstrings" \
    <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
langs = {l for e in c["strings"].values()
  for l in e.get("localizations", {})}
print(*sorted(langs - {c["sourceLanguage"]}))
PY
}
# The English images, set aside while a
# language is drawn over them and put
# back after, however the script ends.
shots="${app}Tests/__Snapshots__"
aside=build/english-snapshots
set_aside() {
  rm -rf "$aside"
  if [ -d "$shots" ]; then
    cp -Rp "$shots" "$aside"
  fi
  touch build/drawing
}
put_back() {
  [ -e build/drawing ] || return 0
  rm -rf "$shots"
  if [ -d "$aside" ]; then
    mv "$aside" "$shots"
  fi
  rm -f build/drawing
}
# Whether a session that records ran to
# the end with no failure but the
# recording's own (why: below, where the
# tests' status is read). $2 is the
# notice that counts.
recorded() {
  local arg suite
  if grep -qE "$runner" "$1"; then
    echo "::error::A test runner failed;" \
      "the recording isn't complete."
    return 1
  fi
  for arg in "${only[@]}"; do
    suite=${arg#-only-testing:}
    [ "$suite" != "$arg" ] || continue
    suite="Test Suite '${suite%%/*}.xctest'"
    if ! grep -qF "$suite passed" "$1" \
      && ! grep -qF "$suite failed" "$1"
    then
      echo "::error::$suite didn't" \
        "finish; the recording isn't" \
        "complete."
      return 1
    fi
  done
  awk -v notice="$2" '
    /: error: -\[/ {
      errors++
      if (index($0, notice) == 0) other++
      else if (match($0, /-\[[^]]*\]/))
        rec[substr($0, RSTART, RLENGTH)] = 1
    }
    /Test Case .* failed/ {
      if (match($0, /-\[[^]]*\]/))
        failed[substr($0, RSTART,
          RLENGTH)] = 1
    }
    END {
      if (errors == 0 || other) exit 1
      for (t in failed)
        if (!(t in rec)) exit 1
    }' "$1"
}
# A test runner that never ran its tests.
# (Xcode's own lines only: an app's text
# can say "encountered an error" too.)
runner='[(][0-9]+[)] encountered an error'
runner+="|$stuck"
runner+='|Early unexpected exit'
runner+='|Test runner never began executing'
if [ "$shard" = screens ]; then
  snaps="${app}Tests/SnapshotTests"
  only=("-only-testing:$snaps")
  # Its own line, so a catalog it can't
  # read stops the script (set -e) rather
  # than draw nothing and pass.
  list=$(langs)
  if [ -z "$list" ]; then
    echo "::error::No language but" \
      "English in the String Catalog."
    exit 1
  fi
  export \
    TEST_RUNNER_SNAPSHOT_TESTING_RECORD=all
  cp "$plan" build/english.xctestrun
  trap put_back EXIT
  for lang in $list; do
    # Emptied, so only this run's
    # pictures count below.
    out="$PWD/build/screens/$lang"
    rm -rf "$out"
    # Launched in a language it lacks, the
    # app shows English: those would be
    # English pictures under this name.
    built=$(find build/test/Build/Products \
      -type d \
      -path "*/$app.app/$lang.lproj" \
      | head -1)
    if [ -z "$built" ]; then
      echo "::error::The built app has no" \
        "$lang.lproj: it would show" \
        "English, so no $lang screens" \
        "were drawn."
      echo "No screens in $lang" \
        >> "$summary"
      status=1
      continue
    fi
    export TEST_RUNNER_SCREEN_PREVIEWS="$out"
    cp build/english.xctestrun "$plan"
    sed -i '' -e "s/(en)/($lang)/" \
      -e "s/en_US/$lang/" "$plan"
    if ! grep -qF "($lang)" "$plan"; then
      echo "::error::No language" \
        "arguments to swap in $plan"
      exit 1
    fi
    start=$SECONDS
    set_aside
    draw
    # As for the tests below: only if the
    # simulator dropped out before any
    # test ran.
    log="build/$lang.log"
    if [ "$drawn" -ne 0 ] \
      && grep -qF "$gone" "$log" \
      && ! grep -qF "$started" "$log"; then
      echo "::warning::The simulator was" \
        "gone; booting one and drawing" \
        "the $lang screens once more."
      echo "Simulator rebooted ($lang)" \
        >> "$summary"
      pick
      xcrun simctl boot "$device" || true
      draw
    fi
    # The images drawn over the English
    # ones, unless the tests saved their
    # own.
    if [ -z "$(find "$out" -name '*.png' \
      2> /dev/null)" ] && [ -d "$shots" ]
    then
      mkdir -p "$out"
      find "$shots" -name '*.png' \
        -newer build/drawing \
        -exec mv {} "$out/" \;
    fi
    put_back
    grep -E "($shown)" "$log" || true
    echo "Screens in $lang:" \
      "$((SECONDS - start)) s" >> "$summary"
    # Recording fails each snapshot test
    # by design: passed only as a
    # recording is (`recorded`).
    if [ "$drawn" -eq 65 ] \
      && grep -qF \
        '** TEST EXECUTE FAILED **' "$log" \
      && recorded "$log" \
        'Record mode is on'; then
      drawn=0
    fi
    if [ "$drawn" -ne 0 ]; then
      failures "$log"
      status=$drawn
    # Tests that passed without a picture
    # drew nothing in this language:
    # another language's pictures would
    # still fill the artifact.
    elif [ -z "$(find "$out" \
      -name '*.png' 2> /dev/null)" ]; then
      echo "::error::No $lang screens were" \
        "drawn: the snapshot tests passed" \
        "but saved no picture" \
        "(docs/LANGUAGES.md)."
      echo "No screens in $lang" \
        >> "$summary"
      status=1
    fi
  done
  cp build/english.xctestrun "$plan"
  exit "$status"
fi

# On CI's simulators the UI test runner
# sometimes fails to start ("Timed out while
# loading Accessibility", or it crashes
# while bootstrapping), or the simulator
# drops out of the device list ("Unable to
# find a device"), before those tests run.
# Or the shard's first app launch never
# happens: XCTest waits about 150 s, then
# reports no process ID or an Xcode
# launch timeout, while later launches
# in the same run work. Or
# closing the previous test's app before a
# launch hangs for a minute ("Failed to
# terminate", often pid 0). launch-stall.py
# says when stalls were the shard's only
# failures (a launch failure only
# before any UI test passed). Only then,
# run the shard once more (on a freshly
# picked, booted simulator if it dropped
# out). Any other failure stands.
# When the shard's other UI tests all ran
# and passed, only the stalled ones run
# again: a whole second session took as
# long as the first, and in an app with
# many UI tests hit the step's time limit
# (novarena, docs/CI-IMPROVEMENTS.md).
log=build/test.log
# The logs of the tries that count.
tries=("$log")
# The failed try's log and results, for
# the `stalls` artifact: the second run
# overwrites both, so what the stall
# looked like was lost
# (docs/CI-IMPROVEMENTS.md, item 7).
keep() {
  local kept="build/stalls/$shard"
  mkdir -p build/stalls
  rm -rf "$kept.xcresult"
  cp "$log" "$kept.log"
  if [ -f build/before.txt ]; then
    cp build/before.txt "$kept.before.txt"
  fi
  if [ -d build/test.xcresult ]; then
    mv build/test.xcresult "$kept.xcresult"
  fi
}
# A stalled launch can leave the app
# running with no test attached, and the
# next try's launch then fails on it
# ("Failed to get background assertion for
# target app with pid", a pid from the
# first try: ios-template run 51152331497).
# So end the app before running again; at
# most 30 s, and no matter if it isn't
# running.
quit() {
  local id
  id=$(bundle) || return 0
  perl -e 'alarm 30; exec @ARGV' \
    xcrun simctl terminate "$device" "$id" \
    || true
}
# A session before this one that hit its
# step's time limit is told now, and its
# run-tests.sh, xcodebuild and app ended,
# as they would share the simulator with
# this one.
if [ -f build/running ]; then
  "$(dirname "$0")/cut-short.sh"
  quit
fi
run
# Runs the tests named again and, if they
# pass, joins their results to the first
# try's, as coverage needs both. Fails
# only when that can't be done or a test
# didn't run (a name xcodebuild doesn't
# know runs nothing and passes): the whole
# shard then runs. A test that fails again
# leaves the shard failed.
stalled_only() {
  local all=("${only[@]}") name
  local first="build/stalls/$shard"
  local second=build/second.xcresult
  only=()
  for name in "$@"; do
    only+=("-only-testing:$name")
  done
  run
  only=("${all[@]}")
  tries=("$first.log" "$log")
  [ "$status" -eq 0 ] || return 0
  for name in "$@"; do
    # Target/Class/test, as the log has it.
    name="${name/\//.}"
    name="-[${name/\// }]"
    if ! grep -qF \
      "Test Case '$name' passed" "$log"
    then
      echo "$name didn't run again."
      return 1
    fi
  done
  rm -rf "$second"
  mv build/test.xcresult "$second" \
    && xcrun xcresulttool merge \
      "$first.xcresult" "$second" \
      --output-path build/test.xcresult
}
if [ "$status" -ne 0 ]; then
  if grep -qF -e "$stuck" -e "$crashed" \
    "$log" \
    && ! grep -qF "$started$ui." "$log"; then
    echo "::warning::The UI test runner" \
      "didn't start; running the $shard" \
      "tests once more."
    echo "UI test runner restarted" \
      "($shard)" >> "$summary"
    keep
    quit
    run
  elif names=$(
    "$(dirname "$0")/launch-stall.py" \
      "$log" "$ui"); then
    # Only the sessions of UI tests alone.
    case "$shard" in
      rest | ui) ;;
      *) names="" ;;
    esac
    rerun="the $shard tests"
    if [ -n "$names" ]; then
      rerun="only ${names//$'\n'/, }"
    fi
    echo "::warning::An app launch" \
      "stalled (no process ID, Xcode" \
      "launch timeout, or the last app" \
      "wouldn't close) and nothing" \
      "else failed; running $rerun" \
      "once more."
    echo "App launch stalled ($shard)," \
      "ran again: $rerun" >> "$summary"
    keep
    quit
    # (Test names hold no spaces.)
    # shellcheck disable=SC2086
    if [ -z "$names" ]; then
      run
    elif ! stalled_only $names; then
      echo "::warning::Running all the" \
        "$shard tests instead."
      tries=("$log")
      run
    fi
  elif grep -qF "$gone" "$log" \
    && ! grep -qF "$started" "$log"; then
    echo "::warning::The simulator was" \
      "gone; booting one and running the" \
      "$shard tests once more."
    echo "Simulator rebooted ($shard)" \
      >> "$summary"
    keep
    pick
    xcrun simctl boot "$device" || true
    run
  fi
fi

# Recording every image (RECORD_ALL) fails
# each snapshot test by design ("Record
# mode is on"): that's the run's job, so
# it passes if the tests ran to the end
# (xcodebuild's test failure, 65, and its
# closing line) and every error is such a
# notice, in every test that failed, and
# every bundle asked for finished with no
# test runner error. Only XCTest's own
# failure lines count (": error: -[Class
# test]"): the app's log can say "error"
# too, e.g. Core Data on a migration. A run
# cut short keeps its status.
# The same holds for a new screen's
# images, on one Mac (the unit session,
# with NEW_IMAGES=save: a PR whose images
# CI can save): a snapshot test with no
# image to compare draws it and fails
# ("No reference was found"). When those
# are the only failures, the session
# passes and writes the step output
# `recorded`: the UI sessions and the
# gates run, and if they pass too,
# save-snapshots.sh leaves the images for
# the job that pushes them, whose commit
# then reuses this run (reuse.py) rather
# than run it all again. Any other
# failure, a mismatch included, stands.
# So does a failure whose image can't be
# found: the log cuts the path off, so
# drawn() lists the files new in the
# snapshots since the session began
# (build/new-images.txt) and needs one
# for each failure. save-snapshots.sh
# then saves nothing unless every one is
# a new file it is about to save.
if [ "$status" -eq 65 ] \
  && [ "$record" = all ] \
  && grep -qF '** TEST EXECUTE FAILED **' \
    "$log" \
  && recorded "$log" 'Record mode is on'
then
  echo "::notice::Recorded every" \
    "snapshot; no other test failed."
  status=0
fi
new='No reference was found on disk.'
# The images the session drew: the files
# in the snapshots that weren't there when
# it began. One for each such failure, or
# this fails: an image written elsewhere
# or removed again would leave a test
# without its reference.
drawn() {
  local count list=build/new-images.txt
  count=$(grep -cF ": failed - $new" "$1")
  images | LC_ALL=C comm -13 "$before" - \
    | { grep -vxF "$saved" || true; } \
    > "$list"
  [ "$count" -gt 0 ] \
    && [ "$(wc -l < "$list")" -eq "$count" ]
}
# The count alone is no proof (another
# new file could stand in for a lost
# image), so the tests that failed run
# once more, now against the images just
# drawn, with nothing passed over: each
# must find its image and match it. Its
# log is build/again.log.
again() {
  local tests=() name
  while IFS= read -r name; do
    tests+=("-only-testing:$name")
  done < <(sed -nE "s|^Test Case '-\[\
([^. ]+)\.([^ ]+) ([^]]+)\]' failed.*\
|\1/\2/\3|p" "$1" | sort -u)
  if [ "${#tests[@]}" -eq 0 ]; then
    return 1
  fi
  mark again
  echo "Running again, against the new" \
    "images: ${tests[*]}"
  if ! xcode test-without-building \
    -xctestrun "$plan" \
    -destination "id=$device" \
    "${tests[@]}" \
    -resultBundlePath build/again.xcresult \
    > build/again.log 2>&1 \
    || ! grep -qF \
      '** TEST EXECUTE SUCCEEDED **' \
      build/again.log; then
    grep -E "($shown)" build/again.log \
      || tail -n 60 build/again.log
    echo "::error::The tests that drew" \
      "new snapshot images failed when" \
      "run again against them."
    return 1
  fi
}
drew=false
if [ "$status" -eq 65 ] \
  && [ "$record" = missing ] \
  && [ "$shard" = unit ] \
  && [ "${NEW_IMAGES:-}" = save ] \
  && grep -qF '** TEST EXECUTE FAILED **' \
    "$log" \
  && recorded "$log" "$new" \
  && drawn "$log" \
  && again "$log"; then
  count=$(grep -cF ": failed - $new" "$log")
  echo "::notice::Drew $count new" \
    "snapshot images; no other test" \
    "failed, and those tests pass" \
    "against them. They are saved to the" \
    "branch if the rest of the job" \
    "passes too."
  echo "New snapshot images: $count" \
    >> "$summary"
  status=0
  drew=true
fi

for one in "${tries[@]}"; do
  if [ "${#tries[@]}" -gt 1 ]; then
    echo "From $one:"
  fi
  grep -E "($shown)" "$one" || true
done

# A launch XCTest gave up on, whose app was
# then reported running, so its test went
# on (`launchPatiently`, in the `Screens`
# package): no failure, but said, to count
# them.
late=$(cat "${tries[@]}" | grep -c \
  '^App launch reported late' || true)
if [ "${late:-0}" -gt 0 ]; then
  echo "::warning::$late app launch(es)" \
    "in the $shard tests were reported" \
    "late; the tests waited and went on."
  echo "App launch reported late" \
    "($shard): $late" >> "$summary"
fi

echo "Tests ($shard):" \
  "$((SECONDS - start)) s" >> "$summary"

# The results of a failed session whose app
# stopped answering, or whose jump to a
# screen failed: its screenshots and the
# simulator's log, for the `stalls`
# artifact. Seen now and then, in no one
# test, and the job's log doesn't say
# whether the app froze or the runner did
# (docs/CI-IMPROVEMENTS.md, "An app that
# stops answering"). Nothing runs again.
unanswered=": error: -\[$ui\.[^]]*\] : .*("
unanswered+="Timed out while evaluating"
unanswered+="|Jump failed|No jump to )"
if [ "$status" -ne 0 ]; then
  failures build/test.log
  if grep -qE "$unanswered" "$log" \
    && [ -d build/test.xcresult ]; then
    kept="build/stalls/$shard-failed"
    mkdir -p build/stalls
    rm -rf "$kept.xcresult"
    cp "$log" "$kept.log"
    cp -R build/test.xcresult \
      "$kept.xcresult"
    echo "::notice::The app stopped" \
      "answering or a screen jump" \
      "failed. The test's results are in" \
      "the stalls artifact for 7 days."
  fi
fi

# The UI sessions' go-ahead (see the
# shards above). A recording has none.
if [ "$shard" = unit ] \
  && [ "$record" != all ]; then
  if [ "$status" -eq 0 ]; then
    # Unread counts as tests to run.
    left=$("$(dirname "$0")/rest-tests.py" \
      "$app" ${heavy[@]+"${heavy[@]}"}) \
      || left="?"
    rest=true
    if [ -z "$left" ]; then
      rest=false
      echo "No UI test class but" \
        "LocalizationTests and" \
        "UI_TESTS' (${heavy[*]-}): the" \
        "rest session is skipped."
      echo "Tests (rest): none, every" \
        "UI test class has its own" \
        "shard" >> "$summary"
    else
      echo "The rest session runs:" \
        "${left//$'\n'/ }"
    fi
    {
      echo "ui=true"
      echo "rest=$rest"
      echo "recorded=$drew"
    } >> "${GITHUB_OUTPUT:-/dev/null}"
  else
    echo "::notice::The unit tests" \
      "failed, so the UI tests are" \
      "skipped."
    echo "UI tests skipped: the unit" \
      "tests failed" >> "$summary"
  fi
fi
rm -f build/running
exit "$status"
