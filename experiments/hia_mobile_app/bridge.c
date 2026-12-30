#include <jni.h>
#include "probe.h"

JNIEXPORT jstring JNICALL Java_io_hepta_portable_AppKernel_receipt(
        JNIEnv *env, jclass cls, jstring challenge) {
    (void)cls;
    if (!challenge || (*env)->GetStringLength(env,challenge)!=16) return NULL;
    jchar utf16[16];
    char code[17], report[HIA_CAPACITY];
    (*env)->GetStringRegion(env,challenge,0,16,utf16);
    if ((*env)->ExceptionCheck(env)) return NULL;
    for (int i=0; i<16; ++i) {
        if (utf16[i] > 127) return NULL;
        code[i]=(char)utf16[i];
    }
    code[16]=0;
    if (hia_probe(code,report)<0) return NULL;
    return (*env)->NewStringUTF(env,report);
}
