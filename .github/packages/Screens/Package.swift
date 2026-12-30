// swift-tools-version: 6.0
// Shared with every app: CI fetches the
// template's .github at the release an app
// pins into .ci, and the app's project.yml
// lists this package from there, so a
// release bump brings its fixes.
import PackageDescription

let package = Package(
  name: "Screens",
  platforms: [.iOS(.v17)],
  products: [
    // For the app: hidden buttons that
    // show any screen (`screenJumps`).
    .library(
      name: "ScreenJumps",
      targets: ["ScreenJumps"]
    ),
    // For UI tests: `ScreenJumping` and
    // `LocalizationCheck`.
    .library(
      name: "ScreenTests",
      targets: ["ScreenTests"]
    ),
    // For unit tests: App Store
    // screenshots (`Poster`).
    .library(
      name: "Posters",
      targets: ["Posters"]
    ),
  ],
  targets: [
    .target(name: "ScreenJumps"),
    .target(
      name: "ScreenTests",
      dependencies: ["LaunchCatch"]
    ),
    // Objective-C, to catch what XCTest
    // throws when a launch fails.
    .target(name: "LaunchCatch"),
    .target(name: "Posters"),
  ]
)
