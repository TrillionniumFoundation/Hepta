#import "HiaLan.h"
#import <UIKit/UIKit.h>
#import <objc/runtime.h>
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <string.h>

static UIWindow *mainWindow;
static UIWindowScene *mainScene;
static UILabel *statusLabel;
static UITextView *pairingView;
static NSTimer *statusTimer;
static NSDictionary *privateSession;
static BOOL storeOpen=NO;
static NSString *lastError;

static HIA_HOST uint32_t addressHostOrder(uint32_t value) {return __builtin_bswap32(value);}
static HIA_HOST CGRect hostFrame(CGFloat x,CGFloat y,CGFloat width,CGFloat height) {
    return (CGRect){{x,y},{width,height}};
}
static HIA_HOST NSString *selectedAddress(void) {
    struct ifaddrs *interfaces=NULL;if(getifaddrs(&interfaces))return nil;
    NSString *chosen=nil;
    for(struct ifaddrs *p=interfaces;p;p=p->ifa_next){
        if(!p->ifa_addr || p->ifa_addr->sa_family!=AF_INET || !(p->ifa_flags&IFF_UP) ||
           (p->ifa_flags&IFF_LOOPBACK) || strcmp(p->ifa_name,"en0"))continue;
        struct in_addr a=((struct sockaddr_in*)p->ifa_addr)->sin_addr;uint32_t h=addressHostOrder(a.s_addr);
        if(!((h>>24)==10 || (h>>20)==0xac1 || (h>>16)==0xc0a8))continue;
        char text[INET_ADDRSTRLEN];if(inet_ntop(AF_INET,&a,text,sizeof(text)))chosen=[NSString stringWithUTF8String:text];
    }
    freeifaddrs(interfaces);return chosen;
}
static HIA_HOST void refresh(void) {
    NSError *error=nil;NSDictionary *snapshot=storeOpen?HIALanSnapshot(&error):nil;
    BOOL active=mainScene && mainScene.activationState==UISceneActivationStateForegroundActive;
    BOOL live=active && [snapshot[@"listener_running"] boolValue] && [snapshot[@"session_enabled"] boolValue] &&
        [snapshot[@"remaining_ns"] unsignedLongLongValue]>0;
    UIApplication.sharedApplication.idleTimerDisabled=live;
    statusLabel.text=[NSString stringWithFormat:@"Direct native HIA SHA-256\n%@\nRemaining: %.0f s · retained requests: %@\n%@",
        snapshot[@"status"]?:@"UNAVAILABLE",[snapshot[@"remaining_ns"] doubleValue]/1e9,
        snapshot[@"retained_requests"]?:@0,lastError?:error.localizedDescription?:@""];
    if(active && privateSession && live){
        NSData *raw=[NSJSONSerialization dataWithJSONObject:privateSession options:(NSJSONWritingPrettyPrinted|NSJSONWritingSortedKeys|NSJSONWritingWithoutEscapingSlashes) error:NULL];
        pairingView.text=[NSString stringWithFormat:@"Private pairing data. Share only with your selected client.\n\n%@",
            [[NSString alloc] initWithData:raw encoding:NSUTF8StringEncoding]];
    }else pairingView.text=@"The listener runs only during this app's active session. A session lasts at most ten minutes. Backgrounding pauses it; returning preserves its original deadline. Stop ends this session.";
}
static HIA_HOST void tick(id self,SEL selector,NSTimer *timer) {
    (void)self;(void)selector;(void)timer;refresh();
}
static HIA_HOST void start(id self,SEL selector,id sender) {
    (void)self;(void)selector;(void)sender;NSError *error=nil;
    if(!storeOpen){lastError=@"Application input or private state was refused.";refresh();return;}
    NSDictionary *snapshot=HIALanSnapshot(&error);
    if(snapshot && [snapshot[@"session_exists"] boolValue])privateSession=HIALanResume(&error);
    else if(snapshot){NSString *address=selectedAddress();
        if(address)privateSession=HIALanStart(address,&error);
        else lastError=@"Connect this device to a private Wi-Fi LAN first.";}
    if(error)lastError=error.localizedDescription;else if(privateSession)lastError=nil;
    refresh();
}
static HIA_HOST void stop(id self,SEL selector,id sender) {
    (void)self;(void)selector;(void)sender;NSError *error=nil;
    UIApplication.sharedApplication.idleTimerDisabled=NO;privateSession=nil;
    if(storeOpen)HIALanStop(&error);lastError=error.localizedDescription;refresh();
}
static HIA_HOST void resign(id self,SEL selector,UIApplication *app) {
    (void)self;(void)selector;app.idleTimerDisabled=NO;pairingView.text=@"Session paused.";
    privateSession=nil;NSError *error=nil;if(storeOpen)HIALanPause(&error);if(error)lastError=error.localizedDescription;
}
static HIA_HOST void active(id self,SEL selector,UIApplication *app) {
    (void)self;(void)selector;(void)app;
    NSError *error=nil;NSDictionary *snapshot=storeOpen?HIALanSnapshot(&error):nil;
    if([snapshot[@"session_exists"] boolValue] && [snapshot[@"session_enabled"] boolValue]){
        privateSession=HIALanResume(&error);if(error)lastError=error.localizedDescription;
    }refresh();
}
static HIA_HOST void terminate(id self,SEL selector,UIApplication *app) {
    (void)self;(void)selector;app.idleTimerDisabled=NO;
    [statusTimer invalidate];statusTimer=nil;privateSession=nil;HIALanClose();storeOpen=NO;
}
static HIA_HOST BOOL launch(id self,SEL selector,UIApplication *app,NSDictionary *options) {
    (void)self;(void)selector;(void)options;app.idleTimerDisabled=NO;
    NSError *error=nil;
    NSURL *support=[NSFileManager.defaultManager URLsForDirectory:NSApplicationSupportDirectory inDomains:NSUserDomainMask].firstObject;
    if(support && [NSFileManager.defaultManager createDirectoryAtURL:support withIntermediateDirectories:YES attributes:nil error:&error]){
        NSString *path=[[support URLByResolvingSymlinksInPath].path stringByAppendingPathComponent:@"hia-ios-lan-v1"];
        NSData *manifest=[NSData dataWithContentsOfFile:[NSBundle.mainBundle pathForResource:@"AppInput" ofType:@"json"] options:0 error:&error];
        storeOpen=manifest && HIALanOpen(path,manifest,&error);
    }
    lastError=error.localizedDescription;return YES;
}
static HIA_HOST void sceneActive(id self,SEL selector,UIScene *scene) {
    if(scene!=mainScene)return;active(self,selector,UIApplication.sharedApplication);
}
static HIA_HOST void sceneResign(id self,SEL selector,UIScene *scene) {
    if(scene!=mainScene)return;resign(self,selector,UIApplication.sharedApplication);
}
static HIA_HOST void sceneDisconnect(id self,SEL selector,UIScene *scene) {
    if(scene!=mainScene)return;resign(self,selector,UIApplication.sharedApplication);
    [statusTimer invalidate];statusTimer=nil;mainWindow=nil;mainScene=nil;statusLabel=nil;pairingView=nil;
}
static HIA_HOST void sceneConnect(id self,SEL selector,UIScene *scene,UISceneSession *session,UISceneConnectionOptions *options) {
    (void)selector;(void)session;(void)options;
    if(![scene isKindOfClass:UIWindowScene.class] || mainScene)return;
    mainScene=(UIWindowScene*)scene;UIApplication.sharedApplication.idleTimerDisabled=NO;
    mainWindow=[[UIWindow alloc] initWithWindowScene:mainScene];mainWindow.frame=mainScene.coordinateSpace.bounds;UIViewController *controller=[UIViewController new];
    controller.view.frame=mainScene.coordinateSpace.bounds;controller.view.backgroundColor=UIColor.systemBackgroundColor;CGRect bounds=controller.view.bounds;
    statusLabel=[[UILabel alloc] initWithFrame:hostFrame(20,60,bounds.size.width-40,115)];
    statusLabel.numberOfLines=0;statusLabel.font=[UIFont monospacedSystemFontOfSize:13 weight:UIFontWeightRegular];
    statusLabel.autoresizingMask=UIViewAutoresizingFlexibleWidth;
    UIButton *begin=[UIButton buttonWithType:UIButtonTypeSystem];begin.frame=hostFrame(20,180,220,44);
    [begin setTitle:@"Start / resume session" forState:UIControlStateNormal];[begin addTarget:self action:sel_registerName("startSession:") forControlEvents:UIControlEventTouchUpInside];
    UIButton *end=[UIButton buttonWithType:UIButtonTypeSystem];end.frame=hostFrame(245,180,90,44);
    [end setTitle:@"Stop" forState:UIControlStateNormal];[end addTarget:self action:sel_registerName("stopSession:") forControlEvents:UIControlEventTouchUpInside];
    pairingView=[[UITextView alloc] initWithFrame:hostFrame(20,235,bounds.size.width-40,bounds.size.height-260)];
    pairingView.editable=NO;pairingView.selectable=YES;pairingView.font=[UIFont monospacedSystemFontOfSize:12 weight:UIFontWeightRegular];
    pairingView.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
    [controller.view addSubview:statusLabel];[controller.view addSubview:begin];[controller.view addSubview:end];[controller.view addSubview:pairingView];
    mainWindow.rootViewController=controller;[mainWindow makeKeyAndVisible];
    refresh();statusTimer=[NSTimer scheduledTimerWithTimeInterval:1 target:self selector:sel_registerName("tick:") userInfo:nil repeats:YES];
}
static HIA_HOST UISceneConfiguration *configuration(id self,SEL selector,UIApplication *app,UISceneSession *session,UISceneConnectionOptions *options) {
    (void)self;(void)selector;(void)app;(void)options;
    if(![session.role isEqual:UIWindowSceneSessionRoleApplication])return nil;
    UISceneConfiguration *result=[UISceneConfiguration configurationWithName:@"HIA Native LAN" sessionRole:session.role];
    result.sceneClass=UIWindowScene.class;result.delegateClass=objc_getClass("HiaIosLanSceneDelegate");return result;
}
HIA_HOST int main(int argc,char **argv) {@autoreleasepool {
    Class scene=objc_allocateClassPair(UIResponder.class,"HiaIosLanSceneDelegate",0);
    Class delegate=objc_allocateClassPair(UIResponder.class,"HiaIosLanDelegate",0);if(!scene||!delegate)return 100;
    if(!class_addProtocol(scene,objc_getProtocol("UIWindowSceneDelegate")) ||
       !class_addMethod(scene,sel_registerName("scene:willConnectToSession:options:"),(IMP)sceneConnect,"v@:@@@") ||
       !class_addMethod(scene,sel_registerName("sceneDidBecomeActive:"),(IMP)sceneActive,"v@:@") ||
       !class_addMethod(scene,sel_registerName("sceneWillResignActive:"),(IMP)sceneResign,"v@:@") ||
       !class_addMethod(scene,sel_registerName("sceneDidEnterBackground:"),(IMP)sceneResign,"v@:@") ||
       !class_addMethod(scene,sel_registerName("sceneDidDisconnect:"),(IMP)sceneDisconnect,"v@:@") ||
       !class_addMethod(scene,sel_registerName("startSession:"),(IMP)start,"v@:@") ||
       !class_addMethod(scene,sel_registerName("stopSession:"),(IMP)stop,"v@:@") ||
       !class_addMethod(scene,sel_registerName("tick:"),(IMP)tick,"v@:@") ||
       !class_addProtocol(delegate,objc_getProtocol("UIApplicationDelegate")) ||
       !class_addMethod(delegate,sel_registerName("application:didFinishLaunchingWithOptions:"),(IMP)launch,"B@:@@") ||
       !class_addMethod(delegate,sel_registerName("application:configurationForConnectingSceneSession:options:"),(IMP)configuration,"@@:@@@") ||
       !class_addMethod(delegate,sel_registerName("applicationWillTerminate:"),(IMP)terminate,"v@:@"))return 101;
    objc_registerClassPair(scene);objc_registerClassPair(delegate);
    return UIApplicationMain(argc,argv,nil,NSStringFromClass(delegate));
}}
