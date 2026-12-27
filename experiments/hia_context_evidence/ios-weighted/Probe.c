#include "HIAWeighted.h"

typedef __UINT64_TYPE__ Word;
typedef Word (*FourWords)(Word, Word, Word, Word);
_Static_assert(sizeof(Word) == 8 && (Word)-1 > 0, "unsigned 64-bit word required");
_Static_assert(__builtin_types_compatible_p(__typeof__(&weighted), FourWords), "wrong HIA prototype");

__attribute__((disable_tail_calls))
Word hia_probe(Word x, Word gain, Word bias, Word charge) {
    return weighted(x, gain, bias, charge);
}
