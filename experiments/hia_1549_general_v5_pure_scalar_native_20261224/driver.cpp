// Independent native scalar comparison harness; target functions all dynamic SysV C ABI.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <dlfcn.h>
#include <fstream>
#include <string>
#include <vector>
#include <limits>
using U=std::uint64_t;
struct Row{U a[8];U expected;};
static_assert(sizeof(Row)==9*sizeof(U));
static constexpr const char* Names[]={"sum_8","edge_swap"};
static constexpr const char* Engines[]={"hia","cpp","rust","direct_default","v5_caller","v5_wide"};
static constexpr unsigned N=4096, Repeats=33, Rounds=11;
[[noreturn]] void fail(const char* msg){std::fprintf(stderr,"%s\n",msg);std::exit(2);}
U ns(clockid_t id){timespec ts{};if(clock_gettime(id,&ts)!=0)fail("clock_gettime");return U(ts.tv_sec)*1000000000ULL+U(ts.tv_nsec);}
using F2=U(*)(U,U);using F3=U(*)(U,U,U);using F8=U(*)(U,U,U,U,U,U,U,U);
static U call(F2 f,const Row&r){return f(r.a[0],r.a[1]);}
static U call(F3 f,const Row&r){return f(r.a[0],r.a[1],r.a[2]);}
static U call(F8 f,const Row&r){return f(r.a[0],r.a[1],r.a[2],r.a[3],r.a[4],r.a[5],r.a[6],r.a[7]);}
template<class F> __attribute__((noinline)) void correct(F f,const std::vector<Row>& rows){for(const auto&r:rows)if(call(f,r)!=r.expected)fail("exact independent oracle mismatch");}
struct Obs{U cpu,wall,checksum;};
template<class F> __attribute__((noinline)) Obs time_calls(F f,const std::vector<Row>& rows){
 U acc=0;const U start=ns(CLOCK_MONOTONIC_RAW),cpu0=ns(CLOCK_PROCESS_CPUTIME_ID);
 for(unsigned j=0;j<Repeats;j++)for(const auto&r:rows)acc^=call(f,r);
 U cpu=ns(CLOCK_PROCESS_CPUTIME_ID)-cpu0,wall=ns(CLOCK_MONOTONIC_RAW)-start;return{cpu,wall,acc};
}
static unsigned arity(unsigned k){return k==0?8:3;}
static void check(unsigned argc,void* symbol,const std::vector<Row>&rows){if(argc==8)correct(reinterpret_cast<F8>(symbol),rows);else if(argc==3)correct(reinterpret_cast<F3>(symbol),rows);else correct(reinterpret_cast<F2>(symbol),rows);}
static Obs time_arm(unsigned argc,void* symbol,const std::vector<Row>&rows){if(argc==8)return time_calls(reinterpret_cast<F8>(symbol),rows);if(argc==3)return time_calls(reinterpret_cast<F3>(symbol),rows);return time_calls(reinterpret_cast<F2>(symbol),rows);}
int main(int argc,char** argv){
 if(argc!=8)fail("expected six exact shared libraries and fixture directory");
 void* handles[6]{};for(unsigned e=0;e<6;e++){handles[e]=dlopen(argv[e+1],RTLD_NOW|RTLD_LOCAL);if(!handles[e])fail("dlopen exact object failed");}
 void* entries[2][6]{};for(unsigned k=0;k<2;k++)for(unsigned e=0;e<6;e++){entries[k][e]=dlsym(handles[e],Names[k]);if(!entries[k][e])fail("missing selected exact symbol");}
 std::vector<Row> inputs[2];U expects[2]{};
 for(unsigned k=0;k<2;k++){
  std::string file=std::string(argv[7])+"/"+Names[k]+".bin";std::ifstream s(file,std::ios::binary);if(!s)fail("fixture open");inputs[k].resize(N);s.read(reinterpret_cast<char*>(inputs[k].data()),std::streamsize(N*sizeof(Row)));if(!s||s.peek()!=std::ifstream::traits_type::eof())fail("fixture data shape");
  for(const Row&r:inputs[k])expects[k]^=r.expected;
  for(unsigned e=0;e<6;e++)check(arity(k),entries[k][e],inputs[k]);
 }
 // Every call observed through an identical native function-pointer caller, with
 // input corpus preloaded and same checksum accumulation. Warm each arm first.
 for(unsigned k=0;k<2;k++)for(unsigned e=0;e<6;e++){auto o=time_arm(arity(k),entries[k][e],inputs[k]);if(o.checksum!=expects[k])fail("warm checksum mismatch");}
 std::printf("{\"correctness_calls\":%u,\"rows_per_fixture\":%u,\"rounds\":%u,\"calls_per_round\":%u,\"observations\":[",2*6*N,N,Rounds,N*Repeats);
 bool first=true;
 for(unsigned k=0;k<2;k++)for(unsigned round=0;round<Rounds;round++){
  // Paired rotated order, reversed on odd rounds, no privileged arm order.
  unsigned order[6]{};for(unsigned i=0;i<6;i++)order[i]=(round+i)%6;if(round&1)for(unsigned i=0;i<3;i++){unsigned t=order[i];order[i]=order[5-i];order[5-i]=t;}
  for(unsigned i=0;i<6;i++){
   unsigned e=order[i];const Obs o=time_arm(arity(k),entries[k][e],inputs[k]);if(o.checksum!=expects[k])fail("timed checksum mismatch");
   if(!first)std::printf(",");first=false;
   std::printf("{\"fixture\":\"%s\",\"engine\":\"%s\",\"round\":%u,\"position\":%u,\"cpu_ns\":%llu,\"wall_ns\":%llu,\"checksum\":\"%llu\"}",Names[k],Engines[e],round,i,(unsigned long long)o.cpu,(unsigned long long)o.wall,(unsigned long long)o.checksum);
  }
 }
 std::printf("]}\n");for(unsigned e=0;e<6;e++)dlclose(handles[e]);return 0;
}
