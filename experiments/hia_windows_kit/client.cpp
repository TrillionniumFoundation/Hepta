#include <HIACombine.h>

extern "C" unsigned int hia_probe(unsigned int a, unsigned int b) {
    return combine(static_cast<unsigned char>(a), static_cast<unsigned char>(b));
}
