import XCTest

/// Runs the app in Xcode's bounded
/// pseudo-language, which wraps every
/// translatable string in "[# ... #]".
/// Visible text without the brackets would
/// stay in English after translation, so
/// each screen fails on any such text.
///
/// Text the app doesn't translate is let
/// through: system-formatted text (by
/// identifier or identifier prefix), text
/// the user typed, and system areas
/// (navigation bar buttons such as Back,
/// inside date pickers, and views with
/// `systemAreaIDs`, e.g. a chart's axes).
@MainActor
public struct LocalizationCheck {
  /// Turns on the pseudo-language.
  static let pseudo = [
    "-NSSurroundLocalizedStrings", "YES",
  ]

  private typealias Node =
    any XCUIElementSnapshot

  let systemIDs: Set<String>
  let idPrefixes: [String]
  let userText: Set<String>
  let systemAreaIDs: Set<String>

  /// A check letting through the given
  /// identifiers, identifier prefixes,
  /// labels and areas (see above).
  public init(
    systemIDs: Set<String> = [],
    idPrefixes: [String] = [],
    userText: Set<String> = [],
    systemAreaIDs: Set<String> = []
  ) {
    self.systemIDs = systemIDs
    self.idPrefixes = idPrefixes
    self.userText = userText
    self.systemAreaIDs = systemAreaIDs
  }

  /// Shows each screen and checks it: the
  /// first with `launch` (on that screen,
  /// with the given arguments: the
  /// pseudo-language and
  /// `ScreenJumping.arguments`), the rest
  /// with the app's hidden jump buttons,
  /// as a launch takes 10-15 s on CI and a
  /// jump about a second. A failed jump
  /// fails that screen, which then gets a
  /// launch of its own so the rest are
  /// still checked. Each screen is read in
  /// one accessibility snapshot: asking for
  /// each element's label and frame took
  /// hundreds of round trips a screen, and
  /// one timed out when CI's runner
  /// stalled.
  public func run<Screen: RawRepresentable>(
    _ screens: [Screen],
    launch: @MainActor (Screen, [String])
      -> XCUIApplication
  ) where Screen.RawValue == String {
    let arguments = Self.pseudo
      + ScreenJumping.arguments
    var shown: XCUIApplication?
    for screen in screens {
      let name = screen.rawValue
      if let app = shown,
        !app.jump(to: name) {
        XCTFail("[\(name)] Jump failed")
        shown = nil
      }
      let app = shown
        ?? launch(screen, arguments)
      shown = app
      inspect(app, on: name)
    }
  }

  /// Checks the screen `app` shows.
  private func inspect(
    _ app: XCUIApplication,
    on name: String
  ) {
    let text = app.staticTexts.firstMatch
    guard text.waitForExistence(timeout: 10)
    else {
      XCTFail("[\(name)] showed no text")
      return
    }
    do {
      check(try app.snapshot(), on: name)
    } catch {
      XCTFail("[\(name)] \(error)")
    }
  }

  /// `node` and everything inside it.
  private func all(_ node: Node) -> [Node] {
    let inside = node.children.flatMap {
      all($0)
    }
    return [node] + inside
  }

  /// Where system text sits, which isn't
  /// the app's to translate.
  private func systemAreas(
    in nodes: [Node]
  ) -> [CGRect] {
    let bars = nodes.filter {
      $0.elementType == .navigationBar
    }
    .flatMap { all($0) }
    .filter { $0.elementType == .button }
    let pickers = nodes.filter {
      $0.elementType == .datePicker
    }
    .flatMap { all($0).dropFirst() }
    let areas = nodes.filter {
      systemAreaIDs.contains($0.identifier)
    }
    return (bars + pickers + areas)
      .map(\.frame)
  }

  /// Whether a label with this identifier
  /// is let through.
  private func isAllowed(
    _ label: String,
    id: String
  ) -> Bool {
    systemIDs.contains(id)
      || idPrefixes.contains {
        id.hasPrefix($0)
      }
      || userText.contains(label)
  }

  /// Fails for each visible text or button
  /// label that has letters but no brackets.
  private func check(
    _ root: Node,
    on screen: String
  ) {
    let nodes = all(root)
    let system = systemAreas(in: nodes)
    let kinds: [XCUIElement.ElementType] =
      [.staticText, .button]
    var bracketed = 0
    for node in nodes
    where kinds.contains(node.elementType) {
      let label = node.label
      let id = node.identifier
      guard label.contains(where: \.isLetter)
      else { continue }
      if label.contains("[#") {
        bracketed += 1
        continue
      }
      let frame = node.frame
      if isAllowed(label, id: id)
        || system.contains(where: {
          $0.contains(frame)
        }) {
        continue
      }
      XCTFail(
        "[\(screen)] Not translatable: "
          + "'\(label)' (id '\(id)')"
      )
    }
    // Guards against the pseudo-language not
    // taking effect at all.
    XCTAssertGreaterThan(
      bracketed,
      0,
      "[\(screen)] No bracketed text"
    )
  }
}
