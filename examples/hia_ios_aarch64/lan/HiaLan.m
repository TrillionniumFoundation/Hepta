#import "HiaLan.h"
#import <CommonCrypto/CommonDigest.h>
#import <CommonCrypto/CommonHMAC.h>
#import <Security/SecRandom.h>
#import <TargetConditionals.h>
#include <arpa/inet.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <limits.h>
#include <mach/mach.h>
#include <mach/mach_time.h>
#include <mach/vm_map.h>
#include <mach-o/dyld.h>
#include <mach-o/getsect.h>
#include <net/if.h>
#include <poll.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <string.h>
#include <sys/file.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <unistd.h>

extern uint64_t digest(uint8_t,size_t,size_t) __attribute__((visibility("hidden")));
static const uint64_t SESSION_NS=600000000000ULL,CONNECTION_NS=8000000000ULL;
static const NSUInteger MAX_FILE=1U<<20,MAX_RESPONSE=4U<<20,MAX_CONNECTIONS=96,MAX_REQUESTS=128;
static int directoryFD=-1,lockFD=-1,listenerFD=-1,wakeRead=-1,wakeWrite=-1;
static pthread_t serverThread;
static BOOL threadStarted=NO,statePoisoned=NO;
static pthread_mutex_t dataMutex=PTHREAD_MUTEX_INITIALIZER;
static atomic_bool stopping=false,threadFinished=false;
static NSMutableDictionary *state,*session;
static NSDictionary *application,*bootIdentity;
static NSString *binding,*terminalReason,*directoryPath;
static struct stat directoryIdentity;
static NSData *businessSnapshot;
static const uint8_t *businessAddress;
static uint64_t businessBytes,entryOffset,nativeCalls=0;
#if HIA_LAN_COMPONENT_CONTROLS
static NSString *faultPoint;
#endif

