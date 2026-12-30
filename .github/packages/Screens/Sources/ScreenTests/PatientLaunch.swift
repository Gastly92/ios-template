import LaunchCatch
import XCTest

extension XCUIApplication {
  /// XCTest's words when an app it launched
  /// isn't reported running in 60 s. The
  /// app has started: on CI's busy runners
  /// the report comes late, as it waits for
  /// its turn on the CPU
  /// (docs/CI-IMPROVEMENTS.md, item 7).
  private static var unreported: String {
    "does not have a process ID"
  }

  /// Launches the app as `launch()` does.
  /// If XCTest gives up on hearing that it
  /// runs, waits up to `seconds` more for
  /// that report, and the test goes on when
  /// it comes (`LaunchCatching`: XCTest
  /// would end it). Any other failure
  /// stands, and so does no report at all.
  /// `run-tests.sh` warns of each late
  /// report by the line printed here, and
  /// `launch-stall.py` knows the failure's
  /// words.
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
        LaunchCatching(self) { late }
      },
      issueMatcher: {
        let stalled = $0.compactDescription
          .contains(Self.unreported)
        late = late || stalled
        return stalled
      }
    )
    guard late else {
      return
    }
    let running = wait(
      for: .runningForeground,
      timeout: seconds
    )
    guard running else {
      XCTFail(
        "App launch stalled: never"
          + " reported running",
        file: file,
        line: line
      )
      return
    }
    let took = Int(
      Date().timeIntervalSince(start)
    )
    print(
      "App launch reported late:"
        + " after \(took) s"
    )
  }
}
