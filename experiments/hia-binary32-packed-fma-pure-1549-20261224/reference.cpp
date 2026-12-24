#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
static uint32_t one(uint32_t a,uint32_t b,uint32_t c){float v=std::fma(std::bit_cast<float>(a),std::bit_cast<float>(b),std::bit_cast<float>(c));return std::isnan(v)?UINT32_C(0x7fc00000):std::bit_cast<uint32_t>(v);}
int main(){uint64_t x[3];while(std::fread(x,8,3,stdin)==3){uint64_t v=(uint64_t)one(x[0],x[1],x[2])|((uint64_t)one(x[0]>>32,x[1]>>32,x[2]>>32)<<32);if(std::fwrite(&v,8,1,stdout)!=1)return 2;}return std::feof(stdin)?0:3;}