static HIA_HOST BOOL fail(NSString *reason,NSError **error) {
    if(error)*error=[NSError errorWithDomain:@"hepta.hia.ios-lan.reference" code:1
        userInfo:@{NSLocalizedDescriptionKey:reason}];
    return NO;
}
_Static_assert(__BYTE_ORDER__==__ORDER_LITTLE_ENDIAN__,"Apple arm64 little-endian target");
static HIA_HOST uint16_t network16(uint16_t value) {return __builtin_bswap16(value);}
static HIA_HOST uint32_t network32(uint32_t value) {return __builtin_bswap32(value);}
static HIA_HOST uint64_t nowNS(void) {
    mach_timebase_info_data_t ratio;
    if(mach_timebase_info(&ratio)!=KERN_SUCCESS || !ratio.denom)return 0;
    __uint128_t value=(__uint128_t)mach_continuous_time()*ratio.numer/ratio.denom;
    return value<=UINT64_MAX?(uint64_t)value:0;
}
static HIA_HOST NSDictionary *readBoot(NSError **error) {
    int keys[2]={CTL_KERN,KERN_BOOTTIME};struct timeval boot;size_t count=sizeof(boot);
    if(sysctl(keys,2,&boot,&count,NULL,0) || count!=sizeof(boot) || boot.tv_sec<=0 ||
       boot.tv_usec<0 || boot.tv_usec>=1000000){fail(@"kernel boot identity unavailable",error);return nil;}
    return @{@"seconds":@(boot.tv_sec),@"microseconds":@(boot.tv_usec)};
}
static HIA_HOST NSString *hex(NSData *data) {
    const uint8_t *bytes=data.bytes;static const char digits[]="0123456789abcdef";
    NSMutableData *encoded=[NSMutableData dataWithLength:data.length*2];char *out=encoded.mutableBytes;
    for(NSUInteger i=0;i<data.length;i++){out[2*i]=digits[bytes[i]>>4];out[2*i+1]=digits[bytes[i]&15];}
    return [[NSString alloc] initWithData:encoded encoding:NSASCIIStringEncoding];
}
static HIA_HOST NSData *unhex(NSString *value,NSUInteger count,NSError **error) {
    if(![value isKindOfClass:NSString.class] || value.length!=count*2){fail(@"exact lowercase hex length",error);return nil;}
    NSData *encoded=[value dataUsingEncoding:NSASCIIStringEncoding allowLossyConversion:NO];
    if(encoded.length!=count*2){fail(@"ASCII lowercase hex required",error);return nil;}
    const uint8_t *text=encoded.bytes;NSMutableData *out=[NSMutableData dataWithLength:count];uint8_t *bytes=out.mutableBytes;
    for(NSUInteger i=0;i<count;i++){
        unsigned a=text[2*i],b=text[2*i+1];
        if(!((a>='0'&&a<='9')||(a>='a'&&a<='f')) || !((b>='0'&&b<='9')||(b>='a'&&b<='f'))){fail(@"canonical lowercase hex required",error);return nil;}
        a=a<='9'?a-'0':a-'a'+10;b=b<='9'?b-'0':b-'a'+10;bytes[i]=(uint8_t)((a<<4)|b);
    }
    return out;
}
static HIA_HOST NSString *hash(NSData *raw) {
    uint8_t digestBytes[CC_SHA256_DIGEST_LENGTH];CC_SHA256(raw.bytes,(CC_LONG)raw.length,digestBytes);
    return hex([NSData dataWithBytes:digestBytes length:sizeof(digestBytes)]);
}
static HIA_HOST BOOL equalBytes(NSData *left,NSData *right) {
    if(left.length!=right.length)return NO;
    const uint8_t *a=left.bytes,*b=right.bytes;uint8_t difference=0;
    for(NSUInteger i=0;i<left.length;i++)difference|=a[i]^b[i];
    return difference==0;
}
static HIA_HOST BOOL unsignedInteger(id value,uint64_t maximum,uint64_t *out) {
    if(![value isKindOfClass:NSNumber.class] || CFGetTypeID((__bridge CFTypeRef)value)==CFBooleanGetTypeID() ||
       CFNumberIsFloatType((__bridge CFNumberRef)value) || [value longLongValue]<0)return NO;
    uint64_t number=[value unsignedLongLongValue];if(number>maximum)return NO;
    if(out)*out=number;return YES;
}
static HIA_HOST BOOL requestID(id value) {
    if(![value isKindOfClass:NSString.class] || [value length]<1 || [value length]>64)return NO;
    NSData *raw=[value dataUsingEncoding:NSASCIIStringEncoding allowLossyConversion:NO];if(raw.length!=[value length])return NO;
    const uint8_t *p=raw.bytes;for(NSUInteger i=0;i<raw.length;i++)
        if(!((p[i]>='a'&&p[i]<='z')||(p[i]>='A'&&p[i]<='Z')||(p[i]>='0'&&p[i]<='9')||p[i]=='_'||p[i]=='-'))return NO;
    return YES;
}
static HIA_HOST NSData *canonical(id value,NSError **error) {
    if(![NSJSONSerialization isValidJSONObject:value]){fail(@"ordinary finite JSON object",error);return nil;}
    NSData *raw=[NSJSONSerialization dataWithJSONObject:value options:(NSJSONWritingSortedKeys|NSJSONWritingWithoutEscapingSlashes) error:error];
    if(!raw || raw.length>=MAX_FILE){if(raw)fail(@"bounded canonical JSON",error);return nil;}
    NSMutableData *result=[raw mutableCopy];uint8_t newline=10;[result appendBytes:&newline length:1];return result;
}
static HIA_HOST id document(NSData *raw,NSError **error) {
    if(!raw || !raw.length || raw.length>MAX_FILE){fail(@"bounded complete JSON bytes",error);return nil;}
    id parsed=[NSJSONSerialization JSONObjectWithData:raw options:NSJSONReadingMutableContainers error:error];
    if(!parsed)return nil;NSData *encoded=canonical(parsed,error);
    // The sole persisted representation rejects duplicates, trailing bytes and alternative numeric syntax.
    if(!encoded || ![raw isEqualToData:encoded]){fail(@"noncanonical or duplicate-key JSON document",error);return nil;}
    return parsed;
}
static HIA_HOST BOOL sameStat(const struct stat *a,const struct stat *b) {
    return a->st_dev==b->st_dev && a->st_ino==b->st_ino && a->st_mode==b->st_mode &&
        a->st_nlink==b->st_nlink && a->st_uid==b->st_uid && a->st_gid==b->st_gid &&
        a->st_size==b->st_size && a->st_mtimespec.tv_sec==b->st_mtimespec.tv_sec &&
        a->st_mtimespec.tv_nsec==b->st_mtimespec.tv_nsec && a->st_ctimespec.tv_sec==b->st_ctimespec.tv_sec &&
        a->st_ctimespec.tv_nsec==b->st_ctimespec.tv_nsec;
}
static HIA_HOST BOOL ownFile(const struct stat *s) {
    return S_ISREG(s->st_mode) && s->st_nlink==1 && s->st_uid==geteuid() &&
        (s->st_mode&0777)==0600 && s->st_size>=0 && (uint64_t)s->st_size<=MAX_FILE;
}
static HIA_HOST BOOL directoryStable(NSError **error) {
    struct stat held,path;
    if(directoryFD<0 || fstat(directoryFD,&held) || lstat(directoryPath.fileSystemRepresentation,&path) ||
       !S_ISDIR(held.st_mode) || held.st_uid!=geteuid() || (held.st_mode&0777)!=0700 ||
       held.st_dev!=directoryIdentity.st_dev || held.st_ino!=directoryIdentity.st_ino ||
       held.st_mode!=path.st_mode || held.st_uid!=path.st_uid ||
       held.st_dev!=path.st_dev || held.st_ino!=path.st_ino)
        {statePoisoned=YES;atomic_store(&stopping,true);return fail(@"private state directory identity changed",error);}
    return YES;
}
static HIA_HOST NSData *readFile(NSString *name,BOOL allowMissing,NSError **error) {
    if(!directoryStable(error))return nil;const char *path=name.fileSystemRepresentation;
    int fd=openat(directoryFD,path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0){if(allowMissing&&errno==ENOENT)return nil;fail(@"open owned regular input",error);return nil;}
    struct stat before,after,last;NSMutableData *raw=nil;BOOL ok=NO;
    if(fstat(fd,&before)==0 && ownFile(&before)){
        raw=[NSMutableData dataWithLength:(NSUInteger)before.st_size];NSUInteger offset=0;
        while(offset<raw.length){ssize_t n=read(fd,(uint8_t*)raw.mutableBytes+offset,raw.length-offset);
            if(n<0&&errno==EINTR)continue;if(n<=0)break;offset+=(NSUInteger)n;}
        uint8_t extra;ssize_t tail;do{tail=read(fd,&extra,1);}while(tail<0&&errno==EINTR);
        ok=offset==raw.length && tail==0 && fstat(fd,&after)==0 &&
            fstatat(directoryFD,path,&last,AT_SYMLINK_NOFOLLOW)==0 && sameStat(&before,&after) && sameStat(&before,&last);
    }
    close(fd);if(!ok){fail(@"complete unchanged private descriptor/path input",error);return nil;}return raw;
}
static HIA_HOST NSString *randomHex(NSUInteger count,NSError **error) {
    NSMutableData *raw=[NSMutableData dataWithLength:count];
    if(SecRandomCopyBytes(kSecRandomDefault,count,raw.mutableBytes)!=errSecSuccess){fail(@"secure random bytes unavailable",error);return nil;}
    return hex(raw);
}
static HIA_HOST BOOL saveFileInner(NSString *name,NSData *raw,NSError **error) {
    if(!directoryStable(error))return NO;
    if(!raw || !raw.length || raw.length>MAX_FILE)return fail(@"bounded persistent output",error);
    struct stat original;const char *path=name.fileSystemRepresentation;
    if(fstatat(directoryFD,path,&original,AT_SYMLINK_NOFOLLOW)==0){if(!ownFile(&original))return fail(@"existing output ownership",error);}
    else if(errno!=ENOENT)return fail(@"existing output observation",error);
    NSString *nonce=randomHex(16,error);if(!nonce)return NO;
    NSString *temporary=[@"transaction-" stringByAppendingString:nonce];
    int fd=openat(directoryFD,temporary.fileSystemRepresentation,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(fd<0)return fail(@"create private unique transaction",error);
    NSUInteger offset=0;BOOL ok=YES;struct stat before,after,pathStat;
    while(offset<raw.length){ssize_t n=write(fd,(const uint8_t*)raw.bytes+offset,raw.length-offset);
        if(n<0&&errno==EINTR)continue;if(n<=0){ok=NO;break;}offset+=(NSUInteger)n;}
    if(ok)ok=fsync(fd)==0 && fstat(fd,&before)==0 && ownFile(&before) && before.st_size==(off_t)raw.length;
    if(ok)ok=renameat(directoryFD,temporary.fileSystemRepresentation,directoryFD,path)==0;
    if(ok)ok=fsync(directoryFD)==0 && fstat(fd,&after)==0 &&
        fstatat(directoryFD,path,&pathStat,AT_SYMLINK_NOFOLLOW)==0 && sameStat(&after,&pathStat) &&
        after.st_dev==before.st_dev && after.st_ino==before.st_ino && ownFile(&after);
    close(fd);
    // Never interpret unpublished transactions as results or delete failed evidence.
    if(!ok)return fail(@"durable atomic transaction did not complete",error);
    NSData *readback=readFile(name,NO,error);
    return (readback && [readback isEqualToData:raw]) || fail(@"committed output readback differs",error);
}
static HIA_HOST BOOL saveFile(NSString *name,NSData *raw,NSError **error) {
    BOOL ok=saveFileInner(name,raw,error);
    if(!ok){terminalReason=@"DURABLE_WRITE_FAILED";statePoisoned=YES;atomic_store(&stopping,true);}
    return ok;
}
static HIA_HOST BOOL saveJSON(NSString *name,id value,NSError **error) {
    NSData *raw=canonical(value,error);return raw && saveFile(name,raw,error);
}
static HIA_HOST BOOL keys(id value,NSArray *expected) {
    return [value isKindOfClass:NSDictionary.class] &&
        [[NSSet setWithArray:[value allKeys]] isEqual:[NSSet setWithArray:expected]];
}
static HIA_HOST BOOL validPin(id value) {
    return keys(value,@[@"bytes",@"sha256"]) && unsignedInteger(value[@"bytes"],64U<<20,NULL) &&
        unhex(value[@"sha256"],32,NULL)!=nil;
}
static HIA_HOST BOOL validBoot(id value) {
    return keys(value,@[@"seconds",@"microseconds"]) &&
        unsignedInteger(value[@"seconds"],INT64_MAX,NULL) && [value[@"seconds"] longLongValue]>0 &&
        unsignedInteger(value[@"microseconds"],999999,NULL);
}
static HIA_HOST NSDictionary *loadedInner(NSError **error) {
    if(!businessAddress || !businessBytes || businessBytes>MAX_FILE){fail(@"bounded loaded business range",error);return nil;}
    _Static_assert(sizeof(vm_address_t)==8 && sizeof(vm_size_t)==8,"64-bit Apple VM interface");
    vm_address_t address=(vm_address_t)businessAddress;vm_size_t size=0;
    vm_region_basic_info_data_64_t info;mach_msg_type_number_t count=VM_REGION_BASIC_INFO_COUNT_64;
    mach_port_t object=MACH_PORT_NULL;
    kern_return_t result=vm_region_64(mach_task_self(),&address,&size,VM_REGION_BASIC_INFO_64,
        (vm_region_info_t)&info,&count,&object);
    if(object!=MACH_PORT_NULL)mach_port_deallocate(mach_task_self(),object);
    uintptr_t entry=(uintptr_t)&digest;
    if(result!=KERN_SUCCESS || count!=VM_REGION_BASIC_INFO_COUNT_64 ||
       address>(uintptr_t)businessAddress || size>UINT64_MAX-address ||
       (uintptr_t)businessAddress>UINT64_MAX-businessBytes ||
       (uintptr_t)businessAddress+businessBytes>address+size ||
       info.protection!=(VM_PROT_READ|VM_PROT_EXECUTE) ||
       entry!=(uintptr_t)businessAddress+entryOffset){fail(@"actual business entry and complete RX mapping",error);return nil;}
    NSData *raw=[NSData dataWithBytes:businessAddress length:(NSUInteger)businessBytes];
    if(![hash(raw) isEqual:application[@"loaded_payload"][@"sha256"]] ||
       (businessSnapshot && ![raw isEqualToData:businessSnapshot])){fail(@"actual loaded business bytes changed",error);return nil;}
    return @{@"address":@((uintptr_t)businessAddress),@"entry_address":@(entry),
        @"protection":@(info.protection),@"payload_hex":hex(raw)};
}
static HIA_HOST NSDictionary *loaded(NSError **error) {
    NSDictionary *value=loadedInner(error);
    if(!value){statePoisoned=YES;atomic_store(&stopping,true);if(!terminalReason)terminalReason=@"LOADED_BUSINESS_REFUSED";}
    return value;
}
static HIA_HOST BOOL admitApplication(NSData *raw,NSError **error) {
    id value=document(raw,error);
    if(!keys(value,@[@"schema",@"source_commit",@"source_tree",@"source_manifest",@"emitter_source",@"platform",
        @"native_workspace_scope",@"workspace_input",@"core",@"business_object",@"loaded_payload"]) ||
       ![value[@"schema"] isEqual:@"hepta.hia.ios-lan-app-input.v1"] ||
       ![value[@"native_workspace_scope"] isEqual:@"DEVELOPMENT_NOT_COLD_QUALIFICATION"] ||
       !unhex(value[@"source_commit"],20,error) || !unhex(value[@"source_tree"],20,error) ||
       !validPin(value[@"source_manifest"]) || !validPin(value[@"emitter_source"]) ||
       !validPin(value[@"workspace_input"]) || !validPin(value[@"core"]) || !validPin(value[@"business_object"]) ||
       !keys(value[@"loaded_payload"],@[@"bytes",@"sha256",@"entry_offset"]) ||
       !unsignedInteger(value[@"loaded_payload"][@"bytes"],MAX_FILE,&businessBytes) || !businessBytes ||
       !unsignedInteger(value[@"loaded_payload"][@"entry_offset"],businessBytes-1,&entryOffset) || entryOffset%4 ||
       !unhex(value[@"loaded_payload"][@"sha256"],32,error))return fail(@"closed application input manifest",error);
#if TARGET_OS_OSX
    if(![value[@"platform"] isEqual:@"macos"])return fail(@"actual macOS platform binding",error);
#elif TARGET_OS_IOS && !TARGET_OS_SIMULATOR
    if(![value[@"platform"] isEqual:@"ios"])return fail(@"actual iOS device platform binding",error);
#else
    return fail(@"unreviewed Apple platform",error);
#endif
    const struct mach_header_64 *header=(const struct mach_header_64*)_dyld_get_image_header(0);
    unsigned long count=0;
    if(!header || header->magic!=MH_MAGIC_64 || header->cputype!=CPU_TYPE_ARM64 || header->cpusubtype!=CPU_SUBTYPE_ARM64_ALL ||
       header->filetype!=MH_EXECUTE)return fail(@"ordinary arm64 executable required",error);
    businessAddress=getsectiondata(header,"__TEXT","__text",&count);
    if(count!=businessBytes)return fail(@"whole business section length",error);
    application=value;binding=hash(raw);
    if(!loaded(error))return NO;
    businessSnapshot=[NSData dataWithBytes:businessAddress length:(NSUInteger)businessBytes];return YES;
}
static HIA_HOST BOOL validIndex(id row,BOOL pending) {
    NSArray *base=@[@"byte",@"size",@"version",@"generation",@"nonce"];
    NSArray *expected=pending?base:[base arrayByAddingObjectsFromArray:@[@"receipt_bytes",@"receipt_sha256"]];
    return keys(row,expected) && unsignedInteger(row[@"byte"],255,NULL) && unsignedInteger(row[@"size"],1024,NULL) &&
        unsignedInteger(row[@"version"],1,NULL) && [row[@"version"] unsignedLongLongValue]==1 &&
        unsignedInteger(row[@"generation"],1000000000,NULL) && unhex(row[@"nonce"],16,NULL) &&
        (pending || (unsignedInteger(row[@"receipt_bytes"],MAX_FILE,NULL) &&
         [row[@"receipt_bytes"] unsignedLongLongValue]>0 && unhex(row[@"receipt_sha256"],32,NULL)));
}
static HIA_HOST NSString *receiptName(NSString *identifier) {return [@"receipt-" stringByAppendingString:identifier];}
static HIA_HOST NSDictionary *admitReceipt(NSData *raw,NSString *identifier,NSDictionary *index,NSError **error) {
    id value=document(raw,error);uint64_t started=0,ended=0,before=0,after=0,address=0,entry=0;
    if(!keys(value,@[@"schema",@"status",@"operation",@"request_id",@"byte",@"size",@"version",@"generation",
        @"app_sha256",@"nonce",@"digest",@"native"]) ||
       ![value[@"schema"] isEqual:@"hepta.hia.ios-lan-receipt.v1"] || ![value[@"status"] isEqual:@"EXECUTED"] ||
       ![value[@"operation"] isEqual:@"run"] || ![value[@"request_id"] isEqual:identifier] ||
       ![value[@"app_sha256"] isEqual:binding] || !unhex(value[@"digest"],32,error) || !unsignedInteger(value[@"byte"],255,NULL) ||
       !unsignedInteger(value[@"size"],1024,NULL) || !unsignedInteger(value[@"version"],1,NULL) ||
       !unsignedInteger(value[@"generation"],1000000000,NULL) || !unhex(value[@"nonce"],16,error)){
        fail(@"closed original execution receipt binding",error);return nil;}
    for(NSString *key in @[@"byte",@"size",@"version",@"generation",@"nonce"])
        if(![value[key] isEqual:index[key]]){fail(@"receipt differs from its retained request",error);return nil;}
    id native=value[@"native"];
    if(!keys(native,@[@"schema",@"pid",@"word_calls",@"calls_before",@"calls_after",@"started_ns",@"ended_ns",
        @"elapsed_ns",@"boot",@"payload_bytes",@"entry_offset",@"address",@"entry_address",
        @"protection_before",@"protection_after",@"payload_before_hex",@"payload_after_hex"]) ||
       ![native[@"schema"] isEqual:@"hepta.hia.apple-in-process-native.v1"] ||
       !unsignedInteger(native[@"pid"],INT_MAX,NULL) || [native[@"pid"] longLongValue]<=0 ||
       !unsignedInteger(native[@"word_calls"],4,NULL) || [native[@"word_calls"] intValue]!=4 ||
       !unsignedInteger(native[@"calls_before"],INT64_MAX-4,&before) || !unsignedInteger(native[@"calls_after"],INT64_MAX,&after) || after!=before+4 ||
       !unsignedInteger(native[@"started_ns"],INT64_MAX,&started) || !started ||
       !unsignedInteger(native[@"ended_ns"],INT64_MAX,&ended) || ended<started ||
       !unsignedInteger(native[@"elapsed_ns"],INT64_MAX,NULL) || [native[@"elapsed_ns"] unsignedLongLongValue]!=ended-started ||
       !validBoot(native[@"boot"]) || !unsignedInteger(native[@"payload_bytes"],MAX_FILE,NULL) ||
       [native[@"payload_bytes"] unsignedLongLongValue]!=businessBytes ||
       !unsignedInteger(native[@"entry_offset"],businessBytes-1,NULL) || [native[@"entry_offset"] unsignedLongLongValue]!=entryOffset ||
       !unsignedInteger(native[@"address"],INT64_MAX,&address) || !address || !unsignedInteger(native[@"entry_address"],INT64_MAX,&entry) || entry!=address+entryOffset ||
       !unsignedInteger(native[@"protection_before"],7,NULL) || [native[@"protection_before"] intValue]!=5 ||
       !unsignedInteger(native[@"protection_after"],7,NULL) || [native[@"protection_after"] intValue]!=5){
        fail(@"original native observation fields",error);return nil;}
    NSData *first=unhex(native[@"payload_before_hex"],(NSUInteger)businessBytes,error);
    NSData *last=unhex(native[@"payload_after_hex"],(NSUInteger)businessBytes,error);
    if(!first || ![first isEqualToData:last] || ![first isEqualToData:businessSnapshot]){
        fail(@"original complete native loaded bytes",error);return nil;}
    NSMutableData *input=[NSMutableData dataWithLength:[value[@"size"] unsignedIntegerValue]];
    if(input.length)memset(input.mutableBytes,[value[@"byte"] intValue],input.length);
    if(![value[@"digest"] isEqual:hash(input)]){fail(@"independent full digest differs",error);return nil;}
    if(index[@"receipt_sha256"] && (![hash(raw) isEqual:index[@"receipt_sha256"]] ||
        raw.length!=[index[@"receipt_bytes"] unsignedIntegerValue])){fail(@"immutable original receipt bytes differ",error);return nil;}
    return value;
}
static HIA_HOST BOOL commitPending(NSString *identifier,NSDictionary *pending,NSData *raw,NSError **error) {
    NSMutableDictionary *index=[pending mutableCopy];index[@"receipt_bytes"]=@(raw.length);index[@"receipt_sha256"]=hash(raw);
    NSMutableDictionary *next=[state mutableCopy];NSMutableDictionary *requests=[state[@"requests"] mutableCopy];
    requests[identifier]=index;next[@"requests"]=requests;next[@"pending"]=NSNull.null;
    if(!saveJSON(@"state.json",next,error))return NO;state=next;return YES;
}
static HIA_HOST BOOL admitState(NSError **error) {
    NSError *readError=nil;NSData *raw=readFile(@"state.json",YES,&readError);
    if(readError){if(error)*error=readError;return NO;}
    if(!raw){
        int copy=dup(directoryFD);DIR *entries=copy<0?NULL:fdopendir(copy);BOOL empty=entries!=NULL;
        if(!entries&&copy>=0)close(copy);struct dirent *item;
        while(entries&&(item=readdir(entries))){if(strcmp(item->d_name,".")&&strcmp(item->d_name,"..")&&strcmp(item->d_name,"LOCK")){empty=NO;break;}}
        if(entries)closedir(entries);
        if(!empty)return fail(@"missing state in a nonempty retained directory",error);
        state=[@{@"schema":@"hepta.hia.ios-lan-state.v1",@"app_sha256":binding,@"version":@1,@"generation":@0,
            @"requests":[NSMutableDictionary new],@"pending":NSNull.null,@"session":NSNull.null} mutableCopy];
        return saveJSON(@"state.json",state,error);
    }
    id value=document(raw,error);
    if(!keys(value,@[@"schema",@"app_sha256",@"version",@"generation",@"requests",@"pending",@"session"]) ||
       ![value[@"schema"] isEqual:@"hepta.hia.ios-lan-state.v1"] || ![value[@"app_sha256"] isEqual:binding] ||
       !unsignedInteger(value[@"version"],1,NULL) || [value[@"version"] intValue]!=1 ||
       !unsignedInteger(value[@"generation"],1000000000,NULL) ||
       ![value[@"requests"] isKindOfClass:NSDictionary.class] || [value[@"requests"] count]>MAX_REQUESTS)
        return fail(@"closed retained application state",error);
    state=value;
    for(id identifier in state[@"requests"]){
        id index=state[@"requests"][identifier];
        if(!requestID(identifier) || !validIndex(index,NO) || [index[@"generation"] longLongValue]>[state[@"generation"] longLongValue])
            return fail(@"retained request index",error);
        NSData *receipt=readFile(receiptName(identifier),NO,error);
        if(!receipt || !admitReceipt(receipt,identifier,index,error))return NO;
    }
    id pending=state[@"pending"];
    if(pending==NSNull.null)return YES;
    if(!keys(pending,@[@"request_id",@"index"]) || !requestID(pending[@"request_id"]) || !validIndex(pending[@"index"],YES) ||
       state[@"requests"][pending[@"request_id"]] || [state[@"requests"] count]>=MAX_REQUESTS ||
       ![pending[@"index"][@"generation"] isEqual:state[@"generation"]])return fail(@"retained pending request",error);
    readError=nil;NSData *receipt=readFile(receiptName(pending[@"request_id"]),YES,&readError);
    if(readError){if(error)*error=readError;return NO;}
    if(!receipt)return YES; // Missing result remains UNKNOWN; never execute it again.
    if(!admitReceipt(receipt,pending[@"request_id"],pending[@"index"],error))return NO;
    return commitPending(pending[@"request_id"],pending[@"index"],receipt,error);
}

static HIA_HOST BOOL localAddress(NSString *text,NSString **mode,NSError **error) {
    if(![text isKindOfClass:NSString.class] || text.length>15){return fail(@"selected local IPv4 required",error);}
    struct in_addr address;const char *value=text.UTF8String;char encoded[INET_ADDRSTRLEN];
    if(!value || inet_pton(AF_INET,value,&address)!=1 || !inet_ntop(AF_INET,&address,encoded,sizeof(encoded)) ||
       ![[NSString stringWithUTF8String:encoded] isEqual:text])return fail(@"canonical IPv4 address",error);
    uint32_t host=network32(address.s_addr);BOOL loopback=host==0x7f000001;
    BOOL private=(host>>24)==10 || (host>>20)==0xac1 || (host>>16)==0xc0a8;
#if HIA_LAN_COMPONENT_CONTROLS && TARGET_OS_OSX
    if(!private && !loopback)return fail(@"private LAN or explicit Mac component loopback",error);
#else
    if(!private || loopback)return fail(@"only a selected private IPv4 LAN endpoint",error);
#endif
    struct ifaddrs *interfaces=NULL;BOOL found=NO;
    if(getifaddrs(&interfaces))return fail(@"enumerate local network interfaces",error);
    for(struct ifaddrs *p=interfaces;p;p=p->ifa_next){
        if(p->ifa_addr && p->ifa_addr->sa_family==AF_INET && (p->ifa_flags&IFF_UP) &&
           ((struct sockaddr_in*)p->ifa_addr)->sin_addr.s_addr==address.s_addr){found=YES;break;}
    }
    freeifaddrs(interfaces);if(!found)return fail(@"address does not belong to an active local interface",error);
    if(mode)*mode=loopback?@"MAC_COMPONENT_LOOPBACK":@"PRIVATE_IPV4_LAN";return YES;
}
static HIA_HOST BOOL admitSession(NSError **error) {
    NSError *readError=nil;NSData *raw=readFile(@"session.json",YES,&readError);
    if(readError){if(error)*error=readError;return NO;}
    if(!raw){if(state[@"session"]!=NSNull.null)return fail(@"original private session file is missing",error);session=nil;return YES;}
    if(state[@"session"]==NSNull.null || ![canonical(state[@"session"],error) isEqualToData:raw])
        return fail(@"private session differs from its retained application checkpoint",error);
    id value=document(raw,error);uint64_t start=0,deadline=0;NSString *mode=nil;
    if(!keys(value,@[@"schema",@"app_sha256",@"enabled",@"session",@"key_hex",@"address",@"port",
        @"started_ns",@"deadline_ns",@"boot",@"last_sequence",@"connections",@"mode"]) ||
       ![value[@"schema"] isEqual:@"hepta.hia.ios-lan-private.v1"] || ![value[@"app_sha256"] isEqual:binding] ||
       ![value[@"enabled"] isKindOfClass:NSNumber.class] || CFGetTypeID((__bridge CFTypeRef)value[@"enabled"])!=CFBooleanGetTypeID() ||
       !unhex(value[@"session"],16,error) || !unhex(value[@"key_hex"],32,error) ||
       !unsignedInteger(value[@"port"],65535,NULL) || [value[@"port"] intValue]<1024 ||
       !unsignedInteger(value[@"started_ns"],INT64_MAX-SESSION_NS,&start) || !start ||
       !unsignedInteger(value[@"deadline_ns"],INT64_MAX,&deadline) || deadline-start!=SESSION_NS ||
       !validBoot(value[@"boot"]) || !unsignedInteger(value[@"last_sequence"],1000000000,NULL) ||
       !unsignedInteger(value[@"connections"],MAX_CONNECTIONS,NULL) ||
       !([value[@"mode"] isEqual:@"PRIVATE_IPV4_LAN"] || [value[@"mode"] isEqual:@"MAC_COMPONENT_LOOPBACK"]))
        return fail(@"closed original private session authority",error);
    // Interface liveness is checked only when actually binding. A paused app can
    // inspect its retained session while the original network is disconnected.
    struct in_addr a;char canonicalAddress[INET_ADDRSTRLEN];NSString *text=value[@"address"];
    if(![text isKindOfClass:NSString.class] || inet_pton(AF_INET,text.UTF8String,&a)!=1 ||
       !inet_ntop(AF_INET,&a,canonicalAddress,sizeof(canonicalAddress)) || ![[NSString stringWithUTF8String:canonicalAddress] isEqual:text])
        return fail(@"retained canonical IPv4",error);
    uint32_t host=network32(a.s_addr);
    mode=host==0x7f000001?@"MAC_COMPONENT_LOOPBACK":@"PRIVATE_IPV4_LAN";
    if(![value[@"mode"] isEqual:mode] ||
       (![mode isEqual:@"MAC_COMPONENT_LOOPBACK"] && !((host>>24)==10 || (host>>20)==0xac1 || (host>>16)==0xc0a8)))
        return fail(@"retained endpoint network scope",error);
#if !HIA_LAN_COMPONENT_CONTROLS || !TARGET_OS_OSX
    if(![mode isEqual:@"PRIVATE_IPV4_LAN"])return fail(@"loopback controls absent from iOS application",error);
#endif
    session=value;return YES;
}
static HIA_HOST BOOL saveSession(NSMutableDictionary *next,NSError **error) {
    // The application checkpoint remembers the original session even if the
    // exported private pairing file is lost. Cross-file interruption refuses
    // reopening; it never grants a replacement session or restores old counters.
    NSMutableDictionary *checkpoint=[state mutableCopy];checkpoint[@"session"]=next;
    if(!saveJSON(@"state.json",checkpoint,error))return NO;
#if HIA_LAN_COMPONENT_CONTROLS && TARGET_OS_OSX
    if(session && [faultPoint isEqual:@"after-session-checkpoint"])_exit(88);
    if(!session && [faultPoint isEqual:@"after-initial-session-checkpoint"])_exit(89);
#endif
    if(!saveJSON(@"session.json",next,error))return NO;
    state=checkpoint;session=next;return YES;
}
static HIA_HOST BOOL sessionLive(NSError **error) {
    if(statePoisoned)return fail(@"durable state failure requires reopening",error);
    if(!directoryStable(error))return NO;
    uint64_t now=nowNS();
    if(!session || ![session[@"enabled"] boolValue] || !now ||
       ![session[@"boot"] isEqual:bootIdentity] || now<[session[@"started_ns"] unsignedLongLongValue] ||
       now>=[session[@"deadline_ns"] unsignedLongLongValue] ||
       [session[@"connections"] unsignedLongLongValue]>MAX_CONNECTIONS)
        return fail(@"original session is stopped, expired, exhausted, or from another boot",error);
    return YES;
}
static HIA_HOST NSDictionary *snapshotLocked(NSError **error) {
    if(!state || !directoryStable(error) || !loaded(error))return nil;
    uint64_t now=nowNS(),deadline=[session[@"deadline_ns"] unsignedLongLongValue];
    BOOL enabled=session && [session[@"enabled"] boolValue];
    return @{@"status":statePoisoned?@"STORE_FAILED":(state[@"pending"]==NSNull.null?@"READY":@"READY_WITH_UNKNOWN"),
        @"state_poisoned":@(statePoisoned),
        @"app_sha256":binding,@"version":state[@"version"],@"generation":state[@"generation"],
        @"retained_requests":@([state[@"requests"] count]),@"pending":state[@"pending"]==NSNull.null?NSNull.null:state[@"pending"][@"request_id"],
        @"native_calls_in_process":@(nativeCalls),@"pid":@(getpid()),@"session_exists":@(session!=nil),
        @"session_enabled":@(enabled),@"listener_running":@(threadStarted&&!atomic_load(&threadFinished)),
        @"session_started_ns":session?session[@"started_ns"]:@0,@"session_deadline_ns":session?session[@"deadline_ns"]:@0,
        @"remaining_ns":@(enabled&&now<deadline?deadline-now:0),@"connections":session?session[@"connections"]:@0,
        @"last_sequence":session?session[@"last_sequence"]:@0,@"terminal_reason":terminalReason?:NSNull.null};
}
static HIA_HOST NSDictionary *retained(NSString *identifier,BOOL includeBytes,NSError **error) {
    NSDictionary *index=state[@"requests"][identifier];
    if(!index){fail(@"request has no committed receipt",error);return nil;}
    NSData *raw=readFile(receiptName(identifier),NO,error);
    NSDictionary *value=raw?admitReceipt(raw,identifier,index,error):nil;
    if(!value){terminalReason=@"RETAINED_RECEIPT_FAILED";statePoisoned=YES;atomic_store(&stopping,true);return nil;}
    NSMutableDictionary *result=[@{@"status":includeBytes?@"RETAINED_RECEIPT":@"REPLAYED",
        @"app_sha256":binding,@"request_id":identifier,@"receipt_bytes":@(raw.length),
        @"receipt_sha256":hash(raw),@"native_calls_in_process":@(nativeCalls)} mutableCopy];
    if(includeBytes)result[@"receipt_utf8"]=[[NSString alloc] initWithData:raw encoding:NSUTF8StringEncoding];
    else {
        result[@"cached"]=@YES;
        for(NSString *key in @[@"byte",@"size",@"version",@"generation",@"digest"])result[key]=value[key];
    }
    return result;
}
static HIA_HOST BOOL reserveRun(NSString *identifier,NSNumber *byte,NSNumber *size,NSString **nonceOut,NSError **error) {
    *nonceOut=nil;id existing=state[@"requests"][identifier];
    if(existing){
        if(![existing[@"byte"] isEqual:byte] || ![existing[@"size"] isEqual:size])
            return fail(@"request identifier already binds another body",error);
        return retained(identifier,NO,error)!=nil;
    }
    if(state[@"pending"]!=NSNull.null)return fail(@"unresolved pending request remains UNKNOWN; no automatic re-execution",error);
    if([state[@"requests"] count]>=MAX_REQUESTS)return fail(@"retained request capacity exhausted",error);
    NSError *readError=nil;NSData *orphan=readFile(receiptName(identifier),YES,&readError);
    if(orphan || readError){statePoisoned=YES;atomic_store(&stopping,true);if(readError&&error)*error=readError;else fail(@"unindexed receipt cannot be overwritten",error);return NO;}
    NSString *nonce=randomHex(16,error);if(!nonce)return NO;
    NSDictionary *index=@{@"byte":byte,@"size":size,@"version":@1,@"generation":state[@"generation"],@"nonce":nonce};
    NSMutableDictionary *next=[state mutableCopy];next[@"pending"]=@{@"request_id":identifier,@"index":index};
    // This durable reservation precedes TRANSPORT_ACCEPTED. The fresh nonce is
    // an in-memory capability held only by this connection, never by a replay.
    if(!saveJSON(@"state.json",next,error))return NO;state=next;*nonceOut=nonce;return YES;
}
static HIA_HOST NSDictionary *executeRun(NSString *identifier,NSNumber *byte,NSNumber *size,NSString *reservation,NSError **error) {
    if(state[@"requests"][identifier]){
        if(reservation){fail(@"cached request cannot acquire fresh native authority",error);return nil;}
        return retained(identifier,NO,error);
    }
    id pending=state[@"pending"];NSDictionary *index=pending==NSNull.null?nil:pending[@"index"];
    if(!reservation || !keys(pending,@[@"request_id",@"index"]) || !validIndex(index,YES) || ![pending[@"request_id"] isEqual:identifier] || ![index[@"byte"] isEqual:byte] ||
       ![index[@"size"] isEqual:size] || ![index[@"nonce"] isEqual:reservation] ||
       ![index[@"generation"] isEqual:state[@"generation"]]){
        fail(@"native entry requires this connection's fresh durable reservation",error);return nil;}
    NSString *nonce=reservation;
#if HIA_LAN_COMPONENT_CONTROLS && TARGET_OS_OSX
    if([faultPoint isEqual:@"after-pending"])_exit(86);
#endif
    NSDictionary *before=loaded(error);if(!before)return nil;
    uint64_t started=nowNS(),callsBefore=nativeCalls;
    if(!started || started>=[session[@"deadline_ns"] unsignedLongLongValue]){fail(@"original session deadline before native entry",error);return nil;}
    uint8_t output[32];
    for(size_t word=0;word<4;word++){
        uint64_t value=digest((uint8_t)byte.unsignedIntValue,(size_t)size.unsignedIntegerValue,word);nativeCalls++;
        for(size_t i=0;i<8;i++)output[word*8+i]=(uint8_t)(value>>(8*i));
    }
    uint64_t ended=nowNS();NSDictionary *after=loaded(error);
    if(!after || ended<started || ended>=[session[@"deadline_ns"] unsignedLongLongValue]){
        fail(@"native return or loaded readback outside original session",error);return nil;}
    NSMutableData *input=[NSMutableData dataWithLength:size.unsignedIntegerValue];if(input.length)memset(input.mutableBytes,byte.intValue,input.length);
    NSString *answer=hex([NSData dataWithBytes:output length:sizeof(output)]);
    if(![answer isEqual:hash(input)]){fail(@"actual direct native digest differs from independent oracle",error);return nil;}
    NSDictionary *native=@{@"schema":@"hepta.hia.apple-in-process-native.v1",@"pid":@(getpid()),@"word_calls":@4,
        @"calls_before":@(callsBefore),@"calls_after":@(nativeCalls),@"started_ns":@(started),@"ended_ns":@(ended),
        @"elapsed_ns":@(ended-started),@"boot":bootIdentity,@"payload_bytes":@(businessBytes),@"entry_offset":@(entryOffset),
        @"address":before[@"address"],@"entry_address":before[@"entry_address"],@"protection_before":before[@"protection"],
        @"protection_after":after[@"protection"],@"payload_before_hex":before[@"payload_hex"],@"payload_after_hex":after[@"payload_hex"]};
    NSDictionary *receipt=@{@"schema":@"hepta.hia.ios-lan-receipt.v1",@"status":@"EXECUTED",@"operation":@"run",
        @"request_id":identifier,@"byte":byte,@"size":size,@"version":@1,@"generation":index[@"generation"],
        @"app_sha256":binding,@"nonce":nonce,@"digest":answer,@"native":native};
    NSData *raw=canonical(receipt,error);
    if(!raw || !admitReceipt(raw,identifier,index,error) || !saveFile(receiptName(identifier),raw,error))return nil;
#if HIA_LAN_COMPONENT_CONTROLS && TARGET_OS_OSX
    if([faultPoint isEqual:@"after-receipt"])_exit(87);
#endif
    if(!commitPending(identifier,index,raw,error))return nil;
    NSMutableDictionary *result=[retained(identifier,NO,error) mutableCopy];
    if(result){result[@"status"]=@"EXECUTED";result[@"cached"]=@NO;}return result;
}
static HIA_HOST NSDictionary *operation(NSArray *words,NSString *reservation,NSError **error) {
    NSString *name=words[0];
    if([name isEqual:@"status"])return snapshotLocked(error);
    if([name isEqual:@"receipt"])return retained(words[1],YES,error);
    if([name isEqual:@"run"])return executeRun(words[1],@([words[2] longLongValue]),@([words[3] longLongValue]),reservation,error);
    if([name isEqual:@"select"]){
        uint64_t generation=[state[@"generation"] unsignedLongLongValue];
        if(state[@"pending"]!=NSNull.null || (uint64_t)[words[2] longLongValue]!=generation || generation>=1000000000){
            fail(@"selection generation conflict or unresolved pending request",error);return nil;}
        NSMutableDictionary *next=[state mutableCopy];next[@"generation"]=@(generation+1);
        if(!saveJSON(@"state.json",next,error))return nil;state=next;
        return @{@"status":@"SELECTED",@"app_sha256":binding,@"version":@1,@"generation":@(generation+1),
            @"selection_scope":@"SAME_PACKAGED_IMAGE_ONLY",@"native_calls_in_process":@(nativeCalls)};
    }
    fail(@"unreviewed business operation",error);return nil;
}

static HIA_HOST BOOL canonicalNumber(NSString *text,uint64_t maximum) {
    NSData *raw=[text dataUsingEncoding:NSASCIIStringEncoding allowLossyConversion:NO];
    if(!raw || !raw.length || raw.length>19 || (raw.length>1&&((const uint8_t*)raw.bytes)[0]=='0'))return NO;
    uint64_t number=0;const uint8_t *p=raw.bytes;
    for(NSUInteger i=0;i<raw.length;i++){if(p[i]<'0'||p[i]>'9')return NO;
        unsigned digit=p[i]-'0';if(digit>maximum || number>(maximum-digit)/10)return NO;number=number*10+digit;}
    return number<=maximum;
}
static HIA_HOST NSArray *requestWords(NSData *raw,uint64_t *sequence,NSError **error) {
    if(!raw.length || raw.length>1024){fail(@"bounded request payload",error);return nil;}
    const uint8_t *bytes=raw.bytes;
    if(bytes[raw.length-1]!=10){fail(@"single request line terminator",error);return nil;}
    for(NSUInteger i=0;i<raw.length-1;i++)if((bytes[i]<32&&bytes[i]!=9) || bytes[i]>126){
        fail(@"request is one ASCII line",error);return nil;}
    NSString *line=[[NSString alloc] initWithBytes:bytes length:raw.length-1 encoding:NSASCIIStringEncoding];
    NSArray *words=[line componentsSeparatedByString:@"\t"];
    if(words.count<3 || ![words[0] isEqual:session[@"session"]] || !canonicalNumber(words[1],1000000000)){
        fail(@"session and canonical sequence fields",error);return nil;}
    NSString *name=words[2];BOOL valid=NO;
    if([name isEqual:@"status"])valid=words.count==3;
    else if([name isEqual:@"receipt"])valid=words.count==4 && requestID(words[3]);
    else if([name isEqual:@"run"])valid=words.count==6 && requestID(words[3]) &&
        canonicalNumber(words[4],255) && canonicalNumber(words[5],1024);
    else if([name isEqual:@"select"])valid=words.count==5 && [words[3] isEqual:@"1"] && canonicalNumber(words[4],1000000000);
    if(!valid){fail(@"closed finite LAN command",error);return nil;}
    *sequence=[words[1] longLongValue];return [words subarrayWithRange:NSMakeRange(2,words.count-2)];
}
static HIA_HOST BOOL waitIO(int fd,short event,uint64_t deadline) {
    for(;;){
        uint64_t now=nowNS();if(atomic_load(&stopping) || !now || now>=deadline)return NO;
        uint64_t milliseconds=(deadline-now+999999)/1000000;if(milliseconds>INT_MAX)milliseconds=INT_MAX;
        struct pollfd descriptors[2]={{.fd=fd,.events=event},{.fd=wakeRead,.events=POLLIN}};
        int result=poll(descriptors,2,(int)milliseconds);
        if(result<0&&errno==EINTR)continue;
        if(result<=0 || descriptors[1].revents || atomic_load(&stopping))return NO;
        if(descriptors[0].revents&POLLNVAL)return NO;
        if(descriptors[0].revents&(event|POLLERR|POLLHUP))return YES;
    }
}
static HIA_HOST BOOL receiveExact(int fd,void *out,size_t length,uint64_t deadline) {
    size_t offset=0;
    while(offset<length){
        if(!waitIO(fd,POLLIN,deadline))return NO;
        ssize_t count=recv(fd,(uint8_t*)out+offset,length-offset,0);
        if(count<0&&(errno==EINTR||errno==EAGAIN||errno==EWOULDBLOCK))continue;
        if(count<=0)return NO;offset+=(size_t)count;
    }
    return YES;
}
static HIA_HOST BOOL sendExact(int fd,NSData *raw,uint64_t deadline) {
    size_t offset=0;
    while(offset<raw.length){
        if(!waitIO(fd,POLLOUT,deadline))return NO;
        ssize_t count=send(fd,(const uint8_t*)raw.bytes+offset,raw.length-offset,0);
        if(count<0&&(errno==EINTR||errno==EAGAIN||errno==EWOULDBLOCK))continue;
        if(count<=0)return NO;offset+=(size_t)count;
    }
    return YES;
}
static HIA_HOST NSData *authenticate(NSData *key,const char *domain,size_t domainBytes,NSData *header,NSData *payload) {
    CCHmacContext context;uint8_t mac[CC_SHA256_DIGEST_LENGTH];
    CCHmacInit(&context,kCCHmacAlgSHA256,key.bytes,key.length);
    CCHmacUpdate(&context,domain,domainBytes);CCHmacUpdate(&context,header.bytes,header.length);
    CCHmacUpdate(&context,payload.bytes,payload.length);CCHmacFinal(&context,mac);
    return [NSData dataWithBytes:mac length:sizeof(mac)];
}
static HIA_HOST NSData *receiveFrame(int fd,NSData *key,uint64_t deadline) {
    uint8_t header[12];if(!receiveExact(fd,header,sizeof(header),deadline) || memcmp(header,"HIAILAN1",8))return nil;
    uint32_t length;memcpy(&length,header+8,4);length=network32(length);if(!length || length>1024)return nil;
    NSMutableData *payload=[NSMutableData dataWithLength:length];uint8_t mac[32];
    if(!receiveExact(fd,payload.mutableBytes,length,deadline) || !receiveExact(fd,mac,sizeof(mac),deadline))return nil;
    // A single frame must end at the peer's actual write EOF; no trailing byte is accepted.
    uint8_t extra;ssize_t tail;
    for(;;){if(!waitIO(fd,POLLIN,deadline))return nil;tail=recv(fd,&extra,1,0);
        if(tail<0&&(errno==EINTR||errno==EAGAIN||errno==EWOULDBLOCK))continue;break;}
    if(tail!=0)return nil;
    static const char domain[]="hepta.hia.ios-lan.request.v1";
    NSData *expected=authenticate(key,domain,sizeof(domain),[NSData dataWithBytes:header length:sizeof(header)],payload);
    return equalBytes(expected,[NSData dataWithBytes:mac length:sizeof(mac)])?payload:nil;
}
static HIA_HOST BOOL respond(int fd,NSData *key,uint64_t sequence,NSString *requestHash,NSString *phase,id extra,uint64_t deadline) {
    NSMutableDictionary *envelope=[@{@"schema":@"hepta.hia.ios-lan-response.v1",@"phase":phase,
        @"session":session[@"session"],@"sequence":@(sequence),@"request_sha256":requestHash} mutableCopy];
    if([phase isEqual:@"RESULT"])envelope[@"result"]=extra;
    else if([phase isEqual:@"REFUSED"])envelope[@"error"]=extra?:@"operation refused";
    NSData *payload=canonical(envelope,NULL);if(!payload || payload.length>MAX_RESPONSE)return NO;
    uint8_t header[12];memcpy(header,"HIAILAR1",8);uint32_t length=network32((uint32_t)payload.length);memcpy(header+8,&length,4);
    NSData *headerData=[NSData dataWithBytes:header length:sizeof(header)];
    static const char domain[]="hepta.hia.ios-lan.response.v1";
    NSData *mac=authenticate(key,domain,sizeof(domain),headerData,payload);
    NSMutableData *frame=[headerData mutableCopy];[frame appendData:payload];[frame appendData:mac];
    return sendExact(fd,frame,deadline);
}
static HIA_HOST void connection(int fd,uint64_t acceptedNS) {
    pthread_mutex_lock(&dataMutex);
    NSData *key=unhex(session[@"key_hex"],32,NULL);
    uint64_t deadline=[session[@"deadline_ns"] unsignedLongLongValue];
    if(acceptedNS<=UINT64_MAX-CONNECTION_NS && acceptedNS+CONNECTION_NS<deadline)deadline=acceptedNS+CONNECTION_NS;
    pthread_mutex_unlock(&dataMutex);
    NSData *payload=receiveFrame(fd,key,deadline);if(!payload)return;
    uint64_t sequence=0;NSError *error=nil;NSString *requestHash=hash(payload),*reservation=nil;
    pthread_mutex_lock(&dataMutex);
    NSArray *words=requestWords(payload,&sequence,&error);
    BOOL admitted=words && !atomic_load(&stopping) && sessionLive(&error) && sequence>[session[@"last_sequence"] unsignedLongLongValue];
    if(admitted){
        NSMutableDictionary *next=[session mutableCopy];next[@"last_sequence"]=@(sequence);
        admitted=saveSession(next,&error);
        if(admitted && [words[0] isEqual:@"run"])
            admitted=reserveRun(words[1],@([words[2] longLongValue]),@([words[3] longLongValue]),&reservation,&error);
    }
    pthread_mutex_unlock(&dataMutex);
    if(!admitted){if(words)respond(fd,key,sequence,requestHash,@"REFUSED",error.localizedDescription?:@"sequence already consumed",deadline);return;}
#if HIA_LAN_COMPONENT_CONTROLS && TARGET_OS_OSX
    if(reservation && [faultPoint isEqual:@"before-accept"])_exit(85);
#endif
    if(!respond(fd,key,sequence,requestHash,@"TRANSPORT_ACCEPTED",nil,deadline))return;
    pthread_mutex_lock(&dataMutex);
    NSDictionary *result=(!atomic_load(&stopping)&&sessionLive(&error))?operation(words,reservation,&error):nil;
    pthread_mutex_unlock(&dataMutex);
    respond(fd,key,sequence,requestHash,result?@"RESULT":@"REFUSED",result?:error.localizedDescription,deadline);
}
static HIA_HOST void *serve(void *unused) {
    (void)unused;@autoreleasepool {
        for(;;){@autoreleasepool {
            pthread_mutex_lock(&dataMutex);NSError *error=nil;
            BOOL live=sessionLive(&error) && [session[@"connections"] unsignedLongLongValue]<MAX_CONNECTIONS;
            uint64_t deadline=[session[@"deadline_ns"] unsignedLongLongValue];
            if(!live && !terminalReason)terminalReason=error.localizedDescription?:@"CONNECTION_BUDGET_EXHAUSTED";
            int listening=listenerFD;pthread_mutex_unlock(&dataMutex);
            if(!live || !waitIO(listening,POLLIN,deadline))break;
            struct sockaddr_in peer;socklen_t length=sizeof(peer);
            int fd=accept(listening,(struct sockaddr*)&peer,&length);
            if(fd<0){if(errno==EAGAIN||errno==EWOULDBLOCK||errno==EINTR)continue;break;}
            uint64_t acceptedNS=nowNS();int yes=1;
            BOOL ready=acceptedNS && fcntl(fd,F_SETFD,FD_CLOEXEC)==0 && fcntl(fd,F_SETFL,O_NONBLOCK)==0 &&
                setsockopt(fd,SOL_SOCKET,SO_NOSIGPIPE,&yes,sizeof(yes))==0;
            pthread_mutex_lock(&dataMutex);
            NSMutableDictionary *next=[session mutableCopy];next[@"connections"]=@([session[@"connections"] unsignedLongLongValue]+1);
            ready=saveSession(next,&error)&&ready;
            pthread_mutex_unlock(&dataMutex);
            if(ready)connection(fd,acceptedNS);
            shutdown(fd,SHUT_RDWR);close(fd); // Only this thread owns accepted/listening descriptors.
        }}
        pthread_mutex_lock(&dataMutex);
        if(listenerFD>=0){close(listenerFD);listenerFD=-1;}
        if(!atomic_load(&stopping)){
            if(!terminalReason)terminalReason=@"ORIGINAL_SESSION_EXPIRED_OR_LISTENER_CLOSED";
            NSMutableDictionary *next=[session mutableCopy];next[@"enabled"]=@NO;
            saveSession(next,NULL);
        }
        atomic_store(&threadFinished,true);pthread_mutex_unlock(&dataMutex);
    }return NULL;
}
static HIA_HOST int openListener(NSString *address,uint16_t port,NSError **error) {
    if(!localAddress(address,NULL,error))return -1;
    int fd=socket(AF_INET,SOCK_STREAM,0),yes=1;
    if(fd<0){fail(@"create owned TCP listener",error);return -1;}
    struct sockaddr_in socketAddress;memset(&socketAddress,0,sizeof(socketAddress));
    socketAddress.sin_len=sizeof(socketAddress);socketAddress.sin_family=AF_INET;socketAddress.sin_port=network16(port);
    inet_pton(AF_INET,address.UTF8String,&socketAddress.sin_addr);
    if(fcntl(fd,F_SETFD,FD_CLOEXEC) || fcntl(fd,F_SETFL,O_NONBLOCK) ||
       setsockopt(fd,SOL_SOCKET,SO_NOSIGPIPE,&yes,sizeof(yes)) ||
       setsockopt(fd,SOL_SOCKET,SO_REUSEADDR,&yes,sizeof(yes)) ||
       bind(fd,(struct sockaddr*)&socketAddress,sizeof(socketAddress)) || listen(fd,8)){
        close(fd);fail(@"bind selected original private TCP endpoint",error);return -1;}
    return fd;
}
static HIA_HOST BOOL startThread(NSError **error) {
    int descriptors[2];if(pipe(descriptors)){close(listenerFD);listenerFD=-1;return fail(@"private listener wake pipe",error);}
    wakeRead=descriptors[0];wakeWrite=descriptors[1];
    if(fcntl(wakeRead,F_SETFD,FD_CLOEXEC) || fcntl(wakeWrite,F_SETFD,FD_CLOEXEC) ||
       fcntl(wakeRead,F_SETFL,O_NONBLOCK) || fcntl(wakeWrite,F_SETFL,O_NONBLOCK)){
        close(wakeRead);close(wakeWrite);wakeRead=wakeWrite=-1;close(listenerFD);listenerFD=-1;
        return fail(@"private nonblocking wake descriptors",error);}
    atomic_store(&stopping,false);atomic_store(&threadFinished,false);terminalReason=nil;
    if(pthread_create(&serverThread,NULL,serve,NULL)){
        close(wakeRead);close(wakeWrite);wakeRead=wakeWrite=-1;close(listenerFD);listenerFD=-1;
        return fail(@"owned serial listener thread",error);}
    threadStarted=YES;return YES;
}
static HIA_HOST BOOL joinThread(NSError **error) {
    if(!threadStarted)return YES;
    atomic_store(&stopping,true);uint8_t byte=1;
    // The wake descriptor remains owned until pthread_join. Never close a socket
    // from another thread or reuse a stale descriptor to interrupt it.
    if(wakeWrite>=0){ssize_t result=write(wakeWrite,&byte,1);(void)result;}
    if(pthread_join(serverThread,NULL))return fail(@"join owned listener thread",error);
    threadStarted=NO;
    if(wakeRead>=0)close(wakeRead);if(wakeWrite>=0)close(wakeWrite);wakeRead=wakeWrite=-1;
    return YES;
}
HIA_HOST BOOL HIALanOpen(NSString *directory,NSData *manifest,NSError **error) {
    if(directoryFD>=0 || threadStarted)return fail(@"only one open application store per process",error);
    if(![directory isKindOfClass:NSString.class] || !directory.isAbsolutePath ||
       ![[directory stringByStandardizingPath] isEqual:directory])return fail(@"canonical absolute private directory",error);
    const char *path=directory.fileSystemRepresentation;char resolved[PATH_MAX];
    if(!path || strlen(path)!=[directory lengthOfBytesUsingEncoding:NSUTF8StringEncoding])return fail(@"complete directory pathname",error);
    if(mkdir(path,0700) && errno!=EEXIST)return fail(@"create application private directory",error);
    if(!realpath(path,resolved) || strcmp(path,resolved))return fail(@"state root contains a symbolic or noncanonical path",error);
    directoryFD=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);directoryPath=directory;
    BOOL ok=directoryFD>=0 && fstat(directoryFD,&directoryIdentity)==0 && directoryStable(error);
    if(ok){
        lockFD=openat(directoryFD,"LOCK",O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK,0600);
        struct stat held,named;
        ok=lockFD>=0 && fstat(lockFD,&held)==0 && ownFile(&held) && held.st_size==0 &&
            fstatat(directoryFD,"LOCK",&named,AT_SYMLINK_NOFOLLOW)==0 && sameStat(&held,&named) &&
            flock(lockFD,LOCK_EX|LOCK_NB)==0;
        if(!ok)fail(@"exclusive descriptor-bound private store lock",error);
    }
    if(ok){bootIdentity=readBoot(error);ok=bootIdentity!=nil && admitApplication(manifest,error) && admitState(error) && admitSession(error);}
    if(!ok){HIALanClose();if(error&&!*error)fail(@"open application state failed",error);}
    return ok;
}
HIA_HOST NSDictionary *HIALanStart(NSString *address,NSError **error) {
    if(threadStarted){fail(@"listener already owned by this process",error);return nil;}
    pthread_mutex_lock(&dataMutex);NSDictionary *result=nil;NSString *mode=nil,*identifier=nil,*key=nil;
    NSMutableDictionary *next=nil;uint64_t started=0;
    struct sockaddr_in actual;socklen_t length=sizeof(actual);
    if(!state || statePoisoned){fail(@"durable state failure requires reopening",error);goto done;}
    if(session){fail(@"a retained session is never replaced or given a new deadline",error);goto done;}
    if(!localAddress(address,&mode,error))goto done;
    listenerFD=openListener(address,0,error);if(listenerFD<0)goto done;
    if(getsockname(listenerFD,(struct sockaddr*)&actual,&length) || length!=sizeof(actual) || network16(actual.sin_port)<1024){
        close(listenerFD);listenerFD=-1;fail(@"actual selected listener endpoint",error);goto done;}
    started=nowNS();identifier=randomHex(16,error);key=randomHex(32,error);
    if(!started || started>INT64_MAX-SESSION_NS || !identifier || !key){close(listenerFD);listenerFD=-1;goto done;}
    next=[@{@"schema":@"hepta.hia.ios-lan-private.v1",@"app_sha256":binding,@"enabled":@YES,
        @"session":identifier,@"key_hex":key,@"address":address,@"port":@(network16(actual.sin_port)),
        @"started_ns":@(started),@"deadline_ns":@(started+SESSION_NS),@"boot":bootIdentity,
        @"last_sequence":@0,@"connections":@0,@"mode":mode} mutableCopy];
    if(!saveSession(next,error)){close(listenerFD);listenerFD=-1;goto done;}
    if(startThread(error))result=[session copy];
done:
    pthread_mutex_unlock(&dataMutex);return result;
}
HIA_HOST NSDictionary *HIALanResume(NSError **error) {
    if(threadStarted&&!atomic_load(&threadFinished)){
        pthread_mutex_lock(&dataMutex);NSDictionary *current=sessionLive(error)?[session copy]:nil;
        pthread_mutex_unlock(&dataMutex);return current;
    }
    if(threadStarted && !joinThread(error))return nil;
    pthread_mutex_lock(&dataMutex);NSDictionary *result=nil;
    if(!state || !sessionLive(error) || [session[@"connections"] unsignedLongLongValue]>=MAX_CONNECTIONS)goto done;
    listenerFD=openListener(session[@"address"],[session[@"port"] unsignedShortValue],error);
    if(listenerFD<0)goto done;
    if(startThread(error))result=[session copy];
done:
    pthread_mutex_unlock(&dataMutex);return result;
}
HIA_HOST NSDictionary *HIALanSnapshot(NSError **error) {
    pthread_mutex_lock(&dataMutex);NSDictionary *result=snapshotLocked(error);pthread_mutex_unlock(&dataMutex);return result;
}
HIA_HOST BOOL HIALanPause(NSError **error) {
    BOOL joined=joinThread(error);
    pthread_mutex_lock(&dataMutex);if(joined && !terminalReason)terminalReason=@"PAUSED_WITH_ORIGINAL_DEADLINE";
    pthread_mutex_unlock(&dataMutex);return joined;
}
HIA_HOST BOOL HIALanStop(NSError **error) {
    if(!joinThread(error))return NO;
    pthread_mutex_lock(&dataMutex);BOOL result=YES;
    if(session){NSMutableDictionary *next=[session mutableCopy];next[@"enabled"]=@NO;
        result=saveSession(next,error);}
    terminalReason=@"STOPPED";pthread_mutex_unlock(&dataMutex);return result;
}
HIA_HOST void HIALanClose(void) {
    if(!joinThread(NULL))return;
    if(lockFD>=0){flock(lockFD,LOCK_UN);close(lockFD);lockFD=-1;}
    if(directoryFD>=0){close(directoryFD);directoryFD=-1;}
    state=nil;session=nil;application=nil;bootIdentity=nil;binding=nil;terminalReason=nil;directoryPath=nil;
    businessSnapshot=nil;businessAddress=NULL;businessBytes=entryOffset=nativeCalls=0;statePoisoned=NO;
#if HIA_LAN_COMPONENT_CONTROLS
    faultPoint=nil;
#endif
}
#if HIA_LAN_COMPONENT_CONTROLS && TARGET_OS_OSX
HIA_HOST BOOL HIALanTestFault(NSString *point,NSError **error) {
    if(threadStarted || !([point isEqual:@"before-accept"]||[point isEqual:@"after-pending"]||[point isEqual:@"after-receipt"]||
        [point isEqual:@"after-session-checkpoint"]||[point isEqual:@"after-initial-session-checkpoint"]))
        return fail(@"finite Mac-only crash control",error);
    faultPoint=[point copy];return YES;
}
#endif
