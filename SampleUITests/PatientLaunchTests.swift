import ScreenTests
import XCTest

/// The `Screens` package's patient launch,
/// tested here for every app: that a plain
/// `launch()` is one, and which failures it
/// waits on.
final class PatientLaunchTests: XCTestCase {
  private let stall = """
    Application 'com.x.app' does not have a \
    process ID
    """

  /// With nothing in `App.start` asking for
  /// it, as apps have their own copy.
  @MainActor
  func testLaunchIsPatient() {
    ScreenJumping.forget()
    XCTAssertTrue(
      XCUIApplication.launchesPatiently
    )
  }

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
  /// the patient launch's own.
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
