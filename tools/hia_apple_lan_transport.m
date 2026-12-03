#import "hia_apple_lan_transport.h"
#import <CommonCrypto/CommonHMAC.h>
#import <CommonCrypto/CommonDigest.h>
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <mach/mach_time.h>
#include <net/if.h>
#include <poll.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <sys/file.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <unistd.h>

static const size_t HIAFrameLimit = 1024, HIAResponseLimit = 1024 * 1024;
static const unsigned char HIARequestMagic[8] = {'H','I','A','P','L','A','N','1'};
static const unsigned char HIAResponseMagic[8] = {'H','I','A','P','L','A','R','1'};
static const char HIARequestDomain[] = "hepta.hia.apple-lan.request.v1";
static const char HIAResponseDomain[] = "hepta.hia.apple-lan.response.v1";

static void HIANeed(BOOL ok, NSString *message) {
    if (!ok) @throw [NSException exceptionWithName:@"HIALanRefusal" reason:message userInfo:nil];
}
static uint64_t HIANow(void) {
    mach_timebase_info_data_t scale;
    HIANeed(mach_timebase_info(&scale) == KERN_SUCCESS && scale.denom != 0, @"clock unavailable");
    __uint128_t value = (__uint128_t)mach_continuous_time() * scale.numer / scale.denom;
    HIANeed(value <= UINT64_MAX, @"clock overflow");
    return (uint64_t)value;
}
static NSString *HIABoot(void) {
    struct timeval value; size_t size = sizeof(value);
    HIANeed(sysctlbyname("kern.boottime", &value, &size, NULL, 0) == 0 && size == sizeof(value),
            @"boot identity unavailable");
    return [NSString stringWithFormat:@"%lld:%d", (long long)value.tv_sec, (int)value.tv_usec];
}
static NSString *HIAHex(NSData *value) {
    const unsigned char *bytes = value.bytes;
    NSMutableString *out = [NSMutableString stringWithCapacity:value.length * 2];
    for (NSUInteger i = 0; i < value.length; i++) [out appendFormat:@"%02x", bytes[i]];
    return out;
}
static BOOL HIAIsHex(NSString *value, NSUInteger length) {
    if (![value isKindOfClass:NSString.class] || value.length != length) return NO;
    for (NSUInteger i = 0; i < length; i++) {
        unichar c = [value characterAtIndex:i];
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return NO;
    }
    return YES;
}
static NSData *HIAUnhex(NSString *value, NSUInteger length) {
    HIANeed(HIAIsHex(value, length * 2), @"invalid session key");
    NSMutableData *out = [NSMutableData dataWithLength:length];
    unsigned char *bytes = out.mutableBytes;
    for (NSUInteger i = 0; i < length; i++) {
        unsigned int octet = 0;
        HIANeed(sscanf([[value substringWithRange:NSMakeRange(i*2, 2)] UTF8String], "%2x", &octet) == 1,
                @"invalid hexadecimal");
        bytes[i] = (unsigned char)octet;
    }
    return out;
}
static NSString *HIASHA(NSData *value) {
    unsigned char digest[CC_SHA256_DIGEST_LENGTH];
    HIANeed(value.length <= UINT32_MAX, @"digest input too large");
    CC_SHA256(value.bytes, (CC_LONG)value.length, digest);
    return HIAHex([NSData dataWithBytes:digest length:sizeof(digest)]);
}
static NSData *HIAJSON(id value) {
    NSError *error = nil;
    NSData *data = [NSJSONSerialization dataWithJSONObject:value options:NSJSONWritingSortedKeys error:&error];
    HIANeed(data != nil && error == nil, @"invalid JSON value");
    return data;
}
static BOOL HIAKey(NSString *key) {
    if (![key isKindOfClass:NSString.class] || !key.length || key.length > 64) return NO;
    for (NSUInteger i = 0; i < key.length; i++) {
        unichar c = [key characterAtIndex:i];
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
              (c >= '0' && c <= '9') || c == '-' || c == '_')) return NO;
    }
    return YES;
}
static uint64_t HIADecimal(NSString *text, uint64_t maximum) {
    HIANeed([text isKindOfClass:NSString.class] && text.length >= 1 && text.length <= 20,
            @"integer syntax");
    HIANeed(text.length == 1 || [text characterAtIndex:0] != '0', @"noncanonical integer");
    uint64_t result = 0;
    for (NSUInteger i = 0; i < text.length; i++) {
        unichar c = [text characterAtIndex:i];
        HIANeed(c >= '0' && c <= '9', @"integer syntax");
        uint64_t digit = (uint64_t)(c-'0');
        HIANeed(digit <= maximum && result <= (maximum - digit) / 10, @"integer range");
        result = result * 10 + digit;
    }
    HIANeed(result <= maximum, @"integer range");
    return result;
}
static uint64_t HIANumber(id value, uint64_t maximum) {
    HIANeed([value isKindOfClass:NSNumber.class] &&
            CFGetTypeID((__bridge CFTypeRef)value) != CFBooleanGetTypeID() &&
            !CFNumberIsFloatType((__bridge CFNumberRef)value), @"integer type");
    return HIADecimal([value stringValue], maximum);
}
static void HIAPrivateIPv4(NSString *address) {
    struct in_addr ip;
    HIANeed([address isKindOfClass:NSString.class] &&
            inet_pton(AF_INET, address.UTF8String, &ip) == 1, @"literal IPv4 required");
    uint32_t x = ntohl(ip.s_addr);
    HIANeed((x >> 24) == 10 || (x >> 20) == 0xac1 || (x >> 16) == 0xc0a8,
            @"private LAN IPv4 required");
    struct ifaddrs *all = NULL;
    HIANeed(getifaddrs(&all) == 0, @"interface inventory");
    BOOL found = NO;
    for (struct ifaddrs *p = all; p; p = p->ifa_next) {
        if (p->ifa_addr && p->ifa_addr->sa_family == AF_INET && (p->ifa_flags & IFF_UP) &&
            !(p->ifa_flags & IFF_LOOPBACK) &&
            ((struct sockaddr_in *)p->ifa_addr)->sin_addr.s_addr == ip.s_addr) found = YES;
    }
    freeifaddrs(all);
    HIANeed(found, @"selected private IPv4 is not an active local interface");
}
static int HIADirectory(NSString *path) {
    int fd = open(path.fileSystemRepresentation, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    struct stat st;
    if (fd < 0) HIANeed(NO, @"private directory unavailable");
    if (fstat(fd, &st) != 0 || !S_ISDIR(st.st_mode) || st.st_uid != getuid() ||
        (st.st_mode & 0777) != 0700) { close(fd); HIANeed(NO, @"private directory custody"); }
    return fd;
}
static void HIAAssertDirectory(int directory, NSString *path) {
    struct stat opened,named;
    HIANeed(fstat(directory,&opened)==0 && lstat(path.fileSystemRepresentation,&named)==0 &&
            S_ISDIR(opened.st_mode) && S_ISDIR(named.st_mode) &&
            opened.st_dev==named.st_dev && opened.st_ino==named.st_ino &&
            opened.st_uid==getuid() && named.st_uid==getuid() &&
            (opened.st_mode&0777)==0700 && (named.st_mode&0777)==0700,
            @"private session directory replaced or custody changed");
}
static NSData *HIAReadAt(int directory, const char *name) {
    int fd = openat(directory, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) HIANeed(NO, @"session file unavailable");
    @try {
        struct stat a, b, named;
        HIANeed(fstat(fd, &a) == 0 && S_ISREG(a.st_mode) && a.st_nlink == 1 &&
                a.st_uid == getuid() && (a.st_mode & 0777) == 0600 &&
                a.st_size > 0 && a.st_size <= 65536, @"session file custody");
        NSMutableData *data = [NSMutableData dataWithLength:(NSUInteger)a.st_size];
        size_t pos = 0;
        while (pos < data.length) {
            ssize_t n = read(fd, (char *)data.mutableBytes + pos, data.length - pos);
            if (n < 0 && errno == EINTR) continue;
            HIANeed(n > 0, @"short session file"); pos += (size_t)n;
        }
        char extra;
        HIANeed(read(fd, &extra, 1) == 0 && fstat(fd, &b) == 0 &&
                a.st_dev == b.st_dev && a.st_ino == b.st_ino && a.st_size == b.st_size &&
                a.st_mode == b.st_mode && a.st_uid == b.st_uid && b.st_nlink == 1 &&
                a.st_mtimespec.tv_sec == b.st_mtimespec.tv_sec &&
                a.st_mtimespec.tv_nsec == b.st_mtimespec.tv_nsec &&
                a.st_ctimespec.tv_sec == b.st_ctimespec.tv_sec &&
                a.st_ctimespec.tv_nsec == b.st_ctimespec.tv_nsec &&
                fstatat(directory,name,&named,AT_SYMLINK_NOFOLLOW)==0 &&
                b.st_dev==named.st_dev && b.st_ino==named.st_ino && b.st_size==named.st_size &&
                b.st_mode==named.st_mode && b.st_uid==named.st_uid && named.st_nlink==1 &&
                b.st_mtimespec.tv_sec==named.st_mtimespec.tv_sec &&
                b.st_mtimespec.tv_nsec==named.st_mtimespec.tv_nsec &&
                b.st_ctimespec.tv_sec==named.st_ctimespec.tv_sec &&
                b.st_ctimespec.tv_nsec==named.st_ctimespec.tv_nsec, @"session changed during read");
        return data;
    } @finally { close(fd); }
}
static void HIAWriteAt(int directory, NSData *data, NSData *expected, BOOL initial) {
    if (!initial) HIANeed([HIAReadAt(directory, "session.json") isEqual:expected],
                          @"session changed outside its owner");
    unsigned char nonce[12]; arc4random_buf(nonce, sizeof(nonce));
    NSString *name = [@"session-" stringByAppendingString:HIAHex([NSData dataWithBytes:nonce length:sizeof(nonce)])];
    int fd = openat(directory, name.UTF8String, O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC, 0600);
    HIANeed(fd >= 0, @"new session record");
    BOOL installed = NO;
    @try {
        size_t pos = 0;
        while (pos < data.length) {
            ssize_t n = write(fd, (const char *)data.bytes + pos, data.length-pos);
            if (n < 0 && errno == EINTR) continue;
            HIANeed(n > 0, @"write session record"); pos += (size_t)n;
        }
        HIANeed(fsync(fd) == 0, @"sync session record");
        if (initial) {
            HIANeed(linkat(directory, name.UTF8String, directory, "session.json", 0) == 0,
                    @"existing session cannot be replaced");
            HIANeed(unlinkat(directory, name.UTF8String, 0) == 0, @"remove temporary session link");
        } else {
            HIANeed(renameat(directory, name.UTF8String, directory, "session.json") == 0,
                    @"replace owned session record");
        }
        installed = YES;
        HIANeed(fsync(directory) == 0, @"sync session directory");
    } @finally {
        close(fd);
        if (!installed) unlinkat(directory, name.UTF8String, 0);
    }
}
static BOOL HIAWait(int fd, short events, uint64_t deadline) {
    for (;;) {
        uint64_t now = HIANow();
        if (now >= deadline) return NO;
        uint64_t ms = (deadline-now+999999)/1000000;
        struct pollfd p = {fd, events, 0};
        int ready = poll(&p, 1, (int)MIN(ms, (uint64_t)1000));
        if (ready < 0 && errno == EINTR) continue;
        if (ready < 0) return NO;
        if (ready > 0) return (p.revents & (events|POLLHUP)) != 0;
    }
}
static BOOL HIAReadExact(int fd, void *buffer, size_t count, uint64_t deadline) {
    size_t pos = 0;
    while (pos < count) {
        if (!HIAWait(fd, POLLIN, deadline)) return NO;
        ssize_t n = recv(fd, (char *)buffer+pos, count-pos, 0);
        if (n < 0 && (errno == EINTR || errno == EAGAIN)) continue;
        if (n <= 0) return NO;
        pos += (size_t)n;
    }
    return YES;
}
static BOOL HIAWriteExact(int fd, NSData *data, uint64_t deadline) {
    size_t pos = 0;
    while (pos < data.length) {
        if (!HIAWait(fd, POLLOUT, deadline)) return NO;
        ssize_t n = send(fd, (const char *)data.bytes+pos, data.length-pos, 0);
        if (n < 0 && (errno == EINTR || errno == EAGAIN)) continue;
        if (n <= 0) return NO;
        pos += (size_t)n;
    }
    return YES;
}
static NSData *HIAMAC(NSData *key, const char *domain, size_t domainLength, NSData *frame) {
    CCHmacContext ctx; unsigned char mac[CC_SHA256_DIGEST_LENGTH];
    CCHmacInit(&ctx, kCCHmacAlgSHA256, key.bytes, key.length);
    CCHmacUpdate(&ctx, domain, domainLength); CCHmacUpdate(&ctx, frame.bytes, frame.length);
    CCHmacFinal(&ctx, mac); return [NSData dataWithBytes:mac length:sizeof(mac)];
}
static BOOL HIAEqualMAC(NSData *a, NSData *b) {
    if (a.length != 32 || b.length != 32) return NO;
    const unsigned char *x=a.bytes,*y=b.bytes; unsigned int d=0;
    for (NSUInteger i=0;i<32;i++) d |= x[i]^y[i];
    return d == 0;
}
static NSData *HIAResponse(NSData *key, NSDictionary *response) {
    NSData *payload = HIAJSON(response);
    HIANeed(payload.length <= HIAResponseLimit, @"response exceeds closed bound");
    uint32_t length = htonl((uint32_t)payload.length);
    NSMutableData *frame = [NSMutableData dataWithBytes:HIAResponseMagic length:8];
    [frame appendBytes:&length length:4]; [frame appendData:payload];
    [frame appendData:HIAMAC(key,HIAResponseDomain,sizeof(HIAResponseDomain),frame)];
    return frame;
}

@implementation HIALanTransport {
    int _directory, _lock, _listener;
    NSMutableDictionary *_state;
    NSString *_directoryPath;
    NSData *_expected, *_key;
    HIALanRun _run;
    HIALanReceipt _receipt;
    HIALanStatus _status;
    HIALanEvent _event;
    atomic_bool _stop;
}
+ (NSDictionary *)createSessionAtDirectory:(NSString *)directory bindIPv4:(NSString *)address
                                     port:(NSUInteger)port lifetimeSeconds:(NSUInteger)lifetime
                          connectionLimit:(NSUInteger)limit {
    HIAPrivateIPv4(address);
    HIANeed(port <= 65535 && lifetime >= 1 && lifetime <= 600 && limit >= 1 && limit <= 96,
            @"closed session bounds");
    HIANeed(mkdir(directory.fileSystemRepresentation, 0700) == 0, @"new session directory required");
    int dir = HIADirectory(directory);
    @try {
        unsigned char key[32], session[16]; arc4random_buf(key,sizeof(key)); arc4random_buf(session,sizeof(session));
        uint64_t now = HIANow();
        NSDictionary *state = @{@"schema":@"hepta.hia.apple-lan-session.v1",
            @"session":HIAHex([NSData dataWithBytes:session length:sizeof(session)]),
            @"key":HIAHex([NSData dataWithBytes:key length:sizeof(key)]), @"bind":address, @"port":@(port),
            @"created_ns":@(now), @"deadline_ns":@(now+(uint64_t)lifetime*1000000000ULL),
            @"boot":HIABoot(), @"connection_limit":@(limit), @"connections":@0, @"last_seq":@0};
        HIAWriteAt(dir,HIAJSON(state),nil,YES);
        return state; /* Local pairing custody only; callers must not publish this key. */
    } @finally { close(dir); }
}
- (instancetype)initWithDirectory:(NSString *)directory run:(HIALanRun)run
                         receipt:(HIALanReceipt)receipt status:(HIALanStatus)status
                           event:(HIALanEvent)event {
    self=[super init]; if (!self) return nil;
    _directory=_lock=_listener=-1; atomic_init(&_stop,false);
    @try {
        HIANeed(run != nil && receipt != nil && status != nil, @"all journal callbacks required");
        _run=[run copy]; _receipt=[receipt copy]; _status=[status copy]; _event=[event copy];
        _directory=HIADirectory(directory);_directoryPath=[directory copy];
        HIAAssertDirectory(_directory,_directoryPath);
        _lock=openat(_directory,"owner.lock",O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC,0600);
        struct stat lockStat;
        HIANeed(_lock >= 0 && fstat(_lock,&lockStat)==0 && S_ISREG(lockStat.st_mode) &&
                lockStat.st_nlink==1 && lockStat.st_uid==getuid() && (lockStat.st_mode&0777)==0600 &&
                flock(_lock,LOCK_EX|LOCK_NB)==0, @"session already owned or lock custody differs");
        _expected=HIAReadAt(_directory,"session.json");
        NSError *error=nil;
        id value=[NSJSONSerialization JSONObjectWithData:_expected options:NSJSONReadingMutableContainers error:&error];
        NSSet *keys=[NSSet setWithArray:@[@"schema",@"session",@"key",@"bind",@"port",@"created_ns",
                                        @"deadline_ns",@"boot",@"connection_limit",@"connections",@"last_seq"]];
        HIANeed([value isKindOfClass:NSMutableDictionary.class] && error==nil &&
                [[NSSet setWithArray:[value allKeys]] isEqual:keys], @"closed session schema");
        _state=value;
        HIANeed([_state[@"schema"] isEqual:@"hepta.hia.apple-lan-session.v1"] &&
                HIAIsHex(_state[@"session"],32) && [_state[@"boot"] isEqual:HIABoot()], @"session identity/boot");
        _key=HIAUnhex(_state[@"key"],32);
        uint64_t created=HIANumber(_state[@"created_ns"],UINT64_MAX);
        uint64_t deadline=HIANumber(_state[@"deadline_ns"],UINT64_MAX);
        uint64_t limit=HIANumber(_state[@"connection_limit"],96);
        HIANeed(deadline>created && deadline-created<=600000000000ULL && HIANow()<deadline &&
                created<=HIANow() && limit>=1 && HIANumber(_state[@"connections"],96)<limit,
                @"original session deadline or connection allowance exhausted");
        HIANumber(_state[@"last_seq"],9007199254740991ULL);
        NSUInteger port=(NSUInteger)HIANumber(_state[@"port"],65535);
        HIAPrivateIPv4(_state[@"bind"]);
        _listener=socket(AF_INET,SOCK_STREAM,0);
        int one=1; HIANeed(_listener>=0 && fcntl(_listener,F_SETFD,FD_CLOEXEC)==0 &&
                          setsockopt(_listener,SOL_SOCKET,SO_REUSEADDR,&one,sizeof(one))==0,
                          @"listener creation");
        struct sockaddr_in address={0};address.sin_len=sizeof(address);address.sin_family=AF_INET;
        address.sin_port=htons((uint16_t)port);
        HIANeed(inet_pton(AF_INET,[_state[@"bind"] UTF8String],&address.sin_addr)==1 &&
                bind(_listener,(struct sockaddr *)&address,sizeof(address))==0 &&
                listen(_listener,4)==0, @"bind exact LAN interface");
        socklen_t size=sizeof(address);
        HIANeed(getsockname(_listener,(struct sockaddr *)&address,&size)==0 && size==sizeof(address),
                @"bound listener identity");
        if (port==0) { _state[@"port"]=@(ntohs(address.sin_port)); [self persist]; }
        HIANeed(fcntl(_listener,F_SETFL,O_NONBLOCK)==0, @"nonblocking listener");
    } @catch (NSException *error) {
        if (_listener>=0) {close(_listener);_listener=-1;}
        if (_lock>=0) {close(_lock);_lock=-1;}
        if (_directory>=0) {close(_directory);_directory=-1;}
        @throw error;
    }
    return self;
}
- (void)dealloc {
    if (_listener>=0) close(_listener);
    if (_lock>=0) close(_lock);
    if (_directory>=0) close(_directory);
}
- (void)persist {
    HIAAssertDirectory(_directory,_directoryPath);
    NSData *next=HIAJSON(_state);
    HIAWriteAt(_directory,next,_expected,NO);_expected=next;
}
- (NSDictionary *)connectionInformation {
    NSMutableDictionary *info=[_state mutableCopy];[info removeObjectForKey:@"key"];
    info[@"foreground_only"]=@YES; info[@"hard_native_cpu_owner"]=@NO;
    info[@"hard_native_wall_owner"]=@NO; info[@"hard_native_address_space_owner"]=@NO;
    return info;
}
- (void)requestStop { atomic_store(&_stop,true); }
- (void)emit:(NSDictionary *)event { if (_event) _event(event); }
- (void)handle:(int)fd deadline:(uint64_t)deadline {
    unsigned char header[12];
    HIANeed(HIAReadExact(fd,header,sizeof(header),deadline) &&
            memcmp(header,HIARequestMagic,8)==0, @"frame header");
    uint32_t encoded;memcpy(&encoded,header+8,4);uint32_t length=ntohl(encoded);
    HIANeed(length>0 && length<=HIAFrameLimit, @"frame length");
    NSMutableData *payload=[NSMutableData dataWithLength:length];unsigned char received[32];
    HIANeed(HIAReadExact(fd,payload.mutableBytes,length,deadline) &&
            HIAReadExact(fd,received,sizeof(received),deadline), @"complete authenticated frame");
    HIANeed(HIAWait(fd,POLLIN,deadline), @"request EOF deadline");
    unsigned char extra;
    HIANeed(recv(fd,&extra,1,0)==0, @"request trailing bytes or missing EOF");
    NSMutableData *frame=[NSMutableData dataWithBytes:header length:sizeof(header)];[frame appendData:payload];
    HIANeed(HIAEqualMAC(HIAMAC(_key,HIARequestDomain,sizeof(HIARequestDomain),frame),
                       [NSData dataWithBytes:received length:sizeof(received)]), @"authentication");
    [frame appendBytes:received length:sizeof(received)];
    NSString *requestSHA=HIASHA(frame);
    const unsigned char *p=payload.bytes;
    for (NSUInteger i=0;i<payload.length;i++)
        HIANeed((p[i]>=32 && p[i]<=126) || p[i]=='\t' || (p[i]=='\n' && i==payload.length-1),
                @"closed ASCII request");
    HIANeed(p[payload.length-1]=='\n', @"request newline");
    NSString *text=[[NSString alloc] initWithData:payload encoding:NSASCIIStringEncoding];
    NSArray *parts=[[text substringToIndex:text.length-1] componentsSeparatedByString:@"\t"];
    HIANeed(parts.count>=3 && [parts[0] isEqual:_state[@"session"]], @"request session");
    uint64_t sequence=HIADecimal(parts[1],9007199254740991ULL);
    HIANeed(sequence>HIANumber(_state[@"last_seq"],9007199254740991ULL), @"request sequence");
    NSString *operation=parts[2],*key=nil;NSDictionary *identity=nil;
    if ([operation isEqual:@"status"]) HIANeed(parts.count==3, @"status arguments");
    else if ([operation isEqual:@"receipt"]) {
        HIANeed(parts.count==4 && HIAKey(parts[3]), @"receipt arguments");key=parts[3];
    } else if ([operation isEqual:@"run"]) {
        HIANeed(parts.count==10 && HIAKey(parts[3]) && HIAKey(parts[4]) &&
                ([parts[5] isEqual:@"8"] || [parts[5] isEqual:@"9"]) &&
                HIAIsHex(parts[8],64) && HIAIsHex(parts[9],64), @"run identity");
        key=parts[3];uint64_t byte=HIADecimal(parts[6],255),size=HIADecimal(parts[7],1024);
        identity=@{@"id":parts[4],@"version":parts[5],@"byte":@(byte),@"size":@(size),
                   @"core_sha256":parts[8],@"prepared_manifest_sha256":parts[9]};
    } else HIANeed(NO, @"unsupported operation");
    HIANeed(HIANow()<HIANumber(_state[@"deadline_ns"],UINT64_MAX), @"original admission deadline");
    _state[@"last_seq"]=@(sequence);[self persist];
    NSMutableDictionary *response=[@{@"schema":@"hepta.hia.apple-lan-response.v1",
        @"session":_state[@"session"],@"seq":@(sequence),@"request_sha256":requestSHA,
        @"phase":@"TRANSPORT_ACCEPTED"} mutableCopy];
    [self emit:@{@"type":@"TRANSPORT_ACCEPTED",@"seq":@(sequence),@"request_sha256":requestSHA,
                 @"operation":operation}];
    BOOL acknowledged=HIAWriteExact(fd,HIAResponse(_key,response),deadline);
    /* Once durably accepted, dispatch even if the client loses the ACK. The
     * request journal must decide commit/replay/HOLD; transport never retries. */
    @try {
        NSDictionary *result;
        HIANeed(HIANow()<HIANumber(_state[@"deadline_ns"],UINT64_MAX), @"original session expired before dispatch");
        if ([operation isEqual:@"run"]) result=_run(key,identity);
        else if ([operation isEqual:@"receipt"]) result=_receipt(key);
        else result=_status();
        HIANeed([result isKindOfClass:NSDictionary.class], @"journal result type");
        response[@"phase"]=@"RESULT";response[@"result"]=result;
    } @catch (NSException *error) {
        response[@"phase"]=@"REFUSED";
        response[@"error"]=@{@"name":error.name?:@"JournalRefusal",@"reason":error.reason?:@"request refused"};
    }
    BOOL delivered=acknowledged && HIAWriteExact(fd,HIAResponse(_key,response),deadline);
    [self emit:@{@"type":@"RESPONSE_FINISHED",@"seq":@(sequence),@"request_sha256":requestSHA,
                 @"phase":response[@"phase"],@"ack_written":@(acknowledged),@"result_written":@(delivered)}];
}
- (NSDictionary *)serve {
    uint64_t initial=HIANumber(_state[@"connections"],96);
    while (!atomic_load(&_stop) && HIANow()<HIANumber(_state[@"deadline_ns"],UINT64_MAX) &&
           HIANumber(_state[@"connections"],96)<HIANumber(_state[@"connection_limit"],96)) {
        @autoreleasepool {
            uint64_t waitUntil=MIN(HIANow()+250000000ULL,HIANumber(_state[@"deadline_ns"],UINT64_MAX));
            if (!HIAWait(_listener,POLLIN,waitUntil)) continue;
            struct sockaddr_in peer;socklen_t length=sizeof(peer);
            int fd=accept(_listener,(struct sockaddr *)&peer,&length);
            if (fd<0 && (errno==EINTR || errno==EAGAIN || errno==EWOULDBLOCK)) continue;
            HIANeed(fd>=0, @"accept connection");
            @try {
                int one=1;
                HIANeed(fcntl(fd,F_SETFD,FD_CLOEXEC)==0 && fcntl(fd,F_SETFL,O_NONBLOCK)==0 &&
                        setsockopt(fd,SOL_SOCKET,SO_NOSIGPIPE,&one,sizeof(one))==0, @"bounded connection");
                _state[@"connections"]=@(HIANumber(_state[@"connections"],96)+1);[self persist];
                uint64_t deadline=MIN(HIANow()+8000000000ULL,HIANumber(_state[@"deadline_ns"],UINT64_MAX));
                [self emit:@{@"type":@"CONNECTION_ACCEPTED",@"connections":_state[@"connections"],
                    @"peer_ipv4":[NSString stringWithUTF8String:inet_ntoa(peer.sin_addr)],
                    @"peer_port":@(ntohs(peer.sin_port)),@"original_deadline_ns":_state[@"deadline_ns"]}];
                [self handle:fd deadline:deadline];
            } @catch (NSException *error) {
                [self emit:@{@"type":@"REFUSED_BEFORE_RESULT",@"name":error.name?:@"HIALanRefusal",
                             @"reason":error.reason?:@"connection refused"}];
            } @finally {shutdown(fd,SHUT_RDWR);close(fd);}
        }
    }
    return @{@"schema":@"hepta.hia.apple-lan-transport-stop.v1",@"session":_state[@"session"],
        @"connections_served":@(HIANumber(_state[@"connections"],96)-initial),
        @"connection_information":[self connectionInformation],
        @"business_execution_qualified":@NO,@"ios_device_network_recovery_qualified":@NO};
}
@end
