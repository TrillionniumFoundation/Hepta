  legacy:u64 = call(v185,v191,v189) {"function":"older_schema"}
  missing:bool = compare.eq(legacy,v206)
  unmatched:bool = compare.eq(v205,v206)
  v207:bool = bool.and(unmatched,missing)
