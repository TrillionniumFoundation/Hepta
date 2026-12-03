#import <Foundation/Foundation.h>
#import "hia_apple_lan_transport.h"
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
static NSData *JSON(id x) {
    NSError *error=nil;NSData *b=[NSJSONSerialization dataWithJSONObject:x options:NSJSONWritingSortedKeys error:&error];
    if(!b||error) @throw [NSException exceptionWithName:@"ControlError" reason:@"JSON" userInfo:nil];return b;
}
static void Save(NSString *p,id x) {
    NSError *e=nil;if(![JSON(x) writeToFile:p options:NSDataWritingAtomic error:&e]||e)
        @throw [NSException exceptionWithName:@"ControlError" reason:@"save" userInfo:nil];
}
static id Read(NSString *p) {
    NSData *b=[NSData dataWithContentsOfFile:p];if(!b)return nil;
    return [NSJSONSerialization JSONObjectWithData:b options:0 error:nil];
}
int main(int argc,char **argv) {
    @autoreleasepool { @try {
        if(argc<4)return 64;
        NSString *command=@(argv[1]),*dir=@(argv[2]),*arg=@(argv[3]);
        if([command isEqual:@"create"]) {
            if(argc!=6)return 64;
            NSDictionary *s=[HIALanTransport createSessionAtDirectory:dir bindIPv4:arg port:0
                lifetimeSeconds:(NSUInteger)strtoull(argv[4],NULL,10)
                connectionLimit:(NSUInteger)strtoull(argv[5],NULL,10)];
            printf("{\"session_created\":true,\"deadline_ns\":%llu}\n",[s[@"deadline_ns"] unsignedLongLongValue]);
            return 0;
        }
        if(![command isEqual:@"serve"] || argc!=4)return 64;
        NSString *root=arg;
        NSFileManager *fm=NSFileManager.defaultManager;
        [fm createDirectoryAtPath:root withIntermediateDirectories:YES attributes:@{NSFilePosixPermissions:@0700} error:nil];
        __block unsigned long long runCalls=0;
        NSString *events=[root stringByAppendingPathComponent:@"events.jsonl"];
        HIALanTransport *server=[[HIALanTransport alloc] initWithDirectory:dir
            run:^NSDictionary *(NSString *key,NSDictionary *identity) {
                runCalls++;
                NSString *count=[root stringByAppendingPathComponent:@"calls.json"];
                NSDictionary *prior=Read(count);
                unsigned long long total=[prior[@"total"] unsignedLongLongValue]+1;
                Save(count,@{@"total":@(total)});
                NSDictionary *receipt=@{@"status":@"CONTROL_CALLBACK_COMPLETED",@"identity":identity,
                    @"control_scope":@"transport_only_no_native_business",@"callback_pid":@(getpid()),
                    @"callback_total":@(total)};
                Save([root stringByAppendingPathComponent:[key stringByAppendingString:@".json"]],receipt);
                return receipt;
            }
            receipt:^NSDictionary *(NSString *key) {
                NSDictionary *x=Read([root stringByAppendingPathComponent:[key stringByAppendingString:@".json"]]);
                if(!x)@throw [NSException exceptionWithName:@"ControlHold" reason:@"missing original receipt" userInfo:nil];
                return x;
            }
            status:^NSDictionary * {
                return @{@"status":@"CONTROL_STATUS",@"scope":@"transport_only_no_native_business",
                         @"run_calls_this_process":@(runCalls)};
            }
            event:^(NSDictionary *event) {
                int fd=open(events.fileSystemRepresentation,O_WRONLY|O_CREAT|O_APPEND|O_CLOEXEC,0600);
                if(fd<0)@throw [NSException exceptionWithName:@"ControlError" reason:@"event open" userInfo:nil];
                NSData *b=JSON(event);write(fd,b.bytes,b.length);write(fd,"\n",1);fsync(fd);close(fd);
            }];
        Save([root stringByAppendingPathComponent:@"ready.json"],[server connectionInformation]);
        Save([root stringByAppendingPathComponent:@"stopped.json"],[server serve]);
        return 0;
    } @catch(NSException *e) {
        fprintf(stderr,"%s: %s\n",e.name.UTF8String,e.reason.UTF8String);return 125;
    }}
}
