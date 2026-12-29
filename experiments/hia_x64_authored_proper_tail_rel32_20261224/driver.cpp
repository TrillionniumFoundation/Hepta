// Seven exact same-algorithm two-call arms, identical full-u64 SysV caller.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <dlfcn.h>
#include <fstream>
#include <vector>
using U=std::uint64_t;using F=U(*)(U,U,U);
extern "C" int check_entry(void*,U,U,U,U*);
struct Row{U a,b,n,expected;};static_assert(sizeof(Row)==32);
static constexpr const char* labels[]={"stock","cpp","rust","call_forward","call_backward","tail_forward","tail_backward"};
static constexpr unsigned arms=7,rounds=11,repeats=33;
[[noreturn]] void fail(const char*m){std::fprintf(stderr,"%s\n",m);std::exit(2);}
U clockns(clockid_t id){timespec t{};if(clock_gettime(id,&t)!=0)fail("clock");return U(t.tv_sec)*1000000000ULL+U(t.tv_nsec);}
struct Obs{U cpu,wall,checksum;};
__attribute__((noinline)) Obs time_calls(F f,const std::vector<Row>&rows){U acc=0;U w=clockns(CLOCK_MONOTONIC_RAW),c=clockns(CLOCK_PROCESS_CPUTIME_ID);for(unsigned j=0;j<repeats;j++)for(auto&r:rows)acc^=f(r.a,r.b,r.n);return {clockns(CLOCK_PROCESS_CPUTIME_ID)-c,clockns(CLOCK_MONOTONIC_RAW)-w,acc};}
std::vector<Row> read(const char*path,unsigned count){std::vector<Row>rows(count);std::ifstream s(path,std::ios::binary);if(!s)fail("fixture open");s.read(reinterpret_cast<char*>(rows.data()),std::streamsize(rows.size()*sizeof(Row)));if(!s||s.peek()!=std::ifstream::traits_type::eof())fail("fixture extent");return rows;}
int main(int argc,char**argv){
 if(argc!=10)fail("seven exact libraries and two exact input files");
 void*handles[arms]{};F funcs[arms]{};for(unsigned i=0;i<arms;i++){handles[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);if(!handles[i])fail("dlopen");funcs[i]=reinterpret_cast<F>(dlsym(handles[i],"outer"));if(!funcs[i])fail("missing scalar symbol");}
 auto small=read(argv[8],4096),extreme=read(argv[9],1024);bool first=true;unsigned checks=0;
 for(unsigned g=0;g<2;g++){auto&rows=g?extreme:small;for(unsigned i=0;i<arms;i++)for(auto&r:rows){U observed=0;if(!check_entry(reinterpret_cast<void*>(funcs[i]),r.a,r.b,r.n,&observed)||observed!=r.expected)fail("full RAX or callee-save/RSP canary mismatch");checks++;}}
 std::printf("{\"full_abi_correctness_calls\":%u,\"observations\":[",checks);
 for(unsigned g=0;g<2;g++){auto&rows=g?extreme:small;U expected=0;for(auto&r:rows)expected^=r.expected;
  for(unsigned j=0;j<arms;j++)if(time_calls(funcs[j],rows).checksum!=expected)fail("warm checksum");
  for(unsigned t=0;t<rounds;t++){unsigned order[arms]{};for(unsigned i=0;i<arms;i++)order[i]=(t+i)%arms;if(t&1)for(unsigned i=0;i<arms/2;i++){unsigned v=order[i];order[i]=order[arms-1-i];order[arms-1-i]=v;}
   for(unsigned i=0;i<arms;i++){unsigned e=order[i];auto o=time_calls(funcs[e],rows);if(o.checksum!=expected)fail("timed checksum");if(!first)std::printf(",");first=false;
    std::printf("{\"group\":\"%s\",\"engine\":\"%s\",\"round\":%u,\"position\":%u,\"calls\":%zu,\"cpu_ns\":%llu,\"wall_ns\":%llu,\"checksum\":\"%llu\"}",g?"extreme":"small",labels[e],t,i,rows.size()*repeats,(unsigned long long)o.cpu,(unsigned long long)o.wall,(unsigned long long)o.checksum);
   }
  }
 }
 std::printf("]}\n");for(auto h:handles)dlclose(h);return 0;
}
