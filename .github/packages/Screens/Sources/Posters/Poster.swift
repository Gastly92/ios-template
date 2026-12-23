import UIKit

/// An App Store screenshot: a caption on a
/// gradient, over a screen of the app in a
/// phone frame with a 9:41 status bar.
/// Drawn with Core Graphics, on the CPU:
/// SwiftUI's `ImageRenderer` now and then
/// stalled on CI's GPU-less runners and
/// gave an all-black image.
@MainActor
public struct Poster {
  /// The size, in points, of the screen to
  /// picture: an iPhone Pro Max.
  public static let screenSize = CGSize(
    width: 440,
    height: 956
  )

  private let caption: String
  private let screen: UIImage
  private let dark: Bool
  private let colors: [UIColor]

  /// The status and home bars' color.
  private var ink: UIColor {
    dark ? .white : .black
  }

  /// `screen`, as drawn on a phone of
  /// `screenSize`, under `caption` (a short
  /// phrase that adds to the picture), on
  /// a gradient of `colors`, top to bottom
  /// (pick ones white text reads well on).
  /// `dark` for a screen in dark mode: a
  /// white status bar and home bar.
  public init(
    caption: String,
    screen: UIImage,
    dark: Bool,
    colors: [UIColor]
  ) {
    self.caption = caption
    self.screen = screen
    self.dark = dark
    self.colors = colors
  }

  /// The poster at `size`, with no alpha
  /// channel (App Store Connect turns those
  /// down); nil only if no bitmap could be
  /// made.
  public func image(
    _ size: PosterSize
  ) -> UIImage? {
    let space = CGColorSpace(
      name: CGColorSpace.sRGB
    )
    guard let space,
      let context = CGContext(
        data: nil,
        width: size.width,
        height: size.height,
        bitsPerComponent: 8,
        bytesPerRow: 0,
        space: space,
        bitmapInfo: CGImageAlphaInfo
          .noneSkipLast.rawValue
      )
    else { return nil }
    // UIKit's coordinates: points from the
    // top left, whatever the size in
    // pixels (the two sizes' shapes differ
    // by 0.07%).
    let page = Layout.page
    context.translateBy(
      x: 0,
      y: CGFloat(size.height)
    )
    context.scaleBy(
      x: CGFloat(size.width) / page.width,
      y: -CGFloat(size.height) / page.height
    )
    context.interpolationQuality = .high
    UIGraphicsPushContext(context)
    draw(in: context)
    UIGraphicsPopContext()
    guard let drawn = context.makeImage()
    else { return nil }
    return UIImage(
      cgImage: drawn,
      scale: 3,
      orientation: .up
    )
  }

  private func draw(in context: CGContext) {
    drawBackground(in: context)
    drawCaption()
    let frame = Layout.frame
    context.saveGState()
    context.translateBy(
      x: frame.minX,
      y: frame.minY
    )
    context.scaleBy(
      x: Layout.scale,
      y: Layout.scale
    )
    drawPhone(in: context)
    context.restoreGState()
  }

  private func drawBackground(
    in context: CGContext
  ) {
    let page = Layout.page
    context.setFillColor(
      (colors.first ?? .black).cgColor
    )
    context.fill(page)
    let all = colors.map(\.cgColor)
    let gradient = CGGradient(
      colorsSpace: nil,
      colors: all as CFArray,
      locations: nil
    )
    guard let gradient else {
      return
    }
    context.drawLinearGradient(
      gradient,
      start: .zero,
      end: CGPoint(x: 0, y: page.height),
      options: []
    )
  }

