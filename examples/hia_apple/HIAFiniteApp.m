// UIKit/TCP/persistence are explicit host responsibilities. HIA business bytes
// are the statically linked prepared ios.o; CommonCrypto is an independent oracle.
#import <UIKit/UIKit.h>
#import <Foundation/Foundation.h>
#import <CommonCrypto/CommonDigest.h>
#import <CoreFoundation/CoreFoundation.h>
#include <arpa/inet.h>
#include <errno.h>
#include <dirent.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <netinet/in.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

extern int hia_apple_finite_cases(void);
extern void hia_apple_counter_snapshot(uint32_t out[4]);
extern uint64_t digest(uint64_t byte, uint64_t length, uint64_t word);

static NSString *const HIARequestSchema = @"hepta.hia.ios-lan-request.v1";
static NSString *const HIAAckSchema = @"hepta.hia.ios-lan-ack.v1";
static NSString *const HIAResultSchema = @"hepta.hia.ios-lan-result.v1";
static const uint64_t HIASeconds = 25;
static const NSUInteger HIAMaxRequests = 64;
static _Atomic(uint64_t) HIAWatchdogGeneration;
static _Atomic(uint64_t) HIAListenerGeneration;
static _Atomic(unsigned) HIAQueuedConnections;
static uint64_t HIANow(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) != 0) _Exit(125);
    return (uint64_t)t.tv_sec * 1000000000ULL + (uint64_t)t.tv_nsec;
}
static void HIARequire(BOOL good, NSString *reason) {
    if (!good) @throw [NSException exceptionWithName:@"HIAFiniteRefusal" reason:reason userInfo:nil];
}
static NSString *HIAHex(const unsigned char *bytes, NSUInteger count) {
    static const char digits[] = "0123456789abcdef";
    NSMutableData *out = [NSMutableData dataWithLength:2 * count];
    char *p = out.mutableBytes;
    for (NSUInteger i = 0; i < count; ++i) { p[2*i] = digits[bytes[i] >> 4]; p[2*i+1] = digits[bytes[i] & 15]; }
    return [[NSString alloc] initWithData:out encoding:NSASCIIStringEncoding];
}
static NSString *HIASHA(NSData *raw) {
    HIARequire(raw.length <= UINT32_MAX, @"independent SHA input exceeds finite bound");
    unsigned char value[CC_SHA256_DIGEST_LENGTH];
    CC_SHA256(raw.bytes, (CC_LONG)raw.length, value);
    return HIAHex(value, sizeof(value));
}
static BOOL HIAHexString(id value, NSUInteger size) {
    if (![value isKindOfClass:NSString.class] || [value length] != size) return NO;
    NSData *data = [value dataUsingEncoding:NSASCIIStringEncoding];
    if (!data || data.length != size) return NO;
    const unsigned char *p = data.bytes; BOOL nonzero = NO;
    for (NSUInteger i = 0; i < size; ++i) {
        if (!((p[i] >= '0' && p[i] <= '9') || (p[i] >= 'a' && p[i] <= 'f'))) return NO;
        nonzero |= p[i] != '0';
    }
    return nonzero;
}
static NSString *HIANonce(void) {
    return [[[NSUUID.UUID UUIDString] stringByReplacingOccurrencesOfString:@"-" withString:@""] lowercaseString];
}
static BOOL HIAInteger(id value, uint64_t maximum) {
    if (![value isKindOfClass:NSNumber.class] || CFGetTypeID((__bridge CFTypeRef)value) == CFBooleanGetTypeID()) return NO;
    const char *kind = [value objCType];
    if (strchr("fdD", kind[0]) != NULL || [value compare:@0] == NSOrderedAscending) return NO;
    return [value unsignedLongLongValue] <= maximum;
}
static BOOL HIAKeys(id value, NSArray<NSString *> *keys) {
    return [value isKindOfClass:NSDictionary.class] &&
        [[NSSet setWithArray:[value allKeys]] isEqualToSet:[NSSet setWithArray:keys]];
}
static NSData *HIACanonical(id document) {
    NSError *error = nil;
    NSData *result = [NSJSONSerialization dataWithJSONObject:document
        options:NSJSONWritingSortedKeys | NSJSONWritingWithoutEscapingSlashes error:&error];
    HIARequire(result != nil && error == nil, @"canonical JSON serialization failed");
    return result;
}
static id HIAParse(NSData *raw, NSUInteger maximum) {
    HIARequire(raw.length > 0 && raw.length <= maximum, @"JSON frame bound differs");
    const unsigned char *p = raw.bytes;
    for (NSUInteger i = 0; i < raw.length; ++i) HIARequire(p[i] < 128, @"non-ASCII protocol bytes");
    NSError *error = nil;
    id value = [NSJSONSerialization JSONObjectWithData:raw options:0 error:&error];
    HIARequire(value != nil && error == nil && [HIACanonical(value) isEqualToData:raw],
               @"noncanonical, duplicate, incomplete or invalid JSON");
    return value;
}
static BOOL HIAPair(uint64_t byte, uint64_t length) {
    static const uint64_t pairs[9][2] = {{0,0},{0,1},{165,55},{165,56},{255,63},{97,64},{97,65},{127,127},{49,128}};
    for (NSUInteger i = 0; i < 9; ++i) if (pairs[i][0] == byte && pairs[i][1] == length) return YES;
    return NO;
}
static NSDictionary *HIACheckRequest(id request, NSString *identity) {
    HIARequire(HIAKeys(request, @[@"schema",@"id",@"identity_sha256",@"input"]) &&
        [request[@"schema"] isEqual:HIARequestSchema] && HIAHexString(request[@"id"],64) &&
        HIAHexString(request[@"identity_sha256"],64) && [request[@"identity_sha256"] isEqual:identity],
        @"request identity or shape differs");
    id input = request[@"input"];
    HIARequire(HIAKeys(input,@[@"byte",@"length"]) && HIAInteger(input[@"byte"],255) &&
        HIAInteger(input[@"length"],128) && HIAPair([input[@"byte"] unsignedLongLongValue],
        [input[@"length"] unsignedLongLongValue]), @"input is outside the original nine pairs");
    return request;
}
static NSArray *HIACounters(void) {
    uint32_t values[4]; hia_apple_counter_snapshot(values);
    return @[@(values[0]),@(values[1]),@(values[2]),@(values[3])];
}
static BOOL HIACounterArray(id value) {
    if (![value isKindOfClass:NSArray.class] || [value count] != 4) return NO;
    for (id v in value) if (!HIAInteger(v, UINT32_MAX)) return NO;
    return YES;
}
static BOOL HIAStamp(struct stat a, struct stat b) {
    return a.st_dev == b.st_dev && a.st_ino == b.st_ino && a.st_mode == b.st_mode &&
        a.st_uid == b.st_uid && a.st_gid == b.st_gid && a.st_nlink == b.st_nlink && a.st_size == b.st_size &&
        a.st_mtimespec.tv_sec == b.st_mtimespec.tv_sec && a.st_mtimespec.tv_nsec == b.st_mtimespec.tv_nsec &&
        a.st_ctimespec.tv_sec == b.st_ctimespec.tv_sec && a.st_ctimespec.tv_nsec == b.st_ctimespec.tv_nsec;
}
static NSData *HIAReadAt(int directory, const char *name, NSUInteger maximum, BOOL requirePrivate) {
    int fd = openat(directory, name, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    HIARequire(fd >= 0, @"record is absent or not readable");
    @try {
        struct stat before, after, path;
        HIARequire(fstat(fd, &before) == 0 && S_ISREG(before.st_mode) &&
            before.st_size >= 0 && (uint64_t)before.st_size <= maximum &&
            (!requirePrivate || ((before.st_mode & 0777) == 0600 && before.st_uid == geteuid() && before.st_nlink == 1)),
            @"record mode/type/extent differs");
        NSMutableData *data = [NSMutableData dataWithLength:(NSUInteger)before.st_size];
        unsigned char *p = data.mutableBytes; size_t used = 0;
        while (used < data.length) {
            ssize_t n = read(fd, p + used, data.length - used);
            if (n < 0 && errno == EINTR) continue;
            HIARequire(n > 0, @"incomplete record read"); used += (size_t)n;
        }
        unsigned char extra;
        HIARequire(read(fd, &extra, 1) == 0 && fstat(fd, &after) == 0 &&
            fstatat(directory, name, &path, AT_SYMLINK_NOFOLLOW) == 0 && HIAStamp(before, after) && HIAStamp(before,path),
            @"record changed during complete FD/path read");
        return data;
    } @finally { close(fd); }
}
static void HIAWriteAll(int fd, NSData *data) {
    const unsigned char *p = data.bytes; size_t used = 0;
    while (used < data.length) {
        ssize_t n = write(fd, p + used, data.length - used);
        if (n < 0 && errno == EINTR) continue;
        HIARequire(n > 0, @"incomplete durable record write"); used += (size_t)n;
    }
}
static void HIACreateRecord(int directory, const char *name, NSData *raw) {
    int fd = openat(directory, name, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    HIARequire(fd >= 0, @"record already exists or cannot be created");
    @try { HIAWriteAll(fd,raw); HIARequire(fsync(fd) == 0, @"record fsync failed"); }
    @finally { close(fd); }
    HIARequire(fsync(directory) == 0, @"record directory fsync failed");
    HIARequire([HIAReadAt(directory,name,65536,YES) isEqualToData:raw], @"new record complete readback differs");
}
static void HIAPublishRecord(int directory, const char *finalName, NSData *raw) {
    NSString *temporary = [@"pending-" stringByAppendingString:HIANonce()];
    HIACreateRecord(directory,temporary.fileSystemRepresentation,raw);
    // linkat is an atomic NOREPLACE publication. Never overwrite a terminal.
    HIARequire(linkat(directory,temporary.fileSystemRepresentation,directory,finalName,0) == 0,
               @"terminal publication already exists or failed");
    HIARequire(unlinkat(directory,temporary.fileSystemRepresentation,0) == 0 && fsync(directory) == 0,
               @"terminal publication cleanup/fsync failed");
    HIARequire([HIAReadAt(directory,finalName,65536,YES) isEqualToData:raw], @"published terminal bytes differ");
}
static int HIAOpenPrivateDirectory(int parent, const char *name, BOOL create) {
    if (create && mkdirat(parent,name,0700) != 0) HIARequire(errno == EEXIST, @"private directory creation failed");
    int fd = openat(parent,name,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    HIARequire(fd >= 0, @"private directory unavailable");
    struct stat info;
    if (fstat(fd,&info) != 0 || !S_ISDIR(info.st_mode) || (info.st_mode & 0777) != 0700 || info.st_uid != geteuid()) {
        close(fd); HIARequire(NO, @"private directory owner/mode differs");
    }
    return fd;
}
static uint64_t HIAStartWatchdog(uint64_t deadline) {
    uint64_t now = HIANow();
    HIARequire(now < deadline && deadline - now <= HIASeconds * NSEC_PER_SEC,
               @"original finite work deadline expired or enlarged");
    uint64_t token = atomic_fetch_add(&HIAWatchdogGeneration,1) + 1;
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(deadline - now)),
                   dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0), ^{
        if (atomic_load(&HIAWatchdogGeneration) == token) _Exit(124);
    });
    return token;
}
static void HIAEndWatchdog(uint64_t token) {
    uint64_t expected = token;
    HIARequire(atomic_compare_exchange_strong(&HIAWatchdogGeneration,&expected,token+1),
               @"native watchdog ownership changed");
}
static BOOL HIAWaitSocket(int fd, BOOL writing, uint64_t deadline) {
    for (;;) {
        uint64_t now = HIANow(); if (now >= deadline) return NO;
        uint64_t remain = deadline - now;
        struct timeval timeout = {(time_t)(remain / 1000000000ULL),(suseconds_t)((remain % 1000000000ULL) / 1000)};
        fd_set set; FD_ZERO(&set); FD_SET(fd,&set);
        int result = select(fd+1,writing?NULL:&set,writing?&set:NULL,NULL,&timeout);
        if (result < 0 && errno == EINTR) continue;
        return result > 0;
    }
}
static BOOL HIASendBytes(int fd, NSData *raw, uint64_t deadline) {
    const unsigned char *p = raw.bytes; size_t used = 0;
    while (used < raw.length) {
        if (HIANow() >= deadline) return NO;
        ssize_t n = send(fd,p+used,raw.length-used,0);
        if (n > 0) { used += (size_t)n; continue; }
        if (n < 0 && errno == EINTR) continue;
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK) && HIAWaitSocket(fd,YES,deadline)) continue;
        return NO;
    }
    return YES;
}
static BOOL HIASendFrame(int fd, NSDictionary *value, uint64_t deadline) {
    NSData *raw = HIACanonical(value); if (!raw.length || raw.length > 65536) return NO;
    uint32_t size = htonl((uint32_t)raw.length);
    NSMutableData *wire = [NSMutableData dataWithBytes:&size length:4]; [wire appendData:raw];
    return HIASendBytes(fd,wire,deadline);
}
static NSData *HIAReceive(int fd, NSUInteger count, uint64_t deadline) {
    NSMutableData *data = [NSMutableData dataWithLength:count]; unsigned char *p = data.mutableBytes; NSUInteger used = 0;
    while (used < count) {
        HIARequire(HIANow() < deadline,@"original connection deadline expired");
        ssize_t n = recv(fd,p+used,count-used,0);
        if (n > 0) { used += (NSUInteger)n; continue; }
        if (n < 0 && errno == EINTR) continue;
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK) && HIAWaitSocket(fd,NO,deadline)) continue;
        HIARequire(NO, @"connection incomplete or original deadline expired");
    }
    return data;
}
static NSData *HIAReceiveFrame(int fd, uint64_t deadline) {
    NSData *head = HIAReceive(fd,4,deadline); uint32_t length; memcpy(&length,head.bytes,4); length = ntohl(length);
    HIARequire(length > 0 && length <= 1024, @"request frame outside original finite bound");
    return HIAReceive(fd,length,deadline);
}
static NSDictionary *HIAValidateResult(id result, NSDictionary *request, NSString *identity) {
    NSArray *keys = @[@"schema",@"status",@"request",@"request_sha256",@"identity_sha256",@"execution_id",
        @"started_monotonic_ns",@"ended_monotonic_ns",@"native_words",@"hia_digest_hex",@"reference_digest_hex",
        @"reference_implementation",@"independent_match",@"native_calls",@"counters_before",@"counters_after",
        @"resource_custody",@"actual_mapped_bytes_proved",@"whole_backend_qualified",@"whole_runtime_qualified"];
    HIARequire(HIAKeys(result,keys) && [result[@"schema"] isEqual:HIAResultSchema] &&
        [result[@"status"] isEqual:@"completed"] && [HIACanonical(result[@"request"]) isEqual:HIACanonical(request)] &&
        [result[@"request_sha256"] isEqual:HIASHA(HIACanonical(request))] &&
        [result[@"identity_sha256"] isEqual:identity] && HIAHexString(result[@"execution_id"],32),
        @"terminal result identity differs");
    HIARequire(HIAInteger(result[@"started_monotonic_ns"],UINT64_MAX) &&
        HIAInteger(result[@"ended_monotonic_ns"],UINT64_MAX), @"terminal clock types differ");
    uint64_t start = [result[@"started_monotonic_ns"] unsignedLongLongValue], end = [result[@"ended_monotonic_ns"] unsignedLongLongValue];
    HIARequire(start > 0 && end >= start && end-start <= HIASeconds*NSEC_PER_SEC, @"terminal interval differs");
    NSArray *words = result[@"native_words"];
    HIARequire([words isKindOfClass:NSArray.class] && words.count == 4, @"four actual HIA words required");
    unsigned char actual[32];
    for (NSUInteger i = 0; i < 4; ++i) {
        HIARequire(HIAInteger(words[i],UINT64_MAX), @"actual word not u64");
        uint64_t value = [words[i] unsignedLongLongValue];
        for (NSUInteger j = 0; j < 8; ++j) actual[8*i+j] = (unsigned char)(value >> (8*j));
    }
    uint64_t byte = [request[@"input"][@"byte"] unsignedLongLongValue], length = [request[@"input"][@"length"] unsignedLongLongValue];
    unsigned char input[128]; memset(input,(int)byte,(size_t)length);
    NSString *reference = HIASHA([NSData dataWithBytes:input length:(NSUInteger)length]);
    HIARequire([HIAHex(actual,32) isEqual:reference] && [result[@"hia_digest_hex"] isEqual:reference] &&
        [result[@"reference_digest_hex"] isEqual:reference] &&
        [result[@"reference_implementation"] isEqual:@"CommonCrypto.CC_SHA256-independent-only"] &&
        result[@"independent_match"] == (__bridge id)kCFBooleanTrue &&
        HIAInteger(result[@"native_calls"],4) && [result[@"native_calls"] unsignedLongLongValue] == 4,
        @"actual HIA result differs from independent reference");
    NSArray *before = result[@"counters_before"], *after = result[@"counters_after"];
    HIARequire(HIACounterArray(before) && HIACounterArray(after), @"terminal counters malformed");
    uint64_t amount = 4 * (2 + (length != 0));
    HIARequire([before[0] unsignedLongLongValue] == [before[1] unsignedLongLongValue] &&
        [before[2] unsignedLongLongValue] == 0 && [before[3] unsignedLongLongValue] == 0 &&
        [after[0] unsignedLongLongValue] >= [before[0] unsignedLongLongValue] &&
        [after[1] unsignedLongLongValue] >= [before[1] unsignedLongLongValue] &&
        [after[0] unsignedLongLongValue]-[before[0] unsignedLongLongValue] == amount &&
        [after[1] unsignedLongLongValue]-[before[1] unsignedLongLongValue] == amount &&
        [after[2] unsignedLongLongValue] == 0 && [after[3] unsignedLongLongValue] == 0 &&
        [result[@"resource_custody"] isEqual:@"retained-eight-slot-caller-cumulative"] &&
        result[@"actual_mapped_bytes_proved"] == (__bridge id)kCFBooleanFalse &&
        result[@"whole_backend_qualified"] == (__bridge id)kCFBooleanFalse &&
        result[@"whole_runtime_qualified"] == (__bridge id)kCFBooleanFalse,
        @"resource counts were reset/lost or result overstates qualification");
    return result;
}

