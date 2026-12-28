/* AArch64 JNI caller only. The graph algorithm resides in the direct HIA object. */
#include <jni.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#if !defined(__aarch64__) || !defined(__ANDROID__)
#error "Android AArch64 required"
#endif
enum { MAX = 1048576, OUT = 80000, WORK = 131072 };
extern uint64_t f0(const uint8_t *, uint64_t, uint8_t *, uint64_t, uint8_t *, uint64_t);

JNIEXPORT jbyteArray JNICALL Java_org_hepta_partition_Check_instructions(JNIEnv *env, jclass cl) {
    (void)cl;
    jbyteArray bytes = (*env)->NewByteArray(env, HIA_BYTES);
    if (bytes)
        (*env)->SetByteArrayRegion(env, bytes, 0, HIA_BYTES, (const jbyte *)((uintptr_t)f0 - HIA_OFFSET));
    return bytes;
}

static int pristine(const uint8_t *bytes, size_t n) {
    for (size_t i = 0; i < n; ++i) if (bytes[i] != 0xc5) return 0;
    return 1;
}
static int guards(const uint8_t *base, size_t start, size_t length) {
    return pristine(base, start) && pristine(base + start + length, 64 - start);
}

JNIEXPORT jbyteArray JNICALL Java_org_hepta_partition_Check_invoke(JNIEnv *env, jclass cl, jbyteArray request,
                                                                  jint seed) {
    (void)cl;
    if (!request) return NULL;
    jsize n = (*env)->GetArrayLength(env, request);
    if (n < 36 || n > MAX) return NULL;
    unsigned a = 1 + ((unsigned)seed & 7u), b = 1 + (((unsigned)seed+3u)&7u), c = 1 + (((unsigned)seed+5u)&7u);
    uint8_t *raw = malloc(n+64), *result = malloc(OUT+64), *area = malloc(WORK+64);
    jbyteArray response = NULL;
    if (!raw || !result || !area) goto done;
    memset(raw, 0xc5, n+64);
    memset(result, 0xc5, OUT+64);
    memset(area, 0xc5, WORK+64);
    (*env)->GetByteArrayRegion(env, request, 0, n, (jbyte *)(raw+a));
    if ((*env)->ExceptionCheck(env)) goto done;
    if (f0(NULL, n, result+b, OUT, area+c, WORK) != (2ull << 32) ||
        f0(raw+a, MAX+1, result+b, OUT, area+c, WORK) != (1ull << 32) ||
        f0(raw+a, n, area+c, OUT, area+c, WORK) != (4ull << 32) ||
        f0(raw+a, n, result+b, OUT-1, area+c, WORK) != 0xfffffffeu ||
        f0(raw+a, n, result+b, OUT, area+c, WORK-1) != 0xfffffffeu ||
        !pristine(result, OUT+64) || !pristine(area, WORK+64)) goto done;
    uint64_t length = f0(raw+a, n, result+b, OUT, area+c, WORK);
    if (length < 24 || length > OUT || !guards(raw, a, n) || !guards(result, b, OUT) ||
        !guards(area, c, WORK)) goto done;
    jbyte *original = (*env)->GetByteArrayElements(env, request, NULL);
    if (!original) goto done;
    int changed = memcmp(original, raw+a, n);
    (*env)->ReleaseByteArrayElements(env, request, original, JNI_ABORT);
    if (changed) goto done;
    response = (*env)->NewByteArray(env, (jsize)length);
    if (response) (*env)->SetByteArrayRegion(env, response, 0, (jsize)length, (const jbyte *)(result+b));
done:
    free(area);
    free(result);
    free(raw);
    return response;
}
