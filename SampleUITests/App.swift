import XCTest

/// The app under test.
typealias App = XCUIApplication

extension XCUIApplication {
  /// US English and UTC, whatever the
  /// simulator is set to, so dates and
  /// numbers read the same on every runner
  /// (the scheme sets the same for unit and
  /// snapshot tests in `project.yml`).
  static let fixedRegion = [
    "-AppleLanguages", "(en)",
    "-AppleLocale", "en_US",
  ]

  /// Launches the app for a UI test with
  /// `-uiTesting` (the app turns off
  /// animations), and `-seedData` when
  /// `seeded`.
  @MainActor
  static func start(
    seeded: Bool = false,
    arguments: [String] = []
  ) -> XCUIApplication {
    let app = XCUIApplication()
    let seed = seeded
      ? ["-seedData"] : []
    app.launchArguments = ["-uiTesting"]
      + fixedRegion + seed + arguments
    app.launchEnvironment["TZ"] = "UTC"
    // This launch replaces the app `show`
    // jumps within.
    jumping = nil
    app.launch()
    return app
  }

  /// Launches straight into one screen
  /// (`-showScreen <id>`; see the app's
  /// `ScreenID` and `ScreenHost`).
  @MainActor
  static func start(
    screen: ScreenID,
    arguments: [String] = []
  ) -> XCUIApplication {
    let show = [
      "-showScreen", screen.rawValue,
    ]
    return start(arguments: show + arguments)
  }

  /// The launch argument that gives the app
  /// its hidden screen buttons
  /// (`ScreenJumps`).
  static let jumps = ["-screenJumps"]

  /// The hidden button that shows `screen`.
  static func jumpID(
    _ screen: ScreenID
  ) -> String {
    "show-\(screen.rawValue)"
  }

  /// The hidden toggle that opens the jump
  /// buttons; its value is "<screen>
  /// <jumps>".
  static let jumpsID = "jumps"

  /// Shows `screen` with its hidden button:
  /// opens the jump buttons, taps it, and
  /// waits until the toggle names it with a
  /// new count. False if any step fails
  /// (e.g. a menu covers the toggle).
  @MainActor
  func jump(to screen: ScreenID) -> Bool {
    let toggle = buttons[Self.jumpsID]
    guard toggle.exists, toggle.isHittable
    else { return false }
    let before = toggle.value as? String
    toggle.tap()
    let target = buttons[Self.jumpID(screen)]
    guard target.appears() else {
      return false
    }
    target.tap()
    let match = NSPredicate(
      format: "identifier == %@ AND "
        + "value BEGINSWITH %@ AND "
        + "value != %@",
      Self.jumpsID,
      "\(screen.rawValue) ",
      before ?? ""
    )
    return buttons.matching(match)
      .firstMatch
      .appears()
  }

  /// The app launched by `show`, which
  /// later `show`s jump within.
  @MainActor
  private static var jumping: App?

  /// Shows `screen` as a launch on it would:
  /// by a jump in the app an earlier `show`
  /// launched, or with a new launch if
  /// there's none or the jump fails
  /// (logged).
  /// A launch takes 10-15 s on CI's busy
  /// runners; a jump about a second.
  @MainActor
  static func show(
    _ screen: ScreenID
  ) -> XCUIApplication {
    if let app = jumping {
      if app.jump(to: screen) {
        return app
      }
      print(
        "Jump to \(screen.rawValue) failed;"
          + " launching it"
      )
    }
    let app = start(
      screen: screen,
      arguments: jumps
    )
    jumping = app
    return app
  }

  /// A static text, by label or identifier.
  @MainActor
  func text(_ id: String) -> XCUIElement {
    staticTexts[id]
  }

  /// A button, by label or identifier.
  @MainActor
  func button(_ id: String) -> XCUIElement {
    buttons[id]
  }

  /// A navigation bar, by title.
  @MainActor
  func bar(_ id: String) -> XCUIElement {
    navigationBars[id]
  }
}

extension XCUIElement {
  /// Waits up to `seconds` for the element
  /// to exist.
  @MainActor
  func appears(
    within seconds: TimeInterval = 5
  ) -> Bool {
    waitForExistence(timeout: seconds)
  }

  /// Waits up to `seconds` for the element
  /// to go away.
  @MainActor
  func disappears(
    within seconds: TimeInterval = 5
  ) -> Bool {
    waitForNonExistence(timeout: seconds)
  }
}
