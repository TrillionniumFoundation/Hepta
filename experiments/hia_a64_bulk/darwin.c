/* ABI adapter for four fixed, directly emitted HIA AArch64 owners.
   Start in the normalized-arguments child continuation. */
#define _DARWIN_C_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

typedef uint64_t word;
typedef unsigned char byte;
typedef word owner(const byte *,word,byte *,word,byte *,word);
#include "owners.h"

enum { STATE=384<<20, CHILD=240<<20, B=325<<20, MAX=1048576 };
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"refused %d errno=%d\n",__LINE__,errno); _exit(77); } } while(0)
static void bytes(const void *src,size_t n) { CHECK(fwrite(src,1,n,stdout)==n); }
static void loaded(void) {
    for(size_t i=0;i<sizeof(owners)/sizeof(*owners);i++)
        bytes((const void *)(uintptr_t)owners[i].fn,owners[i].size);
}
static word stamp(void) {
    struct timespec t;
    CHECK(!clock_gettime(CLOCK_MONOTONIC,&t));
    return (word)t.tv_sec*1000000000+t.tv_nsec;
}
static byte *slot(byte *w,word offset,word size) {
    CHECK(offset>=B && offset<=329u<<20 && size<=65536 && offset+size<=329u<<20);
    return w+offset;
}
static int fd(word n) { CHECK(n>=3 && n<65536); return (int)n; }
static const char *name(byte *w,word at) {
    const char *p=(const char *)slot(w,at,160);
    CHECK(memchr(p,0,160));
    CHECK(!strcmp(p,"..")||!strcmp(p,".")||!strcmp(p,"publication.lock")||
          ((!strncmp(p,"blob-",5)||!strncmp(p,"stage-",6)||!strncmp(p,"page-",5))&&!strchr(p,'/')));
    return p;
}
static word issue(word *q,byte *w,word *stats) {
    word id=q[0],a=q[1],b=q[2],c=q[3],d=q[4];
    long rc=-1;
    stats[3]++;
    if(id==174) return getuid();
    switch (id) {
        case 56: {
            const char *p=name(w,b);
            int flags=O_CLOEXEC|O_NOFOLLOW;
            CHECK(c==559104||c==559297||c==573440);
            if(c==559297) {
                CHECK(!strncmp(p,"stage-",6) && d==0400);
                flags|=O_WRONLY|O_CREAT|O_EXCL|O_NONBLOCK;
            } else flags|=O_RDONLY|(c==573440?O_DIRECTORY:O_NONBLOCK);
            if(a==(word)-100) {
                CHECK(c==573440 && !strcmp(p,".."));
                rc=openat(AT_FDCWD,p,flags,0);
            } else {
                CHECK(strcmp(p,".."));
                rc=openat(fd(a),p,flags,(mode_t)d);
            }
            break;
        }
        case 57: rc=close(fd(a));break;
        case 32: CHECK(b==2);rc=flock(fd(a),LOCK_EX);break;
        case 38:
            CHECK(a==c && !strncmp(name(w,b),"stage-",6) && !strncmp(name(w,d),"page-",5));
            rc=renameat(fd(a),name(w,b),fd(c),name(w,d));break;
        case 63: rc=read(fd(a),slot(w,b,c),c);break;
        case 64: CHECK(c<=8);rc=write(fd(a),slot(w,b,c),c);break;
        case 82: stats[18]++;rc=fsync(fd(a));break;
        case 113: {
            struct timespec t;
            CHECK(a==1);
            rc=clock_gettime(CLOCK_MONOTONIC,&t);
            if(!rc) {
                word values[2]={t.tv_sec,t.tv_nsec};
                memcpy(slot(w,b,16),values,16);
            }
            break;
        }
        case 79:
        case 80: {
            struct stat s;
            if(id==80) rc=fstat(fd(a),&s);
            else {
                CHECK(d==256);
                rc=fstatat(fd(a),name(w,b),&s,AT_SYMLINK_NOFOLLOW);
            }
            if(!rc) {
                word fields[8]={(uint32_t)s.st_dev,s.st_ino,s.st_mode|((word)s.st_nlink<<32),
                    s.st_uid|((word)s.st_gid<<32),0,0,s.st_size,0};
                memcpy(slot(w,id==80?b:c,64),fields,64);
            }
            break;
        }
        default: CHECK(0);
    }
    if(rc>=0) return (word)rc;
    if(errno==ENOENT) return (word)-2;
    if(errno==EINTR) return (word)-4;
    if(errno==EEXIST) return (word)-17;
    CHECK(0);
    return 0;
}
static word invoke(owner *f,word *q,byte *w) {
    for(int i=0;i<6;i+=2) {
        CHECK(q[i]<=STATE && q[i+1]<=STATE-q[i]);
        for(int j=0;j<i;j+=2)
            CHECK(!q[i+1]||!q[j+1]||q[j]+q[j+1]<=q[i]||q[i]+q[i+1]<=q[j]);
    }
    return f(w+q[0],q[1],w+q[2],q[3],w+q[4],q[5]);
}
int main(int argc,char **argv) {
    CHECK(argc==2 && (!strcmp(argv[1],"stop")||!strcmp(argv[1],"run")));
    int stop=!strcmp(argv[1],"stop");
    byte *w=mmap(NULL,STATE+4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0);
    CHECK(w!=MAP_FAILED);
    word *m=(word *)w,*q=(word *)(w+STATE),stats[20]={0};
    size_t n=fread(w+(278u<<20),1,2049,stdin);
    CHECK(n>0 && n<=2048 && feof(stdin) && !ferror(stdin));
    memcpy(w+(279u<<20),w+(278u<<20),n);
    memcpy(w+270000000,catalog,64);
    m[264/8]=3;m[456/8]=1;m[512/8]=3;m[520/8]=4;m[528/8]=20;
    for(int i=14;i<=15;i++) {
        m[4096+2*i]=(264+i)<<20;
        m[4096+2*i+1]=n;
    }
    m[4096+62]=270000000;m[4096+63]=64;
    loaded();
    word start=stamp();
    for(int i=0;i<32000;i++) {
        word rc=h14(w,0,w+STATE,128,w,STATE);
        if(rc==1) m[1]=issue(q,w,stats);
        else if(rc==3) {
            CHECK(q[0] && q[0]<=65536 && w[131072]<=2);
            stats[4+w[131072]]++;
            m[1]=h12(w+131072,q[0],w+196608,32,w+200704,4096);
        } else if(rc==4) {
            stats[7]++;
            m[1]=invoke(h8,q,w);
        } else if(rc==5) {
            CHECK(q[0]==8);stats[8]++;
            m[1]=invoke(h13,q+1,w);
        } else if(rc==7 && m[0]==44) {
            if(stop) { stats[2]=1;break; }
            m[1]=0;
        } else if(rc==6 && m[0]==4 && m[2]==3) {
            stats[0]=m[624/8];break;
        } else CHECK(0);
    }
    stats[1]=stamp()-start;
    CHECK(stats[2]==(word)stop && (stop?stats[0]==0:stats[0]>0) && stats[0]<=MAX);
    memcpy(stats+9,w+B+640,72);
    stats[19]=m[0];
    bytes(stats,sizeof(stats));bytes(w+CHILD,stats[0]);loaded();
    CHECK(!fflush(stdout));
    return 0;
}
