#include <cstdint>
extern "C" std::uint64_t mixed(std::uint64_t raw_x,std::uint64_t raw_y,std::uint64_t z) {
  auto x=static_cast<std::uint8_t>(raw_x); auto y=static_cast<std::uint32_t>(raw_y);
  auto x32=static_cast<std::uint32_t>(x); auto sum=static_cast<std::uint32_t>(y+x32);
#if COND_GE
  bool condition=x32>=y;
#else
  bool condition=x32<y;
#endif
  return z+(condition?static_cast<std::uint64_t>(sum):static_cast<std::uint64_t>(x));
}
