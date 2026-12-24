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
#include <sys/prctl.h>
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
static size_t page;
struct own {unsigned char *map,*data,*payload;size_t total, middle,n;};
static struct own allocated(const unsigned char *data,size_t n,int readonly){
    struct own a={0};a.n=n;
    need(n<=1048576,"safe actual allocated length");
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

static void set_bound(int resource,rlim_t n) {
    struct rlimit r={n,n},got={0,0};int sr=setrlimit(resource,&r),er=errno,gr=getrlimit(resource,&got);if(sr||gr||got.rlim_cur!=n||got.rlim_max!=n){fprintf(stderr,"resource %d requested %llu set %d errno %d get %d actual %llu/%llu\n",resource,(unsigned long long)n,sr,er,gr,(unsigned long long)got.rlim_cur,(unsigned long long)got.rlim_max);need(0,"unchanged original numeric process bound");}
}
static uint64_t numeric(const char *s,uint64_t max){
    char *end=0;errno=0;unsigned long long n=strtoull(s,&end,10);need(!errno&&s[0]&&end&&!*end&&n<=max,"bounded numeric input");return n;
}
static void store(const char *name,const unsigned char *p,size_t n){
    FILE *f=fopen(name,"wbx");need(f&&fwrite(p,1,n,f)==n&&!fclose(f),"durable exact output");
}
int main(int argc,char **argv){
    need(argc==10,"observer <dso> <source> <output> <workspace> <capacity> <workspace_size> <fill> <output-fill> <exact-glibc>");
    set_bound(RLIMIT_CORE,0);need(!prctl(PR_SET_DUMPABLE,0,0,0,0)&&prctl(PR_GET_DUMPABLE,0,0,0,0)==0,"actual original core dumpable bound");set_bound(RLIMIT_CPU,10);set_bound(RLIMIT_AS,256u<<20);set_bound(RLIMIT_STACK,8u<<20);set_bound(RLIMIT_FSIZE,16u<<20);set_bound(RLIMIT_NOFILE,32);
    alarm(20);puts("ORIGINAL_RESOURCE_GATES_READY");fflush(stdout);
    need(getchar()=='Y',"host resource gate approval missing");page=(size_t)sysconf(_SC_PAGESIZE);need(page>=4096&&page<=65536,"actual page size");
    size_t cap=numeric(argv[5],1u<<20),wn=numeric(argv[6],1u<<20);unsigned char fill=(unsigned char)numeric(argv[7],255),output_fill=(unsigned char)numeric(argv[8],255);
    size_t linked_n;ino_t ino;unsigned char *linked=file_data(argv[1],&linked_n,&ino);
    Elf64_Ehdr *eh=(void *)linked;
    need(linked_n>=sizeof(*eh)&&!memcmp(eh->e_ident,ELFMAG,SELFMAG)&&eh->e_ident[EI_CLASS]==ELFCLASS64&&eh->e_ident[EI_DATA]==ELFDATA2LSB&&eh->e_machine==EM_AARCH64&&eh->e_type==ET_DYN,"actual Linux ARM64 DSO");
    Elf64_Shdr *text=section(linked,linked_n,eh,".text");void *handle=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);need(handle!=NULL,"actual glibc dlopen");
    void *fn=dlsym(handle,"f0");need(fn!=NULL,"actual f0 glibc dlsym");Dl_info info;need(dladdr(fn,&info)!=0&&info.dli_fbase,"actual load base");
    uintptr_t base=(uintptr_t)info.dli_fbase;need(base+symbol_address(linked,linked_n,eh,"f0")==(uintptr_t)fn,"actual entry VA");
    check_loaded(linked,text,base,ino);
    need(!strcmp(gnu_get_libc_version(),"2.41"),"actual authenticated Linux glibc");
    void *runtime=dlsym(RTLD_DEFAULT,"abort");need(runtime!=NULL,"actual libc abort");Dl_info ci;need(dladdr(runtime,&ci)!=0&&ci.dli_fbase,"actual loaded libc owner");
    size_t libc_n;ino_t libc_ino;unsigned char *libc_file=file_data(argv[9],&libc_n,&libc_ino);Elf64_Ehdr *libc_eh=(void *)libc_file;
    need(libc_n>=sizeof(*libc_eh)&&!memcmp(libc_eh->e_ident,ELFMAG,SELFMAG)&&libc_eh->e_machine==EM_AARCH64,"actual supplied glibc ARM64 file");
    Elf64_Shdr *libc_text=section(libc_file,libc_n,libc_eh,".text");check_loaded(libc_file,libc_text,(uintptr_t)ci.dli_fbase,libc_ino);
    size_t raw_n;ino_t raw_ino;unsigned char *raw=file_data(argv[2],&raw_n,&raw_ino);
    struct own input=allocated(raw,raw_n,1),output=allocated(NULL,cap,0),workspace=allocated(NULL,wn,0);
    memset(output.payload,output_fill,cap);memset(workspace.payload,fill,wn);owned_maps(input,1);owned_maps(output,0);owned_maps(workspace,0);
    struct context c={0};c.fn=(uintptr_t)fn;uint64_t args[8]={(uintptr_t)input.payload,raw_n,(uintptr_t)output.payload,cap,(uintptr_t)workspace.payload,wn,0,0};memcpy(c.args,args,sizeof(args));
    observe_ndu(&c);abi_check(&c);
    need(!memcmp(input.payload,raw,raw_n),"source bytes unchanged");
    canary(input);canary(output);canary(workspace);owned_maps(input,1);owned_maps(output,0);owned_maps(workspace,0);check_loaded(linked,text,base,ino);check_loaded(libc_file,libc_text,(uintptr_t)ci.dli_fbase,libc_ino);
    size_t changed=0;for(size_t i=0;i<cap;i++)changed+=(output.payload[i]!=output_fill);
    store(argv[3],output.payload,cap);store(argv[4],workspace.payload,wn);
    printf("{\"result_u64\":%" PRIu64 ",\"core_u32\":%" PRIu64 ",\"abi_status\":%" PRIu64 ",\"source_unchanged\":true,\"output_bytes_changed\":%zu,\"actual_abi_guards\":true,\"x18_unchanged\":%s,\"loaded_hia_glibc_before_after\":true,\"actual_original_numeric_process_bounds\":true}\n",c.result,c.result&UINT64_C(0xffffffff),c.result>>32,changed,c.x18_before==c.x18_after?"true":"false");
    dispose(input);dispose(output);dispose(workspace);free(raw);free(linked);free(libc_file);need(!dlclose(handle),"actual glibc dlclose");alarm(0);return 0;
}
