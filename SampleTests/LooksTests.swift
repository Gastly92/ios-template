import XCTest

/// When `Looks` refuses to draw a
/// translation: the app must show the
/// language the run asked for.
@MainActor
final class LooksTests: XCTestCase {
  private func fault(
    _ asked: String,
    _ shown: String,
    folder: String? = "/tmp/screens/ko"
  ) -> String? {
    Looks.fault(
      folder: folder,
      asked: asked,
      shown: shown
    )
  }

  /// A language the app lacks falls back to
  /// English; comparing that with the
  /// English images passed, with nothing
  /// drawn.
  func testFallbackToEnglishFails() {
    XCTAssertNotNil(fault("ko", "en"))
    XCTAssertNotNil(fault("ko-KR", "ja"))
  }

  func testTheLanguageAskedForDraws() {
    XCTAssertNil(fault("ko", "ko"))
    XCTAssertNil(fault("ko-KR", "ko"))
  }

  /// An ordinary run compares, in English.
  func testComparingNeedsNoLanguage() {
    XCTAssertNil(
      fault("en-US", "en", folder: nil)
    )
  }
}
