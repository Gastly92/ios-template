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
    toggle.tap()
    XCTAssertEqual(
      toggle.value as? String, "1"
    )
    XCTAssertTrue(wheel.appears())
    wheel.adjust(toPickerWheelValue: "10")
  }
}
