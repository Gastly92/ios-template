import UIKit

/// A poster's caption: white, bold and
/// centered, on as many lines as it needs.
@MainActor
struct Caption {
  private static let wraps:
    NSStringDrawingOptions = [
      .usesLineFragmentOrigin,
      .usesFontLeading,
    ]

  /// Room for any caption on one line.
  private static let endless =
    CGFloat.greatestFiniteMagnitude

  private let text: NSAttributedString

  init(_ caption: String) {
    let style = NSMutableParagraphStyle()
    style.alignment = .center
    text = NSAttributedString(
      string: caption,
      attributes: [
        .font: UIFont.systemFont(
          ofSize: 34,
          weight: .bold
        ),
        .foregroundColor: UIColor.white,
        .paragraphStyle: style,
      ]
    )
  }

  /// The width to draw in, at most `full`,
  /// for even lines: the narrowest that
  /// takes no more lines than `full` does.
  /// At `full` the first line fills up and
  /// can leave one word on the last. A
  /// caption that fits on one line, or has
  /// line breaks of its own, keeps `full`.
  func evenWidth(
    within full: CGFloat
  ) -> CGFloat {
    let tall = height(full)
    guard !text.string.contains("\n"),
      tall > height(Self.endless)
    else { return full }
    // No narrower than the longest word,
    // which would be cut in two.
    let longest = text.string
      .split(separator: " ")
      .map { Self(String($0)).width }
      .max() ?? full
    var even = full
    while even - 2 >= longest,
      height(even - 2) <= tall {
      even -= 2
    }
    return even
  }

  /// The height of its lines, wrapped at
  /// `width`.
  func height(_ width: CGFloat) -> CGFloat {
    ceil(size(within: width).height)
  }

  /// The width of it all on one line.
  var width: CGFloat {
    ceil(size(within: Self.endless).width)
  }

  func draw(in rect: CGRect) {
    text.draw(
      with: rect,
      options: Self.wraps,
      context: nil
    )
  }

  private func size(
    within width: CGFloat
  ) -> CGSize {
    text.boundingRect(
      with: CGSize(
        width: width,
        height: Self.endless
      ),
      options: Self.wraps,
      context: nil
    )
    .size
  }
}
