#ifndef HEPTA_HIA_FD_TRANSFER_V1_H
#define HEPTA_HIA_FD_TRANSFER_V1_H
#include <stdint.h>
/* Only the owning caller may access a live state. Zero it before INIT.
 * Buffer/state must be disjoint and valid for the complete declared extents.
 * The fd must retain the same open-file description and exclusive offset
 * custody; duplicated descriptors share offsets. WRITE input stays immutable.
 */
typedef struct { uint64_t words[10]; } hia_fd_state_v1;
enum hia_fd_action_v1 { HIA_FD_INIT=0, HIA_FD_ADVANCE=1, HIA_FD_RESUME=2, HIA_FD_CANCEL=3 };
enum hia_fd_mode_v1 { HIA_FD_READ_EXACT=0, HIA_FD_WRITE_ALL=1 };
enum hia_fd_status_v1 {
    HIA_FD_ACTIVE=1, HIA_FD_COMPLETE=2, HIA_FD_EOF=3, HIA_FD_AGAIN=4,
    HIA_FD_CANCELLED=5, HIA_FD_ERROR=6, HIA_FD_PENDING=7, HIA_FD_ZERO_WRITE=8
};
#define HIA_FD_INVALID UINT32_C(0xffffffff)
/* ACTIVE after ADVANCE means short progress or EINTR. AGAIN and CANCELLED
 * require explicit RESUME; ADVANCE preserves them without issuing I/O.
 * words[6] is the completed byte count; words[8] is a positive Linux errno
 * for ERROR/AGAIN, zero otherwise. A normally returned PENDING is invalid.
 */
uint32_t hia_fd_transfer_v1(hia_fd_state_v1 *, uint32_t action, uint32_t mode,
                          int32_t fd, void *buffer, uint64_t length);
#endif
