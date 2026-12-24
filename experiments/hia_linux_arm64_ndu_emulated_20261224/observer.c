/* Independent Linux AArch64 glibc observer under user-mode emulator. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <elf.h>
#include <gnu/libc-version.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <unistd.h>

struct context {
    uintptr_t fn; uint64_t args[8], result,sp0,sp1,x18_before,x18_after,gpr[11],fpr[8];
};
_Static_assert(offsetof(struct context,result)==72 && offsetof(struct context,gpr)==112 &&
               offsetof(struct context,fpr)==200 && sizeof(struct context)==264,"exact assembly context");
struct context *observer_context;
extern void observe_ndu(struct context *);
static void need(int ok,const char *what){if(!ok){fprintf(stderr,"observer refusal: %s\n",what);exit(1);}}
static void read_all(FILE *f,void *p,size_t n){need(fread(p,1,n,f)==n,"exact bounded case file read");}
static const char *names[2]={"final_response_owner_128k","final_response_owner_1m"};
static size_t page;
struct own {unsigned char *map,*data,*payload;size_t total, middle,n;};
static struct own allocated(const unsigned char *data,size_t n,int readonly){
    struct own a={0};a.n=n;
    need(n<=1048577,"safe actual allocated length");
    a.middle=(n+64+page-1)/page*page;a.total=a.middle+2*page;
    a.map=mmap(NULL,a.total,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    need(a.map!=MAP_FAILED,"private guard pages");
    a.data=a.map+page;a.payload=a.data+32;
    need(mprotect(a.data,a.middle,PROT_READ|PROT_WRITE)==0,"private payload page writable");
    memset(a.data,0x6d,a.middle);if(data)memcpy(a.payload,data,n);else memset(a.payload,0xa5,n);
    if(readonly)need(mprotect(a.data,a.middle,PROT_READ)==0,"actual source readonly");
    return a;
}
static void canary(struct own a){
    for(size_t i=0;i<32;i++)need(a.data[i]==0x6d,"prefix guard");
    for(size_t i=32+a.n;i<a.middle;i++)need(a.data[i]==0x6d,"suffix guard");
}
static void dispose(struct own a){need(munmap(a.map,a.total)==0,"own mapping cleanup");}
static void maps_check(uintptr_t p,size_t n,const char *want,ino_t inode){
    FILE *f=fopen("/proc/self/maps","r");need(f!=NULL,"actual maps");
    char line[1024],perm[8];unsigned long long lo,hi,offset,ino;int found=0;
    while(fgets(line,sizeof(line),f)){
        if(sscanf(line,"%llx-%llx %7s %llx %*s %llu",&lo,&hi,perm,&offset,&ino)!=5)continue;
        if(lo<=p&&p<hi){need(n<=hi-p && !strcmp(perm,want) && (!inode||inode==ino),"complete exact mapping permissions/inode");found++;}
    }
    fclose(f);need(found==1,"unique mapping");
}
static void owned_maps(struct own a,int readonly){
    maps_check((uintptr_t)a.map,page,"---p",0);
    maps_check((uintptr_t)a.data,a.middle,readonly?"r--p":"rw-p",0);
    maps_check((uintptr_t)a.data+a.middle,page,"---p",0);
}
static unsigned char *file_data(const char *path,size_t *length,ino_t *inode){
    int f=open(path,O_RDONLY|O_CLOEXEC);need(f>=0,"open exact file");
    struct stat s;need(fstat(f,&s)==0&&S_ISREG(s.st_mode)&&s.st_size>0&&s.st_size< (16<<20),"bounded regular file");
    *length=(size_t)s.st_size;*inode=s.st_ino;
    unsigned char *r=malloc(*length);need(r!=NULL,"link bytes");
    for(size_t i=0;i<*length;){ssize_t n=read(f,r+i,*length-i);need(n>0,"file read");i+=(size_t)n;}
    close(f);return r;
}
static Elf64_Shdr *section(unsigned char *raw,size_t length,Elf64_Ehdr *eh,const char *name){
    need(eh->e_shentsize==sizeof(Elf64_Shdr)&&eh->e_shoff<=length&&
      eh->e_shnum<256&&eh->e_shnum*sizeof(Elf64_Shdr)<=length-eh->e_shoff&&eh->e_shstrndx<eh->e_shnum,"exact ELF tables");
    Elf64_Shdr *s=(void *)(raw+eh->e_shoff),*str=s+eh->e_shstrndx;
    need(str->sh_offset<=length&&str->sh_size<=length-str->sh_offset,"section strings");
    char *strs=(char *)raw+str->sh_offset;
    for(size_t i=0;i<eh->e_shnum;i++){
        need(s[i].sh_name<str->sh_size&&memchr(strs+s[i].sh_name,0,str->sh_size-s[i].sh_name),"section name");
        if(!strcmp(strs+s[i].sh_name,name)){
            need(s[i].sh_offset<=length&&s[i].sh_size<=length-s[i].sh_offset,"section bytes");return s+i;
        }
    }
    need(0,"missing section");return NULL;
}
static uint64_t symbol_address(unsigned char *raw,size_t length,Elf64_Ehdr *eh,const char *name){
    Elf64_Shdr *s=section(raw,length,eh,".dynsym"),*str=section(raw,length,eh,".dynstr");
    need(s->sh_entsize==sizeof(Elf64_Sym)&&s->sh_size%s->sh_entsize==0,"dynamic symbol shape");
    Elf64_Sym *rows=(void *)(raw+s->sh_offset);char *names=(void *)(raw+str->sh_offset);
    for(size_t i=0;i<s->sh_size/s->sh_entsize;i++){
        need(rows[i].st_name<str->sh_size&&memchr(names+rows[i].st_name,0,str->sh_size-rows[i].st_name),"dynamic symbol string");
        if(!strcmp(names+rows[i].st_name,name)){need(rows[i].st_shndx!=0&&rows[i].st_size>0,"real defined entry");return rows[i].st_value;}
    }
    need(0,"missing exact public symbol");return 0;
}
static void check_loaded(unsigned char *raw,Elf64_Shdr *text,uintptr_t base,ino_t ino){
    maps_check(base+text->sh_addr,text->sh_size,"r-xp",ino);
    need(!memcmp(raw+text->sh_offset,(void *)(base+text->sh_addr),text->sh_size),"actual full loaded text exact");
}
static void abi_check(struct context *c){
    need(c->sp0==c->sp1&&c->sp0%16==0,"actual SP");
    for(size_t i=0;i<11;i++)need(c->gpr[i]==(UINT64_C(0x13579bdf24680000)|(19+i)),"actual callee GPR");
    for(size_t i=0;i<8;i++)need(c->fpr[i]==(UINT64_C(0x13579bdf24680000)|(8+i)),"actual callee D low64");
}
int main(int argc,char **argv){
    need(argc==5,"observer <dso> <cases> <actual-output> <exact-glibc-file>");
    struct rlimit limit={0,0};need(!setrlimit(RLIMIT_CORE,&limit),"no core output");alarm(420);
    page=(size_t)sysconf(_SC_PAGESIZE);need(page>=4096&&page<=65536,"actual page size");
    size_t linked_n;ino_t ino;unsigned char *linked=file_data(argv[1],&linked_n,&ino);
    Elf64_Ehdr *eh=(void *)linked;
    need(linked_n>=sizeof(*eh)&&!memcmp(eh->e_ident,ELFMAG,SELFMAG)&&eh->e_ident[EI_CLASS]==ELFCLASS64&&
         eh->e_ident[EI_DATA]==ELFDATA2LSB&&eh->e_machine==EM_AARCH64&&eh->e_type==ET_DYN,"actual Linux A64 DSO");
    Elf64_Shdr *text=section(linked,linked_n,eh,".text");
    void *handle=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);need(handle!=NULL,"actual glibc dlopen");
    void *fn[2];uintptr_t base=0;
    for(int i=0;i<2;i++){
        fn[i]=dlsym(handle,names[i]);need(fn[i]!=NULL,"actual glibc dlsym");
        Dl_info info;need(dladdr(fn[i],&info)!=0&&info.dli_fbase,"actual load base");
        if(!i)base=(uintptr_t)info.dli_fbase;
        need(base==(uintptr_t)info.dli_fbase&&base+symbol_address(linked,linked_n,eh,names[i])==(uintptr_t)fn[i],"actual entry VA");
    }
    check_loaded(linked,text,base,ino);
    need(!strcmp(gnu_get_libc_version(),"2.41"),"actual authenticated Linux glibc version");
    void *actual_calloc=dlsym(RTLD_DEFAULT,"calloc");need(actual_calloc!=NULL,"actual libc symbol");
    Dl_info ci;need(dladdr(actual_calloc,&ci)!=0&&ci.dli_fbase,"actual loaded libc owner");
    size_t libc_n;ino_t libc_ino;unsigned char *libc_file=file_data(argv[4],&libc_n,&libc_ino);
    Elf64_Ehdr *libc_eh=(void *)libc_file;
    need(libc_n>=sizeof(*libc_eh)&&!memcmp(libc_eh->e_ident,ELFMAG,SELFMAG)&&libc_eh->e_machine==EM_AARCH64,"actual supplied ARM64 glibc file");
    Elf64_Shdr *libc_text=section(libc_file,libc_n,libc_eh,".text");
    check_loaded(libc_file,libc_text,(uintptr_t)ci.dli_fbase,libc_ino);
    printf("actual loaded glibc 2.41 text exact before\n");fflush(stdout);
    unsigned x18_unchanged=0;
    FILE *f=fopen(argv[2],"rb"),*out=fopen(argv[3],"wb");
    need(f&&out,"exact fixture/output files");
    char magic[8];uint64_t n;read_all(f,magic,8);read_all(f,&n,8);
    need(!memcmp(magic,"HLNXUV91",8)&&n==11,"exact case corpus");
    need(fwrite(magic,1,8,out)==8&&fwrite(&n,8,1,out)==1,"actual output wire");
    for(uint64_t i=0;i<n;i++){
        uint64_t h[8];read_all(f,h,sizeof(h));
        uint64_t which=h[0],raw_n=h[1],out_n=h[2],binding_n=h[3],decode=h[4],budget=h[5],wanted=h[6],expected_n=h[7];
        need(which<2&&raw_n<=1048577&&out_n==440960&&binding_n==96&&expected_n<=out_n&&budget==600000,"exact case boundary");
        unsigned char *raw=malloc((size_t)raw_n),binding[96];
        unsigned char *expected=malloc((size_t)(expected_n?expected_n:1));
        need(raw&&expected,"actual expected bytes");
        read_all(f,raw,raw_n);read_all(f,binding,96);read_all(f,expected,expected_n);
        struct own input=allocated(raw,raw_n,1),output=allocated(NULL,out_n,0),identity=allocated(binding,96,1);
        owned_maps(input,1);owned_maps(output,0);owned_maps(identity,1);
        struct context c={0};c.fn=(uintptr_t)fn[which];
        uint64_t args[8]={(uintptr_t)input.payload,raw_n,(uintptr_t)output.payload,out_n,
                          (uintptr_t)identity.payload,96,decode,budget};
        memcpy(c.args,args,sizeof(args));observe_ndu(&c);abi_check(&c);x18_unchanged+=(c.x18_before==c.x18_after);
        need(c.result==wanted,"actual original semantic return");
        need(!memcmp(input.payload,raw,raw_n)&&!memcmp(identity.payload,binding,96),"readonly source/binding exact");
        need(!memcmp(output.payload,expected,expected_n),"actual original target-bound response bytes");
        for(size_t j=expected_n;j<out_n;j++)need(output.payload[j]==0xa5,"full output unchanged tail/refusal");
        canary(input);canary(output);canary(identity);
        owned_maps(input,1);owned_maps(output,0);owned_maps(identity,1);
        uint64_t observation[4]={i,c.result,expected_n,1};
        need(fwrite(observation,8,4,out)==4&&fwrite(output.payload,1,expected_n,out)==expected_n,"actual raw observation");
        printf("case %" PRIu64 " status %" PRIu64 " response %" PRIu64 " abi_canary_loaded_ok\n",i,c.result,expected_n);fflush(stdout);
        dispose(input);dispose(output);dispose(identity);free(raw);free(expected);
    }
    need(fgetc(f)==EOF,"no fixture suffix");need(!fclose(f)&&!fclose(out),"durable result close");
    check_loaded(linked,text,base,ino);
    check_loaded(libc_file,libc_text,(uintptr_t)ci.dli_fbase,libc_ino);free(libc_file);
    need(!dlclose(handle),"actual glibc close");free(linked);alarm(0);
    printf("complete %" PRIu64 " actual emulated normal/refusal calls; loaded HIA/glibc text before/after; GPR,FP,SP,LR and guards exact; x18 unchanged observations %u\n",n,x18_unchanged);
    return 0;
}
