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
static void read_all(FILE *f,void *p,size_t n){need(fread(p,1,n,f)==n,"exact bounded case file read");}
static const char *names[2]={"final_response_owner_128k","final_response_owner_1m"};
static size_t page;
struct own {unsigned char *map,*data,*payload;size_t total, middle,n;};
static struct own allocated(const unsigned char *data,size_t n,int readonly){
    struct own a={0};a.n=n;
    need(n<=1048577,"safe actual allocated length");
    a.middle=(n+64+page-1)/page*page;a.total=a.middle+2*page;
    a.map=mmap(NULL,a.total,PROT_NONE,MAP_PRIVATE|MAP_ANON,-1,0);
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
static void owned_maps(struct own a,int readonly){
    maps_check((uintptr_t)a.map,page,VM_PROT_NONE,NULL);
    maps_check((uintptr_t)a.data,a.middle,readonly?VM_PROT_READ:VM_PROT_READ|VM_PROT_WRITE,NULL);
    maps_check((uintptr_t)a.data+a.middle,page,VM_PROT_NONE,NULL);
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
    for(size_t i=0;i<11;i++)need(c->gpr[i]==(UINT64_C(0x13579bdf24680000)|19+i),"actual callee GPR");
    for(size_t i=0;i<8;i++)need(c->fpr[i]==(UINT64_C(0x13579bdf24680000)|8+i),"actual callee D low64");
}
int main(int argc,char **argv){
    need(argc==4,"observer <dylib> <cases> <actual-output>");
    struct rlimit limit={0,0};need(!setrlimit(RLIMIT_CORE,&limit),"no core output");alarm(180);
    page=(size_t)sysconf(_SC_PAGESIZE);need(page>=4096&&page<=65536,"actual page size");
    size_t linked_n;ino_t ino;unsigned char *linked=file_data(argv[1],&linked_n,&ino);
    struct macho_view m=macho(linked,linked_n);
    void *handle=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);need(handle!=NULL,"actual dyld dlopen");
    void *fn[2];uintptr_t base=0;
    for(int i=0;i<2;i++){
        fn[i]=dlsym(handle,names[i]);need(fn[i]!=NULL,"actual dyld dlsym");
        Dl_info info;need(dladdr(fn[i],&info)!=0&&info.dli_fbase,"actual load base");
        if(!i)base=(uintptr_t)info.dli_fbase;
        need(base==(uintptr_t)info.dli_fbase&&base+symbol_address(linked,linked_n,m,names[i])-m.base_vm==(uintptr_t)fn[i],"actual entry VA");
    }
    check_loaded(linked,m,base,argv[1]);
    FILE *f=fopen(argv[2],"rb"),*out=fopen(argv[3],"wb");
    need(f&&out,"exact fixture/output files");
    char magic[8];uint64_t n;read_all(f,magic,8);read_all(f,&n,8);
    need(!memcmp(magic,"HMACUV91",8)&&n==11,"exact case corpus");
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
        memcpy(c.args,args,sizeof(args));observe_ndu(&c);abi_check(&c);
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
    check_loaded(linked,m,base,argv[1]);
    need(!dlclose(handle),"actual dyld close");free(linked);alarm(0);
    printf("complete %" PRIu64 " actual normal/refusal calls; loaded text before/after; x18,GPR,FP,SP,LR and guards exact\n",n);
    return 0;
}