  /// The caption, centered in the space
  /// above the phone.
  private func drawCaption() {
    let style = NSMutableParagraphStyle()
    style.alignment = .center
    let text = NSAttributedString(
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
    let width = Layout.page.width
      - 2 * Layout.margin
    let wraps: NSStringDrawingOptions = [
      .usesLineFragmentOrigin,
      .usesFontLeading,
    ]
    let needed = text.boundingRect(
      with: CGSize(
        width: width,
        height: .greatestFiniteMagnitude
      ),
      options: wraps,
      context: nil
    )
    let height = ceil(needed.height)
    let above = Layout.frame.minY
    text.draw(
      with: CGRect(
        x: Layout.margin,
        y: (above - height) / 2,
        width: width,
        height: height
      ),
      options: wraps,
      context: nil
    )
  }

  /// The phone at full size, from its top
  /// left: a black bezel, the screen with
  /// its status and home bars, and a grey
  /// rim like the metal edge (so it shows
  /// around a dark screen).
  private func drawPhone(
    in context: CGContext
  ) {
    let body = Layout.body
    context.setFillColor(
      UIColor.black.cgColor
    )
    context.addPath(Layout.round(body, 70))
    context.fillPath()

    let glass = Layout.glass
    context.saveGState()
    context.addPath(Layout.round(glass, 56))
    context.clip()
    screen.draw(in: glass)
    drawStatusBar(in: context)
    let bar = CGRect(
      x: glass.midX - 75,
      y: glass.maxY - 13,
      width: 150,
      height: 5
    )
    context.setFillColor(ink.cgColor)
    context.addPath(Layout.round(bar, 2.5))
    context.fillPath()
    context.restoreGState()

    let rim = body.insetBy(dx: 2, dy: 2)
    context.setStrokeColor(
      UIColor.gray.cgColor
    )
    context.setLineWidth(4)
    context.addPath(Layout.round(rim, 68))
    context.strokePath()
  }

  /// A tidy status bar, as in Apple's own
  /// pictures: 9:41, full signal and
  /// battery, either side of the Dynamic
  /// Island.
  private func drawStatusBar(
    in context: CGContext
  ) {
    let glass = Layout.glass
    let island = CGRect(
      x: glass.midX - 63,
      y: glass.minY + 11,
      width: 126,
      height: 37
    )
    context.setFillColor(
      UIColor.black.cgColor
    )
    context.addPath(
      Layout.round(island, 18.5)
    )
    context.fillPath()

    let font = UIFont.systemFont(
      ofSize: 17,
      weight: .semibold
    )
    let time = NSAttributedString(
      string: "9:41",
      attributes: [
        .font: font,
        .foregroundColor: ink,
      ]
    )
    let clock = time.size()
    let left = (glass.minX + island.minX) / 2
    time.draw(
      at: CGPoint(
        x: left - clock.width / 2,
        y: island.midY - clock.height / 2
      )
    )

    drawIcons(font: font, around: island)
  }

  /// Signal, Wi-Fi and battery, centered
  /// between the island and the edge.
  private func drawIcons(
    font: UIFont,
    around island: CGRect
  ) {
    let glass = Layout.glass
    let icons = Layout.icons.compactMap {
      UIImage(
        systemName: $0,
        withConfiguration:
          UIImage.SymbolConfiguration(
            font: font
          )
      )?
      .withTintColor(
        ink,
        renderingMode: .alwaysOriginal
      )
    }
    let gaps = CGFloat(icons.count - 1)
      * Layout.gap
    let total = icons
      .map(\.size.width)
      .reduce(gaps, +)
    let right =
      (island.maxX + glass.maxX) / 2
    var start = right - total / 2
    for icon in icons {
      icon.draw(
        at: CGPoint(
          x: start,
          y: island.midY
            - icon.size.height / 2
        )
      )
      start += icon.size.width + Layout.gap
    }
  }
}

/// Where a poster's parts go, in points.
@MainActor
private enum Layout {
  /// The whole poster.
  static let page = CGRect(
    origin: .zero,
    size: Poster.screenSize
  )

  /// The caption's space either side.
  static let margin: CGFloat = 32

  /// The phone's size on the poster.
  static let scale: CGFloat = 0.76

  /// The phone at full size: its screen
  /// and a bezel of 14.
  static let body = CGRect(
    x: 0,
    y: 0,
    width: 468,
    height: 984
  )

  /// The screen within `body`.
  static let glass = body.insetBy(
    dx: 14,
    dy: 14
  )

  /// The phone on the poster: centered, 40
  /// from the bottom.
  static let frame = CGRect(
    x: (page.width - wide) / 2,
    y: page.height - 40 - tall,
    width: wide,
    height: tall
  )

  private static let wide =
    body.width * scale
  private static let tall =
    body.height * scale

  /// The status bar's symbols.
  static let icons = [
    "cellularbars",
    "wifi",
    "battery.100percent",
  ]

  /// The space between two symbols.
  static let gap: CGFloat = 6

  /// `rect` with corners of `radius`.
  static func round(
    _ rect: CGRect,
    _ radius: CGFloat
  ) -> CGPath {
    CGPath(
      roundedRect: rect,
      cornerWidth: radius,
      cornerHeight: radius,
      transform: nil
    )
  }
}
