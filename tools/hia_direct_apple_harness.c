/* Independent Apple-platform caller and complete direct-payload readback.
 * The SHA implementation is supplied only by the emitted Mach-O object.
 * This file contains no SHA implementation and never interprets Core.
 */
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <mach/mach.h>
#include <mach/vm_map.h>
#include <mach-o/dyld.h>
#include <mach-o/loader.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

extern uint64_t digest(uint8_t, size_t, size_t);
extern const unsigned char __hia_arm_payload_begin[];
extern const unsigned char __hia_arm_payload_end[];

static void require(int ok, const char *why) {
    if (!ok) { fprintf(stderr, "HIA_APPLE_CONTROL: %s\n", why); exit(125); }
}
static void hex(const unsigned char *bytes, size_t size) {
    for (size_t i = 0; i < size; ++i) printf("%02x", bytes[i]);
}
static uint64_t number(const char *text) {
    errno = 0; char *end = NULL;
    require(text[0] && text[0] != '-', "unsigned argument required");
    unsigned long long value = strtoull(text, &end, 10);
    require(!errno && end && !*end, "invalid numeric argument");
    return (uint64_t)value;
}
int main(int argc, char **argv) {
    const int inspect = argc == 2 && !strcmp(argv[1], "--inspect");
    const int receipt = argc == 4 && !strcmp(argv[1], "--receipt");
    require(inspect || receipt || argc == 3, "expected byte and length, --inspect, or --receipt byte length");
    uint64_t seed = inspect ? 97 : number(argv[receipt ? 2 : 1]);
    uint64_t count = inspect ? 3 : number(argv[receipt ? 3 : 2]);
    require(seed <= 255 && count <= 1024, "finite shipping SHA caller input exceeded");
    uintptr_t begin = (uintptr_t)__hia_arm_payload_begin, end = (uintptr_t)__hia_arm_payload_end;
    require(end > begin && end - begin <= (16u << 20), "payload anchor extent");
    size_t length = end - begin;
    const struct mach_header_64 *header = (const struct mach_header_64 *)_dyld_get_image_header(0);
    intptr_t slide = _dyld_get_image_vmaddr_slide(0);
    require(header && header->magic == MH_MAGIC_64 && header->cputype == CPU_TYPE_ARM64,
            "actual loaded header is not arm64 Mach-O");
    require(header->ncmds <= 4096 && header->sizeofcmds <= (1u << 20), "load command bounds");
    const unsigned char *cursor = (const unsigned char *)(header + 1);
    const unsigned char *commands_end = cursor + header->sizeofcmds;
    uint64_t payload_vmaddr = begin - (uintptr_t)slide, payload_fileoff = 0;
    int found = 0;
    for (uint32_t i = 0; i < header->ncmds; ++i) {
        require(cursor + sizeof(struct load_command) <= commands_end, "short load command");
        const struct load_command *lc = (const struct load_command *)cursor;
        require(lc->cmdsize >= sizeof(*lc) && lc->cmdsize <= (size_t)(commands_end - cursor),
                "invalid load command extent");
        if (lc->cmd == LC_SEGMENT_64) {
            require(lc->cmdsize >= sizeof(struct segment_command_64), "short segment");
            const struct segment_command_64 *segment = (const struct segment_command_64 *)lc;
            if (payload_vmaddr >= segment->vmaddr && payload_vmaddr - segment->vmaddr <= segment->filesize &&
                    length <= segment->filesize - (payload_vmaddr - segment->vmaddr)) {
                require(segment->initprot == (VM_PROT_READ | VM_PROT_EXECUTE), "payload segment is not RX");
                require(!found, "ambiguous payload file mapping");
                payload_fileoff = segment->fileoff + payload_vmaddr - segment->vmaddr; found = 1;
            }
        }
        cursor += lc->cmdsize;
    }
    require(found && cursor == commands_end, "complete payload segment not found");
    _Static_assert(sizeof(vm_address_t) == sizeof(uintptr_t) && sizeof(vm_size_t) == 8,
                   "the public vm_region_64 observer requires the arm64 address ABI");
    vm_address_t region = begin; vm_size_t region_bytes = 0;
    vm_region_basic_info_data_64_t info;
    mach_msg_type_number_t info_count = VM_REGION_BASIC_INFO_COUNT_64;
    mach_port_t object = MACH_PORT_NULL;
    kern_return_t status = vm_region_64(mach_task_self(), &region, &region_bytes,
        VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info, &info_count, &object);
    require(status == KERN_SUCCESS && info_count == VM_REGION_BASIC_INFO_COUNT_64 && region <= begin && begin - region <= region_bytes &&
            length <= region_bytes - (begin - region), "actual payload VM region");
    require(info.protection == (VM_PROT_READ | VM_PROT_EXECUTE), "actual payload is not RX");
    if (object != MACH_PORT_NULL) mach_port_deallocate(mach_task_self(), object);
    char executable[8192]; uint32_t path_bytes = sizeof(executable);
    require(_NSGetExecutablePath(executable, &path_bytes) == 0, "executable path");
    int descriptor = open(executable, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    require(descriptor >= 0, "open exact executable");
    struct stat st; require(fstat(descriptor, &st) == 0 && S_ISREG(st.st_mode) && st.st_size >= 0 &&
        payload_fileoff <= (uint64_t)st.st_size && length <= (uint64_t)st.st_size - payload_fileoff,
        "payload file extent");
    unsigned char *file = malloc(length); require(file != NULL, "readback allocation");
    size_t received = 0;
    while (received < length) {
        ssize_t n = pread(descriptor, file + received, length - received, (off_t)(payload_fileoff + received));
        require(n > 0, "complete payload file read"); received += (size_t)n;
    }
    require(memcmp(file, (const void *)begin, length) == 0, "every loaded payload byte before entry");
    unsigned char result[32];
    for (size_t word = 0; word < 4; ++word) {
        uint64_t value = digest((uint8_t)seed, (size_t)count, word);
        for (size_t byte = 0; byte < 8; ++byte) result[word * 8 + byte] = (unsigned char)(value >> (byte * 8));
    }
    require(memcmp(file, (const void *)begin, length) == 0, "every loaded payload byte after entry");
    vm_address_t after_region = begin; vm_size_t after_region_bytes = 0;
    vm_region_basic_info_data_64_t after_info;
    mach_msg_type_number_t after_count = VM_REGION_BASIC_INFO_COUNT_64;
    mach_port_t after_object = MACH_PORT_NULL;
    status = vm_region_64(mach_task_self(), &after_region, &after_region_bytes,
        VM_REGION_BASIC_INFO_64, (vm_region_info_t)&after_info, &after_count, &after_object);
    require(status == KERN_SUCCESS && after_count == VM_REGION_BASIC_INFO_COUNT_64 &&
            after_region == region && after_region_bytes == region_bytes &&
            after_info.protection == (VM_PROT_READ | VM_PROT_EXECUTE), "actual payload remains in the original RX region");
    if (after_object != MACH_PORT_NULL) mach_port_deallocate(mach_task_self(), after_object);
    unsigned char page[4096]; size_t checked = 0;
    while (checked < length) {
        size_t wanted = length - checked; if (wanted > sizeof(page)) wanted = sizeof(page);
        ssize_t n = pread(descriptor, page, wanted, (off_t)(payload_fileoff + checked));
        require(n > 0 && (size_t)n <= wanted &&
                memcmp(file + checked, page, (size_t)n) == 0, "complete payload file bytes after entry");
        checked += (size_t)n;
    }
    struct stat after_st, named_st;
    require(fstat(descriptor, &after_st) == 0 && lstat(executable, &named_st) == 0 &&
            S_ISREG(named_st.st_mode) && st.st_dev == after_st.st_dev &&
            st.st_ino == after_st.st_ino && st.st_size == after_st.st_size &&
            st.st_mtimespec.tv_sec == after_st.st_mtimespec.tv_sec &&
            st.st_mtimespec.tv_nsec == after_st.st_mtimespec.tv_nsec &&
            st.st_ctimespec.tv_sec == after_st.st_ctimespec.tv_sec &&
            st.st_ctimespec.tv_nsec == after_st.st_ctimespec.tv_nsec &&
            st.st_dev == named_st.st_dev && st.st_ino == named_st.st_ino &&
            st.st_size == named_st.st_size &&
            st.st_mtimespec.tv_sec == named_st.st_mtimespec.tv_sec &&
            st.st_mtimespec.tv_nsec == named_st.st_mtimespec.tv_nsec &&
            st.st_ctimespec.tv_sec == named_st.st_ctimespec.tv_sec &&
            st.st_ctimespec.tv_nsec == named_st.st_ctimespec.tv_nsec, "same executable file identity before and after entry");
    require(close(descriptor) == 0, "close captured executable");
    if (inspect || receipt) {
        printf("{\"machine\":\"arm64\",\"payload_bytes\":%zu,\"payload_address\":%" PRIuPTR
               ",\"payload_vmaddr\":%" PRIu64 ",\"payload_file_offset\":%" PRIu64
               ",\"slide\":%" PRIdPTR ",\"protection\":%d,\"inode\":%" PRIu64
               ",\"readback_before_entry\":true,\"readback_after_entry\":true,\"file_identity_unchanged\":true,\"payload_hex\":\"",
               length, begin, payload_vmaddr, payload_fileoff, slide, info.protection, (uint64_t)st.st_ino);
        hex((const unsigned char *)begin, length);
        printf("\",\"payload_before_hex\":\""); hex(file, length);
        printf("\",\"payload_after_hex\":\""); hex((const unsigned char *)begin, length);
        printf("\",\"byte\":%" PRIu64 ",\"size\":%" PRIu64
               ",\"pid\":%ld,\"device\":%" PRIu64 ",\"file_bytes\":%" PRIu64
               ",\"digest\":\"", seed, count, (long)getpid(), (uint64_t)st.st_dev, (uint64_t)st.st_size);
        hex(result, sizeof(result)); printf("\"}\n");
    } else {
        require(fwrite(result, 1, sizeof(result), stdout) == sizeof(result), "complete digest output");
    }
    require(fflush(stdout) == 0, "flush target output");
    free(file); return 0;
}
