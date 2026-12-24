#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
uint32_t canon(float v){return std::isnan(v)?0x7fc00000u:std::bit_cast<uint32_t>(v);}
int main(){uint32_t x[2];size_t n;while((n=std::fread(x,4,2,stdin))==2){float a=std::bit_cast<float>(x[0]),b=std::bit_cast<float>(x[1]);uint32_t r[3]={canon(a/b),canon(std::sqrt(a)),canon(std::sqrt(b))};if(std::fwrite(r,4,3,stdout)!=3)return 2;}return n||ferror(stdin)?1:0;}
