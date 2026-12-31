#!/usr/bin/env bash
# Says what a test session was doing when
# it was cut short by its step's time
# limit. run-tests.sh prints a session's
# log only once it's over, so the job's log
# said nothing but "timed out" (novarena
# run 52831851352: 45 minutes on a Mac,
# nothing to read). Run after the test
# steps, and by run-tests.sh before the
# next session.
# Prints each test's result, the test that
# was running and its steps, and leaves
# the log and what results there are in
# build/stalls, for the `stalls` artifact.
#
# run-tests.sh writes build/running (the
# session's name and its own process ID)
# as it starts and removes it at its end;
# none means nothing was cut short, and
# this does nothing. It never fails: the
# step that was cut has.
set -uo pipefail

[ -f build/running ] || exit 0
{ read -r shard; read -r runner; } \
  < build/running
rm -f build/running
# The limit ends only the step's own shell.
# run-tests.sh goes on unseen: it could run
# the tests again, or start them after this
# (ios-template run 52890395241). So it
# goes first, for good. The second is for
# an xcodebuild it was just starting.
if kill -KILL "$runner" 2> /dev/null; then
  sleep 1
fi
log=build/test.log
summary="${GITHUB_STEP_SUMMARY:-/dev/null}"
# What the log said when it was cut: being
# ended, xcodebuild adds hundreds of lines
# about itself, and may close the running
# test as failed.
lines=0
if [ -f "$log" ]; then
  lines=$(wc -l < "$log")
fi

# xcodebuild goes on too, holding the
# simulator and its log. Ended as with
# Ctrl-C, so it closes its results, which
# took about a minute on a busy Mac: it
# gets two. Only the one run-tests.sh
# started.
if [ -s build/xcodebuild.pid ]; then
  pid=$(cat build/xcodebuild.pid)
  if kill -INT "$pid" 2> /dev/null; then
    for _ in $(seq 120); do
      kill -0 "$pid" 2> /dev/null || break
      sleep 1
    done
    if kill -KILL "$pid" 2> /dev/null; then
      echo "xcodebuild didn't stop in two" \
        "minutes, so its results may be" \
        "incomplete."
    fi
  fi
  rm -f build/xcodebuild.pid
fi

kept="build/stalls/$shard-cut"
mkdir -p build/stalls
rm -rf "$kept.xcresult"
if [ -f build/before.txt ]; then
  cp build/before.txt "$kept.before.txt"
fi
if [ -d build/test.xcresult ]; then
  mv build/test.xcresult "$kept.xcresult"
fi
if [ ! -f "$log" ]; then
  echo "::error::The $shard tests were cut" \
    "short before they began."
  echo "Cut short ($shard): before the" \
    "tests began" >> "$summary"
  exit 0
fi
mv "$log" "$kept.log"
said() {
  head -n "$lines" "$kept.log"
}

# The first try's, if this was a second
# (its log is kept there after a stall).
shown='Test Case .*(passed|failed)'
shown+='|error:|\*\* TEST'
shown+='|App launch reported late'
first="build/stalls/$shard.log"
if [ -f "$first" ]; then
  echo "::group::The first try, before" \
    "the one cut short"
  grep -E "($shown)" "$first" || true
  echo "::endgroup::"
fi
said | grep -E "($shown)" || true

# The last test that started and hadn't
# ended, and how many had.
read -r passed failed name <<< "$(said \
  | awk '
  match($0, /-\[[^]]*\]/) {
    test = substr($0, RSTART, RLENGTH)
  }
  /^Test Case .* started/ { now = test }
  /^Test Case .* passed/ { p++; now = "" }
  /^Test Case .* failed/ { f++; now = "" }
  END { print p + 0, f + 0, now }')"
what="${name:-no test}"
echo "::error::The $shard tests were cut" \
  "short with $what running ($passed" \
  "passed, $failed failed). Their log and" \
  "results are in the stalls artifact" \
  "for 7 days."
echo "Cut short ($shard): $what was" \
  "running; $passed passed, $failed" \
  "failed" >> "$summary"
if [ -n "$name" ]; then
  echo "::group::What $name was doing"
  said | awk -v name="$name" '
    index($0, "Test Case") == 1 \
      && index($0, name) \
      && / started/ { buf = "" }
    { buf = buf "\n" $0 }
    END { print buf }' | tail -n 200
else
  echo "::group::The end of the log"
  said | tail -n 60
fi
echo "::endgroup::"
exit 0
