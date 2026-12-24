/* Independent macOS executable observer. No app deployment. */
#define _DARWIN_C_SOURCE
#include <dlfcn.h>
#include <mach-o/loader.h>
#include <mach-o/nlist.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <libproc.h>
#include <limits.h>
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
static void maps_check(uintptr_t p,size_t n,int want,const char *path){
    mach_vm_address_t address=(mach_vm_address_t)p;
    mach_vm_size_t span=0;vm_region_basic_info_data_64_t info;
    mach_msg_type_number_t count=VM_REGION_BASIC_INFO_COUNT_64;
    mach_port_t object=MACH_PORT_NULL;
    kern_return_t status=mach_vm_region(mach_task_self(),&address,&span,
        VM_REGION_BASIC_INFO_64,(vm_region_info_t)&info,&count,&object);
    if(object!=MACH_PORT_NULL)mach_port_deallocate(mach_task_self(),object);
    need(status==KERN_SUCCESS&&address<=p&&span>=p-address&&n<=span-(p-address)
         &&info.protection==want,"complete actual Mach VM region permissions");
    if(path){
        char found[PROC_PIDPATHINFO_MAXSIZE],want_real[PATH_MAX],actual_real[PATH_MAX];
        int got=proc_regionfilename(getpid(),(uint64_t)p,found,sizeof(found));
        need(got>0&&realpath(found,actual_real)!=NULL&&realpath(path,want_real)!=NULL&&
             !strcmp(actual_real,want_real),"actual mapped file path");
    }
}
static unsigned char *file_data(const char *path,size_t *length,ino_t *inode){
    int f=open(path,O_RDONLY|O_CLOEXEC);need(f>=0,"open exact file");
    struct stat s;need(fstat(f,&s)==0&&S_ISREG(s.st_mode)&&s.st_size>0&&s.st_size< (16<<20),"bounded regular file");
    *length=(size_t)s.st_size;*inode=s.st_ino;
    unsigned char *r=malloc(*length);need(r!=NULL,"link bytes");
    for(size_t i=0;i<*length;){ssize_t n=read(f,r+i,*length-i);need(n>0,"file read");i+=(size_t)n;}
    close(f);return r;
}
struct macho_view {
    struct mach_header_64 *header;
    struct section_64 *text;
    struct symtab_command *symtab;
    uint64_t base_vm;
};
static struct macho_view macho(unsigned char *raw,size_t length){
    struct macho_view m={0};m.header=(void *)raw;
    const struct mach_header_64 *h=m.header;
    need(length>=sizeof(*h)&&h->magic==MH_MAGIC_64&&h->cputype==CPU_TYPE_ARM64&&
         h->cpusubtype==CPU_SUBTYPE_ARM64_ALL&&h->filetype==MH_DYLIB&&
         h->sizeofcmds<=length-sizeof(*h),"exact Mac ARM64 dylib");
    size_t pos=sizeof(*h);int min=0;
    for(uint32_t i=0;i<h->ncmds;i++){
        need(pos<=length&&sizeof(struct load_command)<=length-pos,"load command bounds");
        struct load_command *lc=(void *)(raw+pos);
        need(lc->cmdsize>=sizeof(*lc)&&lc->cmdsize<=length-pos,"bounded load command");
        if(lc->cmd==LC_SEGMENT_64){
            struct segment_command_64 *seg=(void *)lc;
            need(lc->cmdsize==sizeof(*seg)+seg->nsects*sizeof(struct section_64),"bounded segment");
            if(!strncmp(seg->segname,"__TEXT",16)){
                need(seg->fileoff==0,"image header segment");m.base_vm=seg->vmaddr;
                struct section_64 *sections=(void *)(seg+1);
                for(uint32_t j=0;j<seg->nsects;j++)if(!strncmp(sections[j].sectname,"__text",16))m.text=sections+j;
            }
        }else if(lc->cmd==LC_SYMTAB){
            need(lc->cmdsize==sizeof(struct symtab_command),"symbol table shape");m.symtab=(void *)lc;
        }else if(lc->cmd==LC_BUILD_VERSION){
            struct build_version_command *b=(void *)lc;
            need(b->platform==PLATFORM_MACOS&&b->minos==(13u<<16),"actual Mac13 target note");min++;
        }
        pos+=lc->cmdsize;
    }
    need(pos==sizeof(*h)+h->sizeofcmds&&m.text&&m.symtab&&min==1,"exact image metadata");
    need(m.text->offset<=length&&m.text->size<=length-m.text->offset,"whole text extent");
    return m;
}
static uint64_t symbol_address(unsigned char *raw,size_t length,struct macho_view m,const char *name){
    struct symtab_command *s=m.symtab;
    need(s->symoff<=length&&s->nsyms*sizeof(struct nlist_64)<=length-s->symoff&&
         s->stroff<=length&&s->strsize<=length-s->stroff,"bounded Mach symbols");
    struct nlist_64 *rows=(void *)(raw+s->symoff);char *names=(void *)(raw+s->stroff);
    for(uint32_t i=0;i<s->nsyms;i++){
        uint32_t offset=rows[i].n_un.n_strx;
        need(offset<s->strsize&&memchr(names+offset,0,s->strsize-offset),"symbol string");
        if(names[offset]=='_'&&!strcmp(names+offset+1,name)){
            need(rows[i].n_sect!=0&&(rows[i].n_type&N_TYPE)==N_SECT,"real defined Mach symbol");
            return rows[i].n_value;
        }
    }
    need(0,"missing exact public symbol");return 0;
}
static void check_loaded(unsigned char *raw,struct macho_view m,uintptr_t base,const char *path){
    uintptr_t loaded=base+m.text->addr-m.base_vm;
    maps_check(loaded,m.text->size,VM_PROT_READ|VM_PROT_EXECUTE,path);
    need(!memcmp(raw+m.text->offset,(void *)loaded,m.text->size),"actual full loaded Mach text exact");
}
static void abi_check(struct context *c){
    need(c->sp0==c->sp1&&c->sp0%16==0&&c->x18_before==c->x18_after,"actual SP/x18");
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
    need(argc==4,"observer <dylib> <descriptor> <actual-output>");
    struct rlimit limit={0,0};need(!setrlimit(RLIMIT_CORE,&limit),"no core output");alarm(180);
    size_t linked_n;ino_t ino;unsigned char *linked=file_data(argv[1],&linked_n,&ino);
    struct macho_view m=macho(linked,linked_n);
    void *handle=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);need(handle!=NULL,"actual dyld dlopen");
    void *fn[3];uintptr_t base=0;
    for(int i=0;i<3;i++){
        fn[i]=dlsym(handle,names[i]);need(fn[i]!=NULL,"actual dyld dlsym");
        Dl_info info;need(dladdr(fn[i],&info)!=0&&info.dli_fbase,"actual load base");
        if(!i)base=(uintptr_t)info.dli_fbase;
        need(base==(uintptr_t)info.dli_fbase&&base+symbol_address(linked,linked_n,m,names[i])-m.base_vm==(uintptr_t)fn[i],"actual entry VA");
    }
    check_loaded(linked,m,base,argv[1]);
    size_t n;ino_t descriptor_ino;unsigned char *descriptor=file_data(argv[2],&n,&descriptor_ino);need(n==8559,"exact original descriptor length");
    FILE *out=fopen(argv[3],"wb");need(out!=NULL,"raw observation file");
    uint64_t allcalls=1077;need(fwrite("HRSCV801",1,8,out)==8&&fwrite(&allcalls,8,1,out)==1,"actual observation header");
    unsigned x18=0;row(fn[0],0,0,n,out,&x18);row(fn[1],1,0,1070,out,&x18);
    for(uint64_t i=0;i<1070;i++){
        uint64_t w=0;size_t j=i*8,remain=n-j;memcpy(&w,descriptor+j,remain<8?remain:8);row(fn[2],2,i,w,out,&x18);
    }
    uint64_t invalid[]={1070,1071,UINT64_C(1)<<32,UINT64_C(1)<<63,UINT64_MAX};
    for(size_t i=0;i<sizeof(invalid)/sizeof(invalid[0]);i++)row(fn[2],2,invalid[i],0,out,&x18);
    need(!fclose(out),"durable raw output");check_loaded(linked,m,base,argv[1]);
    need(!dlclose(handle),"actual dyld dlclose");free(linked);free(descriptor);alarm(0);
    printf("actual original 1077 scalar calls; all 1070 words, 5 invalid u64 indexes, 2 metadata; actual ABI and full dylib loaded text before/after; x18 unchanged %u\n",x18);
    return 0;
}
