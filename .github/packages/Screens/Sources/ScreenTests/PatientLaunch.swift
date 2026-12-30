import LaunchCatch
import XCTest

/// Whether `issue` (a failure's compact
/// description) is XCTest giving up, after
/// 60 s, on hearing that an app it launched
/// runs: that whole message, with or
/// without XCTest's own words before it. A
/// failure that only quotes it isn't.
public func isUnreportedLaunch(
  _ issue: String
) -> Bool {
  let failure = "UI Automation Failure"
  let place = #"( at [^\r\n]+:\d+)?"#
  let app = #"Application '[^'\r\n]+'"#
  let why = " does not have a process ID"
  let whole = "^(\(failure)\(place): )?"
    + #"\#(app)\#(why)\z"#
  return issue.range(
    of: whole,
    options: .regularExpression
  ) != nil
}

extension XCUIApplication {
  /// Launches the app as `launch()` does.
  /// If XCTest gives up on hearing that it
  /// runs (`isUnreportedLaunch`), the app
  /// has started: on CI's busy runners the
  /// report comes late, as it waits for its
  /// turn on the CPU
  /// (docs/CI-IMPROVEMENTS.md, item 7). So
  /// this waits up to `seconds` more for
  /// it, and the test goes on when it
  /// comes. With no report the test fails
  /// and ends here, whatever its
  /// `continueAfterFailure`, so nothing
  /// checks an app that isn't there. Any
  /// other failure stands. `run-tests.sh`
  /// warns of each late report by the line
  /// printed here, and `launch-stall.py`
  /// knows the failure's words.
  @MainActor
  public func launchPatiently(
    upTo seconds: TimeInterval = 180,
    file: StaticString = #filePath,
    line: UInt = #line
  ) {
    let start = Date()
    var late = false
    XCTExpectFailure(
      "The app is reported running late",
      strict: false,
      failingBlock: {
        LaunchCatching(self) {
          late && self.isReported(
            within: seconds,
            since: start,
            file: file,
            line: line
          )
        }
      },
      issueMatcher: {
        let stalled = isUnreportedLaunch(
          $0.compactDescription
        )
        late = late || stalled
        return stalled
      }
    )
  }

  /// Waits for the late report, and says it
  /// came or fails the test.
  @MainActor
  private func isReported(
    within seconds: TimeInterval,
    since start: Date,
    file: StaticString,
    line: UInt
  ) -> Bool {
    // TEMPORARY: see prove-stall.sh.
    let forced = FileManager.default
      .fileExists(
        atPath: "/private/tmp/no-report"
      )
    let running = !forced && wait(
      for: .runningForeground,
      timeout: seconds
    )
    if running {
      let took = Int(
        Date().timeIntervalSince(start)
      )
      print(
        "App launch reported late:"
          + " after \(took) s"
      )
    } else {
      XCTFail(
        "App launch stalled: never"
          + " reported running",
        file: file,
        line: line
      )
    }
    return running
  }
}
