import XCTest

final class SettingsTests: XCTestCase {
  /// The switch itself, inside the
  /// labelled row (a tap on the label
  /// doesn't flip it, and the row's right
  /// end sat only half a point inside the
  /// switch on iOS 27).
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
    // Slide the thumb across its track.
    let off = toggle.coordinate(
      withNormalizedOffset:
        CGVector(dx: 0.25, dy: 0.5)
    )
    let on = toggle.coordinate(
      withNormalizedOffset:
        CGVector(dx: 0.75, dy: 0.5)
    )
    off.press(
      forDuration: 0.1, thenDragTo: on
    )
    XCTAssertEqual(
      toggle.value as? String, "1"
    )
    XCTAssertTrue(wheel.appears())
    wheel.adjust(toPickerWheelValue: "10")
  }
}
