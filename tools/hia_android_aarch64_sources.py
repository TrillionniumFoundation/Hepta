"""Exact, reversible host-caller adaptation; never generates business SHA C."""
from __future__ import annotations
from hashlib import sha256
from . import hia_android_aarch64_bridge as bridge

LINK_SCRIPT = b'''SECTIONS {
 .hia_payload : ALIGN(16) {
  HIDDEN(__hia_arm_payload_begin = .);
  KEEP(*business.o(.text))
  HIDDEN(__hia_arm_payload_end = .);
 }
} INSERT BEFORE .text;
'''

COUNTER_WRAPPER = b'''
/* Read-only adapter: never clears or compensates original allocator counters. */
__attribute__((visibility("hidden")))
void hia_android_read_counters(__UINT64_TYPE__ *out) {
    out[0] = successful_allocations; out[1] = releases;
    out[2] = outstanding; out[3] = denied_allocations;
    out[4] = peak_outstanding;
}
__attribute__((visibility("hidden")))
int hia_android_finite_cases(void) { return smoke(); }
'''

COUNTER_DECLARATIONS = b'''extern void hia_android_read_counters(uint64_t *) __attribute__((visibility("hidden")));
extern int hia_android_finite_cases(void) __attribute__((visibility("hidden")));
'''

ORIGINAL_DIGEST_CALLS = b'''    unsigned char result[32];
    for(size_t word=0;word<4;++word) {
        uint64_t value=digest((uint8_t)byte,(size_t)count,word);
        for(size_t j=0;j<8;++j)result[word*8+j]=(unsigned char)(value>>(8*j));
    }
'''

BRIDGED_DIGEST_CALLS = b'''    unsigned char result[32]={0};
    uint64_t resource_before[5],resource_after[5];
    hia_android_read_counters(resource_before);
    need(resource_before[0]==0&&resource_before[1]==0&&resource_before[2]==0&&
         resource_before[3]==0&&resource_before[4]==0,"fresh original allocator counters");
    if(finite) {
        need(hia_android_finite_cases()==0,"all 36 original finite cases and original counters");
    } else {
        for(size_t word=0;word<4;++word) {
            uint64_t value=digest((uint8_t)byte,(size_t)count,word);
            for(size_t j=0;j<8;++j)result[word*8+j]=(unsigned char)(value>>(8*j));
        }
    }
    hia_android_read_counters(resource_after);
    need(resource_after[0]==resource_after[1]&&resource_after[2]==0&&resource_after[3]==0&&
         resource_after[4]>0&&resource_after[4]<=8,"full allocator terminal conservation");
    need(resource_after[0]==(finite?104:(count?12:8)),"original finite allocation denominator");
'''


def _replace(raw, old, new, changes, *, count=1):
    bridge.need(type(raw) is bytes and raw.count(old)==count and old!=new,
                "exact retained source replacement")
    # Reverse in reverse order; the resulting full byte equality is checked.
    out=raw.replace(old,new)
    changes.append((old,new,count))
    return out


def _inverse(raw, original, changes):
    for old,new,count in reversed(changes):
        bridge.need(raw.count(new)==count,"inverse occurrence count")
        raw=raw.replace(new,old)
    bridge.need(raw==original,"whole retained source inverse")


def runtime_source(original):
    bridge.need(sha256(original).hexdigest()==bridge.RUNTIME_SHA256,"original whole Linux caller")
    suffix=b'__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }\n'
    bridge.need(original.endswith(suffix) and original.count(suffix)==1,"original process-only entry")
    # smoke(), all 36 actual calls, expected values and resource check remain
    # byte-for-byte. Only the process entry is owned by the Android supervisor.
    generated=original[:-len(suffix)]+COUNTER_WRAPPER
    bridge.need(generated[:-len(COUNTER_WRAPPER)]+suffix==original,"whole finite caller inverse")
    return generated


