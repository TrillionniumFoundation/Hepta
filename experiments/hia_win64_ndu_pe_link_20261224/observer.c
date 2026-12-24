/* Independently compiled Windows-target diagnostic. No execution receipt yet.
 * Require externally verified original DLL/corpus bytes before any future run.
 * Original x64 provider binding is deliberate replay input, not Windows identity.
 */
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"REFUSE line %d\n",__LINE__); exit(2); } } while(0)
typedef struct {
    uint64_t fn,args[8],result,sp0,sp1,gpr[8],xmm[20];
    uint32_t mx0,mx1;uint16_t fp0,fp1;uint32_t pad;uint64_t flags,guard;
} Observation;
_Static_assert(sizeof(Observation)==352 && offsetof(Observation,xmm)==160 && offsetof(Observation,mx0)==320,"exact observer ABI");
extern void observe_ms(Observation *o);
typedef struct { unsigned char *base,*ptr;size_t n,mid,page;DWORD prot; } Guard;
static int equal_fill(const unsigned char *b,size_t n,unsigned char byte){for(size_t i=0;i<n;i++)if(b[i]!=byte)return 0;return 1;}
static void map_check(const void *p,size_t n,DWORD prot,void *base,DWORD type){
    MEMORY_BASIC_INFORMATION m;
    CHECK(VirtualQuery(p,&m,sizeof(m))==sizeof(m));
    CHECK(m.State==MEM_COMMIT && m.Protect==prot && m.AllocationBase==base && m.Type==type);
    CHECK((uintptr_t)p>=(uintptr_t)m.BaseAddress && n<=(uintptr_t)m.BaseAddress+m.RegionSize-(uintptr_t)p);
}
static void guard_check(const Guard *g){
    map_check(g->base,g->page,PAGE_NOACCESS,g->base,MEM_PRIVATE);
    map_check(g->base+g->page,g->mid,g->prot,g->base,MEM_PRIVATE);
    map_check(g->base+g->page+g->mid,g->page,PAGE_NOACCESS,g->base,MEM_PRIVATE);
    CHECK(equal_fill(g->base+g->page,32,0x6d));
    CHECK(equal_fill(g->ptr+g->n,g->mid-32-g->n,0x6d));
}
static Guard guard_new(const unsigned char *b,size_t n,DWORD prot,size_t page){
    CHECK(n<=1048577 && page==4096);
    Guard g={0};g.n=n;g.mid=(n+64+page-1)&~(page-1);g.page=page;g.prot=prot;
    g.base=VirtualAlloc(NULL,g.mid+2*page,MEM_RESERVE|MEM_COMMIT,PAGE_NOACCESS);CHECK(g.base!=NULL);
    DWORD old;CHECK(VirtualProtect(g.base+page,g.mid,PAGE_READWRITE,&old));memset(g.base+page,0x6d,g.mid);g.ptr=g.base+page+32;
    if(b)memcpy(g.ptr,b,n);else memset(g.ptr,0xa5,n);
    CHECK(VirtualProtect(g.base+page,g.mid,prot,&old));guard_check(&g);return g;
}
static unsigned char *read_exact(const wchar_t *name,size_t limit,size_t *size){
    FILE *f=_wfopen(name,L"rb");CHECK(f);CHECK(fseek(f,0,SEEK_END)==0);long n=ftell(f);CHECK(n>0 && (size_t)n<=limit);
    CHECK(fseek(f,0,SEEK_SET)==0);unsigned char *b=malloc((size_t)n);CHECK(b);CHECK(fread(b,1,(size_t)n,f)==(size_t)n && fclose(f)==0);*size=(size_t)n;return b;
}
static void verify_image(HMODULE h,const unsigned char *pe,size_t size){
    unsigned char *base=(unsigned char *)h;CHECK(size==882638);
    /* The complete exact linked HIA text is file offset 1024 and RVA 4096. */
    map_check(base+4096,848521,PAGE_EXECUTE_READ,base,MEM_IMAGE);
    CHECK(memcmp(base+4096,pe+1024,848521)==0);
    /* All 203 supplied image function entries, not manually registered tables. */
    const DWORD *p=(const DWORD *)(const void *)(pe+850432);
    for(size_t i=0;i<203;i++){
        DWORD64 imagebase=0;
        PRUNTIME_FUNCTION row=RtlLookupFunctionEntry((DWORD64)(uintptr_t)(base+p[3*i]),&imagebase,NULL);
        CHECK(row && imagebase==(DWORD64)(uintptr_t)base && row->BeginAddress==p[3*i] && row->EndAddress==p[3*i+1] && row->UnwindData==p[3*i+2]);
    }
    HMODULE crt=GetModuleHandleW(L"msvcrt.dll");CHECK(crt);
    const char *names[]={"abort","calloc","free","memcpy","memset"};
    const uint64_t *iat=(const uint64_t *)(const void *)(base+872536);
    for(size_t i=0;i<5;i++)CHECK(iat[i]==(uint64_t)(uintptr_t)GetProcAddress(crt,names[i]) && iat[i]);
}
static void check_row(Observation *o,uint64_t wanted){
    CHECK(o->result==wanted && o->sp0==o->sp1 && o->sp0%16==0 && o->guard==1);
    for(size_t i=0;i<8;i++)CHECK(o->gpr[i]==UINT64_C(0x13579bdf24680001)+i);
    for(size_t i=0;i<10;i++){CHECK(o->xmm[2*i]==UINT64_C(0x1234567800000006)+i);CHECK(o->xmm[2*i+1]==UINT64_C(0x89abcdef00000006)+i);}
    CHECK((o->mx0&~63u)==(o->mx1&~63u) && o->fp0==o->fp1 && !(o->flags&(1u<<10)));
}
int wmain(int argc,wchar_t **argv){
    CHECK(argc==3);size_t size,cs;unsigned char *pe=read_exact(argv[1],882638,&size),*cases=read_exact(argv[2],4u<<20,&cs);
    CHECK(cs>=16 && memcmp(cases,"HWINUV91",8)==0 && memcmp(cases+8,"\x0b\0\0\0\0\0\0\0",8)==0);
    wchar_t full[32768];DWORD pathlen=GetFullPathNameW(argv[1],32768,full,NULL);CHECK(pathlen>0 && pathlen<32768);
    CHECK(SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32|LOAD_LIBRARY_SEARCH_USER_DIRS));
    HMODULE h=LoadLibraryExW(full,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);CHECK(h);
    FARPROC fn[2]={GetProcAddress(h,"final_response_owner_128k"),GetProcAddress(h,"final_response_owner_1m")};
    CHECK((uintptr_t)fn[0]==(uintptr_t)h+851437 && (uintptr_t)fn[1]==(uintptr_t)h+852027);
    SYSTEM_INFO si;GetSystemInfo(&si);size_t p=16;
    verify_image(h,pe,size);
    for(size_t i=0;i<11;i++){
        uint64_t v[8];CHECK(p<=cs && cs-p>=sizeof(v));memcpy(v,cases+p,sizeof(v));p+=sizeof(v);
        CHECK(v[0]<2 && v[1]<=1048577 && v[2]==440960 && v[3]==96 && v[5]==600000 && v[7]<=v[2] && v[1]+v[3]+v[7]<=cs-p);
        const unsigned char *req=cases+p,*binding=req+v[1],*expect=binding+v[3];p+=v[1]+v[3]+v[7];
        Guard a=guard_new(req,v[1],PAGE_READONLY,si.dwPageSize),b=guard_new(NULL,v[2],PAGE_READWRITE,si.dwPageSize),c=guard_new(binding,v[3],PAGE_READONLY,si.dwPageSize);
        Observation o={0};o.fn=(uintptr_t)fn[v[0]];o.args[0]=(uintptr_t)a.ptr;o.args[1]=v[1];o.args[2]=(uintptr_t)b.ptr;o.args[3]=v[2];o.args[4]=(uintptr_t)c.ptr;o.args[5]=v[3];o.args[6]=v[4];o.args[7]=v[5];
        observe_ms(&o);check_row(&o,v[6]);
        guard_check(&a);guard_check(&b);guard_check(&c);CHECK(memcmp(a.ptr,req,v[1])==0 && memcmp(c.ptr,binding,v[3])==0 && memcmp(b.ptr,expect,v[7])==0 && equal_fill(b.ptr+v[7],v[2]-v[7],0xa5));
        CHECK(VirtualFree(a.base,0,MEM_RELEASE) && VirtualFree(b.base,0,MEM_RELEASE) && VirtualFree(c.base,0,MEM_RELEASE));
        verify_image(h,pe,size);printf("CASE %zu RETURN %llu ABI+GUARDS+IMAGE PASS\n",i,(unsigned long long)o.result);
    }
    CHECK(p==cs && FreeLibrary(h));free(pe);free(cases);puts("11 selected previous-binding replay cases");return 0;
}
