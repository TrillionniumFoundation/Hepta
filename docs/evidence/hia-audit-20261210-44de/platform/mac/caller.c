
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#include <limits.h>
#include <sys/resource.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <mach-o/dyld.h>
#include <mach-o/getsect.h>
#define OBS __attribute__((section("__TEXT,__observer,regular,pure_instructions"),noinline))
static const uint8_t *payload;
static unsigned long payload_bytes;
static OBS void hex_payload(void) {
  for (unsigned long i=0;i<payload_bytes;i++) printf("%02x",payload[i]);
}
static OBS int begin_record(void) {
  if (sizeof(void*)!=8 || sizeof(long)!=8 || sizeof(size_t)!=8 || sizeof(bool)!=1) return 90;
  const struct mach_header_64 *h=(const struct mach_header_64*)_dyld_get_image_header(0);
  if (!h || h->magic!=MH_MAGIC_64 || h->cputype!=CPU_TYPE_ARM64 || h->filetype!=MH_EXECUTE) return 91;
  payload=getsectiondata(h,"__TEXT","__text",&payload_bytes);
  if (!payload || !payload_bytes || payload_bytes>16777216) return 92;
  mach_vm_address_t address=(mach_vm_address_t)payload;mach_vm_size_t size=0;
  vm_region_basic_info_data_64_t info;mach_msg_type_number_t count=VM_REGION_BASIC_INFO_COUNT_64;
  mach_port_t object=MACH_PORT_NULL;
  kern_return_t kr=mach_vm_region(mach_task_self(),&address,&size,VM_REGION_BASIC_INFO_64,
      (vm_region_info_t)&info,&count,&object);
  if (object!=MACH_PORT_NULL) mach_port_deallocate(mach_task_self(),object);
  if (kr!=KERN_SUCCESS || address>(uintptr_t)payload ||
      (uintptr_t)payload+payload_bytes>address+size ||
      info.protection!=(VM_PROT_READ|VM_PROT_EXECUTE)) return 93;
  struct rlimit cpu,core;
  if(getrlimit(RLIMIT_CPU,&cpu) || getrlimit(RLIMIT_CORE,&core) ||
      cpu.rlim_cur!=10 || cpu.rlim_max!=10 || core.rlim_cur!=0 || core.rlim_max!=0) return 94;
  printf("{\"machine\":\"arm64\",\"payload_bytes\":%lu,\"actual_protection\":%d,"
      "\"cpu_limit_seconds\":[10,10],\"core_limit_bytes\":[0,0],\"payload_before_hex\":\"",
      payload_bytes,info.protection);
  hex_payload();printf("\",");return 0;
}
static OBS void end_record(void) {printf(",\"payload_after_hex\":\"");hex_payload();printf("\"}\n");}

extern uint8_t transform(uint8_t);
OBS int main(void) {
 int failure=begin_record();if(failure)return failure;
 printf("\"results\":[");
 for(unsigned x=0;x<256;x++){
   uint8_t value=transform((uint8_t)x);
   if(x)printf(",");printf("%u",(unsigned)value);
   if(value!=(uint8_t)(x+7))return 95;
 }
 printf("]");end_record();return 0;
}
