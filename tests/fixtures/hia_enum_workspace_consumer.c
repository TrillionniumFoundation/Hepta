/* Independent Linux x86-64 scalar consumer for finite workspace-v7 fixtures.
 * It reads the linked ELF .text and compares the actual loaded bytes before
 * and after every finite campaign. No HIA checker/emitter is called here. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <elf.h>
#include <inttypes.h>
#include <link.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void require(int good, const char *why) {
    if (!good) { fprintf(stderr, "consumer refusal: %s\n", why); exit(2); }
}
static int range(size_t off, size_t len, size_t cap) { return off <= cap && len <= cap - off; }
static void hex(const unsigned char *p, size_t n) {
    static const char h[] = "0123456789abcdef";
    for (size_t i=0;i<n;i++) { putchar(h[p[i]>>4]); putchar(h[p[i]&15]); }
}
static int rx_only(uintptr_t lo, uintptr_t hi) {
    FILE *f=fopen("/proc/self/maps","r"); require(f!=NULL,"maps unavailable");
    char line[4096], mode[8]; unsigned long a,b; uintptr_t at=lo;
    while (fgets(line,sizeof(line),f)) {
        if (sscanf(line,"%lx-%lx %7s",&a,&b,mode)!=3) continue;
        if (a<=at && at<b) {
            if (mode[0]!='r'||mode[1]!='-'||mode[2]!='x') { fclose(f); return 0; }
            at=b<hi?b:hi;
            if (at==hi) { fclose(f); return 1; }
        }
    }
    fclose(f); return 0;
}
static uint64_t expected(const char *profile, unsigned x) {
    if (!strcmp(profile,"mixed")) return (x&3)==0?5000:(x&3)==1?10000+x:20257+x;
    if (!strcmp(profile,"payloadless")) return (x&1)?29:11;
    if (!strcmp(profile,"six")) return UINT64_C(1000) + x
        + ((uint64_t)((x+1)&255) << 8) + ((uint64_t)((x+3)&255) << 16)
        + ((uint64_t)((x+7)&255) << 24) + ((uint64_t)((x+15)&255) << 32);
    require(0,"unknown finite profile"); return 0;
}
int main(int argc, char **argv) {
    require(argc==3,"usage: consumer linked.so finite-profile");
    FILE *f=fopen(argv[1],"rb"); require(f!=NULL,"shared file unavailable");
    require(!fseek(f,0,SEEK_END),"seek"); long length=ftell(f);
    require(length>=(long)sizeof(Elf64_Ehdr)&&length<4*1024*1024,"bounded ELF required");
    rewind(f); unsigned char *raw=malloc((size_t)length); require(raw!=NULL,"allocation");
    require(fread(raw,1,(size_t)length,f)==(size_t)length,"complete ELF read"); fclose(f);
    Elf64_Ehdr eh; memcpy(&eh,raw,sizeof(eh));
    require(!memcmp(eh.e_ident,ELFMAG,SELFMAG)&&eh.e_ident[EI_CLASS]==ELFCLASS64
        &&eh.e_ident[EI_DATA]==ELFDATA2LSB&&eh.e_type==ET_DYN&&eh.e_machine==EM_X86_64,
        "ELF64 x86-64 shared object required");
    require(eh.e_shentsize==sizeof(Elf64_Shdr)&&eh.e_shnum>0&&eh.e_shstrndx<eh.e_shnum
        &&range(eh.e_shoff,(size_t)eh.e_shnum*sizeof(Elf64_Shdr),(size_t)length),"section table");
    Elf64_Shdr strings; memcpy(&strings,raw+eh.e_shoff+eh.e_shstrndx*sizeof(strings),sizeof(strings));
    require(range(strings.sh_offset,strings.sh_size,(size_t)length),"section names range");
    Elf64_Shdr text={0}; unsigned found=0;
    for (unsigned i=0;i<eh.e_shnum;i++) {
        Elf64_Shdr sh; memcpy(&sh,raw+eh.e_shoff+i*sizeof(sh),sizeof(sh));
        require(sh.sh_name<strings.sh_size,"section name offset");
        const char *name=(const char *)(raw+strings.sh_offset+sh.sh_name);
        require(memchr(name,0,strings.sh_size-sh.sh_name)!=NULL,"section name terminator");
        if (!strcmp(name,".text")) { text=sh; found++; }
    }
    require(found==1&&text.sh_type==SHT_PROGBITS&&(text.sh_flags&SHF_EXECINSTR)
        &&!(text.sh_flags&SHF_WRITE)&&text.sh_size>0&&text.sh_size<1024*1024
        &&range(text.sh_offset,text.sh_size,(size_t)length),"one bounded nonwritable text");
    void *handle=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL); require(handle!=NULL,"dlopen");
    struct link_map *map=NULL; require(!dlinfo(handle,RTLD_DI_LINKMAP,&map)&&map!=NULL,"link map");
    const unsigned char *live=(const unsigned char *)(map->l_addr+text.sh_addr);
    require(rx_only((uintptr_t)live,(uintptr_t)live+text.sh_size),"complete loaded RX before");
    require(!memcmp(live,raw+text.sh_offset,text.sh_size),"complete loaded bytes before");
    void *symbol=dlsym(handle,"main"); require(symbol!=NULL,"main export");
    require((uintptr_t)symbol>=(uintptr_t)live&&(uintptr_t)symbol<(uintptr_t)live+text.sh_size,
        "export belongs to actual text");
    uint64_t (*call)(uint64_t)=NULL; memcpy(&call,&symbol,sizeof(call));
    const uint64_t high[]={0,UINT64_C(0x00000000ffffff00),UINT64_C(0xffffffffffffff00),
                           UINT64_C(0x8080808080808000)};
    printf("{\"schema\":\"hepta.hia.enum-workspace-independent-scalar-consumer.v1\","
           "\"profile\":\"%s\",\"text_bytes\":%" PRIu64 ",\"export_offset\":%" PRIuPTR
           ",\"loaded_rx_before\":true,\"loaded_text_before_hex\":\"",
           argv[2],(uint64_t)text.sh_size,(uintptr_t)symbol-(uintptr_t)live);
    hex(live,text.sh_size); printf("\",\"observations\":[");
    unsigned count=0;
    for (unsigned h=0;h<4;h++) for (unsigned x=0;x<256;x++) {
        uint64_t input=high[h]|x, wanted=expected(argv[2],x), actual=call(input);
        if (count++) putchar(',');
        printf("{\"argument_u64\":\"%" PRIu64 "\",\"low_u8\":%u,"
               "\"full_rax_u64\":\"%" PRIu64 "\",\"expected_u64\":\"%" PRIu64 "\"}",
               input,x,actual,wanted);
        require(actual==wanted,"full return register differs from finite oracle");
    }
    require(rx_only((uintptr_t)live,(uintptr_t)live+text.sh_size),"complete loaded RX after");
    require(!memcmp(live,raw+text.sh_offset,text.sh_size),"complete loaded bytes after");
    printf("],\"calls\":%u,\"loaded_rx_after\":true,\"loaded_text_after_hex\":\"",count);
    hex(live,text.sh_size);
    printf("\",\"passed\":true,\"all_input_soundness_proved\":false}\n");
    require(!dlclose(handle),"dlclose"); free(raw); return 0;
}