@interface HIAService : NSObject
@property(nonatomic,strong) dispatch_queue_t work;
@property(nonatomic,strong) NSDictionary *identity;
@property(nonatomic,strong) NSString *identitySHA;
@property(nonatomic,strong) NSString *instance;
@property(nonatomic,strong) NSString *session;
@property(nonatomic,strong) NSString *status;
@property(nonatomic,assign) int rootFD;
@property(nonatomic,assign) int requestsFD;
@property(nonatomic,assign) int listener;
@property(nonatomic,assign) uint16_t port;
@property(nonatomic,assign) BOOL ready;
@property(nonatomic,copy) void (^changed)(void);
- (void)prepare;
- (void)start;
- (void)stop;
@end

@implementation HIAService
- (instancetype)init {
    if ((self = [super init])) {
        _rootFD = _requestsFD = _listener = -1;
        _work = dispatch_queue_create("org.trillionnium.hepta.finite", DISPATCH_QUEUE_SERIAL);
        _instance = HIANonce(); _status = @"Reading fixed HIA inputs…";
    }
    return self;
}
- (void)update:(NSString *)text {
    dispatch_async(dispatch_get_main_queue(), ^{
        self.status = text;
        if (self.changed) self.changed();
    });
}
- (void)prepare {
    dispatch_async(self.work, ^{
        @try {
            NSString *bundle = NSBundle.mainBundle.bundlePath;
            int bundleFD = open(bundle.fileSystemRepresentation,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
            HIARequire(bundleFD >= 0,@"app bundle unavailable");
            @try {
                NSData *raw = HIAReadAt(bundleFD,"HIAIdentity.json",1<<20,NO);
                self.identitySHA = HIASHA(raw);
                HIARequire([self.identitySHA isEqual:[NSBundle.mainBundle objectForInfoDictionaryKey:@"HIAIdentitySHA256"]],
                           @"app identity differs from embedded Info.plist");
                self.identity = HIAParse(raw,1<<20);
                HIARequire([self.identity[@"schema"] isEqual:@"hepta.hia.ios-finite-app-identity.v1"] &&
                    [self.identity[@"parent"] isEqual:@"7a6cb89c4693261be7b1583f16c5b370b7bff7f3"] &&
                    [self.identity[@"case"] isEqual:@"shipping-sha256-word"] &&
                    [self.identity[@"business_export"] isEqual:@"digest"] &&
                    [self.identity[@"caller_entry"] isEqual:@"hia_apple_finite_cases"] &&
                    self.identity[@"caller_source_unchanged"] == (__bridge id)kCFBooleanTrue &&
                    self.identity[@"counter_snapshot_read_only"] == (__bridge id)kCFBooleanTrue &&
                    self.identity[@"business_source_compiled_by_clang"] == (__bridge id)kCFBooleanFalse,
                    @"unreviewed finite application profile");
                NSArray *inputs = self.identity[@"inputs"];
                HIARequire([inputs isKindOfClass:NSArray.class] && inputs.count == 6,@"complete original input inventory required");
                NSMutableSet *names = [NSMutableSet set];
                NSSet *expected = [NSSet setWithArray:@[@"Inputs/ios.o",@"Inputs/caller.c",@"Inputs/core.json",@"Inputs/CASE.json",
                                                       @"Inputs/ios.object.json",@"Inputs/ios.input-execution.json"]];
                for (NSDictionary *row in inputs) {
                    NSString *path = row[@"path"];
                    HIARequire(HIAKeys(row,@[@"path",@"bytes",@"sha256"]) && [expected containsObject:path] &&
                        ![names containsObject:path] && HIAInteger(row[@"bytes"],64<<20) && HIAHexString(row[@"sha256"],64),
                        @"original resource row differs");
                    [names addObject:path];
                    NSData *value = HIAReadAt(bundleFD,path.fileSystemRepresentation,64<<20,NO);
                    HIARequire(value.length == [row[@"bytes"] unsignedLongLongValue] && [HIASHA(value) isEqual:row[@"sha256"]],
                               @"original resource full bytes differ");
                }
                HIARequire([names isEqualToSet:expected],@"original resource inventory missing");
            } @finally { close(bundleFD); }
            NSURL *support = [NSFileManager.defaultManager URLForDirectory:NSApplicationSupportDirectory
                inDomain:NSUserDomainMask appropriateForURL:nil create:YES error:nil];
            HIARequire(support != nil,@"private application support unavailable");
            int supportFD = open(support.path.fileSystemRepresentation,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
            HIARequire(supportFD >= 0,@"private application support descriptor unavailable");
            @try {
                self.rootFD = HIAOpenPrivateDirectory(supportFD,"HIAFinite",YES);
                HIARequire(fsync(supportFD) == 0,@"private root parent fsync failed");
            }
            @finally { close(supportFD); }
            self.requestsFD = HIAOpenPrivateDirectory(self.rootFD,"requests",YES);
            HIARequire(fsync(self.rootFD) == 0,@"private root fsync failed");
            NSString *capture = [@"startup-" stringByAppendingString:self.instance];
            int fd = openat(self.rootFD,capture.fileSystemRepresentation,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
            HIARequire(fd >= 0,@"startup output already exists");
            int original = dup(STDOUT_FILENO);
            if (original < 0) { close(fd); HIARequire(NO,@"stdout custody unavailable"); }
            int result = -1;
            uint64_t token = HIAStartWatchdog(HIANow() + HIASeconds*NSEC_PER_SEC);
            @try {
                HIARequire(dup2(fd,STDOUT_FILENO) == STDOUT_FILENO,@"startup stdout redirection failed");
                // Exactly one original main per process. Never reset allocator counters.
                result = hia_apple_finite_cases();
                HIARequire(fsync(fd) == 0,@"startup output fsync failed");
            } @finally {
                int restored = dup2(original,STDOUT_FILENO);
                close(original); close(fd); HIAEndWatchdog(token);
                HIARequire(restored == STDOUT_FILENO,@"startup stdout restoration failed");
            }
            NSData *observed = HIAReadAt(self.rootFD,capture.fileSystemRepresentation,65536,YES);
            NSDictionary *startup = self.identity[@"startup"];
            HIARequire(result == 0 && observed.length == [startup[@"bytes"] unsignedLongLongValue] &&
                [HIASHA(observed) isEqual:startup[@"sha256"]] && [HIACounters() isEqual:@[@104,@104,@0,@0]],
                @"original 36 observations or cumulative resource counters differ");
            dispatch_async(dispatch_get_main_queue(), ^{ self.ready = YES; });
            [self update:[NSString stringWithFormat:@"Original 36 SHA calls passed\nResources 104 / 104 / 0 / 0\nIdentity %@",self.identitySHA]];
        } @catch (NSException *exception) {
            [self update:[@"HOLD: " stringByAppendingString:exception.reason ?: @"unknown startup failure"]];
        }
    });
}
- (NSDictionary *)ack:(NSDictionary *)request state:(NSString *)state {
    return @{@"schema":HIAAckSchema,@"id":request[@"id"],@"request_sha256":HIASHA(HIACanonical(request)),
             @"state":state,@"new_execution":@([state isEqual:@"accepted"]),@"process_instance":self.instance};
}
- (NSDictionary *)unsettled:(NSDictionary *)request reason:(NSString *)reason {
    return @{@"schema":@"hepta.hia.ios-lan-unsettled.v1",@"status":@"unknown",
             @"id":request[@"id"] ?: @"unparsed",@"reason":reason ?: @"unknown"};
}
- (void)handle:(int)connection session:(NSString *)session generation:(uint64_t)generation deadline:(uint64_t)deadline {
    NSDictionary *request = nil;
    @try {
        id outer = HIAParse(HIAReceiveFrame(connection,deadline),1024);
        HIARequire(HIAKeys(outer,@[@"request",@"session"]) && HIAHexString(outer[@"session"],32) &&
            [outer[@"session"] isEqual:session],@"session or envelope differs");
        request = HIACheckRequest(outer[@"request"],self.identitySHA);
        NSData *requestRaw = HIACanonical(request);
        const char *name = [request[@"id"] fileSystemRepresentation];
        HIARequire(atomic_load(&HIAListenerGeneration) == generation && HIANow() < deadline,
                   @"listener stopped or original connection interval expired before admission");
        // Inventory before any new mkdir; refusal cannot consume an unbounded 65th identity.
        int duplicate = dup(self.requestsFD);
        HIARequire(duplicate >= 0,@"request inventory descriptor unavailable");
        DIR *stream = fdopendir(duplicate);
        if (!stream) { close(duplicate); HIARequire(NO,@"request inventory unavailable"); }
        NSUInteger count = 0; BOOL exists = NO; struct dirent *entry;
        @try {
            while ((entry = readdir(stream))) {
                if (!strcmp(entry->d_name,".") || !strcmp(entry->d_name,"..")) continue;
                NSString *child = [[NSString alloc] initWithUTF8String:entry->d_name];
                HIARequire(HIAHexString(child,64),@"unrecognized persistent request member");
                struct stat info;
                HIARequire(fstatat(self.requestsFD,entry->d_name,&info,AT_SYMLINK_NOFOLLOW) == 0 &&
                    S_ISDIR(info.st_mode) && (info.st_mode & 0777) == 0700 && info.st_uid == geteuid(),
                    @"persistent request directory custody differs");
                exists |= !strcmp(entry->d_name,name); ++count;
                HIARequire(count <= HIAMaxRequests,@"persistent inventory exceeds original bound");
            }
        } @finally { closedir(stream); }
        HIARequire(exists || count < HIAMaxRequests,@"finite persistent request inventory exhausted");
        BOOL created = mkdirat(self.requestsFD,name,0700) == 0;
        if (!created) HIARequire(errno == EEXIST,@"cannot establish durable request identity");
        int rowFD = HIAOpenPrivateDirectory(self.requestsFD,name,NO);
        @try {
            if (!created) {
                NSData *retainedRequest = nil;
                @try { retainedRequest = HIAReadAt(rowFD,"request.json",1024,YES); }
                @catch (NSException *exception) {
                    HIASendFrame(connection,[self ack:request state:@"unknown"],deadline);
                    HIASendFrame(connection,[self unsettled:request reason:@"accepted identity has no complete original request"],deadline);
                    return;
                }
                if (![retainedRequest isEqualToData:requestRaw]) {
                    HIASendFrame(connection,[self ack:request state:@"conflict"],deadline); return;
                }
                NSData *terminal = nil;
                @try { terminal = HIAReadAt(rowFD,"result.json",65536,YES); }
                @catch (NSException *exception) {
                    HIASendFrame(connection,[self ack:request state:@"unknown"],deadline);
                    HIASendFrame(connection,[self unsettled:request reason:@"original request has no verified terminal; no replay execution"],deadline);
                    return;
                }
                HIAValidateResult(HIAParse(terminal,65536),request,self.identitySHA);
                HIASendFrame(connection,[self ack:request state:@"replayed"],deadline);
                uint32_t length = htonl((uint32_t)terminal.length);
                NSMutableData *wire = [NSMutableData dataWithBytes:&length length:4]; [wire appendData:terminal];
                HIASendBytes(connection,wire,deadline);
                [self update:[NSString stringWithFormat:@"Replayed original saved bytes\n%@\nNo new HIA execution",request[@"id"]]];
                return;
            }
            // Once created, this pending identity is never automatically retried.
            HIACreateRecord(rowFD,"request.json",requestRaw);
            HIARequire(fsync(self.requestsFD) == 0,@"durable request inventory fsync failed");
            // Even if this ACK is lost or the peer disconnects, accepted work continues.
            HIASendFrame(connection,[self ack:request state:@"accepted"],deadline);
            uint64_t byte = [request[@"input"][@"byte"] unsignedLongLongValue];
            uint64_t length = [request[@"input"][@"length"] unsignedLongLongValue];
            NSArray *before = HIACounters();
            uint64_t start = HIANow(), token = HIAStartWatchdog(deadline);
            NSMutableArray *words = [NSMutableArray arrayWithCapacity:4];
            @try { for (uint64_t word = 0; word < 4; ++word) [words addObject:@(digest(byte,length,word))]; }
            @finally { HIAEndWatchdog(token); }
            uint64_t end = HIANow(); NSArray *after = HIACounters();
            unsigned char actual[32];
            for (NSUInteger i = 0; i < 4; ++i) {
                uint64_t value = [words[i] unsignedLongLongValue];
                for (NSUInteger j = 0; j < 8; ++j) actual[8*i+j] = (unsigned char)(value >> (8*j));
            }
            unsigned char input[128]; memset(input,(int)byte,(size_t)length);
            NSString *reference = HIASHA([NSData dataWithBytes:input length:(NSUInteger)length]);
            NSDictionary *result = @{@"schema":HIAResultSchema,@"status":@"completed",@"request":request,
                @"request_sha256":HIASHA(requestRaw),@"identity_sha256":self.identitySHA,@"execution_id":HIANonce(),
                @"started_monotonic_ns":@(start),@"ended_monotonic_ns":@(end),@"native_words":words,
                @"hia_digest_hex":HIAHex(actual,32),@"reference_digest_hex":reference,
                @"reference_implementation":@"CommonCrypto.CC_SHA256-independent-only",
                @"independent_match":@([HIAHex(actual,32) isEqual:reference]),@"native_calls":@4,
                @"counters_before":before,@"counters_after":after,
                @"resource_custody":@"retained-eight-slot-caller-cumulative",
                @"actual_mapped_bytes_proved":@NO,@"whole_backend_qualified":@NO,@"whole_runtime_qualified":@NO};
            HIACreateRecord(rowFD,"observation.json",HIACanonical(@{@"scope":@"unvalidated-original-observation",@"result":result}));
            HIARequire(end <= deadline,@"native work returned after original connection deadline");
            HIAValidateResult(result,request,self.identitySHA);
            HIAPublishRecord(rowFD,"result.json",HIACanonical(result));
            HIASendFrame(connection,result,deadline);
            [self update:[NSString stringWithFormat:@"Saved four actual HIA words\n%@\nResources %@ → %@",request[@"id"],before,after]];
        } @finally { close(rowFD); }
    } @catch (NSException *exception) {
        HIASendFrame(connection,[self unsettled:request reason:exception.reason],deadline);
        [self update:[@"HOLD: " stringByAppendingString:exception.reason ?: @"unknown request failure"]];
    } @finally { close(connection); }
}
- (void)start {
    HIARequire(NSThread.isMainThread,@"listener UI ownership differs");
    if (!self.ready || self.listener >= 0) return;
    int fd = socket(AF_INET,SOCK_STREAM,0);
    if (fd < 0 || fd >= FD_SETSIZE) { if (fd >= 0) close(fd); [self update:@"HOLD: finite TCP listener unavailable"]; return; }
    int yes = 1;
    if (setsockopt(fd,SOL_SOCKET,SO_NOSIGPIPE,&yes,sizeof(yes)) != 0 || fcntl(fd,F_SETFD,FD_CLOEXEC) != 0 ||
        fcntl(fd,F_SETFL,O_NONBLOCK) != 0) {
        close(fd); [self update:@"HOLD: socket custody failed"]; return;
    }
    struct sockaddr_in address = {0};
    address.sin_len = sizeof(address); address.sin_family = AF_INET; address.sin_addr.s_addr = htonl(INADDR_ANY);
    socklen_t size = sizeof(address);
    if (bind(fd,(struct sockaddr *)&address,sizeof(address)) != 0 || listen(fd,4) != 0 ||
        getsockname(fd,(struct sockaddr *)&address,&size) != 0) { close(fd); [self update:@"HOLD: listener bind failed"]; return; }
    self.listener = fd; self.port = ntohs(address.sin_port); self.session = HIANonce();
    NSString *session = self.session;
    uint64_t generation = atomic_fetch_add(&HIAListenerGeneration,1) + 1;
    [self update:[NSString stringWithFormat:@"Foreground LAN enabled\nPort %u\nSession %@\nInstance %@\nIdentity %@",
                  self.port,session,self.instance,self.identitySHA]];
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY,0), ^{
        while (atomic_load(&HIAListenerGeneration) == generation) {
            if (!HIAWaitSocket(fd,NO,HIANow()+250000000ULL)) continue;
            int connection = accept(fd,NULL,NULL);
            if (connection < 0) { if (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK) continue; break; }
            if (atomic_load(&HIAListenerGeneration) != generation) { close(connection); break; }
            if (connection >= FD_SETSIZE || setsockopt(connection,SOL_SOCKET,SO_NOSIGPIPE,&yes,sizeof(yes)) != 0 ||
                fcntl(connection,F_SETFD,FD_CLOEXEC) != 0 || fcntl(connection,F_SETFL,O_NONBLOCK) != 0) {
                close(connection); continue;
            }
            unsigned pending = atomic_fetch_add(&HIAQueuedConnections,1);
            if (pending >= 4) { atomic_fetch_sub(&HIAQueuedConnections,1); close(connection); continue; }
            uint64_t deadline = HIANow() + HIASeconds*NSEC_PER_SEC;
            dispatch_async(self.work, ^{
                @try { [self handle:connection session:session generation:generation deadline:deadline]; }
                @finally { atomic_fetch_sub(&HIAQueuedConnections,1); }
            });
        }
        close(fd); // this accept owner closes its original FD after shutdown wakes it
    });
}
- (void)stop {
    HIARequire(NSThread.isMainThread,@"listener UI ownership differs");
    int fd = self.listener; self.listener = -1; self.port = 0; self.session = nil;
    atomic_fetch_add(&HIAListenerGeneration,1);
    if (fd >= 0) shutdown(fd,SHUT_RDWR);
    [self update:@"LAN stopped. Original accepted request records remain."];
}
@end

@interface HIAViewController : UIViewController
@property(nonatomic,strong) HIAService *service;
@property(nonatomic,strong) UILabel *summary;
@property(nonatomic,strong) UILabel *endpoint;
@property(nonatomic,strong) UIButton *button;
@end
@implementation HIAViewController
- (void)viewDidLoad {
    [super viewDidLoad]; self.view.backgroundColor = UIColor.systemBackgroundColor;
    self.summary = [UILabel new]; self.summary.numberOfLines = 0; self.summary.font = [UIFont monospacedSystemFontOfSize:13 weight:UIFontWeightRegular];
    self.endpoint = [UILabel new]; self.endpoint.numberOfLines = 0; self.endpoint.font = [UIFont monospacedSystemFontOfSize:13 weight:UIFontWeightRegular];
    self.button = [UIButton buttonWithType:UIButtonTypeSystem];
    [self.button addTarget:self action:@selector(toggle) forControlEvents:UIControlEventTouchUpInside];
    UILabel *title = [UILabel new]; title.text = @"HIA finite iOS check"; title.font = [UIFont preferredFontForTextStyle:UIFontTextStyleTitle2];
    UILabel *scope = [UILabel new]; scope.numberOfLines = 0;
    scope.text = @"Original HIA SHA bytes, linked statically. Local requests use the nine registered inputs. Pending work stays unknown; saved responses replay without re-execution.";
    UIStackView *stack = [[UIStackView alloc] initWithArrangedSubviews:@[title,scope,self.summary,self.endpoint,self.button]];
    stack.axis = UILayoutConstraintAxisVertical; stack.spacing = 18; stack.translatesAutoresizingMaskIntoConstraints = NO;
    [self.view addSubview:stack];
    [NSLayoutConstraint activateConstraints:@[[stack.leadingAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.leadingAnchor constant:20],
        [stack.trailingAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.trailingAnchor constant:-20],
        [stack.topAnchor constraintEqualToAnchor:self.view.safeAreaLayoutGuide.topAnchor constant:20]]];
    __weak typeof(self) weakSelf = self;
    self.service.changed = ^{ [weakSelf refresh]; }; [self refresh];
}
- (void)refresh {
    self.summary.text = self.service.status;
    self.endpoint.text = self.service.listener >= 0 ?
        [NSString stringWithFormat:@"Port %u\nSession %@\nInstance %@\nIdentity %@",
         self.service.port,self.service.session,self.service.instance,self.service.identitySHA] : @"";
    [self.button setTitle:self.service.listener >= 0 ? @"Stop local listener" : @"Enable local listener" forState:UIControlStateNormal];
    self.button.enabled = self.service.ready;
}
- (void)toggle { if (self.service.listener >= 0) [self.service stop]; else [self.service start]; }
@end

static HIAService *HIAApplicationService;
@interface HIAAppDelegate : UIResponder <UIApplicationDelegate>
@end
@implementation HIAAppDelegate
- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    (void)application; (void)options;
    HIAApplicationService = [HIAService new]; [HIAApplicationService prepare]; return YES;
}
- (UISceneConfiguration *)application:(UIApplication *)application configurationForConnectingSceneSession:(UISceneSession *)session options:(UISceneConnectionOptions *)options {
    (void)application; (void)options;
    return [[UISceneConfiguration alloc] initWithName:@"HIA Finite" sessionRole:session.role];
}
@end
@interface HIASceneDelegate : UIResponder <UIWindowSceneDelegate>
@property(nonatomic,strong) UIWindow *window;
@end
@implementation HIASceneDelegate
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session options:(UISceneConnectionOptions *)options {
    (void)session; (void)options;
    HIARequire([scene isKindOfClass:UIWindowScene.class],@"window scene required");
    self.window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    HIAViewController *controller = [HIAViewController new]; controller.service = HIAApplicationService;
    self.window.rootViewController = controller; [self.window makeKeyAndVisible];
}
- (void)sceneDidEnterBackground:(UIScene *)scene { (void)scene; [HIAApplicationService stop]; }
@end
int main(int argc, char **argv) {
    @autoreleasepool { return UIApplicationMain(argc,argv,nil,NSStringFromClass(HIAAppDelegate.class)); }
}
