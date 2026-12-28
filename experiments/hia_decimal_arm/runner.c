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
typedef U parser(const B *,U,const B *,U,B *,U);
extern parser hia_decimal,cpp_decimal,rust_decimal,hia_stock,cpp_checked,rust_checked;
static parser *const fns[]={hia_decimal,cpp_decimal,rust_decimal,hia_stock,cpp_checked,rust_checked};
static const char *const labels[]={"hia_decimal","cpp_decimal","rust_decimal","hia_stock","cpp_checked","rust_checked"};
static const unsigned order[]={0,1,5,2,4,3};
enum { FILES=411, SIZE=50109325, PACKED=SIZE+FILES*8+4, TOKENS=16664705, LIMIT=1<<20, SLOTS=6,
       DECIMALS=389270, DIGITS=1488384, MAX_ROWS=3992 };
#define INVALID UINT32_MAX
#define SHORT (UINT32_MAX-1)
struct input { const B *data; W n,expected; };
struct timing { U wall,cpu,tokens; unsigned id; };
struct batch { const B *spans; W size; };
static struct input items[FILES];
static struct batch batches[FILES];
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
static int letter(B c) { return (unsigned)((c|32)-'a')<26 || c=='_'; }
static int digit(B c) { return (unsigned)(c-'0')<10; }

// Independent untimed extraction of all kind-2 spans. Whitespace, strings
// and identifiers containing digits are consumed by the lexical grammar.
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

// Untimed oracle uses a wider integer and the mathematical bound.
static void reference(const B *p,W n,W a,W b,B *out) {
    W valid=a<b && b<=n && b-a<=20 && (b-a==1 || p[a]!='0');
    __uint128_t value=0;
    for (W i=a;valid && i<b;++i) {
        if (!digit(p[i])) { valid=0; break; }
        value=value*10+(p[i]-'0');
    }
    valid=valid && value<=UINT64_MAX;
    U v=valid ? (U)value : 0;
    memcpy(out,&valid,4);
    memcpy(out+4,&v,8);
}

