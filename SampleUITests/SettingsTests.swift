import XCTest

final class SettingsTests: XCTestCase {
  /// The inner switch's frame bounds
  /// the track used for the drag.
  @MainActor
  private func reminderSwitch(
    _ app: App
  ) -> XCUIElement {
    app.switches["Daily reminder"]
      .switches.firstMatch
  }

  @MainActor
  func testReminderTimeShowsWhenOn() {
    continueAfterFailure = false
    let app = App.start(
      screen: .settings
    )
    let wheel = app.pickerWheels.firstMatch
    XCTAssertFalse(wheel.exists)
    let toggle = reminderSwitch(app)
    XCTAssertEqual(
      toggle.value as? String, "0"
    )
    // After tap(), CI saw no picker
    // (runs 46771523938 and 46890722992).
    // In the latter, the switch was off
    // after a tap at its center. Slide
    // the thumb across the track instead.
    let start = toggle.coordinate(
      withNormalizedOffset:
        CGVector(dx: 0.25, dy: 0.5)
    )
    let end = toggle.coordinate(
      withNormalizedOffset:
        CGVector(dx: 0.75, dy: 0.5)
    )
    start.press(
      forDuration: 0.1, thenDragTo: end
    )
    XCTAssertEqual(
      toggle.value as? String, "1"
    )
    XCTAssertTrue(wheel.appears())
    wheel.adjust(toPickerWheelValue: "10")
  }
}
