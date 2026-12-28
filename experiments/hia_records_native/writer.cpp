// One complete binary frame in, one workspace segment out.
#include <algorithm>
#include <array>
#include <bit>
#include <charconv>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string_view>

namespace {
static_assert(std::endian::native==std::endian::little);
constexpr std::size_t cap=900000;
unsigned char input[cap+1];
char output[1048576];

std::uint64_t word(std::size_t pos) {
    std::uint64_t value;
    std::memcpy(&value,input+pos,sizeof(value));
    return value;
}

// At most 900000 bytes of body data, 256 separators, 128 imports
// and 128 definitions. Every reference has a bounded name and index.
struct Buffer {
    char* cursor=output;
    void put(char c) { *cursor++=c; }
    void literal(std::string_view text) {
        std::memcpy(cursor,text.data(),text.size());
        cursor+=text.size();
    }
    void number(unsigned value) {
        cursor=std::to_chars(cursor,cursor+3,value).ptr;
    }
};

std::size_t write_segment(std::size_t size) {
    if (size<72 || size>cap) return 0;
    const auto n=word(0),groups=word(8),count=word(16);
    if (count<2 || count>64 || count>groups || groups>n || n>256) return 0;
    const auto graph=24+n*40, head=graph+n*n;
    if (head+34>size) return 0;
    const auto part=word(head),start=word(head+8),stop=word(head+16),width=word(head+24);
    const auto version=input[head+32];
    if (part>=count || start>=stop || stop>n || width==0 || width>48 ||
        head+33+width>size || (version!=8 && version!=9)) return 0;
    const std::string_view name(reinterpret_cast<const char*>(input+head+33),width);
    for (std::size_t i=0;i<width;++i) {
        const auto c=name[i];
        if ('a'<=c && c<='z') continue;
        if (!i || (c!='_' && (c<'0'||c>'9'))) return 0;
    }
    std::array<unsigned char,256> owner{},group{},exported{},imported{};
    std::array<bool,64> present{};
    unsigned defs=0;
    for (unsigned i=0;i<n;++i) {
        const auto g=word(48+40*i), p=word(56+40*i);
        if (g>=groups || p>=count || (group[g] && group[g]!=p+1)) return 0;
        owner[i]=static_cast<unsigned char>(p);
        group[g]=static_cast<unsigned char>(p+1);
        present[p]=true;
        defs+=p==part;
    }
    if (owner[0]!=count-1 ||
        std::find(group.begin(),group.begin()+groups,0)!=group.begin()+groups ||
        std::find(present.begin(),present.begin()+count,false)!=present.begin()+count) return 0;

    exported[0]=1;
    for (unsigned i=0;i<n;++i) {
        const auto row=input+graph+n*i;
        for (unsigned j=0;j<n;++j) {
            if (!row[j]) continue;
            if (!j || row[j]!=1 || owner[j]>owner[i]) return 0;
            if (owner[j]!=owner[i]) {
                exported[j]=1;
                if (owner[i]==part) imported[j]=1;
            }
        }
    }
    if (defs+std::count(imported.begin(),imported.begin()+n,1)>128) return 0;

    Buffer out;
    auto label=[&](unsigned p) {
        out.literal(name);
        out.literal("_part_");
        out.number(p);
    };
    out.put(1);
    if (!start) {
        if (!part) {
            out.literal("{\"entry\":\"");
            label(count-1);
            out.literal("\",\"modules\":[");
        } else out.put(',');
        out.literal("{\"core\":{\"functions\":[");
    }
    auto cursor=head+33+width;
    bool seen=std::find(owner.begin(),owner.begin()+start,part)!=owner.begin()+start;
    for (auto i=start;i<stop;++i) {
        if (size-cursor<8) return 0;
        auto bytes=word(cursor);
        cursor+=8;
        if (bytes<2 || bytes>size-cursor || input[cursor]!='{' || input[cursor+bytes-1]!='}') return 0;
        if (owner[i]==part) {
            if (seen) out.put(',');
            out.literal({reinterpret_cast<const char*>(input+cursor),bytes});
            seen=true;
        }
        cursor+=bytes;
    }
    if (cursor!=size) return 0;
    if (stop==n) {
        out.literal("],\"module\":\"");
        label(part);
        out.literal("\",\"schema\":\"hepta.hia.program.v");
        out.put('0'+version);
        out.literal("\"},\"exports\":[");
        seen=false;
        for (unsigned i=0;i<n;++i) {
            if (owner[i]!=part || !exported[i]) continue;
            if (seen) out.put(',');
            out.literal("\"f");
            out.number(i);
            out.put('"');
            seen=true;
        }
        out.literal("],\"imports\":[");
        seen=false;
        for (unsigned i=0;i<n;++i) {
            if (!imported[i]) continue;
            if (seen) out.put(',');
            out.literal("{\"alias\":\"f");
            out.number(i);
            out.literal("\",\"module\":\"");
            label(owner[i]);
            out.literal("\",\"symbol\":\"f");
            out.number(i);
            out.literal("\"}");
            seen=true;
        }
        out.literal("]}");
        if (part+1==count) out.literal("],\"schema\":\"hepta.hia.core-workspace.v1\"}");
    }
    return out.cursor-output;
}
}

int main() {
    const auto size=std::fread(input,1,sizeof(input),stdin);
    if (std::ferror(stdin)) return 2;
    const auto length=write_segment(size);
    return length && std::fwrite(output,1,length,stdout)==length ? 0:2;
}