static B *prepare(void) {
    B *all=mmap(NULL,8*DECIMALS,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    CHECK(all!=MAP_FAILED);
    W total=0,digits=0,nonempty=0,max=0;
    for (int j=0;j<FILES;++j) {
        struct input x=items[j];
        W pos=0,first=total,count=0;
        while (pos<x.n) {
            struct row t=next(x.data,x.n,pos);
            CHECK(t.kind!=INVALID);
            if (!t.kind) break;
            CHECK(t.end>pos && t.end<=x.n);
            pos=t.end;
            ++count;
            if (t.kind==2) {
                CHECK(total<DECIMALS);
                memcpy(all+8*total,&t.begin,4);
                memcpy(all+8*total+4,&t.end,4);
                ++total;
                digits+=t.end-t.begin;
            }
        }
        CHECK(count==x.expected);
        W n=total-first;
        if (n) ++nonempty;
        if (n>max) max=n;
        batches[j]=(struct batch){all+8*first,n*8};
    }
    CHECK(total==DECIMALS && digits==DIGITS && max==MAX_ROWS && nonempty==404);
    CHECK(mprotect(all,8*DECIMALS,PROT_READ)==0);
    return all;
}

static void canary(const B *p,W n) {
    for (W i=0;i<n;++i) CHECK(p[i]==0x9e);
}

static void abi(void) {
    B *b=malloc(LIMIT);
    CHECK(b!=NULL);
    for (int j=0;j<SLOTS;++j) {
        parser *fn=fns[j];
        B *top=(B*)UINTPTR_MAX;
        memset(b,0x9e,LIMIT);
        memcpy(b,"12",2);
        const W pair[]={0,2};
        memcpy(b+2,pair,8);
        CHECK(fn(NULL,0,NULL,0,NULL,0)==0);
        CHECK(fn(NULL,1,NULL,0,NULL,0)==UINT64_C(2)<<32);
        CHECK(fn(NULL,LIMIT+1,NULL,0,NULL,0)==UINT64_C(1)<<32);
        CHECK(fn(top,1,NULL,0,NULL,0)==UINT64_C(3)<<32);
        CHECK(fn(NULL,0,NULL,1,NULL,0)==UINT64_C(2)<<32);
        CHECK(fn(NULL,0,NULL,LIMIT+1,NULL,0)==UINT64_C(1)<<32);
        CHECK(fn(NULL,0,top,1,NULL,0)==UINT64_C(3)<<32);
        CHECK(fn(NULL,0,NULL,0,NULL,1)==UINT64_C(2)<<32);
        CHECK(fn(NULL,0,NULL,0,NULL,LIMIT+1)==UINT64_C(1)<<32);
        CHECK(fn(NULL,0,NULL,0,top,1)==UINT64_C(3)<<32);
        CHECK(fn(NULL,1,NULL,LIMIT+1,NULL,1)==UINT64_C(2)<<32);
        CHECK(fn(b,2,b+2,8,b,12)==UINT64_C(4)<<32);
        CHECK(fn(b,2,b+2,8,b+9,12)==UINT64_C(4)<<32);
        CHECK(fn(b,2,b+2,8,b+1,1)==UINT64_C(4)<<32);
        CHECK(fn(b,2,b+2,8,b,0)==SHORT);
        CHECK(fn(b,2,b+2,7,b+10,12)==INVALID);
        CHECK(fn(b,2,b,8,b+10,11)==SHORT);
        CHECK(fn(NULL,0,b,LIMIT,NULL,0)==SHORT);
        CHECK(fn(b,2,b+2,1,NULL,0)==INVALID);
        canary(b+10,LIMIT-10);
        CHECK(!memcmp(b,"12",2) && !memcmp(b+2,pair,8));
        CHECK(fn(b,2,b+2,8,b+10,12)==1);
        CHECK(word(b+10)==1 && word(b+14)==12 && word(b+18)==0);
        canary(b+22,LIMIT-22);
        CHECK(!memcmp(b,"12",2) && !memcmp(b+2,pair,8));
    }
    free(b);
}

static void edge(const B *p,W n,W a,W b) {
    B expected[12],buf[64],pair[9];
    memcpy(pair+1,&a,4);
    memcpy(pair+5,&b,4);
    reference(p,n,a,b,expected);
    for (W j=0;j<SLOTS;++j) {
        memset(buf,0x9e,sizeof(buf));
        CHECK(fns[j](p,n,pair+1,8,buf+15,11)==SHORT);
        canary(buf,sizeof(buf));
        CHECK(fns[j](p,n,pair+1,8,buf+15,13)==1);
        CHECK(!memcmp(buf+15,expected,12));
        canary(buf,15);
        canary(buf+27,sizeof(buf)-27);
    }
    ++edge_cases;
}

static void controls(void) {
    static const char *const patterns[]={"1","10","999","1000000000000000000","18446744073709551615","100000000000000000000"};
    for (W j=0;j<sizeof(patterns)/sizeof(*patterns);++j) {
        B sample[24];
        W n=(W)strlen(patterns[j]);
        for (W pos=0;pos<n;++pos) {
            memcpy(sample,patterns[j],n);
            for (W v=0;v<256;++v) {
                sample[pos]=(B)v;
                edge(sample,n,0,n);
            }
        }
    }
    const B *s=(const B*)"18446744073709551616";
    edge(s,20,0,20);
    edge(s,20,2,1);
    edge(s,20,0,0);
    edge(s,20,0,21);
    edge(s,20,UINT32_MAX,0);
    edge(s,20,0,UINT32_MAX);
    edge((const B*)"00",2,0,2);
    edge(NULL,0,0,0);
    CHECK(edge_cases==16904);
}

static void validate(const B *all) {
    W lut[256];
    for (W k=0;k<256;++k) {
        W v=k;
        for (W bit=0;bit<8;++bit) v=(v>>1)^((v&1)?0xedb88320u:0u);
        lut[k]=v;
    }
    W crc=UINT32_MAX,spans_crc=UINT32_MAX,rejected=0;
    for (W i=0;i<8*DECIMALS;++i) spans_crc=lut[(spans_crc^all[i])&255]^(spans_crc>>8);
    B *expected=malloc(12*MAX_ROWS);
    CHECK(expected!=NULL);
    for (int j=0;j<FILES;++j) {
        struct input x=items[j];
        struct batch batch=batches[j];
        W count=batch.size/8,length=count*12;
        CHECK(count<=MAX_ROWS);
        for (W i=0;i<count;++i) {
            const B *row=batch.spans+8*i;
            reference(x.data,x.n,word(row),word(row+4),expected+12*i);
            if (!word(expected+12*i)) ++rejected;
        }
        for (W i=0;i<length;++i) crc=lut[(crc^expected[i])&255]^(crc>>8);
        for (int i=0;i<SLOTS;++i) {
            memset(rows-16,0x9e,12*MAX_ROWS+32);
            if (length) {
                CHECK(fns[i](x.data,x.n,batch.spans,batch.size,rows,length-1)==SHORT);
                canary(rows-16,12*MAX_ROWS+32);
            }
            CHECK(fns[i](x.data,x.n,batch.spans,batch.size,rows,length)==count);
            CHECK(!memcmp(rows,expected,length));
            canary(rows-16,16);
            canary(rows+length,12*MAX_ROWS+16-length);
        }
    }
    CHECK(rejected==0 && (~crc)==UINT32_C(0x0c137a88) && (~spans_crc)==UINT32_C(0x5c386788));
    free(expected);
    controls();
}

static U pass(unsigned id) {
    U total=0;
    for (int j=0;j<FILES;++j) {
        struct input x=items[j];
        struct batch batch=batches[j];
        total+=fns[id](x.data,x.n,batch.spans,batch.size,rows,12*(batch.size/8));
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
    CHECK(n==DECIMALS && t->wall>0 && t->cpu>0 && sched_getcpu()==cpu);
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
    U start=now(CLOCK_MONOTONIC_RAW);
    uint8_t *buf=inputs();
    U loaded=now(CLOCK_MONOTONIC_RAW);
    B *all=prepare();
    U prepared=now(CLOCK_MONOTONIC_RAW);
    B *space=malloc(12*MAX_ROWS+32);
    CHECK(space!=NULL);
    rows=space+16;
    struct timing samples[7][SLOTS];
    for (int j=0;j<SLOTS;++j) measured(&samples[0][j],(order[j]+rotation)%SLOTS,cpu);
    abi();
    validate(all);
    for (unsigned b=0;b<SLOTS;++b)
        for (int j=0;j<SLOTS;++j)
            measured(&samples[b+1][j],(order[j]+rotation+b)%SLOTS,cpu);
    free(space);
    CHECK(munmap(buf,PACKED)==0);
    CHECK(munmap(all,8*DECIMALS)==0);
    printf("{\"cpu\":%d,\"pid\":%d,\"rotation\":%u,\"files\":%d,\"bytes\":%d,\"tokens\":%d,"
           "\"guards\":20,\"edge_cases\":%u,\"input_checksum\":\"d7720d9830abf5e7\","
           "\"rows_crc32\":\"0c137a88\",\"spans_crc32\":\"5c386788\",\"output_bytes\":%d,"
           "\"decimal_rows\":%d,\"digit_bytes\":%d,\"nonempty_files\":404,\"max_rows\":%d,\"rejected\":0,"
           "\"load_ns\":%" PRIu64 ",\"prepare_ns\":%" PRIu64 ",\"records\":[",cpu,getpid(),rotation,FILES,
           SIZE,TOKENS,edge_cases,DECIMALS*12,DECIMALS,DIGITS,MAX_ROWS,loaded-start,prepared-loaded);
    for (int b=0;b<=SLOTS;++b)
        for (int j=0;j<SLOTS;++j) {
            struct timing t=samples[b][j];
            printf("%s[%d,%d,\"%s\",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "]",
                b||j?",":"",b-1,j,labels[t.id],t.wall,t.cpu,t.tokens);
        }
    puts("]}");
    return ferror(stdout)?3:0;
}
