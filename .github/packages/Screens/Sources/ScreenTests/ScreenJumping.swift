import XCTest

/// Shows screens within one launch, with
/// the app's hidden jump buttons (its
/// `screenJumps`): a launch takes 10-15 s
/// on CI's busy runners, a jump about a
/// second.
@MainActor
public enum ScreenJumping {
  /// The launch argument that gives the app
  /// its hidden screen buttons.
  public static let arguments = [
    "-screenJumps",
  ]

  /// The app an earlier `show` launched,
  /// which later `show`s jump within.
  private static var app: XCUIApplication?

  /// Forgets the app `show` jumps within:
  /// call it when a test launches the app
  /// itself, which replaces that app. Also
  /// makes that launch wait for a late
  /// report (`launchPatiently`).
  public static func forget() {
    XCUIApplication.launchPatiently()
    app = nil
  }

  /// Shows `screen` (its raw value) as a
  /// launch on it would: by a jump in the
  /// app an earlier `show` launched, or with
  /// `launch` (which launches on the screen
  /// with `arguments`) if there's none or
  /// the jump fails, which is logged (e.g. a
  /// menu left open covers the toggle).
  public static func show(
    _ screen: String,
    launch: @MainActor () -> XCUIApplication
  ) -> XCUIApplication {
    XCUIApplication.launchPatiently()
    if let shown = app {
      if shown.jump(to: screen) {
        return shown
      }
      print(
        "Jump to \(screen) failed;"
          + " launching it"
      )
    }
    let launched = launch()
    app = launched
    return launched
  }

  /// Jumps to `screen` (its raw value)
  /// within `app`, which `show` launched,
  /// for tests of the jump itself: fails
  /// the test if it can't, and never
  /// launches the app again, which would
  /// also show the screen afresh.
  public static func jump(
    to screen: String,
    in app: XCUIApplication,
    file: StaticString = #filePath,
    line: UInt = #line
  ) {
    XCTAssertTrue(
      app.jump(to: screen),
      "No jump to \(screen)",
      file: file,
      line: line
    )
  }
}

extension XCUIApplication {
  /// Shows `screen` (its raw value) with
  /// its hidden button: opens the jump
  /// buttons, taps it, and waits until the
  /// toggle names it with a new count.
  /// False if any step fails (e.g. a menu
  /// covers the toggle). Just after a
  /// launch the toggle is there a moment
  /// before it can be tapped, so a jump
  /// waits for that, up to 5 s in all, and
  /// logs that it did.
  @MainActor
  func jump(
    to screen: String
  ) -> Bool {
    let toggle = buttons["jumps"]
    if !toggle.exists || !toggle.isHittable {
      // One limit for both waits.
      let end = Date(timeIntervalSinceNow: 5)
      let ready =
        toggle.waitForExistence(timeout: 5)
        && toggle.wait(
          for: \.isHittable,
          toEqual: true,
          timeout: max(
            0, end.timeIntervalSinceNow
          )
        )
      print(
        "Jump to \(screen) waited for its"
          + " button: "
          + (ready ? "ready" : "never ready")
      )
      if !ready {
        return false
      }
    }
    let before = toggle.value as? String
    toggle.tap()
    let target = buttons["show-\(screen)"]
    guard target.waitForExistence(timeout: 5)
    else { return false }
    target.tap()
    let match = NSPredicate(
      format: "identifier == %@ AND "
        + "value BEGINSWITH %@ AND "
        + "value != %@",
      "jumps",
      "\(screen) ",
      before ?? ""
    )
    return buttons.matching(match)
      .firstMatch
      .waitForExistence(timeout: 5)
  }
}
