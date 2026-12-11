
#include <stdint.h>
#include <stdio.h>
extern uint8_t transform(uint8_t);
int main(void) {
 printf("{\"results\":[");
 for(unsigned x=0;x<256;x++){
  uint8_t value=transform((uint8_t)x);
  if(x)printf(",");printf("%u",(unsigned)value);
  if(value!=(uint8_t)(x+7))return 95;
 }
 printf("]}\n");return 0;
}
