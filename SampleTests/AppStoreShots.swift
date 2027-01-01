import Posters
import SwiftUI
import TestSupport
import XCTest

/// One App Store screenshot: a screen of the
/// app with a caption over it.
struct Shot {
  let name: String
  let caption: String
  let dark: Bool
  let view: AnyView

  /// `view` (e.g. a `ScreenHost` with sample
  /// data) under `caption`, saved as
  /// `name`, in dark mode if `dark`.
  /// Captions are short phrases that add to
  /// the picture.
  init(
    name: String,
    caption: String,
    view: some View,
    dark: Bool = false
  ) {
    self.name = name
    self.caption = caption
    self.dark = dark
    self.view = AnyView(view)
  }
}

/// The App Store screenshots: each `Shot`'s
/// screen drawn on each phone (a 6.9-inch
/// iPhone and the iPhone Duo open:
/// `PosterPhone`), framed and captioned
/// (`Poster`, from the template's `Screens`
/// package), and saved at the sizes App
/// Store Connect takes for that phone.
/// Recorded and compared like the other
/// snapshots; the images in
/// `__Snapshots__/` are the ones to upload.
@MainActor
enum AppStoreShots {
  /// A shot on `phone`, framed in `colors`.
  private struct Page {
    let shot: Shot
    let colors: [Color]
    let phone: PosterPhone
  }

  /// Records or compares every shot, on a
  /// background gradient of `colors` (top
  /// to bottom), and checks each saved file
  /// is one App Store Connect takes.
  static func check(
    _ shots: [Shot],
    colors: [Color],
    fileID: StaticString = #fileID,
    file: StaticString = #filePath,
    testName: String = #function,
    line: UInt = #line,
    column: UInt = #column
  ) throws {
    for shot in shots {
      for phone in PosterPhone.all {
        let page = Page(
          shot: shot,
          colors: colors,
          phone: phone
        )
        for size in phone.sizes {
          let name = shot.name + size.suffix
          assertSnapshot(
            of: page,
            as: poster(size),
            named: name,
            fileID: fileID,
            file: file,
            testName: testName,
            line: line,
            column: column
          )
          let png = PosterFile.url(
            named: name,
            file: file,
            caller: testName
          )
          try verify(
            name, at: png, size: size
          )
        }
      }
    }
  }

  /// Fails on a saved image App Store
  /// Connect wouldn't take at `size`, and
  /// deletes it, so CI never commits one.
  static func verify(
    _ name: String,
    at png: URL,
    size: PosterSize
  ) throws {
    let problems = try PosterFile
      .problems(at: png, size: size)
    for problem in problems {
      XCTFail("\(name): \(problem)")
    }
    if !problems.isEmpty {
      try FileManager.default
        .removeItem(at: png)
    }
  }

  /// `poster`; if it couldn't be drawn, a
  /// failure, and a dot in its place that
  /// passes no comparison and that
  /// `verify` refuses.
  static func drawn(
    _ poster: UIImage?
  ) -> UIImage {
    if let poster {
      return poster
    }
    XCTFail("The poster couldn't be drawn")
    let dot = CGRect(
      x: 0, y: 0, width: 1, height: 1
    )
    return UIGraphicsImageRenderer(
      bounds: dot
    )
    .image { $0.fill(dot) }
  }

  /// `style`, standard text, 3x, sRGB.
  private static func traits(
    dark: Bool
  ) -> UITraitCollection {
    UITraitCollection {
      $0.userInterfaceStyle = dark
        ? .dark : .light
      $0.displayScale = 3
      $0.displayGamut = .SRGB
      $0.preferredContentSizeCategory =
        .large
    }
  }

  /// `phone`'s screen with its safe area,
  /// drawn in the app's window like the
  /// snapshots, compared as strictly.
  private static func screen(
    dark: Bool,
    on phone: PosterPhone = .iPhone
  ) -> Snapshotting<AnyView, UIImage> {
    let look = traits(dark: dark)
    return .image(
      drawHierarchyInKeyWindow: true,
      precision: 0.9999,
      perceptualPrecision: 0.98,
      layout: .device(
        config: ViewImageConfig(
          safeArea: phone.safeArea,
          size: phone.screen,
          traits: look
        )
      ),
      traits: look
    )
  }

  /// Draws the screen, then the `Poster`
  /// around it at `size`.
  private static func poster(
    _ size: PosterSize
  ) -> Snapshotting<Page, UIImage> {
    Snapshotting(
      pathExtension: "png",
      diffing: screen(dark: false).diffing
    ) { page in
      let shot = page.shot
      let draw = screen(
        dark: shot.dark,
        on: page.phone
      )
      return draw.snapshot(shot.view)
        .map { framed($0, page, size) }
    }
  }

  /// `image` in its poster at `size`.
  private static func framed(
    _ image: UIImage,
    _ page: Page,
    _ size: PosterSize
  ) -> UIImage {
    let poster = Poster(
      caption: page.shot.caption,
      screen: image,
      dark: page.shot.dark,
      colors: page.colors.map {
        UIColor($0)
      },
      phone: page.phone
    )
    return drawn(poster.image(size))
  }
}
