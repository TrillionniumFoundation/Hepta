#!/usr/bin/env python3
"""Build unsigned device-only iOS apps from a pinned direct Apple object bundle.

Apple clang/linker build only the C caller, UIKit shell and final container.
The complete SHA business payload is the separately pinned directly emitted
Mach-O object. This command never signs, provisions, installs or launches an app.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import types
import json
from pathlib import Path
import platform
import plistlib
import struct
import subprocess
import sys

REQUEST_STORE_SOURCE = r'''

#import <Foundation/Foundation.h>
#import <CoreFoundation/CoreFoundation.h>
#import <CommonCrypto/CommonDigest.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

/* The journal is append-only. A receipt is durable before its commit marker.
 * Unknown pending requests are retained and never automatically executed again.
 * This is process-crash recovery, not an iOS hard resource or network profile. */
#define HIA_STORE_MAX_BYTES (4u << 20)
typedef struct {
    int directory;
    int lock;
    struct stat identity;
    __unsafe_unretained NSString *path;
} HIARequestStore;

static void HIAStoreNeed(BOOL ok, NSString *why) {
    if (!ok) @throw [NSException exceptionWithName:@"HIA_IOS_HOLD" reason:why userInfo:nil];
}
static NSString *HIAStoreSHA(NSData *data) {
    HIAStoreNeed(data.length <= HIA_STORE_MAX_BYTES, @"bounded metadata or receipt");
    unsigned char hash[CC_SHA256_DIGEST_LENGTH];
    CC_SHA256(data.bytes, (CC_LONG)data.length, hash);
    NSMutableString *text = [NSMutableString stringWithCapacity:64];
    for (NSUInteger i = 0; i < sizeof(hash); ++i) [text appendFormat:@"%02x", hash[i]];
    return text;
}
static NSData *HIAStoreJSON(id object) {
    NSError *error = nil;
    NSData *raw = [NSJSONSerialization dataWithJSONObject:object options:NSJSONWritingSortedKeys error:&error];
    HIAStoreNeed(raw != nil && error == nil && raw.length <= HIA_STORE_MAX_BYTES, @"canonical bounded JSON");
    return raw;
}
static NSDictionary *HIAStoreObject(NSData *raw) {
    HIAStoreNeed(raw != nil && raw.length <= HIA_STORE_MAX_BYTES, @"present bounded JSON");
    NSError *error = nil;
    id object = [NSJSONSerialization JSONObjectWithData:raw options:0 error:&error];
    HIAStoreNeed([object isKindOfClass:NSDictionary.class] && error == nil, @"complete JSON object");
    HIAStoreNeed([HIAStoreJSON(object) isEqualToData:raw], @"canonical unambiguous journal bytes");
    return object;
}
static unsigned long long HIAStoreNow(void) {
    struct timespec now;
    HIAStoreNeed(clock_gettime(CLOCK_REALTIME, &now) == 0 && now.tv_sec >= 0, @"journal timestamp");
    return (unsigned long long)now.tv_sec * 1000000000ull + (unsigned long long)now.tv_nsec;
}
static void HIAStoreKey(NSString *key) {
    HIAStoreNeed([key isKindOfClass:NSString.class] && key.length > 0 && key.length <= 80,
                 @"bounded stable request key");
    for (NSUInteger i = 0; i < key.length; ++i) {
        unichar c = [key characterAtIndex:i];
        HIAStoreNeed((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                     (c >= '0' && c <= '9') || c == '_' || c == '-', @"closed request key alphabet");
    }
}
static BOOL HIAStoreSameFile(const struct stat *a, const struct stat *b) {
    return S_ISREG(a->st_mode) && S_ISREG(b->st_mode) &&
        a->st_dev == b->st_dev && a->st_ino == b->st_ino &&
        a->st_uid == b->st_uid && a->st_mode == b->st_mode &&
        a->st_nlink == 1 && b->st_nlink == 1 && a->st_size == b->st_size &&
        a->st_mtimespec.tv_sec == b->st_mtimespec.tv_sec &&
        a->st_mtimespec.tv_nsec == b->st_mtimespec.tv_nsec &&
        a->st_ctimespec.tv_sec == b->st_ctimespec.tv_sec &&
        a->st_ctimespec.tv_nsec == b->st_ctimespec.tv_nsec;
}
static void HIAStoreDirectory(HIARequestStore *store) {
    struct stat open, named;
    HIAStoreNeed(fstat(store->directory, &open) == 0 &&
        lstat(store->path.fileSystemRepresentation, &named) == 0 &&
        S_ISDIR(open.st_mode) && S_ISDIR(named.st_mode) &&
        open.st_dev == store->identity.st_dev && open.st_ino == store->identity.st_ino &&
        named.st_dev == open.st_dev && named.st_ino == open.st_ino &&
        open.st_uid == getuid() && named.st_uid == getuid() &&
        (open.st_mode & 0777) == 0700 && (named.st_mode & 0777) == 0700,
        @"same private journal directory");
}
static void HIAStoreClose(HIARequestStore *store) {
    if (store->lock >= 0) { flock(store->lock, LOCK_UN); close(store->lock); store->lock = -1; }
    if (store->directory >= 0) { close(store->directory); store->directory = -1; }
}
static void HIAStoreOpen(HIARequestStore *store, NSString *path) {
    store->directory = -1; store->lock = -1; store->path = path;
    HIAStoreNeed(mkdir(path.fileSystemRepresentation, 0700) == 0 || errno == EEXIST, @"create private journal");
    store->directory = open(path.fileSystemRepresentation, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
    HIAStoreNeed(store->directory >= 0 && fstat(store->directory, &store->identity) == 0, @"open journal directory");
    HIAStoreDirectory(store);
    store->lock = openat(store->directory, "owner.lock", O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0600);
    struct stat lock;
    HIAStoreNeed(store->lock >= 0 && fstat(store->lock, &lock) == 0 &&
        S_ISREG(lock.st_mode) && lock.st_nlink == 1 && lock.st_uid == getuid() &&
        (lock.st_mode & 0777) == 0600 && lock.st_size == 0 &&
        flock(store->lock, LOCK_EX | LOCK_NB) == 0, @"exclusive journal owner");
    struct stat named;
    HIAStoreNeed(fstatat(store->directory, "owner.lock", &named, AT_SYMLINK_NOFOLLOW) == 0 &&
        HIAStoreSameFile(&lock, &named), @"same journal lock inode");
}
static NSData *HIAStoreRead(HIARequestStore *store, NSString *name) {
    HIAStoreNeed([name rangeOfString:@"/"].location == NSNotFound, @"flat journal file");
    HIAStoreDirectory(store);
    int fd = openat(store->directory, name.fileSystemRepresentation, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) { HIAStoreNeed(errno == ENOENT, @"open captured journal file"); return nil; }
    @try {
        struct stat before, after, named;
        HIAStoreNeed(fstat(fd, &before) == 0 && S_ISREG(before.st_mode) && before.st_nlink == 1 &&
            before.st_uid == getuid() && (before.st_mode & 0777) == 0600 &&
            before.st_size >= 0 && before.st_size <= HIA_STORE_MAX_BYTES, @"private bounded regular journal file");
        NSMutableData *data = [NSMutableData dataWithLength:(NSUInteger)before.st_size];
        NSUInteger offset = 0;
        while (offset < data.length) {
            ssize_t n = read(fd, (unsigned char *)data.mutableBytes + offset, data.length - offset);
            if (n < 0 && errno == EINTR) continue;
            HIAStoreNeed(n > 0, @"complete journal read"); offset += (NSUInteger)n;
        }
        unsigned char extra;
        ssize_t tail; do { tail = read(fd, &extra, 1); } while (tail < 0 && errno == EINTR);
        HIAStoreNeed(tail == 0 && fstat(fd, &after) == 0 &&
            fstatat(store->directory, name.fileSystemRepresentation, &named, AT_SYMLINK_NOFOLLOW) == 0 &&
            HIAStoreSameFile(&before, &after) && HIAStoreSameFile(&before, &named),
            @"unchanged complete journal bytes and identity");
        HIAStoreDirectory(store);
        return data;
    } @finally { close(fd); }
}
static void HIAStoreCreate(HIARequestStore *store, NSString *name, NSData *data) {
    HIAStoreNeed(data != nil && data.length <= HIA_STORE_MAX_BYTES &&
        [name rangeOfString:@"/"].location == NSNotFound, @"bounded new journal file");
    HIAStoreDirectory(store);
    HIAStoreNeed(HIAStoreRead(store, name) == nil, @"journal records are never replaced");
    NSString *temporary = [@"uncommitted-" stringByAppendingString:NSUUID.UUID.UUIDString];
    int fd = openat(store->directory, temporary.fileSystemRepresentation,
                    O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC | O_NOFOLLOW, 0600);
    HIAStoreNeed(fd >= 0, @"exclusive journal temporary file");
    @try {
        NSUInteger offset = 0;
        while (offset < data.length) {
            ssize_t n = write(fd, (const unsigned char *)data.bytes + offset, data.length - offset);
            if (n < 0 && errno == EINTR) continue;
            HIAStoreNeed(n > 0, @"complete journal write"); offset += (NSUInteger)n;
        }
        HIAStoreNeed(fsync(fd) == 0, @"durable journal file");
        HIAStoreNeed(close(fd) == 0, @"close durable journal file"); fd = -1;
        HIAStoreDirectory(store);
        HIAStoreNeed(renameatx_np(store->directory, temporary.fileSystemRepresentation,
            store->directory, name.fileSystemRepresentation, RENAME_EXCL) == 0,
            @"publish new journal record without replacement");
        HIAStoreNeed(fsync(store->directory) == 0, @"durable journal directory");
        HIAStoreNeed([HIAStoreRead(store, name) isEqualToData:data], @"exact published journal bytes");
    } @finally { if (fd >= 0) close(fd); }
}
static NSString *HIARequestName(NSString *key, NSString *suffix) {
    HIAStoreKey(key);
    return [NSString stringWithFormat:@"%@.%@.json", key, suffix];
}
static void HIARequestPending(NSDictionary *pending, NSString *key, NSData *identity) {
    HIAStoreNeed(pending.count == 7 &&
        [pending[@"schema"] isEqual:@"hepta.hia.ios-request-pending.v1"] &&
        [pending[@"key"] isEqual:key] &&
        [pending[@"identity_b64"] isEqual:[identity base64EncodedStringWithOptions:0]] &&
        [pending[@"identity_sha256"] isEqual:HIAStoreSHA(identity)] &&
        [pending[@"created_ns"] isKindOfClass:NSNumber.class] &&
        [pending[@"created_ns"] unsignedLongLongValue] > 0 &&
        [pending[@"attempt_id"] isKindOfClass:NSString.class] &&
        [[NSUUID alloc] initWithUUIDString:pending[@"attempt_id"]] != nil &&
        [pending[@"execution_deadline_enforced"] isEqual:@NO], @"original pending identity");
}
static NSDictionary *HIARequestReceipt(NSDictionary *receipt, NSString *key, NSData *pendingRaw, NSData *identity) {
    HIAStoreNeed(receipt.count == 7 &&
        [receipt[@"schema"] isEqual:@"hepta.hia.ios-request-receipt.v1"] &&
        [receipt[@"key"] isEqual:key] &&
        [receipt[@"pending_sha256"] isEqual:HIAStoreSHA(pendingRaw)] &&
        [receipt[@"identity_sha256"] isEqual:HIAStoreSHA(identity)] &&
        [receipt[@"payload_b64"] isKindOfClass:NSString.class] &&
        [receipt[@"payload_sha256"] isKindOfClass:NSString.class] &&
        [receipt[@"recorded_ns"] isKindOfClass:NSNumber.class] &&
        [receipt[@"recorded_ns"] unsignedLongLongValue] > 0, @"receipt belongs to original pending request");
    NSData *payload = [[NSData alloc] initWithBase64EncodedString:receipt[@"payload_b64"] options:0];
    HIAStoreNeed(payload != nil && payload.length > 0 &&
        [receipt[@"payload_sha256"] isEqual:HIAStoreSHA(payload)] &&
        [receipt[@"payload_b64"] isEqual:[payload base64EncodedStringWithOptions:0]], @"complete retained original receipt");
    return @{@"payload":payload};
}
static NSData *HIARequestCommitBytes(NSString *key, NSData *pendingRaw, NSData *receiptRaw) {
    return HIAStoreJSON(@{@"schema":@"hepta.hia.ios-request-committed.v1", @"key":key,
        @"pending_sha256":HIAStoreSHA(pendingRaw), @"receipt_sha256":HIAStoreSHA(receiptRaw)});
}
static NSDictionary *HIARequestBegin(HIARequestStore *store, NSString *key, NSDictionary *identity) {
    NSData *identityRaw = HIAStoreJSON(identity);
    NSString *pendingName = HIARequestName(key, @"pending");
    NSString *receiptName = HIARequestName(key, @"receipt");
    NSString *commitName = HIARequestName(key, @"committed");
    NSData *pendingRaw = HIAStoreRead(store, pendingName);
    NSData *receiptRaw = HIAStoreRead(store, receiptName);
    NSData *commitRaw = HIAStoreRead(store, commitName);
    if (pendingRaw == nil) {
        HIAStoreNeed(receiptRaw == nil && commitRaw == nil, @"orphan receipt or commit refused");
        NSDictionary *pending = @{@"schema":@"hepta.hia.ios-request-pending.v1", @"key":key,
            @"identity_b64":[identityRaw base64EncodedStringWithOptions:0], @"identity_sha256":HIAStoreSHA(identityRaw),
            @"created_ns":@(HIAStoreNow()), @"attempt_id":NSUUID.UUID.UUIDString,
            @"execution_deadline_enforced":@NO};
        pendingRaw = HIAStoreJSON(pending);
        HIAStoreCreate(store, pendingName, pendingRaw);
        return @{@"status":@"NEW", @"pending":pendingRaw, @"identity":identityRaw};
    }
    HIARequestPending(HIAStoreObject(pendingRaw), key, identityRaw);
    HIAStoreNeed(receiptRaw != nil, commitRaw == nil ?
        @"pending request has unknown outcome; retained without execution" : @"committed request lost its receipt");
    NSDictionary *decoded = HIARequestReceipt(HIAStoreObject(receiptRaw), key, pendingRaw, identityRaw);
    NSData *expectedCommit = HIARequestCommitBytes(key, pendingRaw, receiptRaw);
    BOOL recovered = commitRaw == nil;
    if (recovered) HIAStoreCreate(store, commitName, expectedCommit);
    else HIAStoreNeed([commitRaw isEqualToData:expectedCommit], @"original commit binds exact receipt and pending");
    HIAStoreNeed([HIAStoreRead(store, pendingName) isEqualToData:pendingRaw] &&
                 [HIAStoreRead(store, receiptName) isEqualToData:receiptRaw], @"unchanged retained request");
    return @{@"status":recovered ? @"RECOVERED" : @"REPLAYED", @"pending":pendingRaw,
        @"identity":identityRaw, @"payload":decoded[@"payload"], @"receipt_sha256":HIAStoreSHA(receiptRaw)};
}
static NSData *HIARequestRetainReceipt(HIARequestStore *store, NSString *key, NSDictionary *transaction, NSData *payload) {
    HIAStoreNeed([transaction[@"status"] isEqual:@"NEW"] && payload != nil && payload.length > 0,
                 @"only a new request can retain its native receipt");
    NSData *pendingRaw = transaction[@"pending"], *identityRaw = transaction[@"identity"];
    HIARequestPending(HIAStoreObject(pendingRaw), key, identityRaw);
    HIAStoreNeed([HIAStoreRead(store, HIARequestName(key, @"pending")) isEqualToData:pendingRaw] &&
                 HIAStoreRead(store, HIARequestName(key, @"committed")) == nil, @"unchanged pending before receipt");
    NSData *receiptRaw = HIAStoreJSON(@{@"schema":@"hepta.hia.ios-request-receipt.v1", @"key":key,
        @"pending_sha256":HIAStoreSHA(pendingRaw), @"identity_sha256":HIAStoreSHA(identityRaw),
        @"payload_b64":[payload base64EncodedStringWithOptions:0], @"payload_sha256":HIAStoreSHA(payload),
        @"recorded_ns":@(HIAStoreNow())});
    HIAStoreCreate(store, HIARequestName(key, @"receipt"), receiptRaw);
    return receiptRaw;
}
static void HIARequestCommit(HIARequestStore *store, NSString *key, NSDictionary *transaction, NSData *receiptRaw) {
    NSData *pendingRaw = transaction[@"pending"], *identityRaw = transaction[@"identity"];
    HIARequestPending(HIAStoreObject(pendingRaw), key, identityRaw);
    HIARequestReceipt(HIAStoreObject(receiptRaw), key, pendingRaw, identityRaw);
    HIAStoreNeed([HIAStoreRead(store, HIARequestName(key, @"pending")) isEqualToData:pendingRaw] &&
                 [HIAStoreRead(store, HIARequestName(key, @"receipt")) isEqualToData:receiptRaw],
                 @"receipt is durable before commit");
    HIAStoreCreate(store, HIARequestName(key, @"committed"), HIARequestCommitBytes(key, pendingRaw, receiptRaw));
}

static BOOL HIAHex(NSString *text, NSUInteger count) {
    if (![text isKindOfClass:NSString.class] || text.length != count) return NO;
    for (NSUInteger i = 0; i < count; ++i) {
        unichar c = [text characterAtIndex:i];
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return NO;
    }
    return YES;
}
static BOOL HIAUnsigned(id value, unsigned long long maximum) {
    if (![value isKindOfClass:NSNumber.class] || CFGetTypeID((__bridge CFTypeRef)value) != CFNumberGetTypeID() ||
        CFNumberIsFloatType((__bridge CFNumberRef)value)) return NO;
    return [value longLongValue] >= 0 && [value unsignedLongLongValue] <= maximum;
}
static NSDictionary *HIARequestIdentity(NSDictionary *request) {
    HIAStoreNeed([request isKindOfClass:NSDictionary.class] && request.count == 6, @"exact request identity fields");
    NSString *identifier = request[@"id"], *version = request[@"version"];
    HIAStoreKey(identifier);
    HIAStoreNeed(([version isEqual:@"8"] || [version isEqual:@"9"]) &&
        HIAUnsigned(request[@"byte"], 255) && HIAUnsigned(request[@"size"], 1024) &&
        HIAHex(request[@"core_sha256"], 64) && HIAHex(request[@"prepared_manifest_sha256"], 64),
        @"bounded complete business request identity");
    return @{@"id":identifier, @"version":version, @"byte":request[@"byte"], @"size":request[@"size"],
        @"core_sha256":request[@"core_sha256"], @"prepared_manifest_sha256":request[@"prepared_manifest_sha256"]};
}
static NSDictionary *HIANativeReceipt(NSData *payload, NSDictionary *identity) {
    NSError *error = nil;
    id object = [NSJSONSerialization JSONObjectWithData:payload options:0 error:&error];
    HIAStoreNeed([object isKindOfClass:NSDictionary.class] && error == nil, @"complete native JSON receipt");
    NSDictionary *receipt = object;
    HIAStoreNeed([receipt[@"machine"] isEqual:@"arm64"] && [receipt[@"readback_before_entry"] isEqual:@YES] &&
        [receipt[@"readback_after_entry"] isEqual:@YES] && [receipt[@"file_identity_unchanged"] isEqual:@YES] &&
        [receipt[@"protection"] isEqual:@5] && [receipt[@"byte"] isEqual:identity[@"byte"]] &&
        [receipt[@"size"] isEqual:identity[@"size"]] && HIAHex(receipt[@"digest"], 64) &&
        HIAUnsigned(receipt[@"payload_bytes"], 16u << 20) && [receipt[@"payload_bytes"] unsignedLongLongValue] > 0 &&
        HIAUnsigned(receipt[@"pid"], INT32_MAX) && [receipt[@"pid"] unsignedLongLongValue] > 0 &&
        HIAUnsigned(receipt[@"inode"], INT64_MAX) && HIAUnsigned(receipt[@"device"], INT64_MAX) &&
        HIAUnsigned(receipt[@"file_bytes"], INT64_MAX), @"native request and file observation identity");
    NSUInteger hexBytes = [receipt[@"payload_bytes"] unsignedLongLongValue] * 2;
    HIAStoreNeed(HIAHex(receipt[@"payload_hex"], hexBytes) &&
        [receipt[@"payload_before_hex"] isEqual:receipt[@"payload_hex"]] &&
        [receipt[@"payload_after_hex"] isEqual:receipt[@"payload_hex"]], @"complete before and after loaded bytes");
    return receipt;
}

'''

REQUEST_DISPATCH_SOURCE = r'''extern int hia_apple_cli_main(int, char **);

static void need(BOOL ok, NSString *why) { HIAStoreNeed(ok, why); }
static NSDictionary *HIAAppContext(void);

NSDictionary *HIARequestStatus(void) {
    NSDictionary *context = HIAAppContext();
    return @{@"status":@"READY", @"version":context[@"version"], @"core_sha256":context[@"core_sha256"],
        @"prepared_manifest_sha256":context[@"prepared_manifest_sha256"], @"request_store":@"append-only-receipt-before-commit-v1",
        @"hard_cpu_budget_qualified":@NO, @"hard_wall_budget_qualified":@NO,
        @"hard_memory_budget_qualified":@NO, @"whole_native_delivery_qualified":@NO};
}
static NSData *invoke(NSString *path, NSArray<NSString *> *args) {
    need(args.count >= 1 && args.count <= 3, @"finite caller argv");
    char *argv[5] = {"hia-direct-sha", NULL, NULL, NULL, NULL};
    for (NSUInteger i = 0; i < args.count; ++i) argv[i + 1] = (char *)args[i].UTF8String;
    need(fflush(stdout) == 0, @"flush before captured caller");
    int saved = dup(STDOUT_FILENO);
    int output = open(path.fileSystemRepresentation, O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (saved < 0 || output < 0) {
        if (saved >= 0) close(saved); if (output >= 0) close(output);
        need(NO, @"exclusive caller capture");
    }
    @try {
        need(dup2(output, STDOUT_FILENO) >= 0, @"capture caller output");
        int code = hia_apple_cli_main((int)args.count + 1, argv);
        need(fflush(stdout) == 0 && fsync(output) == 0, @"durable complete caller output");
        need(code == 0, @"direct caller failed");
    } @finally {
        int restored = dup2(saved, STDOUT_FILENO);
        close(output); close(saved);
        need(restored >= 0, @"restore caller output");
    }
    NSData *data = [NSData dataWithContentsOfFile:path];
    need(data != nil && data.length <= HIA_STORE_MAX_BYTES, @"bounded complete caller bytes");
    return data;
}
static NSDictionary *HIARequestDispatchMode(NSString *key, NSDictionary *request, BOOL existingOnly) {
    HIAStoreKey(key);
    NSDictionary *context = HIAAppContext(), *identity = HIARequestIdentity(request);
    HIARequestStore store = {.directory=-1, .lock=-1};
    @try {
        HIAStoreOpen(&store, context[@"store"]);
        NSData *existing = HIAStoreRead(&store, HIARequestName(key, @"pending"));
        if (existing == nil) {
            need(!existingOnly, @"unknown request has no retained receipt");
            need([identity[@"version"] isEqual:context[@"version"]] &&
                [identity[@"core_sha256"] isEqual:context[@"core_sha256"]] &&
                [identity[@"prepared_manifest_sha256"] isEqual:context[@"prepared_manifest_sha256"]],
                @"new execution requires the current installed application identity");
        }
        NSDictionary *transaction = HIARequestBegin(&store, key, identity);
        NSData *payload = transaction[@"payload"];
        NSString *status = transaction[@"status"], *receiptHash = transaction[@"receipt_sha256"];
        if (payload == nil) {
            NSString *captureName = [NSString stringWithFormat:@"capture-%@.json", NSUUID.UUID.UUIDString];
            NSString *capture = [context[@"store"] stringByAppendingPathComponent:captureName];
            NSData *captured = invoke(capture, @[@"--receipt", [identity[@"byte"] stringValue], [identity[@"size"] stringValue]]);
            payload = HIAStoreRead(&store, captureName);
            need([payload isEqualToData:captured], @"complete original native capture");
            HIANativeReceipt(payload, identity);
            NSData *receiptRaw = HIARequestRetainReceipt(&store, key, transaction, payload);
            HIARequestCommit(&store, key, transaction, receiptRaw);
            receiptHash = HIAStoreSHA(receiptRaw);
            status = @"COMMITTED";
        }
        NSDictionary *native = HIANativeReceipt(payload, identity);
        return @{@"status":status, @"request_key":key, @"identity_sha256":HIAStoreSHA(HIAStoreJSON(identity)),
            @"receipt_sha256":receiptHash, @"native_receipt_sha256":HIAStoreSHA(payload),
            @"native_receipt_b64":[payload base64EncodedStringWithOptions:0], @"native_receipt":native,
            @"digest":native[@"digest"], @"executed_now":@([status isEqual:@"COMMITTED"]),
            @"hard_cpu_budget_qualified":@NO, @"hard_wall_budget_qualified":@NO,
            @"hard_memory_budget_qualified":@NO, @"whole_native_delivery_qualified":@NO};
    } @finally { HIAStoreClose(&store); }
}
NSDictionary *HIARequestDispatch(NSString *key, NSDictionary *request) {
    return HIARequestDispatchMode(key, request, NO);
}
NSDictionary *HIARequestLookup(NSString *key, NSDictionary *request) {
    return HIARequestDispatchMode(key, request, YES);
}

NSDictionary *HIARequestReceiptForKey(NSString *key) {
    HIAStoreKey(key);
    NSDictionary *context = HIAAppContext();
    HIARequestStore store = {.directory=-1, .lock=-1};
    @try {
        HIAStoreOpen(&store, context[@"store"]);
        NSData *pendingRaw = HIAStoreRead(&store, HIARequestName(key, @"pending"));
        need(pendingRaw != nil, @"unknown request has no retained receipt");
        NSDictionary *pending = HIAStoreObject(pendingRaw);
        need([pending[@"identity_b64"] isKindOfClass:NSString.class], @"retained identity bytes");
        NSData *identityRaw = [[NSData alloc] initWithBase64EncodedString:pending[@"identity_b64"] options:0];
        NSDictionary *identity = HIARequestIdentity(HIAStoreObject(identityRaw));
        HIARequestPending(pending, key, HIAStoreJSON(identity));
        NSData *receiptRaw = HIAStoreRead(&store, HIARequestName(key, @"receipt"));
        need(receiptRaw != nil, @"pending outcome remains unknown; no native retry");
        NSDictionary *decoded = HIARequestReceipt(HIAStoreObject(receiptRaw), key, pendingRaw, identityRaw);
        NSData *commitRaw = HIAStoreRead(&store, HIARequestName(key, @"committed"));
        if (commitRaw != nil) need([commitRaw isEqualToData:HIARequestCommitBytes(key, pendingRaw, receiptRaw)],
                                  @"retained commit identity");
        NSData *payload = decoded[@"payload"];
        NSDictionary *native = HIANativeReceipt(payload, identity);
        return @{@"status":commitRaw != nil ? @"REPLAYED" : @"RETAINED_UNCOMMITTED",
            @"request_key":key, @"identity":identity, @"identity_sha256":HIAStoreSHA(identityRaw),
            @"receipt_sha256":HIAStoreSHA(receiptRaw), @"native_receipt_sha256":HIAStoreSHA(payload),
            @"native_receipt_b64":[payload base64EncodedStringWithOptions:0],
            @"native_receipt":native, @"digest":native[@"digest"], @"executed_now":@NO,
            @"hard_cpu_budget_qualified":@NO, @"hard_wall_budget_qualified":@NO,
            @"hard_memory_budget_qualified":@NO, @"whole_native_delivery_qualified":@NO};
    } @finally { HIAStoreClose(&store); }
}


'''

APP_SOURCE = REQUEST_STORE_SOURCE + r'''

#import <UIKit/UIKit.h>
#import <CoreFoundation/CoreFoundation.h>
#include <sys/sysctl.h>


''' + REQUEST_DISPATCH_SOURCE + r'''static NSDictionary *HIAAppContext(void) {
    static NSDictionary *context;
    @synchronized (NSBundle.class) {
        if (context != nil) return context;
        NSBundle *bundle = NSBundle.mainBundle;
        NSString *documents = [NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES) firstObject];
        need(documents != nil, @"Documents directory");
        NSError *error = nil;
        need([NSFileManager.defaultManager createDirectoryAtPath:documents withIntermediateDirectories:YES
             attributes:nil error:&error] && error == nil, @"Documents directory exists");
        NSString *version = [bundle objectForInfoDictionaryKey:@"CFBundleVersion"];
        NSString *core = [bundle objectForInfoDictionaryKey:@"HIACoreSHA256"];
        NSString *manifest = [bundle objectForInfoDictionaryKey:@"HIAPreparedManifestSHA256"];
        need(([version isEqual:@"8"] || [version isEqual:@"9"]) && HIAHex(core, 64) && HIAHex(manifest, 64),
             @"current frozen application identity");
        context = @{@"documents":documents, @"store":[documents stringByAppendingPathComponent:@"hia-request-ledger-v1"],
            @"version":version, @"core_sha256":core, @"prepared_manifest_sha256":manifest};
    }
    return context;
}
static NSDictionary *run_requests(void) {
    NSDictionary *context = HIAAppContext();
    NSBundle *bundle = NSBundle.mainBundle;
    NSData *original = [NSData dataWithContentsOfFile:[bundle pathForResource:@"requests" ofType:@"json"]];
    NSError *error = nil;
    NSDictionary *expected = [NSJSONSerialization JSONObjectWithData:
        [NSData dataWithContentsOfFile:[bundle pathForResource:@"expected" ofType:@"json"]] options:0 error:&error];
    need(original != nil && [expected isKindOfClass:NSDictionary.class] && error == nil, @"bundled request oracle");
    NSArray *requests = [NSJSONSerialization JSONObjectWithData:original options:0 error:&error];
    need([requests isKindOfClass:NSArray.class] && requests.count == 11 && error == nil, @"eleven frozen requests");
    BOOL resumed = NO;
    HIARequestStore store = {.directory=-1, .lock=-1};
    @try {
        HIAStoreOpen(&store, context[@"store"]);
        NSData *saved = HIAStoreRead(&store, @"frozen-requests.json");
        resumed = saved != nil;
        if (saved == nil) HIAStoreCreate(&store, @"frozen-requests.json", original);
        else need([saved isEqualToData:original], @"saved request bytes differ from frozen business");
    } @finally { HIAStoreClose(&store); }
    NSString *launch = NSUUID.UUID.UUIDString;
    NSMutableArray *results = [NSMutableArray array];
    NSUInteger executed = 0, replayed = 0, recovered = 0;
    NSDictionary *inspection = nil;
    NSMutableArray *all = [NSMutableArray arrayWithObject:@{@"id":@"inspection", @"byte":@97, @"size":@3}];
    [all addObjectsFromArray:requests];
    for (NSDictionary *request in all) {
        NSString *identifier = request[@"id"];
        NSMutableDictionary *identity = [request mutableCopy];
        identity[@"version"] = context[@"version"];
        identity[@"core_sha256"] = context[@"core_sha256"];
        identity[@"prepared_manifest_sha256"] = context[@"prepared_manifest_sha256"];
        NSString *key = [NSString stringWithFormat:@"v%@-%@", context[@"version"], identifier];
        NSDictionary *result = HIARequestDispatch(key, identity);
        NSString *oracle = [identifier isEqual:@"inspection"] ? expected[@"inspection_digest"] : expected[@"digests"][identifier];
        need([result[@"digest"] isEqual:oracle], @"complete direct SHA digest equals independent oracle");
        if ([result[@"status"] isEqual:@"COMMITTED"]) ++executed;
        else if ([result[@"status"] isEqual:@"RECOVERED"]) ++recovered;
        else ++replayed;
        if ([identifier isEqual:@"inspection"]) inspection = result;
        else [results addObject:@{@"request_key":result[@"request_key"], @"status":result[@"status"],
            @"digest":result[@"digest"], @"identity_sha256":result[@"identity_sha256"],
            @"receipt_sha256":result[@"receipt_sha256"], @"native_receipt_sha256":result[@"native_receipt_sha256"]}];
    }
    char model[128]; size_t modelBytes = sizeof(model);
    need(sysctlbyname("hw.machine", model, &modelBytes, NULL, 0) == 0, @"actual device model");
    NSDictionary *report = @{@"schema":@"hepta.hia.direct-ios-durable-request-component.v1",
        @"status":@"PASS_EXECUTION_AND_RETAINED_REQUEST_COMPONENT",
        @"hardware_model":[NSString stringWithUTF8String:model], @"system_version":UIDevice.currentDevice.systemVersion,
        @"launch_id":launch, @"resumed_saved_requests":@(resumed), @"build_version":context[@"version"],
        @"core_sha256":context[@"core_sha256"], @"prepared_manifest_sha256":context[@"prepared_manifest_sha256"],
        @"inspection_request":inspection, @"results":results, @"executed_now":@(executed),
        @"replayed_without_execution":@(replayed), @"recovered_without_execution":@(recovered),
        @"retained_request_count":@12, @"business_request_count":@11,
        @"network_recovery_qualified":@NO, @"hard_cpu_budget_qualified":@NO,
        @"hard_wall_budget_qualified":@NO, @"hard_memory_budget_qualified":@NO,
        @"whole_native_delivery_qualified":@NO};
    @try {
        HIAStoreOpen(&store, context[@"store"]);
        HIAStoreCreate(&store, [NSString stringWithFormat:@"launch-%@-report.json", launch], HIAStoreJSON(report));
    } @finally { HIAStoreClose(&store); }
    return report;
}


#import "hia_apple_lan_transport.h"
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <stdatomic.h>
#include <stdbool.h>

static atomic_bool HIAForegroundAdmission;

static NSString *HIAForegroundWiFiAddress(void) {
    struct ifaddrs *interfaces = NULL;
    need(getifaddrs(&interfaces) == 0, @"Wi-Fi interface inventory");
    NSString *selected = nil; BOOL ambiguous = NO;
    for (struct ifaddrs *row = interfaces; row; row = row->ifa_next) {
        if (!row->ifa_addr || row->ifa_addr->sa_family != AF_INET ||
            strcmp(row->ifa_name, "en0") != 0 || !(row->ifa_flags & IFF_UP) ||
            (row->ifa_flags & IFF_LOOPBACK)) continue;
        const struct sockaddr_in *address = (const struct sockaddr_in *)row->ifa_addr;
        uint32_t value = ntohl(address->sin_addr.s_addr);
        if (!((value >> 24) == 10 || (value >> 20) == 0xac1 || (value >> 16) == 0xc0a8)) continue;
        char text[INET_ADDRSTRLEN];
        if (inet_ntop(AF_INET, &address->sin_addr, text, sizeof(text)) == NULL) continue;
        NSString *candidate = [NSString stringWithUTF8String:text];
        if (selected != nil && ![selected isEqual:candidate]) ambiguous = YES;
        selected = candidate;
    }
    freeifaddrs(interfaces);
    need(!ambiguous, @"one active private Wi-Fi address");
    need(selected != nil, @"connect Wi-Fi to a private LAN before enabling this session");
    return selected;
}
static NSString *HIALanHistoryRoot(void) {
    return [HIAAppContext()[@"documents"] stringByAppendingPathComponent:@"hia-lan-sessions-v1"];
}
static NSString *HIALanLatestDirectory(void) {
    NSString *root = HIALanHistoryRoot();
    HIARequestStore store = {.directory=-1, .lock=-1};
    @try {
        HIAStoreOpen(&store, root);
        NSError *error = nil;
        NSArray<NSString *> *names = [NSFileManager.defaultManager contentsOfDirectoryAtPath:root error:&error];
        need(names != nil && error == nil && names.count <= 4096, @"bounded retained LAN session inventory");
        NSDictionary *latest = nil;
        for (NSString *name in names) {
            if (![name hasPrefix:@"lan-entry-"] || ![name hasSuffix:@".json"]) continue;
            NSDictionary *entry = HIAStoreObject(HIAStoreRead(&store, name));
            need(entry.count == 4 && [entry[@"schema"] isEqual:@"hepta.hia.ios-lan-history.v1"] &&
                [entry[@"directory_name"] isKindOfClass:NSString.class] &&
                [[NSUUID alloc] initWithUUIDString:entry[@"directory_name"]] != nil &&
                [entry[@"session"] isKindOfClass:NSString.class] && HIAHex(entry[@"session"], 32) &&
                HIAUnsigned(entry[@"created_ns"], INT64_MAX), @"retained LAN history identity");
            if (latest == nil || [entry[@"created_ns"] unsignedLongLongValue] >
                                   [latest[@"created_ns"] unsignedLongLongValue]) latest = entry;
        }
        need(latest != nil, @"no retained LAN session; create a new session explicitly");
        return [root stringByAppendingPathComponent:latest[@"directory_name"]];
    } @finally { HIAStoreClose(&store); }
}
static NSDictionary *HIALanPrivatePairing(NSString *directory) {
    HIARequestStore store = {.directory=-1, .lock=-1};
    @try {
        HIAStoreOpen(&store, directory);
        NSData *raw = HIAStoreRead(&store, @"session.json");
        NSDictionary *session = HIAStoreObject(raw);
        need([session[@"schema"] isEqual:@"hepta.hia.apple-lan-session.v1"] &&
             HIAHex(session[@"key"], 64) && HIAHex(session[@"session"], 32),
             @"private retained session pairing");
        return session;
    } @finally { HIAStoreClose(&store); }
}

@interface HIAAppDelegate : UIResponder <UIApplicationDelegate>
@property(strong, nonatomic) UIWindow *window;
@property(strong, nonatomic) UILabel *resultLabel;
@property(strong, nonatomic) UITextView *pairingView;
@property(strong, nonatomic) UIButton *enableSessionButton;
@property(strong, nonatomic) UIButton *resumeSessionButton;
@property(strong, nonatomic) UIButton *stopSessionButton;
@property(strong, nonatomic) HIALanTransport *lanTransport;
@end
@implementation HIAAppDelegate
- (UIButton *)buttonWithTitle:(NSString *)title y:(CGFloat)y action:(SEL)action {
    UIButton *button = [UIButton buttonWithType:UIButtonTypeSystem];
    button.frame = CGRectMake(20, y, self.window.bounds.size.width - 40, 40);
    [button setTitle:title forState:UIControlStateNormal];
    [button addTarget:self action:action forControlEvents:UIControlEventTouchUpInside];
    button.enabled = NO;
    return button;
}
- (void)showHOLD:(NSException *)exception {
    self.resultLabel.text = [@"HOLD: " stringByAppendingString:exception.reason ?: @"unknown request outcome"];
}
- (void)startSessionAtDirectory:(NSString *)directory pairing:(NSDictionary *)pairing {
    need(self.lanTransport == nil && UIApplication.sharedApplication.applicationState == UIApplicationStateActive,
         @"LAN session requires this app in the foreground and no active listener");
    HIALanTransport *transport = [[HIALanTransport alloc] initWithDirectory:directory
        run:^NSDictionary *(NSString *key, NSDictionary *identity) {
            need(atomic_load(&HIAForegroundAdmission), @"foreground admission required");
            return HIARequestDispatch(key, identity);
        }
        receipt:^NSDictionary *(NSString *key) {
            need(atomic_load(&HIAForegroundAdmission), @"foreground admission required");
            return HIARequestReceiptForKey(key);
        }
        status:^NSDictionary *{
            need(atomic_load(&HIAForegroundAdmission), @"foreground admission required");
            return HIARequestStatus();
        }
        event:nil];
    NSMutableDictionary *information = [[transport connectionInformation] mutableCopy];
    need([information[@"session"] isEqual:pairing[@"session"]], @"same original pairing session");
    information[@"key"] = pairing[@"key"];
    NSError *error = nil;
    NSData *localPairing = [NSJSONSerialization dataWithJSONObject:information
        options:NSJSONWritingPrettyPrinted | NSJSONWritingSortedKeys error:&error];
    need(localPairing != nil && error == nil, @"local pairing display");
    self.pairingView.text = [[NSString alloc] initWithData:localPairing encoding:NSUTF8StringEncoding];
    self.lanTransport = transport;
    self.enableSessionButton.enabled = NO; self.resumeSessionButton.enabled = NO; self.stopSessionButton.enabled = YES;
    self.resultLabel.text = @"LAN session active while this app stays in the foreground. Keep the pairing key private.";
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
        NSString *ending;
        @try {
            NSDictionary *stopped = [transport serve];
            ending = [NSString stringWithFormat:@"LAN session stopped after %@ connection(s). Its original deadline and request records are retained.",
                      stopped[@"connections_served"]];
        } @catch (NSException *exception) {
            ending = [@"LAN HOLD: " stringByAppendingString:exception.reason ?: @"transport stopped"];
        }
        dispatch_async(dispatch_get_main_queue(), ^{
            if (self.lanTransport == transport) {
                self.lanTransport = nil;
                self.enableSessionButton.enabled = YES; self.resumeSessionButton.enabled = YES; self.stopSessionButton.enabled = NO;
                self.resultLabel.text = ending;
            }
        });
    });
}
- (void)enableNewSession:(id)sender {
    @try {
        need(self.lanTransport == nil, @"stop the active session first");
        NSString *root = HIALanHistoryRoot();
        HIARequestStore store = {.directory=-1, .lock=-1};
        NSString *name = NSUUID.UUID.UUIDString;
        NSString *directory = [root stringByAppendingPathComponent:name];
        NSDictionary *pairing;
        @try {
            HIAStoreOpen(&store, root);
            pairing = [HIALanTransport createSessionAtDirectory:directory
                bindIPv4:HIAForegroundWiFiAddress() port:0 lifetimeSeconds:300 connectionLimit:96];
            NSDictionary *entry = @{@"schema":@"hepta.hia.ios-lan-history.v1", @"directory_name":name,
                @"session":pairing[@"session"], @"created_ns":@(HIAStoreNow())};
            HIAStoreCreate(&store, [NSString stringWithFormat:@"lan-entry-%@.json", name], HIAStoreJSON(entry));
        } @finally { HIAStoreClose(&store); }
        [self startSessionAtDirectory:directory pairing:pairing];
    } @catch (NSException *exception) { [self showHOLD:exception]; }
}
- (void)resumeSession:(id)sender {
    @try {
        need(self.lanTransport == nil, @"stop the active session first");
        NSString *directory = HIALanLatestDirectory();
        NSDictionary *pairing = HIALanPrivatePairing(directory);
        [self startSessionAtDirectory:directory pairing:pairing];
    } @catch (NSException *exception) { [self showHOLD:exception]; }
}
- (void)stopSession:(id)sender {
    [self.lanTransport requestStop];
    self.stopSessionButton.enabled = NO;
    self.resultLabel.text = @"Stopping this session. Existing request receipts and the original deadline remain unchanged.";
}
- (void)applicationWillResignActive:(UIApplication *)application {
    atomic_store(&HIAForegroundAdmission, false);
    [self.lanTransport requestStop];
}
- (void)applicationDidBecomeActive:(UIApplication *)application {
    atomic_store(&HIAForegroundAdmission, true);
}
- (void)applicationDidEnterBackground:(UIApplication *)application {
    atomic_store(&HIAForegroundAdmission, false);
    [self.lanTransport requestStop];
}
- (void)applicationWillTerminate:(UIApplication *)application {
    [self.lanTransport requestStop];
}
- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    atomic_init(&HIAForegroundAdmission, true);
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    UIViewController *view = [UIViewController new];
    view.view.backgroundColor = UIColor.systemBackgroundColor;
    self.resultLabel = [[UILabel alloc] initWithFrame:CGRectMake(20, 60, self.window.bounds.size.width - 40, 140)];
    self.resultLabel.numberOfLines = 0; self.resultLabel.text = @"Checking retained SHA requests...";
    self.enableSessionButton = [self buttonWithTitle:@"Enable a new LAN session" y:200 action:@selector(enableNewSession:)];
    self.resumeSessionButton = [self buttonWithTitle:@"Resume the retained LAN session" y:245 action:@selector(resumeSession:)];
    self.stopSessionButton = [self buttonWithTitle:@"Stop this LAN session" y:290 action:@selector(stopSession:)];
    self.pairingView = [[UITextView alloc] initWithFrame:CGRectMake(20, 340, self.window.bounds.size.width - 40,
                                                                  MAX(100, self.window.bounds.size.height - 370))];
    self.pairingView.editable = NO; self.pairingView.selectable = YES;
    self.pairingView.text = @"Pairing details appear here after you enable or resume a session.";
    for (UIView *item in @[self.resultLabel,self.enableSessionButton,self.resumeSessionButton,
                           self.stopSessionButton,self.pairingView]) [view.view addSubview:item];
    self.window.rootViewController = view; [self.window makeKeyAndVisible];
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
        @try {
            NSDictionary *report = run_requests();
            dispatch_async(dispatch_get_main_queue(), ^{
                self.resultLabel.text = [NSString stringWithFormat:@"SHA requests verified\nExecuted %@ / replayed %@ / recovered %@\nVersion %@",
                    report[@"executed_now"], report[@"replayed_without_execution"],
                    report[@"recovered_without_execution"], report[@"build_version"]];
                self.enableSessionButton.enabled = YES; self.resumeSessionButton.enabled = YES;
            });
        } @catch (NSException *exception) {
            fprintf(stderr, "HIA_IOS_HOLD: %s\n", exception.reason.UTF8String);
            dispatch_async(dispatch_get_main_queue(), ^{
                [self showHOLD:exception];
                self.enableSessionButton.enabled = YES; self.resumeSessionButton.enabled = YES;
            });
        }
    });
    return YES;
}
@end
int main(int argc, char **argv) {
    @autoreleasepool { return UIApplicationMain(argc, argv, nil, NSStringFromClass(HIAAppDelegate.class)); }
}

'''


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def build(bundle, expected, output):
    bundle, output = Path(bundle).resolve(), Path(output).resolve()
    if platform.system() != "Darwin":
        raise ValueError("Apple's installed device SDK is required")
    if output == bundle or bundle in output.parents:
        raise ValueError("app output must be outside the immutable prepared bundle")
    # Pin code bytes before importing the prepared helper; an unknown bundle must
    # never execute code merely to discover whether its manifest was authorized.
    manifest_raw = (bundle / "manifest.json").read_bytes()
    if len(expected) != 64 or sha256(manifest_raw).hexdigest() != expected:
        raise ValueError("the exact prepared manifest pin differs before helper import")
    pinned = json.loads(manifest_raw)
    helper = (bundle / "run_darwin.py").read_bytes()
    helper_pin = pinned["files"]["run_darwin.py"]
    if len(helper) != helper_pin["bytes"] or sha256(helper).hexdigest() != helper_pin["sha256"]:
        raise ValueError("prepared helper bytes differ before import")
    module = types.ModuleType("hia_apple_bundle_reader")
    module.__file__ = str(bundle / "run_darwin.py")
    exec(compile(helper, module.__file__, "exec"), module.__dict__)
    manifest, files = module.read_bundle(bundle, expected)
    if manifest["schema"] != "hepta.hia.direct-apple-prepared.v2":
        raise ValueError("foreground LAN packaging requires the explicit v2 prepared closure")
    if files["build_ios_app.py"] != Path(__file__).read_bytes():
        raise ValueError("executing iOS packager differs from the prepared source")
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.direct-ios-unsigned-build.v2", "status": "FAIL",
              "prepared_manifest_sha256": expected, "source": manifest["source"], "apps": [],
              "claims": {"signed": False, "provisioned": False, "installed": False, "executed": False,
                         "loaded_bytes_verified": False, "network_recovery_qualified": False,
                         "llvm_business_codegen_used": False, "apple_container_toolchain_used": True,
                         "foreground_lan_transport_compiled": False, "hard_ios_resource_limits_qualified": False}}
    def command(label, argv):
        result = subprocess.run(argv, cwd=output, capture_output=True, timeout=60)
        (output / (label + ".stdout")).write_bytes(result.stdout)
        (output / (label + ".stderr")).write_bytes(result.stderr)
        (output / (label + ".command.json")).write_bytes(canonical({
            "argv": argv, "returncode": result.returncode,
            "stdout_sha256": sha256(result.stdout).hexdigest(), "stderr_sha256": sha256(result.stderr).hexdigest()}))
        if result.returncode:
            raise ValueError(label + " failed: " + result.stderr.decode(errors="replace")[:2000])
        return result.stdout
    try:
        sdk = command("sdk", ["/usr/bin/xcrun", "--sdk", "iphoneos", "--show-sdk-path"]).decode().strip()
        report["sdk"] = sdk
        report["compiler"] = command("compiler", ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang", "--version"]).decode()
        (output / "caller.c").write_bytes(files["harness.c"])
        (output / "app.m").write_text(APP_SOURCE)
        for name in ("hia_apple_lan_transport.h", "hia_apple_lan_transport.m"):
            (output / name).write_bytes(files[name])
        clang = ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang", "-target", "arm64-apple-ios16.0",
                 "-isysroot", sdk, "-O2"]
        command("caller", clang + ["-std=c11", "-D_DARWIN_C_SOURCE", "-Dmain=hia_apple_cli_main",
                                  "-c", str(output / "caller.c"), "-o", str(output / "caller.o")])
        command("app-shell", clang + ["-fobjc-arc", "-c", str(output / "app.m"), "-o", str(output / "app.o")])
        command("lan-transport", clang + ["-fobjc-arc", "-Wall", "-Wextra", "-Werror",
            "-c", str(output / "hia_apple_lan_transport.m"), "-o", str(output / "lan-transport.o")])
        oracle = {"inspection_digest": sha256(b"aaa").hexdigest(),
                  "digests": {r["id"]: sha256(bytes([r["byte"]]) * r["size"]).hexdigest()
                              for r in json.loads(files["requests.json"])}}
        for metadata in manifest["objects"]:
            if metadata["target"] != "arm64-apple-ios16.0": continue
            version = metadata["version"]
            app = output / ("HiaDirectSHA-v" + str(version) + ".app"); app.mkdir()
            obj = output / metadata["name"]; obj.write_bytes(files[metadata["name"]])
            executable = app / "HiaDirectSHA"
            command("link-v" + str(version), clang + [str(output / "caller.o"), str(output / "app.o"), str(output / "lan-transport.o"),
                str(obj), "-framework", "UIKit", "-framework", "Foundation", "-framework", "CoreGraphics",
                "-Wl,-no_adhoc_codesign", "-o", str(executable)])
            raw = executable.read_bytes()
            cursor, signatures, platforms = 32, 0, []
            for _ in range(struct.unpack_from("<I", raw, 16)[0]):
                kind, size = struct.unpack_from("<II", raw, cursor)
                if kind == 0x1D: signatures += 1
                if kind == 0x32: platforms.append(struct.unpack_from("<I", raw, cursor + 8)[0])
                cursor += size
            if signatures or platforms != [2]:
                raise ValueError("unsigned device-only Mach-O boundary differs")
            file_check = module.validate_loaded_payload(raw, files[metadata["name"]], metadata)
            if file_check["complete_loaded_bytes_equal_final_file"]:
                raise AssertionError("unexecuted iOS file cannot claim a live readback")
            info = {"CFBundleIdentifier": "org.trillionnium.hia.directhash",
                    "CFBundleExecutable": "HiaDirectSHA", "CFBundleName": "HIA Direct SHA",
                    "CFBundleDisplayName": "HIA Direct SHA", "CFBundlePackageType": "APPL",
                    "CFBundleSupportedPlatforms": ["iPhoneOS"], "UIRequiredDeviceCapabilities": ["arm64"],
                    "CFBundleVersion": str(version), "CFBundleShortVersionString": "1.0",
                    "MinimumOSVersion": "16.0", "LSRequiresIPhoneOS": True,
                    "UIDeviceFamily": [1, 2], "UISupportedInterfaceOrientations": ["UIInterfaceOrientationPortrait"],
                    "UILaunchScreen": {}, "UIFileSharingEnabled": True,
                    "LSSupportsOpeningDocumentsInPlace": True,
                    "NSLocalNetworkUsageDescription": "Connect this foreground app to your chosen computer for verified SHA requests and retained receipts.",
                    "HIACoreSHA256": metadata["core_sha256"], "HIAPreparedManifestSHA256": expected}
            (app / "Info.plist").write_bytes(plistlib.dumps(info, sort_keys=True))
            (app / "requests.json").write_bytes(files["requests.json"])
            (app / "expected.json").write_bytes(canonical(oracle))
            report["apps"].append({"version": version, "path": str(app), "core_sha256": metadata["core_sha256"],
                "object_sha256": metadata["object_sha256"], "final_macho_sha256": sha256(raw).hexdigest(),
                "final_macho_bytes": len(raw), "file_payload_check": file_check,
                "files": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p.read_bytes()).hexdigest()}
                          for p in sorted(app.iterdir())}})
        if len(report["apps"]) != 2: raise ValueError("both v8/v9 device packages are required")
        module.read_bundle(bundle, expected)
        report["claims"]["foreground_lan_transport_compiled"] = True
        report["status"] = "UNSIGNED_DEVICE_PACKAGES_PREPARED_NOT_EXECUTED"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    (output / "ios-build.json").write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    report = build(args.bundle, args.manifest_sha256, args.output)
    print(json.dumps({key: report[key] for key in report if key != "apps"}, sort_keys=True))
    return 0 if report["status"] == "UNSIGNED_DEVICE_PACKAGES_PREPARED_NOT_EXECUTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
