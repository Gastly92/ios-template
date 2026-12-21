import SwiftData
import SwiftUI

/// Shows one screen (`ScreenID`): where the
/// app starts, and each screen state UI and
/// snapshot tests open directly.
struct ScreenHost: View {
  /// What the store-error screen shows in
  /// snapshots (UI tests open it through
  /// the real failure, in `AppLaunch`).
  private static let error =
    CocoaError(.fileWriteOutOfSpace)
      .localizedDescription

  @State private var screen: ScreenID
  /// Counts jumps, so jumping to the screen
  /// already shown builds it afresh too.
  @State private var jumps = 0
  let notifier: any Notifier
  let defaults: UserDefaults
  /// For UI tests: hidden buttons, one a
  /// screen, that show it afresh without
  /// relaunching the app (`ScreenJumps`).
  let jumpable: Bool

  init(
    screen: ScreenID,
    notifier: any Notifier,
    defaults: UserDefaults,
    jumpable: Bool
  ) {
    _screen = State(initialValue: screen)
    self.notifier = notifier
    self.defaults = defaults
    self.jumpable = jumpable
  }

  var body: some View {
    // Built afresh on each jump, so no
    // state carries over.
    page
      .id("\(screen.rawValue) \(jumps)")
      .overlay(alignment: .topLeading) {
        if jumpable {
          ScreenJumps(
            screen: $screen,
            jumps: $jumps,
            defaults: defaults
          )
        }
      }
  }

  /// The screen's view.
  @ViewBuilder
  private var page: some View {
    switch screen {
    case .items, .itemsEmpty:
      NavigationStack {
        ItemListView(
          notifier: notifier,
          defaults: defaults
        )
      }
    case .item:
      NavigationStack {
        FirstItem()
      }
    case .settings, .settingsOn:
      NavigationStack {
        SettingsView(
          notifier: notifier,
          defaults: defaults
        )
      }
    case .storeError:
      StoreErrorView(details: Self.error)
    }
  }
}

/// The first sample item's screen.
private struct FirstItem: View {
  @Query(sort: \Item.created)
  private var items: [Item]

  var body: some View {
    ForEach(items.prefix(1)) {
      ItemView(item: $0)
    }
  }
}
