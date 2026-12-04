/* The original driver is included unchanged; hooks run outside its timer. */
#include "runtime_sse2_observer.h"
#define dlsym hia_sse2_dlsym
#define dlclose hia_sse2_dlclose
#define main hia_original_driver_main
#include "driver.c"
#undef main
#undef dlclose
#undef dlsym
int main(int argc, char **argv) {
    int result = hia_original_driver_main(argc, argv);
    if (result) return result;
    return hia_observation_error || hia_before_count != 1 || hia_after_count != 1 ? 78 : 0;
}
