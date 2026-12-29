/* Normal Android shared-library consumer. The generated include supplies
 * typed calls, HIA object text, and the same 868 independent test cases. */
#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "hia_linux_proc_maps.h"

struct target {
    const unsigned char *code, *expected;
    size_t length;
    uint64_t (*call)(const uint64_t *);
};
struct test_case { size_t target; uint64_t arguments[6], expected; };
#include "fixture.inc"
#define COUNT(x) (sizeof(x) / sizeof((x)[0]))
_Static_assert(COUNT(targets) == 11 && COUNT(cases) == 868, "fixed workload");
_Static_assert(sizeof(jlong) == sizeof(uint64_t), "Java long width");

int hia_result(unsigned index, uint64_t *result) {
    if (!result || index >= COUNT(cases)) return 0;
    const struct test_case *row = cases + index;
    if (row->target >= COUNT(targets)) return 0;
    *result = targets[row->target].call(row->arguments);
    return *result == row->expected;
}

size_t hia_code(unsigned index, const unsigned char **result) {
    if (!result || index >= COUNT(targets)) return 0;
    const struct target *t = targets + index;
    const size_t cap = 4 * 1024 * 1024;
    char *data = malloc(cap);
    if (!data) return 0;
    FILE *maps = fopen("/proc/self/maps", "re");
    if (!maps) { free(data); return 0; }
    size_t size = fread(data, 1, cap, maps);
    int complete = size < cap && feof(maps) && !ferror(maps);
    struct hia_proc_mapping segment;
    int ok = !fclose(maps) && complete &&
        hia_proc_maps_rx_private(data, size, (uintptr_t)t->code, t->length, &segment);
    free(data);
    if (!ok || memcmp(t->code, t->expected, t->length)) return 0;
    *result = t->code;
    return t->length;
}

JNIEXPORT jbyteArray JNICALL Java_HiaScalar_text(JNIEnv *env, jclass cls, jint index) {
    (void)cls;
    const unsigned char *code;
    size_t n = hia_code((unsigned)index, &code);
    if (!n || n > INT32_MAX) return NULL;
    jbyteArray result = (*env)->NewByteArray(env, (jsize)n);
    if (result) (*env)->SetByteArrayRegion(env, result, 0, (jsize)n, (const jbyte *)code);
    return result;
}

JNIEXPORT jlong JNICALL Java_HiaScalar_value(JNIEnv *env, jclass cls, jint index) {
    (void)cls;
    uint64_t result;
    if (!hia_result((unsigned)index, &result)) {
        jclass failure = (*env)->FindClass(env, "java/lang/IllegalArgumentException");
        if (failure) (*env)->ThrowNew(env, failure, "invalid scalar case or result");
        return 0;
    }
    jlong bits;
    memcpy(&bits, &result, sizeof(bits));
    return bits;
}

JNIEXPORT jint JNICALL Java_HiaScalar_pid(JNIEnv *env, jclass cls) {
    (void)env;
    (void)cls;
    return (jint)getpid();
}
