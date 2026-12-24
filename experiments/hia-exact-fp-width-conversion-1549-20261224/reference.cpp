#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
int main(){uint64_t x[2];size_t n;while((n=std::fread(x,8,2,stdin))==2){uint64_t r;if(x[0]==32){float a=std::bit_cast<float>(static_cast<uint32_t>(x[1]));r=std::isnan(a)?0x7ff8000000000000ULL:std::bit_cast<uint64_t>(static_cast<double>(a));}else if(x[0]==64){double a=std::bit_cast<double>(x[1]);r=std::isnan(a)?0x7fc00000u:std::bit_cast<uint32_t>(static_cast<float>(a));}else return 2;if(std::fwrite(&r,8,1,stdout)!=1)return 3;}return n||ferror(stdin)?1:0;}
