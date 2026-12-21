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
  /// and a count), so no state carries
  /// over. Only the toggle stays, small, so
  /// a test's own taps (a Back button
  /// there) reach the app. Its value names
  /// the screen shown and counts the jumps,
  /// so a test knows it changed.
  func screenJumps<Screen: Jumpable>(
    _ isOn: Bool,
    screen: Binding<Screen>,
    reset: @escaping @MainActor (Screen)
      -> Void
  ) -> some View {
    modifier(
      Jumps(
        isOn: isOn,
        screen: screen,
        reset: reset
      )
    )
  }
}

/// A screen list an app can jump around:
/// its `ScreenID` (declared `Sendable`
/// in its own file, which Swift needs).
public protocol Jumpable: CaseIterable,
  Hashable, RawRepresentable<String>,
  Sendable {}

/// Runs a jump (`screenJumps`): takes the
/// screen down first, so `reset` changes
/// nothing a live view observes (a
/// setting's change would run its
/// handler), then shows the new one,
/// counting jumps so jumping to the screen
/// already shown rebuilds it too.
struct Jumps<Screen: Jumpable>:
  ViewModifier {
  let isOn: Bool
  @Binding var screen: Screen
  let reset: @MainActor (Screen) -> Void
  @State private var count = 0
  /// The screen being jumped to, while the
  /// old one is down.
  @State private var target: Screen?

  init(
    isOn: Bool,
    screen: Binding<Screen>,
    reset: @escaping @MainActor (Screen)
      -> Void
  ) {
    self.isOn = isOn
    _screen = screen
    self.reset = reset
  }

  func body(content: Content) -> some View {
    page(content)
      .overlay(alignment: .topLeading) {
        if isOn {
          JumpGrid(shown: shown) {
            target = $0
          }
        }
      }
  }

  /// The screen shown, and the jumps so
  /// far.
  private var shown: String {
    "\(screen.rawValue) \(count)"
  }

  /// The screen, or nothing mid-jump.
  @ViewBuilder
  private func page(
    _ content: Content
  ) -> some View {
    if let target {
      Color.clear.task {
        reset(target)
        screen = target
        count += 1
        self.target = nil
      }
    } else {
      content.id(shown)
    }
  }
}

/// The toggle and its grid (`screenJumps`).
/// The toggle's value is `shown`: the
/// screen and the jumps so far.
struct JumpGrid<Screen: Jumpable>: View {
  let shown: String
  let jump: @MainActor (Screen) -> Void
  @State private var isOpen = false

  init(
    shown: String,
    jump: @escaping @MainActor (Screen)
      -> Void
  ) {
    self.shown = shown
    self.jump = jump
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
            button(for: $0)
          }
        }
      }
    }
  }

  /// The hidden button that shows `target`.
  private func button(
    for target: Screen
  ) -> some View {
    Button {
      isOpen = false
      jump(target)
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
