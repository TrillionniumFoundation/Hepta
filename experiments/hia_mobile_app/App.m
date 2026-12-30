#import <UIKit/UIKit.h>
#include "probe.h"

@interface CheckView : UIViewController
@property(nonatomic,strong) UITextField *field;
@property(nonatomic,strong) UILabel *status;
@property(nonatomic,strong) UITextView *report;
@property(nonatomic,strong) UIButton *receiptButton;
@end

@implementation CheckView
- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor = UIColor.systemBackgroundColor;
    UILabel *title = [[UILabel alloc] init];
    title.font = [UIFont preferredFontForTextStyle:UIFontTextStyleTitle1];
    title.text = @"HIA  /  Local check";
    UILabel *hint = [[UILabel alloc] init];
    hint.numberOfLines = 0;
    hint.text = @"Enter 16 lowercase hex digits. Only share the receipt if you choose.";
    self.field = [[UITextField alloc] init];
    self.field.borderStyle = UITextBorderStyleRoundedRect;
    self.field.autocapitalizationType = UITextAutocapitalizationTypeNone;
    self.field.autocorrectionType = UITextAutocorrectionTypeNo;
    self.field.spellCheckingType = UITextSpellCheckingTypeNo;
    self.field.placeholder = @"Challenge";
    self.field.text = @HIA_DEFAULT;
    self.status = [[UILabel alloc] init];
    self.status.numberOfLines = 0;
    UIButton *run = [UIButton buttonWithType:UIButtonTypeSystem];
    [run setTitle:@"Run local check" forState:UIControlStateNormal];
    [run addTarget:self action:@selector(check) forControlEvents:UIControlEventTouchUpInside];
    self.receiptButton = [UIButton buttonWithType:UIButtonTypeSystem];
    [self.receiptButton setTitle:@"Copy last receipt" forState:UIControlStateNormal];
    [self.receiptButton addTarget:self action:@selector(putReceiptOnClipboard) forControlEvents:UIControlEventTouchUpInside];
    self.report = [[UITextView alloc] init];
    self.report.editable = NO;
    self.report.selectable = YES;
    self.report.font = [UIFont monospacedSystemFontOfSize:12 weight:UIFontWeightRegular];
    UIStackView *stack = [[UIStackView alloc] initWithArrangedSubviews:
        @[title,hint,self.field,run,self.status,self.receiptButton,self.report]];
    stack.axis = UILayoutConstraintAxisVertical;
    stack.spacing = 10;
    stack.translatesAutoresizingMaskIntoConstraints = NO;
    [self.view addSubview:stack];
    UILayoutGuide *safe = self.view.safeAreaLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
        [stack.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor constant:18],
        [stack.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor constant:-18],
        [stack.topAnchor constraintEqualToAnchor:safe.topAnchor constant:18],
        [stack.bottomAnchor constraintEqualToAnchor:safe.bottomAnchor constant:-12]
    ]];
    [self check];
}
- (void)check {
    [self.field resignFirstResponder];
    NSString *code = self.field.text;
    char result[HIA_CAPACITY];
    BOOL ok = code.length==16 && [code lengthOfBytesUsingEncoding:NSUTF8StringEncoding]==16 &&
              hia_probe(code.UTF8String,result)>0;
    self.status.text = ok ? [@"Passed 9 calls for " stringByAppendingString:code] :
                            @"Invalid challenge or failed local check";
    self.report.text = ok ? [NSString stringWithUTF8String:result] : @"";
    self.receiptButton.enabled = ok;
}
- (void)putReceiptOnClipboard {
    UIPasteboard.generalPasteboard.string = self.report.text;
}
@end

@interface TestScene : UIResponder<UIWindowSceneDelegate>
@property(nonatomic,strong) UIWindow *window;
@end

@implementation TestScene
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session
      options:(UISceneConnectionOptions *)options {
    self.window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    self.window.rootViewController = [[CheckView alloc] init];
    [self.window makeKeyAndVisible];
}
@end

@interface TestApp : UIResponder<UIApplicationDelegate>
@end

@implementation TestApp
- (UISceneConfiguration *)application:(UIApplication *)application
      configurationForConnectingSceneSession:(UISceneSession *)session
      options:(UISceneConnectionOptions *)options {
    UISceneConfiguration *config = [[UISceneConfiguration alloc] initWithName:@"Check" sessionRole:session.role];
    config.delegateClass = TestScene.class;
    return config;
}
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(TestApp.class));
    }
}
