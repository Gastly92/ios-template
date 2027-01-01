import Foundation

/// A size App Store Connect takes, in
/// pixels, and what it adds to the image's
/// name. A `PosterPhone` lists its own.
public struct PosterSize: Sendable {
  /// Large (6.9-inch, e.g. 17 Pro Max) and
  /// medium (6.3-inch, e.g. 17 Pro, the one
  /// App Store Connect requires).
  public static let all = [
    Self(
      suffix: "",
      width: 1320,
      height: 2868
    ),
    Self(
      suffix: "-medium",
      width: 1206,
      height: 2622
    ),
  ]

  /// Added to a shot's name.
  public let suffix: String
  /// In pixels.
  public let width: Int
  /// In pixels.
  public let height: Int
}

/// A poster's saved image.
public enum PosterFile {
  /// Where SnapshotTesting saves image
  /// `name` of the calling function
  /// `caller` in source `file`: beside it,
  /// in `__Snapshots__/<file's name>/`, as
  /// `<caller>.<name>.png`.
  public static func url(
    named name: String,
    file: StaticString,
    caller: String
  ) -> URL {
    let source = URL(filePath: "\(file)")
    let folder = source
      .deletingPathExtension()
      .lastPathComponent
    let function = caller.prefix {
      $0 != "("
    }
    return source
      .deletingLastPathComponent()
      .appending(path: "__Snapshots__")
      .appending(path: folder)
      .appending(
        path: "\(function).\(name).png"
      )
  }

  /// What's wrong with the image saved at
  /// `png` for App Store Connect, which
  /// takes `size` in 8-bit RGB (read from
  /// the PNG's header); empty if nothing.
  public static func problems(
    at png: URL,
    size: PosterSize
  ) throws -> [String] {
    let data = try Data(contentsOf: png)
    let head = [UInt8](data.prefix(26))
    guard head.count == 26 else {
      return ["not a PNG"]
    }
    func number(at start: Int) -> Int {
      head[start..<start + 4].reduce(0) {
        $0 << 8 | Int($1)
      }
    }
    let found = [
      number(at: 16),
      number(at: 20),
      // 8 bits a channel; color type 2 is
      // RGB (6 would be RGB with alpha).
      Int(head[24]),
      Int(head[25]),
    ]
    let wanted = [
      size.width, size.height, 8, 2,
    ]
    let names = [
      "width", "height", "bit depth",
      "color type",
    ]
    return names.indices
      .filter { found[$0] != wanted[$0] }
      .map {
        "\(names[$0]) \(found[$0]),"
          + " not \(wanted[$0])"
      }
  }
}
