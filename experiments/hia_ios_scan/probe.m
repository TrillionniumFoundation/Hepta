#import <UIKit/UIKit.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct function {
    uint64_t (*fn)(const uint8_t *,uint64_t);
    const uint8_t *text;
    unsigned size, extent;
    int byte;
};
#include "table.h"

static int inspect(uint8_t *buf, unsigned seed) {
    for (unsigned i=0;i<1048576;i++)
        buf[i] = (uint8_t)((i*73u + (i>>9) + 17u*seed) ^ (i>>5));
    unsigned checks=0;
    for (unsigned k=0;k<sizeof functions / sizeof *functions;k++) {
        struct function f = functions[k];
        if (memcmp((const void *)f.fn, f.text, f.size)) return -100-(int)k;
        unsigned probes[] = {0,1,7,16,127,128,129,32640,f.extent-1,f.extent};
        for (unsigned i=0;i<sizeof probes/sizeof *probes;i++) {
            unsigned n = probes[i], sum = 0;
            if (n<=f.extent) {
                for (unsigned j=0;j<n;j++)
                    sum += f.byte<0 ? (buf[j]&192u)!=128u : buf[j]==f.byte;
            }
            uint64_t expected=n<=f.extent ? (uint64_t)sum : 1ull<<32;
            if (f.fn(buf,n)!=expected) return -200-(int)(10*k+i);
            checks++;
        }
        if (f.fn(NULL,0)!=0 || f.fn(NULL,1)!=(2ull<<32) ||
            f.fn(NULL,(uint64_t)f.extent+1)!=(1ull<<32)) return -500-(int)k;
        checks+=3;
        if (memcmp((const void *)f.fn,f.text,f.size)) return -600-(int)k;
    }
    return (int)checks;
}

@interface ProbeDelegate : UIResponder <UIApplicationDelegate>
@property (nonatomic, strong) UIWindow *window;
@end

@implementation ProbeDelegate
- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    (void)application;
    (void)options;
    unsigned runs = 0;
    uint8_t *storage = malloc(1048577);
    if (storage) {
        for (unsigned i = 0; i < 4; i++) {
            if (inspect(storage + (i & 1), 17 + i) != 234) break;
            runs++;
        }
        free(storage);
    }
    NSString *message = runs == 4 ? @"HIA  936 / 936" : @"HIA  failed";
    printf("HIA_IOS_SCAN %u %u\n", runs, runs * 234);
    fflush(stdout);
    UIViewController *view = [UIViewController new];
    UILabel *label = [UILabel new];
    label.text = message;
    label.textAlignment = NSTextAlignmentCenter;
    label.textColor = UIColor.labelColor;
    label.backgroundColor = UIColor.systemBackgroundColor;
    view.view = label;
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    self.window.rootViewController = view;
    [self.window makeKeyAndVisible];
    return YES;
}
@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(ProbeDelegate.class));
    }
}
