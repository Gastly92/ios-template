import UIKit

/// A phone `Poster` frames: its screen in
/// points, its safe area, what's drawn
/// over the screen, and the sizes App
/// Store Connect takes for it.
public struct PosterPhone: Sendable {
  /// A 6.9-inch iPhone (e.g. 17 Pro Max),
  /// saved at `PosterSize.all`.
  public static let iPhone = Self(
    screen: CGSize(width: 440, height: 956),
    sizes: PosterSize.all,
    top: 62,
    bottom: 34,
    corner: 56,
    island: true
  )

  /// The iPhone Duo open: its inner
  /// screen, at the one size App Store
  /// Connect's Duo slot takes. Apple
  /// publishes no safe area, so it is a
  /// Dynamic Island iPhone's; where its
  /// island sits isn't known, so none is
  /// drawn.
  public static let duo = Self(
    screen: CGSize(width: 669, height: 951),
    sizes: [
      PosterSize(
        suffix: "-duo",
        width: 2007,
        height: 2853
      ),
    ],
    top: 62,
    bottom: 34,
    corner: 55,
    island: false
  )

  /// Every phone an app's screenshots are
  /// drawn for.
  public static let all = [iPhone, duo]

  /// The screen to picture, in points.
  public let screen: CGSize
  /// The sizes its posters are saved at.
  public let sizes: [PosterSize]

  /// The safe area's top and bottom.
  let top: CGFloat
  let bottom: CGFloat
  /// The screen's corner radius.
  let corner: CGFloat
  /// Whether a Dynamic Island is drawn.
  let island: Bool

  /// The screen's safe area, to draw the
  /// app's screen with.
  public var safeArea: UIEdgeInsets {
    UIEdgeInsets(
      top: top,
      left: 0,
      bottom: bottom,
      right: 0
    )
  }
}
