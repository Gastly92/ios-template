import SwiftUI
import TestSupport
import XCTest

/// Pictures of a screen in light mode, dark
/// mode and large text, compared with the
/// committed images in `__Snapshots__/`
/// next to the test file. A screen that
/// looks different fails until its images
/// are recorded again (see AGENTS.md).
///
/// Before a release the same screens are
/// drawn in each translation, to look at:
/// light and large text, not compared or
/// committed (`run-tests.sh test screens`,
/// docs/LANGUAGES.md).
///
/// Pictures are drawn in the app's window:
/// iOS 26's glass bars only show their real
/// colors there (offscreen, small titles
/// came out white on white).
@MainActor
enum Looks {
  /// An iPhone 13-sized screen.
  private static let phone =
    SwiftUISnapshotLayout.device(
      config: .iPhone13
    )

  /// The same width, three times as tall:
  /// large text runs long, and a phone-sized
  /// picture cut off whatever scrolled past
  /// the bottom.
  private static let tall = {
    let base = ViewImageConfig.iPhone13
    let size = base.size.map {
      CGSize(
        width: $0.width,
        height: $0.height * 3
      )
    }
    return SwiftUISnapshotLayout.device(
      config: ViewImageConfig(
        safeArea: base.safeArea,
        size: size,
        traits: base.traits
      )
    )
  }()

  /// Each look's name, traits and screen.
  /// 2x scale keeps the images small but
  /// readable.
  private static let all = [
    ("light", traits(.light), phone),
    ("dark", traits(.dark), phone),
    (
      "large",
      traits(.light, large: true),
      tall
    ),
  ]

  /// sRGB color: in the app's window images
  /// are otherwise wide color (Display P3),
  /// which compares unreliably once saved.
  /// The text size is always set: left
  /// unset, sizes scaled with text (like
  /// @ScaledMetric) drift from the standard
  /// size.
  private static func traits(
    _ style: UIUserInterfaceStyle,
    large: Bool = false
  ) -> UITraitCollection {
    UITraitCollection {
      $0.userInterfaceStyle = style
      $0.displayScale = 2
      $0.displayGamut = .SRGB
      $0.preferredContentSizeCategory = large
        ? .accessibilityExtraLarge : .large
    }
  }

  /// The language the app shows in this
  /// run: English, or a translation when
  /// `run-tests.sh test screens` draws the
  /// screens with the app launched in it
  /// (docs/LANGUAGES.md).
  private static let shown = Bundle.main
    .preferredLocalizations.first ?? "en"

  /// The language the run asked for.
  private static let asked = Locale
    .preferredLanguages.first ?? "en"

  /// The looks drawn in another language,
  /// to see its text fit; dark only
  /// changes colors.
  private static let translated: Set = [
    "light", "large",
  ]

  /// Where another language's pictures
  /// are saved: set by run-tests.sh, and
  /// what makes a run draw to look at
  /// rather than compare.
  private static let previews = ProcessInfo
    .processInfo
    .environment["SCREEN_PREVIEWS"]

  /// What's wrong with a run that draws a
  /// translation (`folder` set), if
  /// anything: the app, launched in a
  /// language it lacks, shows another
  /// (English), and comparing that with
  /// the English images would pass having
  /// drawn nothing.
  static func fault(
    folder: String?,
    asked: String,
    shown: String
  ) -> String? {
    guard folder != nil,
      !asked.hasPrefix(shown)
    else {
      return nil
    }
    return """
      Asked to draw the screens in \
      \(asked), but the app shows \(shown): \
      it has no \(asked) strings
      """
  }

  /// Compares `view` in every look with its
  /// images, named `<name>-<look>` (e.g.
  /// `counter-dark`). The source location
  /// arguments place the images next to the
  /// calling test. When run-tests.sh draws
  /// a translation, light and large text
  /// are saved to `previews` to look at,
  /// with the language in the name
  /// (`counter-ko-large`), and nothing is
  /// compared.
  static func check<Page: View>(
    _ view: Page,
    named name: String,
    fileID: StaticString = #fileID,
    file: StaticString = #filePath,
    testName: String = #function,
    line: UInt = #line,
    column: UInt = #column
  ) {
    let wrong = fault(
      folder: previews,
      asked: asked,
      shown: shown
    )
    if let wrong {
      XCTFail(wrong, file: file, line: line)
      return
    }
    for (look, traits, layout) in all {
      // Nearly every pixel must match:
      // 0.01% (~130 on a phone) may differ,
      // as runners now and then draw up to
      // ~36 pixels a shade off. 1% (0.99)
      // let a changed date format pass.
      let image = Snapshotting<Page, UIImage>
        .image(
          drawHierarchyInKeyWindow: true,
          precision: 0.9999,
          perceptualPrecision: 0.98,
          layout: layout,
          traits: traits
        )
      guard let folder = previews else {
        assertSnapshot(
          of: view,
          as: image,
          named: "\(name)-\(look)",
          fileID: fileID,
          file: file,
          testName: testName,
          line: line,
          column: column
        )
        continue
      }
      guard translated.contains(look) else {
        continue
      }
      // Always saved; its "recorded" note
      // isn't a failure.
      _ = verifySnapshot(
        of: view,
        as: image,
        named: "\(name)-\(shown)-\(look)",
        record: .all,
        snapshotDirectory: folder,
        testName: testName
      )
    }
  }
}
