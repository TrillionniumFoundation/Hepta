// Independent native SysV timing caller, never HIA codegen.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <dlfcn.h>
#include <fcntl.h>
#include <fstream>
#include <string>
#include <vector>
#include <unistd.h>
using U=std::uint64_t;
struct Row{U a[8];U expected;};
static_assert(sizeof(Row)==9*sizeof(U));
static constexpr const char* Names[]={"sum_2","sum_8","affine17","branch_mix","edge_swap"};
static constexpr const char* Arms[]={"stock","parity"};
static constexpr unsigned N=4096, Repeats=9, Rounds=5;
[[noreturn]] void fail(const char* msg){std::fprintf(stderr,"%s\n",msg);std::exit(2);}
U ns(clockid_t id){timespec t{};if(clock_gettime(id,&t)!=0)fail("clock_gettime");return U(t.tv_sec)*1000000000ULL+U(t.tv_nsec);}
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
static unsigned arity(unsigned k){return k==1?8:(k==4?3:2);}
static void check(unsigned argc,void* symbol,const std::vector<Row>&rows){if(argc==8)correct(reinterpret_cast<F8>(symbol),rows);else if(argc==3)correct(reinterpret_cast<F3>(symbol),rows);else correct(reinterpret_cast<F2>(symbol),rows);}
static Obs time_arm(unsigned argc,void* symbol,const std::vector<Row>&rows){if(argc==8)return time_calls(reinterpret_cast<F8>(symbol),rows);if(argc==3)return time_calls(reinterpret_cast<F3>(symbol),rows);return time_calls(reinterpret_cast<F2>(symbol),rows);}
struct Meta{U text_va,text_size,entry[5];};
static_assert(sizeof(Meta)==7*sizeof(U));
static bool same_text(int fd, const Meta&m,const std::vector<char>&text,void*const entries[5]){
 int seals=fcntl(fd,F_GET_SEALS);if(seals<0||(seals&15)!=15||text.size()!=m.text_size)return false;
 const U base=reinterpret_cast<U>(entries[0])-m.entry[0];
 for(unsigned k=0;k<5;k++)if(reinterpret_cast<U>(entries[k])!=base+m.entry[k])return false;
 return std::memcmp(reinterpret_cast<const void*>(base+m.text_va),text.data(),text.size())==0;
}
int main(int argc,char** argv){
 if(argc!=4)fail("expected two inherited sealed fds and fixture directory");
 int fd[2]={std::atoi(argv[1]),std::atoi(argv[2])};void* handles[2]{};void* entries[2][5]{};
 Meta meta[2]{};std::vector<char>text[2];
 for(unsigned e=0;e<2;e++){
  int seals=fcntl(fd[e],F_GET_SEALS);if(fd[e]<3||seals<0||(seals&15)!=15)fail("actual inherited complete seal missing");
  std::string name="/proc/self/fd/"+std::to_string(fd[e]);handles[e]=dlopen(name.c_str(),RTLD_NOW|RTLD_LOCAL);
  if(!handles[e])fail("dlopen exact sealed object failed");
  for(unsigned k=0;k<5;k++){entries[e][k]=dlsym(handles[e],Names[k]);if(!entries[e][k])fail("missing exact symbol");}
  std::string base=std::string(argv[3])+"/"+Arms[e];std::ifstream m(base+".meta",std::ios::binary);
  m.read(reinterpret_cast<char*>(&meta[e]),sizeof(Meta));if(!m||m.peek()!=std::ifstream::traits_type::eof()||!meta[e].text_size||meta[e].text_size>(1U<<20))fail("text meta");
  std::ifstream t(base+".text",std::ios::binary);text[e].resize(meta[e].text_size);t.read(text[e].data(),text[e].size());
  if(!t||t.peek()!=std::ifstream::traits_type::eof()||!same_text(fd[e],meta[e],text[e],entries[e]))fail("actual exact mapped text before");
 }
 std::vector<Row> inputs[5];U expects[5]{};
 for(unsigned k=0;k<5;k++){
  std::string file=std::string(argv[3])+"/"+Names[k]+".bin";std::ifstream s(file,std::ios::binary);if(!s)fail("fixture open");inputs[k].resize(N);s.read(reinterpret_cast<char*>(inputs[k].data()),std::streamsize(N*sizeof(Row)));if(!s||s.peek()!=std::ifstream::traits_type::eof())fail("fixture data shape");
  for(const Row&r:inputs[k])expects[k]^=r.expected;
  for(unsigned e=0;e<2;e++)check(arity(k),entries[e][k],inputs[k]);
 }
 // Candidate-only extreme n observations; never attempt the unbounded stock
 // loop for these values, and do not count them in paired timing.
 constexpr U Values[]={0,1,2,0xffffffffULL,1ULL<<63,~U(1),~U(0)};
 constexpr U Counts[]={1ULL<<63,(1ULL<<63)+1,~U(1),~U(0)};
 unsigned extra=0;
 auto parity=reinterpret_cast<F3>(entries[1][4]);
 for(U a:Values)for(U b:Values)for(U n:Counts){
  U expected=(n&1)?(1000*b+a):(1000*a+b);
  if(parity(a,b,n)!=expected)fail("candidate extreme-u64 mismatch");extra++;
 }
 const U timing_start=ns(CLOCK_MONOTONIC_RAW),deadline=timing_start+10000000000ULL;
 for(unsigned k=0;k<5;k++)for(unsigned e=0;e<2;e++){auto o=time_arm(arity(k),entries[e][k],inputs[k]);if(o.checksum!=expects[k]||ns(CLOCK_MONOTONIC_RAW)>deadline)fail("warm checksum or time");}
 std::printf("{\"correctness_calls\":%u,\"candidate_extra_calls\":%u,\"rows_per_fixture\":%u,\"rounds\":%u,\"calls_per_round\":%u,\"observations\":[",5*2*N,extra,N,Rounds,N*Repeats);
 bool first=true;
 for(unsigned k=0;k<5;k++)for(unsigned round=0;round<Rounds;round++){
  unsigned order[2]={round%2,(round+1)%2};
  for(unsigned i=0;i<2;i++){
   unsigned e=order[i];const Obs o=time_arm(arity(k),entries[e][k],inputs[k]);if(o.checksum!=expects[k]||ns(CLOCK_MONOTONIC_RAW)>deadline)fail("timed checksum mismatch or deadline");
   if(!first)std::printf(",");first=false;
   std::printf("{\"fixture\":\"%s\",\"engine\":\"%s\",\"round\":%u,\"position\":%u,\"cpu_ns\":%llu,\"wall_ns\":%llu,\"checksum\":\"%llu\"}",Names[k],Arms[e],round,i,(unsigned long long)o.cpu,(unsigned long long)o.wall,(unsigned long long)o.checksum);
  }
 }
 const U elapsed=ns(CLOCK_MONOTONIC_RAW)-timing_start;
 for(unsigned e=0;e<2;e++)if(!same_text(fd[e],meta[e],text[e],entries[e]))fail("actual exact mapped text after");
 std::printf("],\"timed_elapsed_ns\":%llu,\"whole_live_text_equal_before_after\":true}\n",(unsigned long long)elapsed);
 for(unsigned e=0;e<2;e++)dlclose(handles[e]);return 0;
}
