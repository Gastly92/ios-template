import ScreenTests
import XCTest

/// A jump opens a screen afresh, within
/// the same launch (`AppLaunch.reset`).
final class JumpTests: XCTestCase {
  /// An item added, a jump to the same
  /// screen shows it empty again.
  @MainActor
  func testJumpStartsAfresh() {
    let app = App.show(.itemsEmpty)
    app.button("Add").tap()
    let added = app.button("New item")
    XCTAssertTrue(added.appears())
    app.jump(to: .itemsEmpty)
    XCTAssertTrue(added.disappears())
  }

  /// A jump that can't be made (here, to
  /// no screen of the app's) fails the
  /// test, and the app isn't launched
  /// again. Tested here for every app, as
  /// the jump is the `Screens` package's.
  @MainActor
  func testFailedJumpFails() {
    sleep(900)
    let app = App.show(.items)
    XCTExpectFailure(
      "No such screen",
      failingBlock: {
        ScreenJumping.jump(
          to: "nowhere", in: app
        )
      },
      issueMatcher: {
        $0.compactDescription
          .contains("No jump to nowhere")
      }
    )
    // The buttons the jump opened are still
    // there, as no launch came after it.
    // Closed for the next test's jump.
    XCTAssertTrue(
      app.button("show-items").exists
    )
    app.button("jumps").tap()
  }
}
