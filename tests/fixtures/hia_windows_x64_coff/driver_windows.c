/* Actual Windows x64 PE loader + Microsoft integer call ABI diagnostic.
 * Only the seven public fixed text bodies are admitted, all linked unchanged. */
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern void observe_win64_leaf(FARPROC,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t*);
static const char *names[]={"constant_return_long","identity","win_add","sub_leaf",
    "mul_leaf","quad_leaf_long","literal_chain"};
static const char *hex[]={
    "48b8ffffffffffffffffc3","4889c8c3","4889c84801d0c3","4889c84829d0c3",
    "4889c8480fafc2c3","4889c84801d04d89c24d29ca4989c34d0fafda4c89d8c3",
    "48b800000000000000f04989c24c0fafd14d89d34901d34c89d8c3"};
static const char digits[]="0123456789abcdef";

static void require(int pass,const char *why) {
    if(!pass){fprintf(stderr,"refused: %s\n",why);exit(2);}
}
static uint32_t word(const unsigned char *b) {
    return (uint32_t)b[0] | (uint32_t)b[1]<<8 | (uint32_t)b[2]<<16 | (uint32_t)b[3]<<24;
}
static int approved(unsigned idx,const unsigned char *data,size_t n) {
    if(idx>=7 || strlen(hex[idx])!=n*2) return 0;
    for(size_t i=0;i<n;++i)
        if(hex[idx][2*i]!=digits[data[i]>>4] || hex[idx][2*i+1]!=digits[data[i]&15]) return 0;
    return 1;
}
static uint64_t result_of(unsigned idx,uint64_t a,uint64_t b,uint64_t c,uint64_t d) {
    switch(idx){
    case 0:return UINT64_MAX; case 1:return a; case 2:return a+b; case 3:return a-b;
    case 4:return a*b; case 5:return (a+b)*(c-d);
    case 6:return UINT64_C(17293822569102704640)*a+b; default:exit(2);
    }
}
static uint64_t value(unsigned i) {
    static const uint64_t edge[]={0,1,2,3,UINT64_MAX,UINT64_MAX-1,UINT64_C(0x8000000000000000),
        UINT64_C(0x7fffffffffffffff),UINT64_C(0xffffffff),UINT64_C(0x100000000),
        UINT64_C(0xaaaaaaaaaaaaaaaa),UINT64_C(0x5555555555555555)};
    if(i<sizeof edge/sizeof *edge) return edge[i];
    uint64_t z=UINT64_C(0x9e3779b97f4a7c15)*i+UINT64_C(0xd1b54a32d192ed03);
    z^=z>>29;z*=UINT64_C(0xbf58476d1ce4e5b9);return z^(z>>32);
}
static void map_check(unsigned idx,const char *phase,HMODULE image,uintptr_t address,
                      const unsigned char *expected,size_t size) {
    MEMORY_BASIC_INFORMATION info;
    uintptr_t base=(uintptr_t)image,region;
    require(address>=base && address<=UINTPTR_MAX-size,"nonwrapping loaded address");
    require(VirtualQuery((LPCVOID)address,&info,sizeof info)==sizeof info,"VirtualQuery full row");
    region=(uintptr_t)info.BaseAddress;
    require(info.AllocationBase==(PVOID)image && info.State==MEM_COMMIT && info.Type==MEM_IMAGE
            && info.Protect==PAGE_EXECUTE_READ && region<=address
            && address-region<=info.RegionSize && size<=info.RegionSize-(address-region),
            "function must be within ordinary nonwritable executable image mapping");
    require(!memcmp((const void*)address,expected,size),"loaded code equals original COFF text");
    printf("MAP %u %s %" PRIxPTR " %zu MEM_IMAGE PAGE_EXECUTE_READ exact\n",
           idx,phase,address-base,size);
}
int main(int argc,char **argv) {
    USHORT process=0,native=0;
    require(sizeof(void*)==8 && IsWow64Process2(GetCurrentProcess(),&process,&native)
            && process==IMAGE_FILE_MACHINE_UNKNOWN && native==IMAGE_FILE_MACHINE_AMD64,
            "actual native Windows AMD64 process required; no WOW or ARM emulation");
    HMODULE image=GetModuleHandleW(NULL);
    require(image!=NULL && argc==8,"exact seven prior validated COFF paths required");
    puts("HOST native_windows_amd64");
    for(unsigned i=0;i<7;++i) {
        FILE *in=NULL;
        unsigned char object[513];
        require(fopen_s(&in,argv[i+1],"rb")==0 && in!=NULL,"read pinned COFF object");
        size_t size=fread(object,1,sizeof object,in);
        require(!ferror(in) && feof(in),"bounded complete COFF read");
        fclose(in);
        require(size>=83 && size<=512 && object[0]==0x64 && object[1]==0x86
                && object[2]==1 && object[3]==0,"ordinary singleton AMD64 object");
        uint32_t count=word(object+36),offset=word(object+40);
        require(offset==60 && count>=1 && count<=64 && offset+count<=size
                && approved(i,object+offset,count),"exact known approved fixture text");
        FARPROC fn=GetProcAddress(image,names[i]);
        require(fn!=NULL,"actual executable export lookup");
        uintptr_t loaded=(uintptr_t)fn;
        map_check(i,"before",image,loaded,object+offset,count);
        for(unsigned j=0;j<400;++j) {
            uint64_t a=value(j%20),b=value(j/20),c=value(j+21),d=value(431-j),row[14]={0};
            observe_win64_leaf(fn,a,b,c,d,row);
            require(row[0]==result_of(i,a,b,c,d),"independent arithmetic result");
            for(unsigned k=1;k<=8;++k)
                require(row[k]==UINT64_C(0x9e3779b900000000)+k,"nonvolatile GPR");
            require(row[9]==0,"RSP after RET");
            for(unsigned k=0;k<4;++k)
                require(row[10+k]==UINT64_C(0x12345670)+k,"stronger leaf unchanged home-space canary");
            printf("ROW %u %u %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %016" PRIx64,i,j,a,b,c,d);
            for(unsigned k=0;k<14;++k) printf(" %016" PRIx64,row[k]);
            putchar('\n');
        }
        map_check(i,"after",image,loaded,object+offset,count);
        printf("LEAF %u %u 400\n",i,count);
    }
    puts("PASS 2800 native Windows AMD64 linked-and-loaded integer leaf calls");
    return 0;
}
