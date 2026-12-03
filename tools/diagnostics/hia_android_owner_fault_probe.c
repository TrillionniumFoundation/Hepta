/* External failure-injection observer only; never linked into the HIA caller.
 * Executes the exact shipping ELF, stops its actual post-exec child, then
 * detaches it. No image, rlimit, native deadline or business byte is changed. */
#define _GNU_SOURCE
#include <sys/ptrace.h>
#include <sys/wait.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <signal.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static pid_t owner=-1,child=-1;
static int owner_reaped=0,child_detached=0,child_stopped=0;
static uint64_t began,killed_at,owner_end,child_gone_at;
static char limits_text[8192],cmdline_text[8192];
static uint64_t now(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(98);
 return (uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec;
}
static void pause_ms(void){struct timespec t={0,1000000};nanosleep(&t,0);}
static ssize_t read_proc(pid_t pid,const char *leaf,char *out,size_t capacity) {
 char path[128];snprintf(path,sizeof(path),"/proc/%ld/%s",(long)pid,leaf);
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return -1;
 size_t n=0;for(;;){if(n==capacity-1){close(fd);errno=EOVERFLOW;return -1;}
 ssize_t k=read(fd,out+n,capacity-1-n);if(k<0&&errno==EINTR)continue;
 if(k<0){close(fd);return -1;}if(!k)break;n+=(size_t)k;}
 close(fd);out[n]=0;return (ssize_t)n;
}
static int absent(pid_t pid) {
 char path[64];snprintf(path,sizeof(path),"/proc/%ld",(long)pid);
 struct stat s;if(!stat(path,&s))return 0;return errno==ENOENT;
}
static int field_int(const char *status,const char *name) {
 const char *p=strstr(status,name);if(!p)return -1;
 p+=strlen(name);return (int)strtol(p,0,10);
}
static int exact_child_args(const char *exe,ssize_t n) {
 size_t len=strlen(exe);return n>(ssize_t)(len+1+8)&&
  !memcmp(cmdline_text,exe,len)&&cmdline_text[len]==0&&
  !memcmp(cmdline_text+len+1,"--child",8);
}
static void note(const char *kind,int status,int event) {
 fprintf(stderr,"{\"diagnostic_event\":\"%s\",\"pid\":%ld,\"raw_status\":%d,\"ptrace_event\":%d,\"elapsed_ns\":%llu}\n",
 kind,(long)child,status,event,(unsigned long long)(now()-began));
 fflush(stderr);
}
static void failure_cleanup(const char *exe) {
 if(owner>0&&!owner_reaped)kill(owner,SIGKILL);
 if(child>0&&!absent(child)){
  ssize_t n=read_proc(child,"cmdline",cmdline_text,sizeof(cmdline_text));
  if(n>=0&&exact_child_args(exe,n))kill(child,SIGKILL);
 }
 uint64_t end=now()+1000000000ull;
 while(now()<end){int st;pid_t p=waitpid(-1,&st,__WALL|WNOHANG);
  if(p>0){if(p==owner&&(WIFEXITED(st)||WIFSIGNALED(st)))owner_reaped=1;
   else if(WIFSTOPPED(st))ptrace(PTRACE_CONT,p,0,(void *)(intptr_t)SIGKILL);
   continue;}
  if(p<0&&errno==ECHILD)break;pause_ms();
 }
}
int main(int argc,char **argv) {
 if(argc!=5||(strcmp(argv[1],"slow")&&strcmp(argv[1],"cancel")))return 97;
 int cancel=!strcmp(argv[1],"cancel"),failed=0,owner_status=-1;const char *reason="unknown";
 const char *exe=argv[2];began=now();
 owner=fork();
 if(owner<0)return 96;
 if(owner==0){
  if(ptrace(PTRACE_TRACEME,0,0,0))_exit(95);
  raise(SIGSTOP);char *args[]={argv[2],argv[3],argv[4],0};execv(exe,args);_exit(94);
 }
 int st=0;pid_t got;
 do {got=waitpid(owner,&st,WNOHANG);if(got==0)pause_ms();}
 while(got==0&&now()-began<500000000ull);
 if(got!=owner||!WIFSTOPPED(st)||WSTOPSIG(st)!=SIGSTOP){failed=1;reason="initial owned trace stop";goto done;}
 if(ptrace(PTRACE_SETOPTIONS,owner,0,(void *)(uintptr_t)(PTRACE_O_TRACEFORK|PTRACE_O_TRACECLONE|PTRACE_O_TRACEEXEC))||
    ptrace(PTRACE_CONT,owner,0,0)){failed=1;reason="owned trace options";goto done;}
 while(now()-began<5000000000ull) {
  got=waitpid(-1,&st,__WALL|WNOHANG);
  if(got<0){if(errno==EINTR)continue;if(errno!=ECHILD){failed=1;reason="diagnostic wait";break;}}
  if(got>0) {
   if(WIFEXITED(st)||WIFSIGNALED(st)) {
    if(got==owner){owner_reaped=1;owner_status=st;owner_end=now();}
    else if(got==child&&!child_detached){failed=1;reason="child exited before detached stop";break;}
   } else if(WIFSTOPPED(st)) {
    unsigned event=(unsigned)st>>16;int sig=WSTOPSIG(st);
    if(got==owner&&(event==PTRACE_EVENT_FORK||event==PTRACE_EVENT_CLONE)) {
     unsigned long created=0;
     if(child>0||ptrace(PTRACE_GETEVENTMSG,owner,0,&created)||!created){failed=1;reason="exact single native child";break;}
     child=(pid_t)created;note("native-child-created",st,event);
     if(ptrace(PTRACE_CONT,owner,0,0)){failed=1;reason="resume exact owner";break;}
    } else if(got==child&&event==PTRACE_EVENT_EXEC) {
     ssize_t n=read_proc(child,"cmdline",cmdline_text,sizeof(cmdline_text));
     char status[8192];
     if(n<0||!exact_child_args(exe,n)||read_proc(child,"status",status,sizeof(status))<0||
        field_int(status,"PPid:")!=owner||read_proc(child,"limits",limits_text,sizeof(limits_text))<0){
      failed=1;reason="exact child image and parent";break;}
     unsigned long long a=0,b=0;char *cp=strstr(limits_text,"Max cpu time");
     char *ap=strstr(limits_text,"Max address space");
     char *co=strstr(limits_text,"Max core file size");
     if(!cp||sscanf(cp,"Max cpu time %llu %llu",&a,&b)!=2||a!=2||b!=2||
        !ap||sscanf(ap,"Max address space %llu %llu",&a,&b)!=2||a!=268435456||b!=268435456||
        !co||sscanf(co,"Max core file size %llu %llu",&a,&b)!=2||a||b){
      failed=1;reason="original actual child limits";break;}
     /* A signal supplied at an exec event-stop can be ignored. Deliver a
      * real SIGSTOP first, wait for its signal-delivery-stop, and detach
      * with that exact signal. The kernel then owns an ordinary group stop. */
     if(kill(child,SIGSTOP)||ptrace(PTRACE_CONT,child,0,0)){failed=1;reason="request real child signal stop";break;}
     uint64_t delivery_by=now()+100000000ull;int delivery_status=0;pid_t delivered=0;
     do {
      delivered=waitpid(child,&delivery_status,__WALL|WNOHANG);
      if(delivered<0&&errno==EINTR){delivered=0;continue;}
      if(delivered!=0)break;pause_ms();
     } while(now()<delivery_by);
     if(delivered!=child||!WIFSTOPPED(delivery_status)||WSTOPSIG(delivery_status)!=SIGSTOP||
        ((unsigned)delivery_status>>16)!=0){failed=1;reason="exact child SIGSTOP delivery stop";break;}
     note("real-child-SIGSTOP-delivery-stop",delivery_status,0);
     if(ptrace(PTRACE_DETACH,child,0,(void *)(intptr_t)SIGSTOP)){failed=1;reason="detach actual child with stop";break;}
     child_detached=1;uint64_t stop_by=now()+100000000ull;
     do {
      if(read_proc(child,"status",status,sizeof(status))>=0&&field_int(status,"TracerPid:")==0&&
         field_int(status,"PPid:")==owner&&strstr(status,"State:\tT (stopped)")){child_stopped=1;break;}
      pause_ms();
     } while(now()<stop_by);
     if(!child_stopped){failed=1;reason="actual detached SIGSTOP not observed";break;}
     note("child-detached-kernel-stopped",st,event);
     if(cancel){killed_at=now();if(kill(owner,SIGKILL)){failed=1;reason="cancel exact owner";break;}
      note("only-owner-killed",0,0);}
    } else {
     int deliver=(sig==SIGTRAP||sig==SIGSTOP)?0:sig;
     if(ptrace(PTRACE_CONT,got,0,(void *)(intptr_t)deliver)){failed=1;reason="resume observed tracee";break;}
    }
   }
  }
  if(child_detached&&absent(child)&&!child_gone_at)child_gone_at=now();
  if(owner_reaped&&child_gone_at)break;
  if(cancel&&killed_at&&now()-killed_at>250000000ull){failed=1;reason="cancelled owner or child outlived 250ms observation";break;}
  pause_ms();
 }
 if(!failed) {
  if(!owner_reaped||!child_detached||!child_stopped||!child_gone_at){failed=1;reason="complete owner child termination";}
  else if(cancel&&(!WIFSIGNALED(owner_status)||WTERMSIG(owner_status)!=SIGKILL)){failed=1;reason="owner cancellation exit";}
  else if(cancel&&child_gone_at-killed_at>250000000ull){failed=1;reason="parent death cleanup ceiling";}
  else if(!cancel&&(!WIFEXITED(owner_status)||WEXITSTATUS(owner_status)!=125)){failed=1;reason="timed out owner exit";}
  else reason="complete";
 }
done:
 if(failed)failure_cleanup(exe);
 fprintf(stderr,"{\"diagnostic\":\"%s\",\"status\":\"%s\",\"reason\":\"%s\",\"owner_pid\":%ld,\"child_pid\":%ld,"
  "\"owner_reaped\":%s,\"child_detached_before_timeout\":%s,\"child_kernel_stopped\":%s,\"original_limits_observed\":%s,"
  "\"only_owner_externally_killed\":%s,\"owner_raw_status\":%d,\"elapsed_ns\":%llu,\"cancellation_to_child_absence_ns\":%llu,"
  "\"owner_absent\":%s,\"child_absent\":%s}\n",
  argv[1],failed?"FAIL":"PASS",reason,(long)owner,(long)child,owner_reaped?"true":"false",
  child_detached?"true":"false",child_stopped?"true":"false",child_detached?"true":"false",
  cancel&&killed_at?"true":"false",owner_status,(unsigned long long)(now()-began),
  (unsigned long long)(cancel&&child_gone_at>=killed_at?child_gone_at-killed_at:0),
  absent(owner)?"true":"false",child>0&&absent(child)?"true":"false");
 fflush(stderr);
 return failed?1:0;
}
