#include <cstdint>
using U=std::uint64_t;
extern "C" U sum_2(U a,U b){return a+b;}
extern "C" U sum_8(U a,U b,U c,U d,U e,U f,U g,U h){return a+b+c+d+e+f+g+h;}
extern "C" U affine17(U a,U b){return a*U(17)+b;}
extern "C" U branch_mix(U a,U b){return a<b ? a+b : a-b;}
extern "C" U edge_swap(U a,U b,U n){while(n!=0){U t=a;a=b;b=t;n-=U(1);}return a*U(1000)+b;}
