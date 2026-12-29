@testable import Posters
import XCTest

/// How a poster's caption breaks into
/// lines (`Caption`, in the `Screens`
/// package). The App Store images here
/// have no caption that shows it.
@MainActor
final class CaptionTests: XCTestCase {
  /// The width `Poster` gives a caption.
  private let full: CGFloat = 376

  /// Too narrow for all but the last word
  /// on the first line, on no more lines.
  func testNoWordLeftAlone() {
    for (start, last) in [
      ("Every balance in one", "place"),
      ("Recent spending at a", "glance"),
      ("Play a story, a turn at a", "time"),
    ] {
      let caption = Caption(
        "\(start) \(last)"
      )
      let even = caption.evenWidth(
        within: full
      )
      XCTAssertLessThan(
        even, Caption(start).width, start
      )
      XCTAssertEqual(
        caption.height(even),
        caption.height(full),
        start
      )
    }
  }

  /// One line, or lines broken by hand:
  /// drawn as they were.
  func testOthersKeepTheirWidth() {
    for text in [
      "Saved here",
      "See what a photo\ngives away",
      "",
    ] {
      XCTAssertEqual(
        Caption(text).evenWidth(
          within: full
        ),
        full,
        text
      )
    }
  }

  /// A long word is never cut in two to
  /// make the lines even.
  func testLongWordStaysWhole() {
    let word = "Internationalized"
    let even = Caption(
      "\(word) from A to Z"
    )
    .evenWidth(within: full)
    XCTAssertGreaterThanOrEqual(
      even, Caption(word).width
    )
    XCTAssertLessThan(even, full)
  }
}
