#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

/// Calls `launch` on `app` (an
/// `XCUIApplication`). When a launch fails,
/// XCTest records it, then throws to end
/// the test, whatever its
/// `continueAfterFailure`. Swift can't
/// catch that: the test just ends, and
/// passes if the failure was expected. So
/// this does, and returns, if `expected`
/// says the failure recorded is one to go
/// on from. Otherwise it throws it on.
void LaunchCatching(
  id app,
  BOOL (NS_NOESCAPE ^expected)(void)
);

NS_ASSUME_NONNULL_END