def observer_source(original):
    bridge.need(sha256(original).hexdigest()==bridge.CALLER_SHA256,"original Android owner source")
    raw=original;changes=[]
    for token in (b"memcpy",b"memset"):
        # Separate observer copies from the exact retained business allocator.
        old=token+b"(";new=b"hia_android_observer_"+old
        raw=_replace(raw,old,new,changes,count=raw.count(old))
    old=b'extern uint64_t digest(uint8_t, size_t, size_t) __attribute__((visibility("hidden")));\n'
    raw=_replace(raw,old,old+COUNTER_DECLARATIONS,changes)
    old=b'''    uint64_t byte=number(byte_arg),count=number(size_arg);
    need(byte<=255&&count<=1024,"closed shipping SHA request bounds");
'''
    new=b'''    int finite=equal_text(byte_arg,"finite");
    uint64_t byte=finite?0:number(byte_arg),count=number(size_arg);
    need((finite&&count==0)||(!finite&&byte<=255&&count<=1024),"closed shipping SHA request bounds");
'''
    raw=_replace(raw,old,new,changes)
    raw=_replace(raw,ORIGINAL_DIGEST_CALLS,BRIDGED_DIGEST_CALLS,changes)
    old=b'    key_number("byte",byte);key_number("size",count);key_number("page_size",page_size);\n'
    new=old+b'''    key_boolean("finite",finite);
    text(",\\"resource_before\\":[");
    for(size_t i=0;i<5;++i){if(i)text(",");unsigned_number(resource_before[i]);}text("]");
    text(",\\"resource_after\\":[");
    for(size_t i=0;i<5;++i){if(i)text(",");unsigned_number(resource_after[i]);}text("]");
'''
    raw=_replace(raw,old,new,changes)
    old=b'''    need(argc==3,"expected byte and count");
    need(number(argv[1])<=255&&number(argv[2])<=1024,"input bounds");
'''
    new=b'''    if(argc==2&&equal_text(argv[1],"--finite")) {
        char *finite_args[]={argv[0],"finite","0",0};
        return main_request(3,finite_args);
    }
    need(argc==3,"expected byte and count");
    need((equal_text(argv[1],"finite")&&equal_text(argv[2],"0"))||
         (!equal_text(argv[1],"finite")&&number(argv[1])<=255&&number(argv[2])<=1024),"input bounds");
'''
    raw=_replace(raw,old,new,changes)
    _inverse(raw,original,changes)
    return raw


def java_source(original):
    bridge.need(sha256(original).hexdigest()==bridge.JAVA_SHA256,"original whole Java caller")
    raw=original;changes=[]
    pairs=[
        (b"package org.hepta.directarm64.lan;",b"package "+bridge.PACKAGE.encode()+b";",1),
        (b"hepta.hia.direct-android-apk-input.v1",b"hepta.hia.android-aarch64-v9-apk-input.v1",1),
        (b'.put("version",8)',b'.put("version",9)',1),
        (b"version==8 || version==9",b"version==9",1),
        (b"version == 8 || version == 9",b"version == 9",2),
        (b"version must be packaged v8 or v9",b"version must be the packaged v9 Linux object",1),
    ]
    for old,new,count in pairs:raw=_replace(raw,old,new,changes,count=count)
    old=b'        byte[] input = new byte[size];java.util.Arrays.fill(input,(byte)byteValue);\n'
    check=b'''        require(!child.getBoolean("finite"),"ordinary request cannot use finite-case receipt");
        JSONArray rb=child.getJSONArray("resource_before"),ra=child.getJSONArray("resource_after");
        require(rb.length()==5&&ra.length()==5,"complete original allocator counters");
        for(int i=0;i<5;++i)require(rb.getLong(i)==0,"fresh original allocator state");
        require(ra.getLong(0)==(size==0?8:12)&&ra.getLong(1)==ra.getLong(0)&&
                ra.getLong(2)==0&&ra.getLong(3)==0&&ra.getLong(4)>0&&ra.getLong(4)<=8,
                "original allocator effects and terminal conservation");
'''
    raw=_replace(raw,old,check+old,changes)
    _inverse(raw,original,changes)
    return raw


def android_manifest(original):
    bridge.need(sha256(original).hexdigest()==bridge.MANIFEST_SHA256,"original Android manifest")
    old=b"org.hepta.directarm64.lan";new=bridge.PACKAGE.encode();changes=[]
    raw=_replace(original,old,new,changes,count=original.count(old))
    _inverse(raw,original,changes)
    return raw


def generate(selected,retained):
    bridge.need(set(retained)=={"caller.c","MainActivity.java","AndroidManifest.xml"},"retained source set")
    return {"runtime.c":runtime_source(selected["runtime.c"]),
            "observer.c":observer_source(retained["caller.c"]),
            "MainActivity.java":java_source(retained["MainActivity.java"]),
            "AndroidManifest.xml":android_manifest(retained["AndroidManifest.xml"]),
            "link.ld":LINK_SCRIPT,"business.o":selected["core.o"]}
