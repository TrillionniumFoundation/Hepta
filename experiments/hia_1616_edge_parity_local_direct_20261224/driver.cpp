// All arms use identical full-u64 SysV function pointer ABI and input data.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <dlfcn.h>
#include <fstream>
#include <string>
#include <vector>
using U=std::uint64_t;using F=U(*)(U,U,U);
struct Row{U a,b,n,expected;};static_assert(sizeof(Row)==32);
static constexpr const char* labels[]={"hia_original","hia_parity_branch","hia_parity_select","cpp_loop","cpp_parity","rust_loop","rust_parity"};
static constexpr unsigned all[]={0,1,2,3,4,5,6}, optimized[]={1,2,4,6}, rounds=11,repeats=33;
[[noreturn]] void fail(const char*m){std::fprintf(stderr,"%s\n",m);std::exit(2);}
U clockns(clockid_t id){timespec t{};if(clock_gettime(id,&t)!=0)fail("clock_gettime");return U(t.tv_sec)*1000000000ULL+U(t.tv_nsec);}
struct Obs{U cpu,wall,checksum;};
__attribute__((noinline)) Obs time_calls(F f,const std::vector<Row>&rows){U acc=0;U w=clockns(CLOCK_MONOTONIC_RAW),c=clockns(CLOCK_PROCESS_CPUTIME_ID);for(unsigned j=0;j<repeats;j++)for(auto&r:rows)acc^=f(r.a,r.b,r.n);return {clockns(CLOCK_PROCESS_CPUTIME_ID)-c,clockns(CLOCK_MONOTONIC_RAW)-w,acc};}
std::vector<Row> read(const char*path,unsigned count){std::vector<Row>rows(count);std::ifstream s(path,std::ios::binary);if(!s)fail("fixture open");s.read(reinterpret_cast<char*>(rows.data()),std::streamsize(rows.size()*sizeof(Row)));if(!s||s.peek()!=std::ifstream::traits_type::eof())fail("fixture extent");return rows;}
int main(int argc,char**argv){
 if(argc!=10)fail("expected seven exact libraries and two distinct input files");
 void*handles[7]{};F funcs[7]{};for(unsigned i=0;i<7;i++){handles[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);if(!handles[i])fail("dlopen");funcs[i]=reinterpret_cast<F>(dlsym(handles[i],"edge_swap"));if(!funcs[i])fail("missing native symbol");}
 auto small=read(argv[8],4096),extreme=read(argv[9],1024);bool first=true;unsigned checks=0;
 for(unsigned g=0;g<2;g++){auto&rows=g?extreme:small;auto*ids=g?optimized:all;unsigned count=g?4:7;for(unsigned j=0;j<count;j++){for(auto&r:rows){if(funcs[ids[j]](r.a,r.b,r.n)!=r.expected)fail("exact full-u64 independent oracle mismatch");checks++;}}}
 std::printf("{\"correctness_calls\":%u,\"observations\":[",checks);
 for(unsigned g=0;g<2;g++){auto&rows=g?extreme:small;auto*ids=g?optimized:all;unsigned count=g?4:7;U expected=0;for(auto&r:rows)expected^=r.expected;
  for(unsigned j=0;j<count;j++)if(time_calls(funcs[ids[j]],rows).checksum!=expected)fail("warm checksum mismatch");
  for(unsigned t=0;t<rounds;t++){unsigned order[7]{};for(unsigned i=0;i<count;i++)order[i]=(t+i)%count;if(t&1)for(unsigned i=0;i<count/2;i++){unsigned v=order[i];order[i]=order[count-1-i];order[count-1-i]=v;}
   for(unsigned i=0;i<count;i++){unsigned e=ids[order[i]];auto o=time_calls(funcs[e],rows);if(o.checksum!=expected)fail("timed checksum mismatch");if(!first)std::printf(",");first=false;
    std::printf("{\"group\":\"%s\",\"engine\":\"%s\",\"round\":%u,\"position\":%u,\"calls\":%zu,\"cpu_ns\":%llu,\"wall_ns\":%llu,\"checksum\":\"%llu\"}",g?"extreme":"small",labels[e],t,i,rows.size()*repeats,(unsigned long long)o.cpu,(unsigned long long)o.wall,(unsigned long long)o.checksum);
   }
  }
 }
 std::printf("]}\n");for(auto h:handles)dlclose(h);return 0;
}
