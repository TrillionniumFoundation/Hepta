// Bounded MCP reader output to length-prefixed Core records.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string_view>

using SV = std::string_view;
constexpr size_t limit = 900000;
static char input[limit+1], output[limit+2048], scratch[limit];

struct Parser {
    SV data;
    size_t at=0, out=0;
    char peek() const { return at<data.size() ? data[at] : '\0'; }
    bool literal(SV key) {
        if (!data.substr(at).starts_with(key)) return false;
        at+=key.size();
        return true;
    }
    void copy(size_t from) {
        std::memcpy(output+out, input+from, at-from);
        out+=at-from;
    }
    bool take(char c) {
        if (peek()!=c) return false;
        output[out++]=c;
        ++at;
        return true;
    }
    bool string() {
        if (peek()!='"') return false;
        ++at;
        for (;;) {
            auto c=peek();
            if (c=='"') { ++at; return true; }
            if (c<33 || c>126 || c=='\\') return false;
            ++at;
        }
    }
    bool object(int depth) {
        if (!take('{')) return false;
        if (take('}')) return true;
        struct Member { SV key; size_t start, size; };
        std::array<Member,8> entries;
        size_t count=0, begin=out;
        bool sorted=true;
        do {
            const auto name=at;
            if (count==8 || !string() || at-name<3 || at-name>34) return false;
            auto key=data.substr(name+1, at-name-2);
            auto start=out;
            copy(name);
            if (!take(':') || !value(depth)) return false;
            size_t i=count++;
            while (i && entries[i-1].key>key) {
                entries[i]=entries[i-1]; --i; sorted=false;
            }
            if (i && entries[i-1].key==key) return false;
            entries[i]={key,start,out-start};
        } while (take(','));
        if (!sorted) {
            size_t off=0;
            for (size_t i=0;i<count;++i) {
                if (i) scratch[off++]=',';
                auto m=entries[i];
                std::memcpy(scratch+off,output+m.start,m.size);
                off+=m.size;
            }
            std::memcpy(output+begin,scratch,off);
        }
        return take('}');
    }
    bool value(int depth) {
        auto c=peek();
        if (c=='{') return depth<32 && object(depth+1);
        if (c=='[') {
            if (depth==32) return false;
            take('[');
            if (take(']')) return true;
            do { if (!value(depth+1)) return false; } while (take(','));
            return take(']');
        }
        size_t p=at;
        if (c=='"') { if (!string()) return false; }
        else if (c>='0' && c<='9') {
            ++at;
            if (c!='0') while (peek()>='0' && peek()<='9') ++at;
        } else if (!(literal("true") || literal("false"))) return false;
        copy(p); return true;
    }
    bool run() {
        if (data.size()<64 || data.size()>limit ||
            !(literal(R"({"schema":"hepta.hia.program.v9","module":")") ||
              literal(R"({"schema":"hepta.hia.program.v8","module":")"))) return false;
        auto start=at;
        while (peek()!='"') {
            char c=peek();
            if (!(c>='a'&&c<='z') && (start==at || (c!='_' && (c<'0'||c>'9')))) return false;
            ++at;
        }
        if (at==start || at-start>64 || !literal(R"(","functions":[)")) return false;
        size_t n=0;
        do {
            if (++n>256) return false;
            auto begin=out;
            out+=8;
            if (!object(1)) return false;
            uint64_t size=out-begin-8;
            std::memcpy(output+begin,&size,8);
        } while (literal(","));
        return literal("]}") && at==data.size();
    }
};

int main() {
    size_t n=std::fread(input,1,sizeof input,stdin);
    Parser p{SV(input,n)};
    if (std::ferror(stdin) || !p.run()) return 2;
    return std::fwrite(output,1,p.out,stdout)==p.out && std::fflush(stdout)==0 ? 0 : 2;
}
