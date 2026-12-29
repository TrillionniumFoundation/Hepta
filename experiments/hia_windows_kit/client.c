#include <HIACombine.h>

unsigned int hia_probe(unsigned int a, unsigned int b) {
    return combine((unsigned char)a, (unsigned char)b);
}
