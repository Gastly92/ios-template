import ScreenTests
import XCTest

/// Every screen's visible text is
/// translatable (see `LocalizationCheck`).
final class LocalizationTests: XCTestCase {
  /// Launches on `screen` with `arguments`.
  @MainActor
  private func launch(
    _ screen: ScreenID,
    _ arguments: [String]
  ) -> App {
    App.start(
      screen: screen,
      arguments: arguments
    )
  }

  override func setUp() {
    continueAfterFailure = true
  }

  @MainActor
  func testEveryScreen() {
    sleep(900)
    let check = LocalizationCheck(
      // The system's own text: a formatted
      // date and an error description.
      systemIDs: [
        "itemDate", "errorDetails",
      ],
      // The sample items' names, as if the
      // user had typed them.
      userText: [
        "Groceries", "Books", "Ideas",
      ]
    )
    // One launch for the screens, jumping
    // between them; the store error opens
    // through the real failure at launch.
    let jumped = ScreenID.allCases.filter {
      $0 != .storeError
    }
    check.run(jumped, launch: launch)
    check.run([.storeError], launch: launch)
  }
}
