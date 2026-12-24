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
static void maps_check(uintptr_t p,size_t n,const char *want,ino_t inode){
    FILE *f=fopen("/proc/self/maps","r");need(f!=NULL,"actual maps");
    char line[1024],perm[8];unsigned long long lo,hi,offset,ino;int found=0;
    while(fgets(line,sizeof(line),f)){
        if(sscanf(line,"%llx-%llx %7s %llx %*s %llu",&lo,&hi,perm,&offset,&ino)!=5)continue;
        if(lo<=p&&p<hi){need(n<=hi-p && !strcmp(perm,want) && (!inode||inode==ino),"complete exact mapping permissions/inode");found++;}
    }
    fclose(f);need(found==1,"unique mapping");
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

static const char *names[3]={"source_plan_byte_length","source_plan_word_count","source_plan_word"};
static void row(void *fn,uint64_t kind,uint64_t arg,uint64_t expected,FILE *out,unsigned *x18){
    struct context c={0};c.fn=(uintptr_t)fn;c.args[0]=arg;
    observe_ndu(&c);abi_check(&c);need(c.result==expected,"exact original scalar result");
    *x18+=(c.x18_before==c.x18_after);
    uint64_t words[4]={kind,arg,c.result,1};need(fwrite(words,8,4,out)==4,"actual raw observation");
}
int main(int argc,char **argv){
    need(argc==5,"observer dso descriptor output exact-glibc-file");
    struct rlimit limit={0,0};need(!setrlimit(RLIMIT_CORE,&limit),"no core output");alarm(120);
    size_t linked_n;ino_t ino;unsigned char *linked=file_data(argv[1],&linked_n,&ino);
    Elf64_Ehdr *eh=(void *)linked;need(linked_n>=sizeof(*eh)&&!memcmp(eh->e_ident,ELFMAG,SELFMAG)&&eh->e_ident[EI_CLASS]==ELFCLASS64&&eh->e_ident[EI_DATA]==ELFDATA2LSB&&eh->e_machine==EM_AARCH64&&eh->e_type==ET_DYN,"actual Linux ARM64 DSO");
    Elf64_Shdr *text=section(linked,linked_n,eh,".text");
    void *handle=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);need(handle!=NULL,"actual glibc dlopen");
    void *fn[3];uintptr_t base=0;
    for(int i=0;i<3;i++){
        fn[i]=dlsym(handle,names[i]);need(fn[i]!=NULL,"actual glibc dlsym");
        Dl_info info;need(dladdr(fn[i],&info)!=0&&info.dli_fbase,"actual load base");
        if(!i)base=(uintptr_t)info.dli_fbase;
        need(base==(uintptr_t)info.dli_fbase&&base+symbol_address(linked,linked_n,eh,names[i])==(uintptr_t)fn[i],"actual entry VA");
    }
    check_loaded(linked,text,base,ino);
    need(!strcmp(gnu_get_libc_version(),"2.41"),"actual authenticated Linux glibc version");
    void *crt=dlsym(RTLD_DEFAULT,"abort");need(crt!=NULL,"actual libc abort symbol");
    Dl_info ci;need(dladdr(crt,&ci)!=0&&ci.dli_fbase,"actual loaded libc owner");
    size_t libc_n;ino_t libc_ino;unsigned char *libc_file=file_data(argv[4],&libc_n,&libc_ino);
    Elf64_Ehdr *libc_eh=(void *)libc_file;
    need(libc_n>=sizeof(*libc_eh)&&!memcmp(libc_eh->e_ident,ELFMAG,SELFMAG)&&libc_eh->e_machine==EM_AARCH64,"actual supplied ARM64 glibc file");
    Elf64_Shdr *libc_text=section(libc_file,libc_n,libc_eh,".text");check_loaded(libc_file,libc_text,(uintptr_t)ci.dli_fbase,libc_ino);
    size_t n;ino_t descriptor_ino;unsigned char *descriptor=file_data(argv[2],&n,&descriptor_ino);need(n==8559,"exact original descriptor length");
    FILE *out=fopen(argv[3],"wb");need(out!=NULL,"raw observation file");
    uint64_t allcalls=1077;need(fwrite("HRSCV801",1,8,out)==8&&fwrite(&allcalls,8,1,out)==1,"actual observation header");
    unsigned x18=0;row(fn[0],0,0,n,out,&x18);row(fn[1],1,0,1070,out,&x18);
    for(uint64_t i=0;i<1070;i++){
        uint64_t w=0;size_t j=i*8,remain=n-j;memcpy(&w,descriptor+j,remain<8?remain:8);row(fn[2],2,i,w,out,&x18);
    }
    uint64_t invalid[]={1070,1071,UINT64_C(1)<<32,UINT64_C(1)<<63,UINT64_MAX};
    for(size_t i=0;i<sizeof(invalid)/sizeof(invalid[0]);i++)row(fn[2],2,invalid[i],0,out,&x18);
    need(!fclose(out),"durable raw output");check_loaded(linked,text,base,ino);check_loaded(libc_file,libc_text,(uintptr_t)ci.dli_fbase,libc_ino);
    need(!dlclose(handle),"actual glibc dlclose");free(linked);free(libc_file);free(descriptor);alarm(0);
    printf("actual original 1077 scalar calls; all 1070 words, 5 invalid u64 indexes, 2 metadata; actual ABI and full DSO/glibc loaded text before/after; x18 unchanged %u\n",x18);
    return 0;
}
