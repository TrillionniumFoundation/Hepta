#ifndef HIA_PROBE_H
#define HIA_PROBE_H
#define HIA_DEFAULT "0123456789abcdef"
enum { HIA_CAPACITY = 2048 };
/* A positive return is the exact JSON length. The challenge has 16 ASCII hex digits. */
int hia_probe(const char *challenge, char out[HIA_CAPACITY]);
#endif
