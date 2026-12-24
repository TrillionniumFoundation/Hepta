/* Independent Linux x64 raw text diagnostic. Never load arbitrary COFF input:
 * the operator must first verify the exact seven supplied test objects. */
#define _GNU_SOURCE
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

extern void observe_win64_leaf(void *,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t*);
static void require(int pass, const char *message) {
    if (!pass) { fprintf(stderr, "refused: %s\n", message); exit(2); }
}
static uint32_t word(const unsigned char *bytes) {
    return (uint32_t)bytes[0]|(uint32_t)bytes[1]<<8|(uint32_t)bytes[2]<<16|(uint32_t)bytes[3]<<24;
}
static int private_rx(void *address, size_t length) {
    FILE *maps = fopen("/proc/self/maps","r");
    require(maps != NULL,"read private maps");
    char line[512], perms[5]; uintptr_t low, high; int found=0;
    while (fgets(line,sizeof line,maps)) {
        if (sscanf(line,"%" SCNxPTR "-%" SCNxPTR " %4s",&low,&high,perms)==3 &&
            low <= (uintptr_t)address && (uintptr_t)address+length <= high) {
            ++found;
            if (strcmp(perms,"r-xp")) { fclose(maps); return 0; }
        }
    }
    fclose(maps);
    return found==1;
}
/* Explicit allow-list of only the seven proven fixture bodies; never execute
 * unknown object text, even when invoked outside the Python proof harness. */
static int approved_fixture_text(unsigned fixture,const unsigned char *text,size_t size) {
    static const char *hex[]={
        "48b8ffffffffffffffffc3",
        "4889c8c3",
        "4889c84801d0c3",
        "4889c84829d0c3",
        "4889c8480fafc2c3",
        "4889c84801d04d89c24d29ca4989c34d0fafda4c89d8c3",
        "48b800000000000000f04989c24c0fafd14d89d34901d34c89d8c3"
    };
    static const char digits[]="0123456789abcdef";
    if(fixture>=7 || strlen(hex[fixture])!=size*2) return 0;
    for(size_t i=0;i<size;++i)
        if(hex[fixture][2*i]!=digits[text[i]>>4] || hex[fixture][2*i+1]!=digits[text[i]&15])
            return 0;
    return 1;
}
static uint64_t expected(unsigned which,uint64_t a,uint64_t b,uint64_t c,uint64_t d) {
    switch(which) {
    case 0: return UINT64_MAX;
    case 1: return a;
    case 2: return a+b;
    case 3: return a-b;
    case 4: return a*b;
    case 5: return (a+b)*(c-d);
    case 6: return UINT64_C(17293822569102704640)*a+b;
    default: exit(2);
    }
}
static uint64_t values(unsigned x) {
    static const uint64_t edge[]={0,1,2,3,UINT64_MAX,UINT64_MAX-1,UINT64_C(0x8000000000000000),
        UINT64_C(0x7fffffffffffffff),UINT64_C(0xffffffff),UINT64_C(0x100000000),
        UINT64_C(0xaaaaaaaaaaaaaaaa),UINT64_C(0x5555555555555555)};
    if(x<sizeof edge/sizeof *edge) return edge[x];
    uint64_t z=UINT64_C(0x9e3779b97f4a7c15)*x+UINT64_C(0xd1b54a32d192ed03);
    z^=z>>29; z*=UINT64_C(0xbf58476d1ce4e5b9); return z^(z>>32);
}
int main(int argc,char **argv) {
    require(argc==8,"exact seven previously validated object paths required");
    long page=sysconf(_SC_PAGESIZE);
    require(page>0,"page size");
    for(unsigned i=0;i<7;++i) {
        unsigned char file[513];
        FILE *stream=fopen(argv[i+1],"rb");
        require(stream!=NULL,"object file");
        size_t size=fread(file,1,sizeof file,stream);
        require(!ferror(stream)&&feof(stream),"bounded full object read");
        fclose(stream);
        require(size>=83&&size<=512&&file[0]==0x64&&file[1]==0x86&&file[2]==1&&file[3]==0,
                "ordinary singleton AMD64 object");
        uint32_t bytes=word(file+36),at=word(file+40);
        require(at==60&&bytes>=1&&bytes<=64&&at+bytes<=size,"text extent");
        require(approved_fixture_text(i,file+at,bytes),"exact validated fixture bytes");
        void *map=mmap(NULL,(size_t)page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
        require(map!=MAP_FAILED,"new private page");
        memcpy(map,file+at,bytes);
        require(mprotect(map,(size_t)page,PROT_READ|PROT_EXEC)==0,"close write access before any execution");
        require(private_rx(map,bytes)&&!memcmp(map,file+at,bytes),"pre-call exact private RX bytes");
        for(unsigned j=0;j<400;++j){
            uint64_t a=values(j%20),b=values(j/20),c=values(j+21),d=values(431-j),row[14]={0};
            observe_win64_leaf(map,a,b,c,d,row);
            require(row[0]==expected(i,a,b,c,d),"independent result oracle");
            for(unsigned k=1;k<=8;++k)
                require(row[k]==UINT64_C(0x9e3779b900000000)+k,"nonvolatile GPR preserved");
            require(row[9]==0,"RSP restored");
            for(unsigned k=0;k<4;++k)
                require(row[10+k]==UINT64_C(0x12345670)+k,"shadow-space canary unchanged");
            printf("ROW %u %u %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %016" PRIx64,
                   i,j,a,b,c,d);
            for(unsigned k=0;k<14;++k) printf(" %016" PRIx64,row[k]);
            putchar('\n');
        }
        require(private_rx(map,bytes)&&!memcmp(map,file+at,bytes),"post-call exact private RX bytes");
        printf("LEAF %u %u 400 pre_rx_exact post_rx_exact\n",i,bytes);
        require(munmap(map,(size_t)page)==0,"unmap own page");
    }
    puts("PASS 2800 Microsoft x64 GPR/shadow-space calls on Linux x86-64 only");
    return 0;
}
