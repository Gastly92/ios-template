@testable import Sample
import SwiftData
import XCTest

@MainActor
final class AppLaunchTests: XCTestCase {
  /// An in-memory store, whatever is asked.
  private let memory: AppLaunch.Opener =
    { _ in
      try AppStore.open(inMemory: true)
    }

  private func launch(
    _ args: [String]
  ) -> AppLaunch {
    AppLaunch(arguments: args, open: memory)
  }

  func testNormalLaunch() {
    let normal = launch([])
    XCTAssertFalse(normal.isUITesting)
    XCTAssertEqual(normal.screen, .items)
    XCTAssertTrue(
      normal.notifier is PhoneNotifier
    )
    XCTAssertEqual(
      normal.defaults, .standard
    )
  }

  func testUITestsPickAScreen() {
    let shown = launch([
      "-uiTesting",
      "-showScreen",
      "settingsOn",
    ])
    XCTAssertTrue(shown.isUITesting)
    XCTAssertEqual(shown.screen, .settingsOn)
    XCTAssertTrue(
      shown.notifier is SilentNotifier
    )
    let isOn = shown.defaults.bool(
      forKey: Reminder.onKey
    )
    XCTAssertTrue(isOn)
    let unknown = launch([
      "-uiTesting", "-showScreen", "nope",
    ])
    XCTAssertEqual(unknown.screen, .items)
  }

  func testSeededScreensGetItems()
    throws {
    let seeded = launch([
      "-uiTesting", "-showScreen", "item",
    ])
    let container = try seeded.store.get()
    let items = try container.mainContext
      .fetch(FetchDescriptor<Item>())
    XCTAssertEqual(
      items.count, SeedData.titles.count
    )
  }

  func testStoreErrorScreenFails() {
    let failed = launch([
      "-uiTesting",
      "-showScreen",
      "storeError",
    ])
    XCTAssertThrowsError(
      try failed.store.get()
    )
  }

  func testJumpsOnlyInUITests() {
    let flag = "-screenJumps"
    XCTAssertFalse(launch([flag]).jumpable)
    XCTAssertFalse(
      launch(["-uiTesting"]).jumpable
    )
    XCTAssertTrue(
      launch(["-uiTesting", flag]).jumpable
    )
  }

  /// A jump leaves the data and settings a
  /// launch on that screen would.
  func testResetMatchesALaunch() throws {
    let app = launch([
      "-uiTesting",
      "-showScreen",
      "settingsOn",
    ])
    let container = try app.store.get()
    let context = container.mainContext
    let all = FetchDescriptor<Item>()
    let defaults = app.defaults
    try withExtendedLifetime(container) {
      try AppLaunch.reset(
        context,
        defaults: defaults,
        for: .item
      )
      let seeded = try context.fetch(all)
      XCTAssertEqual(
        seeded.count, SeedData.titles.count
      )
      XCTAssertFalse(
        defaults.bool(forKey: Reminder.onKey)
      )
      try AppLaunch.reset(
        context,
        defaults: defaults,
        for: .itemsEmpty
      )
      XCTAssertTrue(
        try context.fetch(all).isEmpty
      )
    }
  }

  func testRowsHoldEveryScreen() {
    let rows = ScreenID.rows(of: 4)
    XCTAssertTrue(
      rows.allSatisfy { $0.count <= 4 }
    )
    XCTAssertEqual(
      rows.flatMap(\.self),
      ScreenID.allCases
    )
  }
}
