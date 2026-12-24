#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
int main(){uint64_t x[3];while(std::fread(x,8,3,stdin)==3){double a=std::bit_cast<double>(x[0]),b=std::bit_cast<double>(x[1]),c=std::bit_cast<double>(x[2]);double r=std::fma(a,b,c);uint64_t v=std::isnan(r)?UINT64_C(0x7ff8000000000000):std::bit_cast<uint64_t>(r);if(std::fwrite(&v,8,1,stdout)!=1)return 2;}return std::feof(stdin)?0:3;}
