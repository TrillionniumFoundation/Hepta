#import <UIKit/UIKit.h>

extern int hia_run(char *, size_t);

@interface HIAWindow : UIResponder <UIWindowSceneDelegate>
@property(nonatomic, strong) UIWindow *window;
@end

@implementation HIAWindow
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session
      options:(UISceneConnectionOptions *)options {
    if (![scene isKindOfClass:[UIWindowScene class]]) return;
    UIWindow *window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    UIViewController *root = [[UIViewController alloc] init];
    UITextView *summary = [[UITextView alloc] initWithFrame:window.bounds];
    summary.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
    summary.editable = NO;
    summary.selectable = YES;
    summary.font = [UIFont monospacedSystemFontOfSize:15 weight:UIFontWeightRegular];
    summary.backgroundColor = UIColor.systemBackgroundColor;
    summary.textContainerInset = UIEdgeInsetsMake(32, 16, 32, 16);
    char json[2048];
    int result = hia_run(json, sizeof json);
    NSString *report = result == 2 ? @"Report overflow" : [NSString stringWithUTF8String:json];
    NSLog(@"HIA acceptance %@", report);
    summary.textColor = result ? UIColor.systemRedColor : UIColor.labelColor;
    summary.text = [NSString stringWithFormat:@"HIA selector12  %@\n\n%@\n",
                    result ? @"FAIL" : @"PASS", report];
    root.view = summary;
    window.rootViewController = root;
    self.window = window;
    [window makeKeyAndVisible];
}
@end

@interface HIADelegate : UIResponder <UIApplicationDelegate>
@end
@implementation HIADelegate
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(HIADelegate.class));
    }
}
