// NDK caller shared between the ART and direct dlopen observations.
#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <string.h>

#define EXPORT __attribute__((visibility("default")))
enum { LIMIT = 1048576, ARMS = 6, ROUNDS = 24, MAX_CHUNKS = 54 };
typedef uint64_t (*Counter)(const uint8_t *, uint64_t);
typedef struct {
    Counter call;
    const uint8_t *bytes;
    unsigned size;
} Function;
#include "subjects.inc"

static unsigned runs;
static const unsigned sizes[] = {49970403, 56003186};
static const unsigned order[] = {0, 1, 5, 2, 4, 3};

static int loaded(void) {
    for (unsigned i = 0; i < 8; ++i) {
        const volatile uint8_t *live = (const volatile uint8_t *)functions[i].call;
        for (unsigned j = 0; j < functions[i].size; ++j)
            if (live[j] != functions[i].bytes[j]) return 0;
    }
    return 1;
}

static uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) return 0;
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}

EXPORT int scan_execute(const uint8_t *data, unsigned length, unsigned stream) {
    if (stream > 1 || length != sizes[stream] || data == NULL || runs != stream) return -1;
    if (!loaded()) return -2;
    unsigned chunks = (length + LIMIT - 1) / LIMIT;
    if (chunks > MAX_CHUNKS) return -3;
    if (!stream) dprintf(1, "PROCESS %d\n", (int)getpid());
    unsigned offsets[MAX_CHUNKS], extents[MAX_CHUNKS];
    uint64_t expected[2][MAX_CHUNKS];
    for (unsigned i = 0; i < chunks; ++i) {
        unsigned start = offsets[i] = i * LIMIT;
        unsigned n = extents[i] = length - start > LIMIT ? LIMIT : length - start;
        unsigned lines = 0, starts = 0;
        for (unsigned j = 0; j < n; ++j) {
            uint8_t value = data[start+j];
            lines += value == 10;
            starts += (value & 192) != 128;
        }
        expected[0][i] = lines;
        expected[1][i] = starts;
        dprintf(1, "CHUNK %u %u %u %u\n", stream, i, lines, starts);
    }
    for (unsigned kernel = 0; kernel < 2; ++kernel) {
        uint64_t times[ROUNDS][ARMS];
        for (unsigned r = 0; r <= ROUNDS; ++r) {
            for (unsigned pos = 0; pos < ARMS; ++pos) {
                unsigned arm = r ? (order[pos] + r - 1) % ARMS : pos;
                Counter fn = calls[arm][kernel];
                uint64_t answers[MAX_CHUNKS];
                uint64_t before = now();
                for (unsigned i = 0; i < chunks; ++i)
                    answers[i] = fn(data + offsets[i], extents[i]);
                uint64_t after = now();
                if (!before || after <= before) return -4;
                if (memcmp(answers, expected[kernel], chunks * sizeof(uint64_t))) return -5;
                if (r) times[r-1][arm] = after - before;
            }
        }
        for (unsigned r = 0; r < ROUNDS; ++r)
            dprintf(1, "TIME %u %u %u %llu %llu %llu %llu %llu %llu\n",
                    stream, kernel, r,
                    (unsigned long long)times[r][0], (unsigned long long)times[r][1],
                    (unsigned long long)times[r][2], (unsigned long long)times[r][3],
                    (unsigned long long)times[r][4], (unsigned long long)times[r][5]);
    }
    if (!loaded()) return -6;
    ++runs;
    return 0;
}

JNIEXPORT jbyteArray JNICALL Java_HiaRun_text(JNIEnv *env, jclass cls, jint index) {
    (void)cls;
    if (index < 0 || index >= 8 || !loaded()) return NULL;
    const Function *fn = &functions[index];
    jbyteArray bytes = (*env)->NewByteArray(env, (jsize)fn->size);
    if (bytes) (*env)->SetByteArrayRegion(env, bytes, 0, (jsize)fn->size, (const jbyte *)fn->call);
    return bytes;
}

JNIEXPORT jlong JNICALL Java_HiaRun_count(JNIEnv *env, jclass cls, jobject buf,
                                           jint offset, jint length, jint index) {
    (void)cls;
    if (offset < 0 || length < 0 || index < 0 || index >= 8) return -1;
    if (!buf) return offset ? -1 : (jlong)functions[index].call(NULL, (uint64_t)length);
    jlong capacity = (*env)->GetDirectBufferCapacity(env, buf);
    if (capacity < (jlong)offset + length) return -1;
    const uint8_t *data = (*env)->GetDirectBufferAddress(env, buf);
    return data ? (jlong)functions[index].call(data + offset, (uint64_t)length) : -1;
}

JNIEXPORT jint JNICALL Java_HiaRun_execute(JNIEnv *env, jclass cls, jobject buf, jint stream) {
    (void)cls;
    if (!buf || stream < 0 || stream > 1) return -1;
    jlong capacity = (*env)->GetDirectBufferCapacity(env, buf);
    if (capacity != sizes[stream]) return -1;
    return scan_execute((*env)->GetDirectBufferAddress(env, buf), (unsigned)capacity, (unsigned)stream);
}
