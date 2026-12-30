#import "LaunchCatch.h"
#import <objc/runtime.h>

typedef void (*Launch)(id, SEL);

/// XCTest's own `launch`, once replaced.
static Launch original;

BOOL LaunchReplacing(
  Class app,
  void (^launch)(id app)
) {
  if (original) {
    return YES;
  }
  SEL name = NSSelectorFromString(@"launch");
  Method method =
    class_getInstanceMethod(app, name);
  if (!method) {
    return NO;
  }
  original =
    (Launch)method_getImplementation(method);
  method_setImplementation(
    method,
    imp_implementationWithBlock(launch)
  );
  return YES;
}

void LaunchCatching(
  id app,
  BOOL (NS_NOESCAPE ^expected)(void)
) {
  @try {
    original(
      app,
      NSSelectorFromString(@"launch")
    );
  } @catch (NSException *error) {
    if (!expected()) {
      @throw;
    }
  }
}
