/* Bounded /proc/self/maps prefix parser shared with host parser controls.
 * The caller supplies one complete read and owns all buffers. No allocation,
 * syscall, pathname disclosure, or persistent-immutability claim is made here.
 * uint64_t and size_t must be the caller's unsigned 64-bit/size types.
 */
#ifndef HEPTA_ANDROID_ARM64_SCALAR_MAPS_H
#define HEPTA_ANDROID_ARM64_SCALAR_MAPS_H
struct hia_map_target { uint64_t address, length; };
struct hia_map_row { uint64_t start, end, offset; };

static int hia_maps_number(const char *data, size_t end, size_t *position,
                           unsigned base, uint64_t *value) {
    size_t start = *position;
    uint64_t result = 0;
    while (*position < end) {
        unsigned char byte = (unsigned char)data[*position];
        unsigned digit = byte >= '0' && byte <= '9' ? (unsigned)(byte - '0') :
                         byte >= 'a' && byte <= 'f' ? (unsigned)(byte - 'a' + 10) : 16;
        if (digit >= base) break;
        if (result > ((uint64_t)-1 - digit) / base) return 0;
        result = result * base + digit;
        ++*position;
    }
    if (*position == start) return 0;
    *value = result;
    return 1;
}

static int hia_maps_space(const char *data, size_t end, size_t *position) {
    size_t start = *position;
    while (*position < end && data[*position] == ' ') ++*position;
    return *position > start;
}

static int hia_maps_select(const char *data, size_t bytes,
                           const struct hia_map_target *targets, size_t count,
                           struct hia_map_row *selected) {
    unsigned char found[11] = {0};
    uint64_t previous_end = 0;
    size_t position = 0, lines = 0;
    if (!data || !targets || !selected || !bytes || bytes > 65536
            || !count || count > 11 || data[bytes - 1] != '\n') return 0;
    for (size_t i = 0; i < count; ++i)
        if (!targets[i].length || targets[i].length > 65536
                || targets[i].address > (uint64_t)-1 - targets[i].length) return 0;
    while (position < bytes) {
        size_t end = position;
        while (end < bytes && data[end] != '\n') {
            if (!data[end]) return 0;
            ++end;
        }
        if (end == bytes || ++lines > 1024) return 0;
        uint64_t start, finish, offset, device_major, device_minor, inode;
        if (!hia_maps_number(data, end, &position, 16, &start)
                || position == end || data[position++] != '-'
                || !hia_maps_number(data, end, &position, 16, &finish)
                || !hia_maps_space(data, end, &position)
                || finish <= start || start < previous_end || end - position < 5) return 0;
        const char *permissions = data + position;
        if ((permissions[0] != 'r' && permissions[0] != '-')
                || (permissions[1] != 'w' && permissions[1] != '-')
                || (permissions[2] != 'x' && permissions[2] != '-')
                || (permissions[3] != 'p' && permissions[3] != 's')) return 0;
        position += 4;
        if (!hia_maps_space(data, end, &position)
                || !hia_maps_number(data, end, &position, 16, &offset)
                || !hia_maps_space(data, end, &position)
                || !hia_maps_number(data, end, &position, 16, &device_major)
                || position == end || data[position++] != ':'
                || !hia_maps_number(data, end, &position, 16, &device_minor)
                || !hia_maps_space(data, end, &position)
                || !hia_maps_number(data, end, &position, 10, &inode)
                || (position < end && data[position] != ' ')) return 0;
        (void)device_major; (void)device_minor; (void)inode;
        for (size_t i = 0; i < count; ++i) {
            uint64_t address = targets[i].address;
            if (address < finish && address + targets[i].length > start) {
                if (found[i] || address < start || address + targets[i].length > finish
                        || permissions[0] != 'r' || permissions[1] != '-'
                        || permissions[2] != 'x' || permissions[3] != 'p'
                        || offset > (uint64_t)-1 - (address - start)) return 0;
                selected[i] = (struct hia_map_row){start, finish, offset};
                found[i] = 1;
            }
        }
        previous_end = finish;
        position = end + 1;
    }
    for (size_t i = 0; i < count; ++i) if (!found[i]) return 0;
    return 1;
}
#endif
