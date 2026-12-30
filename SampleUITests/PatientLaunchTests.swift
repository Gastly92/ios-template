import ScreenTests
import XCTest

/// Which launch failures
/// `launchPatiently` waits on. Tested here
/// for every app, as it's the `Screens`
/// package's.
final class PatientLaunchTests: XCTestCase {
  private let stall = """
    Application 'com.x.app' does not have a \
    process ID
    """

  func testKnowsTheStall() {
    let failure = "UI Automation Failure"
    let whole = [
      stall,
      "\(failure): \(stall)",
      "\(failure) at App.swift:3: \(stall)",
    ]
    for issue in whole {
      XCTAssertTrue(
        isUnreportedLaunch(issue),
        issue
      )
    }
  }

  /// Any other failure stands, even one
  /// that quotes the message, and so does
  /// `launchPatiently`'s own.
  func testOtherFailuresStand() {
    let others = [
      "\(stall).",
      "\(stall)\n",
      "\(stall)\nand more",
      "failed - \(stall)",
      "Assertion Failure: \(stall)",
      "Saw: UI Automation Failure: \(stall)",
      "App does not have a process ID",
      "App launch stalled: never"
        + " reported running",
      "",
    ]
    for issue in others {
      XCTAssertFalse(
        isUnreportedLaunch(issue),
        issue
      )
    }
  }
}
