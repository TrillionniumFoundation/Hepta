#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

typedef uint8_t B;
typedef uint32_t W;
typedef uint64_t U;
typedef U counter(const B *,U);
typedef U lexer(const B *,U,B *,U);
extern counter hia_table, cpp_table, rust_table;
extern lexer hia_lex, cpp_lex, rust_lex;
static counter *const counts[]={hia_table,cpp_table,rust_table};
static lexer *const writers[]={hia_lex,cpp_lex,rust_lex};
static const char *const labels[]={"hia_lex","cpp_lex","rust_lex","hia_table","cpp_table","rust_table"};
static const unsigned order[]={0,1,5,2,4,3};
enum { FILES=411, SIZE=50109325, PACKED=SIZE+FILES*8+4, TOKENS=16664705, LIMIT=1<<20, SLOTS=6,
       CHUNK=LIMIT/12 };
#define INVALID UINT32_MAX
#define SHORT (UINT32_MAX-1)
struct input { const B *data; W n,expected; };
struct timing { U wall,cpu,tokens; unsigned id; };
struct stats { W calls,retries,parts,extra,probes,rebased,fallback; };
static struct input items[FILES];
static struct stats seen;
static B *rows;
static W edge_cases;
static void check(int ok,int line) {
    if (!ok) { fprintf(stderr,"verification failed on line %d\n",line); exit(2); }
}
#define CHECK(test) check((test),__LINE__)
static uint32_t number(const char *s,unsigned max) {
    char *end;
    errno=0;
    unsigned long n=strtoul(s,&end,10);
    CHECK(!errno && end!=s && !*end && n<=max);
    return (uint32_t)n;
}
static uint64_t now(clockid_t clock) {
    struct timespec ts;
    CHECK(clock_gettime(clock,&ts)==0);
    return UINT64_C(1000000000)*ts.tv_sec+ts.tv_nsec;
}
static uint32_t word(const uint8_t *p) {
    uint32_t n;
    memcpy(&n,p,sizeof(n));
    return n;
}
static uint8_t *inputs(void) {
    uint8_t *buf=mmap(NULL,PACKED,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    CHECK(buf!=MAP_FAILED);
    CHECK(fread(buf,1,PACKED,stdin)==PACKED);
    CHECK(getchar()==EOF && !ferror(stdin));
    CHECK(mprotect(buf,PACKED,PROT_READ)==0);
    CHECK(word(buf)==FILES);
    uint64_t digest=UINT64_C(14695981039346656037);
    for (size_t i=0;i<PACKED;++i) digest=(digest^buf[i])*UINT64_C(1099511628211);
    CHECK(digest==UINT64_C(0xd7720d9830abf5e7));
    size_t off=4;
    uint64_t expected=0;
    for (int i=0;i<FILES;++i) {
        CHECK(off<=PACKED-8);
        uint32_t n=word(buf+off),count=word(buf+off+4);
        off+=8;
        CHECK(n>0 && n<=LIMIT && n<=PACKED-off && count<=n);
        items[i]=(struct input){buf+off,n,count};
        expected+=count;
        off+=n;
    }
    CHECK(off==PACKED && expected==TOKENS);
    return buf;
}
struct row { W kind,begin,end; };
_Static_assert(sizeof(struct row)==12,"little-endian token row");
static W capacity(W bytes) { return bytes>CHUNK ? LIMIT : 12*bytes; }
static int letter(B c) { return (unsigned)((c|32)-'a')<26 || c=='_'; }
static int digit(B c) { return (unsigned)(c-'0')<10; }

// Independent scalar scanner for untimed output checks and an uncommon
// split fallback. It is never used to produce measured output bytes.
static struct row next(const B *p,W n,W pos) {
    while (pos<n && (p[pos]==' ' || p[pos]=='\n' || p[pos]=='\t' || p[pos]=='\r')) ++pos;
    if (pos==n) return (struct row){0,n,n};
    W begin=pos,k=0;
    B c=p[pos++];
    if (letter(c)) {
        k=1;
        while (pos<n && (letter(p[pos]) || digit(p[pos]) || p[pos]=='.')) ++pos;
    } else if (digit(c)) {
        k=2;
        while (pos<n && digit(p[pos])) ++pos;
    } else if (c=='"') {
        k=3;
        for (;;) {
            if (pos==n) goto bad;
            B ch=p[pos++];
            if (ch=='"') break;
            if (ch=='\\') {
                if (pos==n) goto bad;
                switch (p[pos++]) {
                    case '\\':case '"':case '/':case 'b':case 'f':case 'n':case 'r':case 't':break;
                    default: goto bad;
                }
            } else if (ch<32 || ch>126) goto bad;
        }
    } else {
        switch(c) {
            case '(':case ')':case '[':case ']':case '{':case '}':
            case ',':case ':':case '=':case '>':case '-':case '*':k=c+128; break;
            default: goto bad;
        }
    }
    return (struct row){k,begin,pos};
bad:
    return (struct row){INVALID,0,0};
}

static W reference(const B *p,W n,B *out) {
    W at=0,count=0;
    while (at<n) {
        struct row r=next(p,n,at);
        if (r.kind==INVALID) return INVALID;
        if (!r.kind) break;
        memcpy(out+12*count,&r,12);
        ++count;
        at=r.end;
    }
    return count;
}

// Only called after a successful full-input count with insufficient
// capacity. Raw LF cannot occur inside a valid token.
static W boundary(const B *p,W n,struct stats *s) {
    if (n<=CHUNK) return n;
    for (W i=CHUNK;i;--i) {
        if (p[i-1]=='\n') {
            if (s) s->probes+=CHUNK-i+1;
            return i;
        }
    }
    if (s) ++s->fallback;
    W at=0;
    for (W k=0;k<CHUNK && at<n;++k) {
        struct row r=next(p,n,at);
        CHECK(r.kind!=INVALID && r.end>at && r.end<=n);
        at=r.end;
    }
    return at;
}

// The caller owns 12*n bytes of working space. Every individual
// source and target range passed to a lexer is at most one MiB.
static U whole(lexer *fn,const B *p,W n,B *out,struct stats *s) {
    U value=fn(p,n,out,capacity(n));
    if (s) ++s->calls;
    if (value!=SHORT) return value;
    if (s) { ++s->retries; s->extra+=n; }
    W start=0,total=0;
    while (start<n) {
        W width=boundary(p+start,n-start,s);
        CHECK(width && width<=n-start && total<=start);
        B *dst=out+12*total;
        U count=fn(p+start,width,dst,capacity(width));
        CHECK(count<=width && count<=CHUNK);
        if (s) { ++s->calls; ++s->parts; if(start) s->rebased+=count; }
        if (start) {
            for (W i=0;i<count;++i) {
                B *r=dst+12*i;
                W a=word(r+4)+start,b=word(r+8)+start;
                memcpy(r+4,&a,4);
                memcpy(r+8,&b,4);
            }
        }
        start+=width;
        total+=(W)count;
    }
    return total;
}

static void abi(void) {
    for (int j=0;j<3;++j) {
        counter *c=counts[j];
        CHECK(c(NULL,0)==0 && c(NULL,1)==UINT64_C(2)<<32);
        CHECK(c(NULL,LIMIT+1)==UINT64_C(1)<<32 && c((const B*)UINTPTR_MAX,1)==UINT64_C(3)<<32);
        lexer *f=writers[j];
        B b[32],saved[32],*top=(B*)UINTPTR_MAX;
        memset(b,0x9e,32);
        memcpy(b,"123+",4);
        memcpy(saved,b,32);
        CHECK(f(NULL,0,NULL,0)==0);
        CHECK(f(NULL,1,NULL,0)==UINT64_C(2)<<32);
        CHECK(f(NULL,LIMIT+1,NULL,0)==UINT64_C(1)<<32);
        CHECK(f(top,1,NULL,0)==UINT64_C(3)<<32);
        CHECK(f(b,1,NULL,LIMIT+1)==UINT64_C(1)<<32);
        CHECK(f(b,1,NULL,1)==UINT64_C(2)<<32);
        CHECK(f(b,1,top,1)==UINT64_C(3)<<32);
        CHECK(f(b,4,b,1)==UINT64_C(4)<<32);
        CHECK(f(b,4,b+3,2)==UINT64_C(4)<<32);
        CHECK(f(b+3,1,b,4)==UINT64_C(4)<<32);
        CHECK(f(NULL,1,NULL,LIMIT+1)==UINT64_C(2)<<32);
        CHECK(f(NULL,0,NULL,1)==UINT64_C(2)<<32);
        CHECK(f(NULL,0,b,1)==0 && f(b,0,b,1)==0);
        CHECK(f((const B*)(UINTPTR_MAX-1),2,NULL,0)==UINT64_C(3)<<32);
        CHECK(f(NULL,0,(B*)(UINTPTR_MAX-LIMIT+1),LIMIT)==UINT64_C(3)<<32);
        CHECK(f(b,3,b,0)==SHORT && f(b,4,b+4,12)==INVALID);
        CHECK(!memcmp(b,saved,sizeof(b)));
        CHECK(f(b,3,b+3,12)==1 && word(b+3)==2 && word(b+7)==0 && word(b+11)==3);
        CHECK(!memcmp(b,saved,3) && !memcmp(b+15,saved+15,17));
    }
}

static void canary(const B *p,W n) {
    for (W i=0;i<n;++i) CHECK(p[i]==0x9e);
}

static void edge(const B *p,W n) {
    B expected[12*40],actual[12*40+32];
    W count=reference(p,n,expected);
    for (int j=0;j<3;++j) {
        memset(actual,0x9e,sizeof(actual));
        CHECK(counts[j](p,n)==count);
        if (count && count!=INVALID) {
            CHECK(writers[j](p,n,actual+16,12*count-1)==SHORT);
            canary(actual,sizeof(actual));
        }
        U r=writers[j](p,n,actual+16,12*n);
        W written=count==INVALID ? 0 : 12*count;
        CHECK(r==count && !memcmp(actual+16,expected,written));
        canary(actual,16);
        canary(actual+16+written,sizeof(actual)-16-written);
    }
    ++edge_cases;
}

static void controls(B *expected) {
    const B pat[]={0,'q','0','"','\\'};
    const B suffix[]={0,'r','1','"','"'};
    B test[40];
    for (W spaces=0;spaces<32;++spaces) {
        memset(test,' ',spaces);
        for (W k=0;k<5;++k) {
            W start=spaces;
            if (k==4) test[start++]='"';
            if (k) test[start++]=pat[k];
            test[start+1]=suffix[k];
            for (int v=0;v<256;++v) {
                test[start]=(B)v;
                edge(test,start+1+(k!=0));
            }
        }
    }
    CHECK(edge_cases==40960);
    B *longline=malloc(LIMIT);
    CHECK(longline!=NULL);
    memset(longline,',',LIMIT);
    CHECK(reference(longline,LIMIT,expected)==LIMIT);
    for (int i=0;i<3;++i) {
        struct stats s={0};
        memset(rows,0x9e,12*LIMIT);
        CHECK(writers[i](longline,LIMIT,rows,LIMIT)==SHORT);
        canary(rows,12*LIMIT);
        CHECK(whole(writers[i],longline,LIMIT,rows,&s)==LIMIT && s.fallback>0);
        CHECK(!memcmp(rows,expected,12*LIMIT));
    }
    free(longline);
}

static void validate(void) {
    B *expected=malloc(12*LIMIT);
    CHECK(expected!=NULL);
    W lut[256];
    for (W k=0;k<256;++k) {
        W v=k;
        for (W b=0;b<8;++b) v=(v>>1)^((v&1)?0xedb88320u:0u);
        lut[k]=v;
    }
    W crc=UINT32_MAX;
    struct stats metrics[3]={{0}};
    for (int j=0;j<FILES;++j) {
        const struct input src=items[j];
        W length=12*src.expected;
        CHECK(reference(src.data,src.n,expected)==src.expected);
        for (W i=0;i<length;++i) crc=lut[(crc^expected[i])&255]^(crc>>8);
        for (int i=0;i<3;++i) {
            CHECK(counts[i](src.data,src.n)==src.expected);
            memset(rows-16,0x9e,12*src.n+32);
            if (length>LIMIT) {
                CHECK(writers[i](src.data,src.n,rows,LIMIT)==SHORT);
                canary(rows-16,12*src.n+32);
            }
            CHECK(whole(writers[i],src.data,src.n,rows,&metrics[i])==src.expected);
            CHECK(!memcmp(rows,expected,length));
            canary(rows-16,16);
            canary(rows+length,12*src.n+16-length);
        }
    }
    CHECK((~crc)==UINT32_C(0x7117e30e));
    for (int i=0;i<3;++i) {
        seen=metrics[i];
        CHECK(seen.calls==630 && seen.retries==49 && seen.parts==219 && seen.extra==17099589 &&
              seen.probes==3837 && seen.rebased==4335653 && seen.fallback==0);
    }
    controls(expected);
    free(expected);
}

static U pass(unsigned id) {
    U total=0;
    for (int j=0;j<FILES;++j) {
        const struct input src=items[j];
        if (id<3) total+=whole(writers[id],src.data,src.n,rows,NULL);
        else total+=counts[id-3](src.data,src.n);
    }
    return total;
}
static void measured(struct timing *t,unsigned id,int cpu) {
    const uint64_t c=now(CLOCK_THREAD_CPUTIME_ID),w=now(CLOCK_MONOTONIC_RAW);
    const uint64_t n=pass(id);
    t->wall=now(CLOCK_MONOTONIC_RAW)-w;
    t->cpu=now(CLOCK_THREAD_CPUTIME_ID)-c;
    t->tokens=n;
    t->id=id;
    CHECK(n==TOKENS && t->wall>0 && t->cpu>0 && sched_getcpu()==cpu);
}
int main(int argc,char **argv) {
    CHECK(argc==3);
    cpu_set_t avail,set;
    CPU_ZERO(&avail);
    CHECK(sched_getaffinity(0,sizeof(avail),&avail)==0);
    int cpu=-1;
    if (!strcmp(argv[1],"auto")) {
        for (int i=0;i<CPU_SETSIZE;++i) if (CPU_ISSET(i,&avail)) cpu=i;
    } else {
        cpu=(int)number(argv[1],CPU_SETSIZE-1);
    }
    const unsigned rotation=number(argv[2],5);
    CHECK(cpu>=0 && CPU_ISSET(cpu,&avail));
    CPU_ZERO(&set);
    CPU_SET(cpu,&set);
    CHECK(sched_setaffinity(0,sizeof(set),&set)==0 && sched_getcpu()==cpu);
    uint8_t *buf=inputs();
    B *space=malloc(12*LIMIT+32);
    CHECK(space!=NULL);
    rows=space+16;
    abi();
    struct timing samples[7][SLOTS];
    for (int j=0;j<SLOTS;++j) measured(&samples[0][j],(order[j]+rotation)%SLOTS,cpu);
    validate();
    for (unsigned b=0;b<SLOTS;++b)
        for (int j=0;j<SLOTS;++j)
            measured(&samples[b+1][j],(order[j]+rotation+b)%SLOTS,cpu);
    free(space);
    CHECK(munmap(buf,PACKED)==0);
    printf("{\"cpu\":%d,\"pid\":%d,\"rotation\":%u,\"files\":%d,\"bytes\":%d,\"tokens\":%d,"
           "\"guards\":19,\"edge_cases\":%u,\"input_checksum\":\"d7720d9830abf5e7\","
           "\"rows_crc32\":\"7117e30e\",\"output_bytes\":%d,\"abi_calls\":%u,\"retry_files\":%u,"
           "\"chunks\":%u,\"extra_input_bytes\":%u,\"lf_probes\":%u,\"rebased\":%u,\"fallback\":%u,"
           "\"records\":[",cpu,getpid(),rotation,FILES,SIZE,TOKENS,edge_cases,TOKENS*12,seen.calls,
           seen.retries,seen.parts,seen.extra,seen.probes,seen.rebased,seen.fallback);
    for (int b=0;b<=SLOTS;++b)
        for (int j=0;j<SLOTS;++j) {
            struct timing t=samples[b][j];
            printf("%s[%d,%d,\"%s\",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "]",
                b||j?",":"",b-1,j,labels[t.id],t.wall,t.cpu,t.tokens);
        }
    puts("]}");
    return ferror(stdout)?3:0;
}
