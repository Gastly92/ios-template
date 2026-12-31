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
# session's name, its own process ID and
# the name of the log and results it is
# writing: test, or again for the check of
# new images) as it starts and removes it
# at its end; none means nothing was cut
# short, and this does nothing. It never
# fails: the step that was cut has.
set -uo pipefail

[ -f build/running ] || exit 0
{
  read -r shard
  read -r runner
  read -r name
} < build/running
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
log="build/$name.log"
results="build/$name.xcresult"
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
if [ -d "$results" ]; then
  mv "$results" "$kept.xcresult"
fi

shown='Test Case .*(passed|failed)'
shown+='|error:|\*\* TEST'
shown+='|App launch reported late'
shown+='|failed to initialize for UI'
shown+='|never finished bootstrapping'
shown+='|Unable to find a device matching'
# The try before the one cut short, if this
# was a second: after a stall its log is in
# build/stalls already; the check of new
# images follows the session that drew
# them, whose log is kept here.
first="build/stalls/$shard.log"
if [ "$name" = again ]; then
  first="$kept.first.log"
  cp build/test.log "$first"
fi
if [ -f "$first" ]; then
  echo "::group::The first try, before" \
    "the one cut short"
  grep -E "($shown)" "$first" || true
  echo "::endgroup::"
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

said | grep -E "($shown)" || true

# The last test that started and hadn't
# ended, and how many had.
read -r passed failed test <<< "$(said \
  | awk '
  match($0, /-\[[^]]*\]/) {
    test = substr($0, RSTART, RLENGTH)
  }
  /^Test Case .* started/ { now = test }
  /^Test Case .* passed/ { p++; now = "" }
  /^Test Case .* failed/ { f++; now = "" }
  END { print p + 0, f + 0, now }')"
what="${test:-no test}"
echo "::error::The $shard tests were cut" \
  "short with $what running ($passed" \
  "passed, $failed failed). Their log and" \
  "results are in the stalls artifact" \
  "for 7 days."
echo "Cut short ($shard): $what was" \
  "running; $passed passed, $failed" \
  "failed" >> "$summary"
if [ -n "$test" ]; then
  echo "::group::What $test was doing"
  said | awk -v name="$test" '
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
