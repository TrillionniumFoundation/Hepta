#include "HIAWSP.h"

/* Original expected u64 values. Return 0 on success, else the 1-based failing row. */
static const HIAWSPWord rows[][8] = {
#include "WSPCases.inc"
};
_Static_assert(sizeof(rows) / sizeof(rows[0]) == 892, "sample count");

int hia_wsp_self_test(void) {
    for (int i = 0; i < 892; ++i) {
        const HIAWSPWord *a = &rows[i][2];
        HIAWSPWord actual;
        switch (rows[i][0]) {
            case 0: actual = wsp_quality_gate(a[0], a[1], a[2], a[3], a[4], a[5]); break;
            case 1: actual = wsp_clock_select(a[0], a[1], a[2], a[3]); break;
            case 2: actual = wsp_local_fosd_select(a[0], a[1], a[2], a[3], a[4]); break;
            case 3: actual = weighted(a[0], a[1], a[2], a[3]); break;
            case 4: actual = merge_bits(a[0], a[1], a[2]); break;
            default: return i + 1;
        }
        if (actual != rows[i][1]) return i + 1;
    }
    return 0;
}
