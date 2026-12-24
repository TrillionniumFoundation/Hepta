#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
int main(){uint64_t x[2];size_t n;while((n=std::fread(x,8,2,stdin))==2){uint64_t out[8];unsigned k=0;if(x[0]==0){for(int m=0;m<4;m++){float a=(m&1)?static_cast<float>(std::bit_cast<int64_t>(x[1])):static_cast<float>(x[1]);if(m&2)a=std::ldexp(a,-32);out[k++]=std::bit_cast<uint32_t>(a);}}else{float a=std::bit_cast<float>(static_cast<uint32_t>(x[1]));for(int m=0;m<4;m++){uint64_t st=0,v=0;if(std::isnan(a))st=1;else if(std::isinf(a))st=2;else{float y=std::nearbyint((m&2)?std::ldexp(a,32):a);if(m&1){if(y>=-0x1p63f&&y<0x1p63f)v=std::bit_cast<uint64_t>(static_cast<int64_t>(y));else st=3;}else if(y>=0&&y<0x1p64f)v=static_cast<uint64_t>(y);else st=3;}out[k++]=st;out[k++]=v;}}if(std::fwrite(out,8,k,stdout)!=k)return 2;}return n||ferror(stdin)?1:0;}
