// Standalone assembly reader, C++20. All word operations are little endian.
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <span>

namespace {
using U = std::uint64_t;
using Read = std::span<const unsigned char>;
using Mut = std::span<unsigned char>;
static_assert(std::endian::native==std::endian::little);
constexpr std::size_t cap=1048576;
unsigned char input[cap+1], output[cap], scratch[cap];
inline bool truth(U v) {return v!=0;}
inline U p_choose(U condition,U a,U b) {return condition ? a:b;}
inline U p_length(Read s) {return s.size();}
inline U shl(U v,U n) {if(n>=64) std::exit(4);return v<<n;}
inline U shr(U v,U n) {if(n>=64) std::exit(4);return v>>n;}
inline void require_extent(U pos,U n,U size) {
    if (pos>size || n>size-pos) std::exit(4);
}
inline U p_byte(U pos, Read s) {
    require_extent(pos,1,s.size());
    return s[pos];
}
inline U p_load_word(U pos, Read s) {
    require_extent(pos,8,s.size());
    U value;
    std::memcpy(&value,s.data()+pos,8);
    return value;
}
inline void p_store(U pos,U value,Mut m) {
    require_extent(pos,1,m.size());
    m[pos]=static_cast<unsigned char>(value);
}
inline void p_store_word(U pos,U value,Mut m) {
    require_extent(pos,8,m.size());
    std::memcpy(m.data()+pos,&value,8);
}
inline void p_fill_range(U pos,U size,U value,Mut m) {
    require_extent(pos,size,m.size());
    std::memset(m.data()+pos,static_cast<unsigned char>(value),size);
}
inline void p_transfer(U at,U start,U size,Mut dest,Read src) {
    require_extent(at,size,dest.size());
    require_extent(start,size,src.size());
    std::memcpy(dest.data()+at,src.data()+start,size);
}

// PARSER
}

int main() {
    const auto n=std::fread(input,1,sizeof(input),stdin);
    if (std::ferror(stdin) || n>cap) return 2;
    const auto written=p_parse(Read(input,n),output,scratch);
    if (written>cap) return written==0xfffffffeu ? 3:2;
    return std::fwrite(output,1,written,stdout)==written ? 0:2;
}
