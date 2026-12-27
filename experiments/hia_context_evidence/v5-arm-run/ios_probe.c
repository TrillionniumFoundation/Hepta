// SDK link-only ABI witnesses. No entry point, UI, user device or installer.
typedef __UINT64_TYPE__ U;
#define BOTH(name,types,args) \
  extern U name types; \
  __attribute__((noinline)) U probe_##name types {volatile U result=name args; return result;}
BOTH(wsp_quality_gate,(U a,U b,U c,U d,U e,U f),(a,b,c,d,e,f))
BOTH(wsp_clock_select,(U a,U b,U c,U d),(a,b,c,d))
BOTH(wsp_local_fosd_select,(U a,U b,U c,U d,U e),(a,b,c,d,e))
BOTH(weighted,(U a,U b,U c,U d),(a,b,c,d))
BOTH(merge_bits,(U a,U b,U c),(a,b,c))
