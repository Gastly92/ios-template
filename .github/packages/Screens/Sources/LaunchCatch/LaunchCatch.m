#import "LaunchCatch.h"

/// `XCUIApplication`'s own `launch`, called
/// without linking XCTest here.
@protocol Launching
- (void)launch;
@end

void LaunchCatching(
  id app,
  BOOL (NS_NOESCAPE ^expected)(void)
) {
  @try {
    [(id<Launching>)app launch];
  } @catch (NSException *error) {
    if (!expected()) {
      @throw;
    }
  }
}
