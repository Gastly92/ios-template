import SwiftData
import SwiftUI

/// For UI tests (`-screenJumps`): show any
/// screen without a new launch (10-15 s on
/// CI). An invisible, unlabelled toggle in
/// the top leading corner of `ScreenHost`
/// opens a grid of buttons, one a screen,
/// in rows of 10; a tap resets the data and
/// settings for that screen, shows it
/// afresh and closes the grid. Only the
/// toggle stays, small, so a test's own
/// taps (a Back button there) reach the
/// app. Its value names the screen shown
/// and counts the jumps, so a test knows
/// it changed.
struct ScreenJumps: View {
  @Binding var screen: ScreenID
  @Binding var jumps: Int
  let defaults: UserDefaults
  @State private var isOpen = false

  @Environment(\.modelContext)
  private var context

  init(
    screen: Binding<ScreenID>,
    jumps: Binding<Int>,
    defaults: UserDefaults
  ) {
    _screen = screen
    _jumps = jumps
    self.defaults = defaults
  }

  var body: some View {
    VStack(alignment: .leading, spacing: 0) {
      Button {
        isOpen.toggle()
      } label: {
        square
      }
      .testID("jumps")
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

  /// A button for each screen.
  private var grid: some View {
    VStack(spacing: 0) {
      let rows = ScreenID.rows(of: 10)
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
    to target: ScreenID
  ) -> some View {
    Button {
      try? AppLaunch.reset(
        context,
        defaults: defaults,
        for: target
      )
      screen = target
      jumps += 1
      isOpen = false
    } label: {
      square
    }
    .testID("show-\(target.rawValue)")
  }

  /// An invisible 20 pt square that takes
  /// taps (6 pt ones didn't).
  private var square: some View {
    Color.clear
      .frame(width: 20, height: 20)
      .contentShape(.rect)
  }
}
