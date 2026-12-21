import SwiftUI

public extension View {
  /// For UI tests (`-screenJumps`): shows
  /// any screen without a new launch (10-15
  /// s on CI). When `isOn`, an invisible,
  /// unlabelled toggle in the top leading
  /// corner opens a grid of buttons, one a
  /// screen, in rows of 10; a tap calls
  /// `reset` (the app sets its data and
  /// settings up as a launch on that screen
  /// would), shows the screen and closes
  /// the grid. The view is built afresh on
  /// each jump (its `id` names the screen
  /// and the count), so no state carries
  /// over. Only the toggle stays, small, so
  /// a test's own taps (a Back button
  /// there) reach the app. Its value names
  /// the screen shown and counts the jumps,
  /// so a test knows it changed.
  func screenJumps<Screen: Jumpable>(
    _ isOn: Bool,
    screen: Binding<Screen>,
    jumps: Binding<Int>,
    reset: @escaping @MainActor (Screen)
      -> Void
  ) -> some View {
    let shown = screen.wrappedValue.rawValue
    let count = jumps.wrappedValue
    return id("\(shown) \(count)")
      .overlay(alignment: .topLeading) {
        if isOn {
          JumpGrid(
            screen: screen,
            jumps: jumps,
            reset: reset
          )
        }
      }
  }
}

/// A screen list an app can jump around:
/// its `ScreenID` (declared `Sendable`
/// in its own file, which Swift needs).
public protocol Jumpable: CaseIterable,
  Hashable, RawRepresentable<String>,
  Sendable {}

/// The toggle and its grid (`screenJumps`).
struct JumpGrid<Screen: Jumpable>: View {
  @Binding var screen: Screen
  @Binding var jumps: Int
  let reset: @MainActor (Screen) -> Void
  @State private var isOpen = false

  init(
    screen: Binding<Screen>,
    jumps: Binding<Int>,
    reset: @escaping @MainActor (Screen)
      -> Void
  ) {
    _screen = screen
    _jumps = jumps
    self.reset = reset
  }

  var body: some View {
    VStack(alignment: .leading, spacing: 0) {
      Button {
        isOpen.toggle()
      } label: {
        square
      }
      .accessibilityIdentifier("jumps")
      .accessibilityValue(
        Text(verbatim: shown)
      )
      if isOpen { grid }
    }
  }

  /// The screen shown, and how many jumps
  /// so far.
  private var shown: String {
    "\(screen.rawValue) \(jumps)"
  }

  /// A button for each screen, in rows of
  /// 10.
  private var grid: some View {
    let all = Array(Screen.allCases)
    let rows = stride(
      from: 0, to: all.count, by: 10
    ).map { start in
      let end = min(start + 10, all.count)
      return Array(all[start..<end])
    }
    return VStack(spacing: 0) {
      ForEach(rows, id: \.self) { row in
        HStack(spacing: 0) {
          ForEach(row, id: \.self) {
            jump(to: $0)
          }
        }
      }
    }
  }

  /// The hidden button that shows `target`.
  private func jump(
    to target: Screen
  ) -> some View {
    Button {
      reset(target)
      screen = target
      jumps += 1
      isOpen = false
    } label: {
      square
    }
    .accessibilityIdentifier(
      "show-\(target.rawValue)"
    )
  }

  /// An invisible 20 pt square that takes
  /// taps (6 pt ones didn't).
  private var square: some View {
    Color.clear
      .frame(width: 20, height: 20)
      .contentShape(.rect)
  }
}
