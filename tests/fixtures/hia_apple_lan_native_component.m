/* Foundation-only owner used by the actual Mac LAN integration qualifier.
 * The generated translation unit prepends the production store/dispatch text.
 * iOS UI execution and device resource ownership remain separate claims. */
#import "hia_apple_lan_transport.h"
#include <signal.h>

extern int hia_component_original_main(int, char **);
static NSDictionary *HIAComponentContext;

static NSDictionary *HIAAppContext(void) {
    need(HIAComponentContext != nil, @"explicit component context");
    return HIAComponentContext;
}

static void componentContext(NSString *root) {
    need(mkdir(root.fileSystemRepresentation, 0700) == 0 || errno == EEXIST,
         @"private component state");
    struct stat st;
    need(lstat(root.fileSystemRepresentation, &st) == 0 && S_ISDIR(st.st_mode) &&
         st.st_uid == getuid() && (st.st_mode & 0777) == 0700,
         @"ordinary private component root");
    HIAComponentContext = @{@"documents":root,
        @"store":[root stringByAppendingPathComponent:@"hia-request-ledger-v1"],
        @"version":HIA_COMPONENT_VERSION,
        @"core_sha256":HIA_COMPONENT_CORE_SHA,
        @"prepared_manifest_sha256":HIA_COMPONENT_MANIFEST_SHA};
}

/* Observe actual entry into the unchanged C caller, outside the linked HIA text.
 * One fsynced, immutable record is retained per entry, across process restarts. */
int hia_apple_cli_main(int argc, char **argv) {
    HIARequestStore observation = {.directory=-1, .lock=-1};
    NSString *root = [HIAAppContext()[@"documents"]
        stringByAppendingPathComponent:@"native-call-observations"];
    @try {
        HIAStoreOpen(&observation, root);
        NSDictionary *entry = @{@"schema":@"hepta.hia.apple-native-entry-observation.v1",
            @"pid":@(getpid()), @"entered_ns":@(HIAStoreNow()),
            @"version":HIA_COMPONENT_VERSION, @"argc":@(argc)};
        HIAStoreCreate(&observation,
            [NSString stringWithFormat:@"entry-%@.json", NSUUID.UUID.UUIDString],
            HIAStoreJSON(entry));
    } @finally { HIAStoreClose(&observation); }
    return hia_component_original_main(argc, argv);
}

static NSDictionary *componentIdentity(NSString *path) {
    NSData *raw = [NSData dataWithContentsOfFile:path];
    NSError *error = nil;
    id value = raw ? [NSJSONSerialization JSONObjectWithData:raw options:0 error:&error] : nil;
    need(raw.length > 0 && raw.length < 4096 && error == nil &&
         [value isKindOfClass:NSDictionary.class], @"complete component request");
    return HIARequestIdentity(value);
}

static void componentStage(NSString *kind, NSString *key, NSDictionary *identity) {
    need([identity[@"version"] isEqual:HIA_COMPONENT_VERSION] &&
         [identity[@"core_sha256"] isEqual:HIA_COMPONENT_CORE_SHA] &&
         [identity[@"prepared_manifest_sha256"] isEqual:HIA_COMPONENT_MANIFEST_SHA],
         @"stage identity matches this exact linked component");
    HIARequestStore store = {.directory=-1, .lock=-1};
    HIAStoreOpen(&store, HIAAppContext()[@"store"]);
    NSDictionary *transaction = HIARequestBegin(&store, key, identity);
    need([transaction[@"status"] isEqual:@"NEW"], @"one new fault-control request");
    if ([kind isEqual:@"stage-receipt"]) {
        NSString *name = [NSString stringWithFormat:@"capture-%@.json", NSUUID.UUID.UUIDString];
        NSString *path = [HIAAppContext()[@"store"] stringByAppendingPathComponent:name];
        NSData *payload = invoke(path, @[@"--receipt", [identity[@"byte"] stringValue],
                                                    [identity[@"size"] stringValue]]);
        need([HIAStoreRead(&store, name) isEqualToData:payload], @"original fault-control capture");
        HIANativeReceipt(payload, identity);
        HIARequestRetainReceipt(&store, key, transaction, payload);
    }
    /* The owner exits after durable pending/receipt and before any commit.
     * OS process death releases the actual journal lock. */
    _exit(73);
}

int main(int argc, char **argv) {
    @autoreleasepool {
        @try {
            need(argc >= 2, @"explicit component operation");
            NSString *operation = [NSString stringWithUTF8String:argv[1]];
            if ([operation isEqual:@"create"]) {
                need(argc == 4, @"create arguments");
                NSDictionary *state = [HIALanTransport
                    createSessionAtDirectory:[NSString stringWithUTF8String:argv[2]]
                    bindIPv4:[NSString stringWithUTF8String:argv[3]]
                    port:0 lifetimeSeconds:300 connectionLimit:96];
                printf("{\"created\":true,\"session\":\"%s\"}\n", [state[@"session"] UTF8String]);
                return 0;
            }
            if ([operation isEqual:@"serve"]) {
                need(argc == 5, @"serve arguments");
                componentContext([NSString stringWithUTF8String:argv[3]]);
                HIALanTransport *transport = [[HIALanTransport alloc]
                    initWithDirectory:[NSString stringWithUTF8String:argv[2]]
                    run:^NSDictionary *(NSString *key, NSDictionary *identity) {
                        return HIARequestDispatch(key, identity);
                    }
                    receipt:^NSDictionary *(NSString *key) {
                        return HIARequestReceiptForKey(key);
                    }
                    status:^NSDictionary * { return HIARequestStatus(); }
                    event:nil];
                NSData *ready = HIAStoreJSON([transport connectionInformation]);
                int fd = open(argv[4], O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC | O_NOFOLLOW, 0600);
                need(fd >= 0, @"new ready receipt");
                need(write(fd, ready.bytes, ready.length) == (ssize_t)ready.length &&
                     fsync(fd) == 0 && close(fd) == 0, @"complete ready receipt");
                NSDictionary *ended = [transport serve];
                NSData *raw = HIAStoreJSON(ended);
                need(fwrite(raw.bytes, 1, raw.length, stdout) == raw.length && fflush(stdout) == 0,
                     @"complete terminal transport record");
                return 0;
            }
            need(([operation isEqual:@"stage-pending"] || [operation isEqual:@"stage-receipt"]) &&
                 argc == 5, @"closed fault-control operation");
            componentContext([NSString stringWithUTF8String:argv[2]]);
            componentStage(operation, [NSString stringWithUTF8String:argv[3]],
                           componentIdentity([NSString stringWithUTF8String:argv[4]]));
            return 1;
        } @catch (NSException *error) {
            fprintf(stderr, "HIA_APPLE_LAN_NATIVE_COMPONENT_HOLD: %s\n", error.reason.UTF8String);
            return 74;
        }
    }
}
