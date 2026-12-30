#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

/// From now on, `[app launch]` on any
/// instance of `app` (`XCUIApplication`)
/// runs `launch` with it instead: an app's
/// own `app.launch()` gets the package's,
/// with no change to the app. The first
/// call counts, later ones do nothing.
/// False if there's no `launch` to replace.
BOOL LaunchReplacing(
  Class app,
  void (^launch)(id app)
);

/// Runs XCTest's own `launch` on `app` (an
/// `XCUIApplication`), the one that
/// `LaunchReplacing` replaced. When a launch
/// fails, XCTest records the failure, then
/// throws an exception to end the test,
/// whatever `continueAfterFailure` says and
/// even if the failure was expected: the
/// test then passes, its checks never run.
/// Swift can't catch it. This does, and
/// returns, if `expected`, asked then, says
/// the test may go on. Otherwise it throws
/// it on, which ends the test as XCTest
/// meant to.
void LaunchCatching(
  id app,
  BOOL (NS_NOESCAPE ^expected)(void)
);

NS_ASSUME_NONNULL_END
