/* Bounded parser for a subject range in a complete /proc/self/maps snapshot.
 * Only an entirely readable, executable, private and nonwritable mapping is
 * accepted. This observes these bytes; it is not a kernel or ABI proof.
 */
#ifndef HIA_LINUX_PROC_MAPS_H
#define HIA_LINUX_PROC_MAPS_H
typedef __UINTPTR_TYPE__ hia_maps_word;
typedef __SIZE_TYPE__ hia_maps_size;
struct hia_proc_mapping {
    hia_maps_word start, end;
    char permissions[5];
};
static int hia_maps_hex(const char **position, const char *end,
                        hia_maps_word *value) {
    const char *at = *position;
    hia_maps_word number = 0;
    hia_maps_size digits = 0;
    while (at < end) {
        unsigned digit;
        if (*at >= '0' && *at <= '9') digit = (unsigned)(*at - '0');
        else if (*at >= 'a' && *at <= 'f') digit = (unsigned)(*at - 'a' + 10);
        else break;
        if (++digits > sizeof(hia_maps_word) * 2) return 0;
        number = (number << 4) | digit;
        ++at;
    }
    if (!digits) return 0;
    *position = at;
    *value = number;
    return 1;
}
static int hia_proc_maps_rx_private(const char *data, hia_maps_size bytes,
                                    hia_maps_word address, hia_maps_size length,
                                    struct hia_proc_mapping *result) {
    const char *at = data, *end = data + bytes;
    hia_maps_word previous_end = 0;
    int found = 0;
    if (!bytes || !length || length > (hia_maps_word)-1 - address) return 0;
    while (at < end) {
        hia_maps_word low, high;
        char permission[4];
        if (!hia_maps_hex(&at, end, &low) || at == end || *at++ != '-'
                || !hia_maps_hex(&at, end, &high)
                || low >= high || low < previous_end
                || at == end || *at++ != ' ' || end - at < 5) return 0;
        for (unsigned i = 0; i < 4; ++i) permission[i] = *at++;
        if ((permission[0] != 'r' && permission[0] != '-')
                || (permission[1] != 'w' && permission[1] != '-')
                || (permission[2] != 'x' && permission[2] != '-')
                || (permission[3] != 'p' && permission[3] != 's')
                || *at++ != ' ') return 0;
        previous_end = high;
        while (at < end && *at != '\n') {
            if (!*at) return 0;
            ++at;
        }
        if (at == end) return 0;
        ++at;
        if (low <= address && address < high) {
            if (found || address + length > high
                    || permission[0] != 'r' || permission[1] != '-'
                    || permission[2] != 'x' || permission[3] != 'p') return 0;
            result->start = low;
            result->end = high;
            for (unsigned i = 0; i < 4; ++i) result->permissions[i] = permission[i];
            result->permissions[4] = 0;
            found = 1;
        }
    }
    return found;
}
#endif
