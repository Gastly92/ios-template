import UIKit

extension URL {
  /// Deletes the image file here if it's
  /// black (`isBlack`), saying whether it
  /// did.
  func deleteIfBlack() throws -> Bool {
    let image = UIImage(
      contentsOfFile: path(
        percentEncoded: false
      )
    )
    guard image?.isBlack == true else {
      return false
    }
    try FileManager.default
      .removeItem(at: self)
    return true
  }
}

extension UIImage {
  /// Whether the image is black all over,
  /// read at 4 × 4 pixels (red, green and
  /// blue; the fourth byte is unused). An
  /// App Store poster never is: it's the
  /// sign of a stalled render
  /// (`AppStoreShots`).
  var isBlack: Bool {
    let side = 4
    guard let source = cgImage,
      let context = CGContext(
        data: nil,
        width: side,
        height: side,
        bitsPerComponent: 8,
        bytesPerRow: side * 4,
        space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo
          .noneSkipLast.rawValue
      )
    else { return false }
    context.draw(
      source,
      in: CGRect(
        x: 0,
        y: 0,
        width: side,
        height: side
      )
    )
    guard let data = context.data else {
      return false
    }
    let bytes = UnsafeBufferPointer(
      start: data.assumingMemoryBound(
        to: UInt8.self
      ),
      count: side * side * 4
    )
    return bytes.indices
      .filter { $0 % 4 != 3 }
      .allSatisfy { bytes[$0] == 0 }
  }
}
