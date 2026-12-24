/* Independent conformance observer, never compiles HIA divide body. */
#define _GNU_SOURCE
#define _CRT_SECURE_NO_WARNINGS
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#else
#if !defined(__linux__) || !defined(__x86_64__)
#error "actual Linux AMD64 cross-ABI diagnostic only"
#endif
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#endif
#include "case_data.h"
extern void observe_win64_divide(void *,uint64_t,uint64_t*);
struct quotient_case {uint64_t input,expected;};
static void require(int pass,const char *why){if(!pass){fprintf(stderr,"refused %s\n",why);exit(37);}}
static uint32_t word(const unsigned char *b){return (uint32_t)b[0]|(uint32_t)b[1]<<8|(uint32_t)b[2]<<16|(uint32_t)b[3]<<24;}
#ifdef _WIN32
static const char *host="native_windows_amd64";
static void mapping(const char *phase,void *address,HMODULE image){
    uintptr_t a=(uintptr_t)address,base=(uintptr_t)image;MEMORY_BASIC_INFORMATION info;
    require(a>=base && a<=UINTPTR_MAX-sizeof expected_text,"nonwrapping actual image address");
    require(VirtualQuery(address,&info,sizeof info)==sizeof info && info.AllocationBase==(void*)image && info.State==MEM_COMMIT && info.Type==MEM_IMAGE && info.Protect==PAGE_EXECUTE_READ,"actual nonwritable RX image mapping");
    uintptr_t start=(uintptr_t)info.BaseAddress;
    require(start<=a && a-start<=info.RegionSize && sizeof expected_text<=info.RegionSize-(a-start),"complete loaded symbol range");
    require(!memcmp(address,expected_text,sizeof expected_text),"actual exact loaded HIA bytes");
    printf("MAP %s %zu ",phase,sizeof expected_text);
    for(size_t i=0;i<sizeof expected_text;i++)printf("%02x",((unsigned char*)address)[i]);
    printf(" RVA %" PRIxPTR " MEM_IMAGE PAGE_EXECUTE_READ\n",a-base);
}
#else
static const char *host="linux_cross_abi";
static void mapping(const char *phase,void *address,void *unused){
    (void)unused;uintptr_t a=(uintptr_t)address;FILE *f=fopen("/proc/self/maps","r");require(f!=NULL,"read maps");
    char line[4096],perms[5];uintptr_t start,end;int found=0;
    while(fgets(line,sizeof line,f))if(sscanf(line,"%" SCNxPTR "-%" SCNxPTR " %4s",&start,&end,perms)==3&&start<=a&&a<end){require(sizeof expected_text<=end-a&&!strcmp(perms,"r-xp"),"nonwritable private RX map");found++;}
    require(!ferror(f)&&!fclose(f)&&found==1,"unique complete actual mapping");require(!memcmp(address,expected_text,sizeof expected_text),"exact actual private loaded code");
    printf("MAP %s %zu ",phase,sizeof expected_text);for(size_t i=0;i<sizeof expected_text;i++)printf("%02x",((unsigned char*)address)[i]);puts(" PRIVATE_RX");
}
#endif
int main(int argc,char **argv){
    require(argc==3&&sizeof(void*)==8&&sizeof(struct quotient_case)==16,"exact original object/corpus paths and native 64-bit layout");
    FILE *f=fopen(argv[1],"rb");require(f!=NULL,"original object");unsigned char object[513];size_t size=fread(object,1,sizeof object,f);
    require(!ferror(f)&&feof(f)&&!fclose(f)&&size>=83&&size<=512&&object[0]==0x64&&object[1]==0x86&&object[2]==1&&object[3]==0,"bounded ordinary singleton AMD64 COFF");
    uint32_t count=word(object+36),off=word(object+40);require(off==60&&count==sizeof expected_text&&off+count<=size&&!memcmp(object+off,expected_text,count),"exact compile-time approved independently verified object body");
    FILE *corpus=fopen(argv[2],"rb");require(corpus!=NULL,"independent exact binary corpus");
    void *address;
#ifdef _WIN32
    USHORT proc=0,native=0;require(IsWow64Process2(GetCurrentProcess(),&proc,&native)&&proc==IMAGE_FILE_MACHINE_UNKNOWN&&native==IMAGE_FILE_MACHINE_AMD64,"actual Windows AMD64 native not WOW/emulation");
    HMODULE image=GetModuleHandleW(NULL);require(image!=NULL,"actual loaded executable image");address=(void*)(uintptr_t)GetProcAddress(image,"divide");require(address!=NULL,"sole actual linked divide export");
#else
    struct rlimit cpu={10,10},core={0,0};require(!setrlimit(RLIMIT_CPU,&cpu)&&!setrlimit(RLIMIT_CORE,&core),"bounded isolated process resources");
    long page=sysconf(_SC_PAGESIZE);require(page>0&&(size_t)page>=count,"page size");void *image=mmap(NULL,(size_t)page*3,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);require(image!=MAP_FAILED,"private guarded mapping");
    address=(unsigned char*)image+page;require(!mprotect(address,(size_t)page,PROT_READ|PROT_WRITE),"only private staging write");memcpy(address,object+off,count);require(!mprotect(address,(size_t)page,PROT_READ|PROT_EXEC),"no writable access before native call");
#endif
    printf("HOST %s\n",host);mapping("before",address,image);
    for(size_t i=0;i<CASE_COUNT;i++){
        struct quotient_case c;require(fread(&c,sizeof c,1,corpus)==1,"complete independent corpus row");uint64_t row[37]={0};observe_win64_divide(address,c.input,row);
        require(row[0]==c.expected,"independent original quotient");for(unsigned k=1;k<=8;k++)require(row[k]==UINT64_C(0x9e3779b900000000)+k,"all 8 Win64 nonvolatile GPRs unchanged");
        require(row[9]==0,"exact actual RSP restored after RET");for(unsigned k=0;k<4;k++)require(row[10+k]==UINT64_C(0x12345670)+k,"caller home-space unchanged under stronger leaf contract");
        for(unsigned k=0;k<10;k++){require(row[14+2*k]==UINT64_C(0x1122334400000000)+k+6&&row[15+2*k]==UINT64_C(0x5566778800000000)+k+6,"all Win64 XMM6..15 low128 canaries unchanged");}
        require((row[34]&UINT64_C(0x400))==0,"direction flag remains clear");require((uint32_t)row[35]==(uint32_t)(row[35]>>32),"actual MXCSR unchanged");require((uint16_t)row[36]==(uint16_t)(row[36]>>16),"actual x87 control unchanged");
        printf("ROW %zu %016" PRIx64 " %016" PRIx64 " GPR_RSP_HOME_XMM6_15_DF_MXCSR_X87\n",i,c.input,row[0]);
    }
    require(fgetc(corpus)==EOF&&!ferror(corpus)&&!fclose(corpus),"exact independent corpus EOF");mapping("after",address,image);
#ifndef _WIN32
    require(!munmap(image,(size_t)page*3),"own private guard mapping removed");
#endif
    printf("PASS %d %" PRIu64 " %zu %s\n",VERSION,DIVISOR,(size_t)CASE_COUNT,host);require(!fflush(stdout)&&!ferror(stdout)&&!ferror(stderr),"complete raw output");return 0;
}
