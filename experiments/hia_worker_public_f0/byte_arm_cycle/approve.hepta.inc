fn f19(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  max:usize = const() {"value":8388608}
  fits:bool = compare.le(n,max)
  branch fits envelope(src,dst,tmp) reject()
block envelope(body:readbuf,result:mutbuf,arena:mutbuf)
  pad1:usize = const() {"value":8}
  word1:u64 = buffer.load.u64.le(body,pad1)
  pad2:usize = const() {"value":16}
  word2:u64 = buffer.load.u64.le(body,pad2)
  totalpad2:u64 = bit.or(word2,word1)
  pad3:usize = const() {"value":24}
  word3:u64 = buffer.load.u64.le(body,pad3)
  totalpad3:u64 = bit.or(word3,totalpad2)
  pad4:usize = const() {"value":32}
  word4:u64 = buffer.load.u64.le(body,pad4)
  totalpad4:u64 = bit.or(word4,totalpad3)
  pad5:usize = const() {"value":40}
  word5:u64 = buffer.load.u64.le(body,pad5)
  totalpad5:u64 = bit.or(word5,totalpad4)
  pad6:usize = const() {"value":48}
  word6:u64 = buffer.load.u64.le(body,pad6)
  totalpad6:u64 = bit.or(word6,totalpad5)
  pad7:usize = const() {"value":56}
  word7:u64 = buffer.load.u64.le(body,pad7)
  totalpad7:u64 = bit.or(word7,totalpad6)
  zero:u64 = const() {"value":0}
  reserved:bool = compare.eq(totalpad7,zero)
  branch reserved check(body,result,arena) reject()
block reject()
  error:u32 = const() {"value":4294967295}
  ret(error)
block check(data:readbuf,buf:mutbuf,scratch:mutbuf)
  hashed:u32 = call(data,buf,scratch) {"function":"f1"}
  need:u32 = const() {"value":32}
  valid:bool = compare.eq(hashed,need)
  branch valid check0(data,buf) reject()
block check0(input0:readbuf,hash0:mutbuf)
  digest0_0:u64 = const() {"value":18108928806541788368}
  digest0_1:u64 = const() {"value":17548018505947546168}
  digest0_2:u64 = const() {"value":4428638381333807327}
  digest0_3:u64 = const() {"value":9486994609892795271}
  digest0_r:u64 = call(hash0,digest0_0,digest0_1,digest0_2,digest0_3) {"function":"f6"}
  one0:u64 = const() {"value":1}
  match0:bool = compare.eq(digest0_r,one0)
  branch match0 capacity0(input0,hash0) check1(input0,hash0)
block capacity0(x0:readbuf,y0:mutbuf)
  room0:usize = buffer.len(y0)
  total0:usize = const() {"value":374322}
  fits0:bool = compare.ge(room0,total0)
  branch fits0 emit0(x0,y0) reject()
block emit0(s0:readbuf,t0:mutbuf)
  dest0_0:usize = const() {"value":0}
  at0_0:usize = const() {"value":80}
  n0_0:usize = const() {"value":1863}
  _ = buffer.copy_range(t0,s0,dest0_0,at0_0,n0_0)
  dest0_1:usize = const() {"value":1863}
  at0_1:usize = const() {"value":12482}
  n0_1:usize = const() {"value":363815}
  _ = buffer.copy_range(t0,s0,dest0_1,at0_1,n0_1)
  dest0_2:usize = const() {"value":365678}
  at0_2:usize = const() {"value":1959}
  n0_2:usize = const() {"value":8644}
  _ = buffer.copy_range(t0,s0,dest0_2,at0_2,n0_2)
  result0:u32 = const() {"value":374322}
  ret(result0)
block check1(input1:readbuf,hash1:mutbuf)
  digest1_0:u64 = const() {"value":13043602395673208676}
  digest1_1:u64 = const() {"value":6841694835356268538}
  digest1_2:u64 = const() {"value":13364029371168982489}
  digest1_3:u64 = const() {"value":7016961604460904713}
  digest1_r:u64 = call(hash1,digest1_0,digest1_1,digest1_2,digest1_3) {"function":"f6"}
  one1:u64 = const() {"value":1}
  match1:bool = compare.eq(digest1_r,one1)
  branch match1 capacity1(input1,hash1) check2(input1,hash1)
block capacity1(x1:readbuf,y1:mutbuf)
  room1:usize = buffer.len(y1)
  total1:usize = const() {"value":504702}
  fits1:bool = compare.ge(room1,total1)
  branch fits1 emit1(x1,y1) reject()
block emit1(s1:readbuf,t1:mutbuf)
  dest1_0:usize = const() {"value":0}
  at1_0:usize = const() {"value":622}
  n1_0:usize = const() {"value":72284}
  _ = buffer.copy_range(t1,s1,dest1_0,at1_0,n1_0)
  dest1_1:usize = const() {"value":72284}
  at1_1:usize = const() {"value":109351}
  n1_1:usize = const() {"value":397089}
  _ = buffer.copy_range(t1,s1,dest1_1,at1_1,n1_1)
  dest1_2:usize = const() {"value":469373}
  at1_2:usize = const() {"value":73464}
  n1_2:usize = const() {"value":35329}
  _ = buffer.copy_range(t1,s1,dest1_2,at1_2,n1_2)
  result1:u32 = const() {"value":504702}
  ret(result1)
block check2(input2:readbuf,hash2:mutbuf)
  digest2_0:u64 = const() {"value":8673092913591762577}
  digest2_1:u64 = const() {"value":2601163954559766590}
  digest2_2:u64 = const() {"value":7383160126265879264}
  digest2_3:u64 = const() {"value":13026528532405390235}
  digest2_r:u64 = call(hash2,digest2_0,digest2_1,digest2_2,digest2_3) {"function":"f6"}
  one2:u64 = const() {"value":1}
  match2:bool = compare.eq(digest2_r,one2)
  branch match2 capacity2(input2,hash2) check3(input2,hash2)
block capacity2(x2:readbuf,y2:mutbuf)
  room2:usize = buffer.len(y2)
  total2:usize = const() {"value":1808465}
  fits2:bool = compare.ge(room2,total2)
  branch fits2 emit2(x2,y2) reject()
block emit2(s2:readbuf,t2:mutbuf)
  offset2_0_0:usize = const() {"value":0}
  word2_0_0:u64 = const() {"value":3544421156343859528}
  _ = buffer.store.u64.le(t2,offset2_0_0,word2_0_0)
  offset2_0_8:usize = const() {"value":8}
  word2_0_8:u64 = const() {"value":397089}
  _ = buffer.store.u64.le(t2,offset2_0_8,word2_0_8)
  offset2_0_16:usize = const() {"value":16}
  word2_0_16:u64 = const() {"value":492565}
  _ = buffer.store.u64.le(t2,offset2_0_16,word2_0_16)
  offset2_0_24:usize = const() {"value":24}
  word2_0_24:u64 = const() {"value":214558}
  _ = buffer.store.u64.le(t2,offset2_0_24,word2_0_24)
  offset2_0_32:usize = const() {"value":32}
  word2_0_32:u64 = const() {"value":596576}
  _ = buffer.store.u64.le(t2,offset2_0_32,word2_0_32)
  offset2_0_40:usize = const() {"value":40}
  word2_0_40:u64 = const() {"value":2}
  _ = buffer.store.u64.le(t2,offset2_0_40,word2_0_40)
  offset2_0_48:usize = const() {"value":48}
  word2_0_48:u64 = const() {"value":72284}
  _ = buffer.store.u64.le(t2,offset2_0_48,word2_0_48)
  offset2_0_56:usize = const() {"value":56}
  word2_0_56:u64 = const() {"value":35329}
  _ = buffer.store.u64.le(t2,offset2_0_56,word2_0_56)
  dest2_1:usize = const() {"value":64}
  at2_1:usize = const() {"value":597214}
  n2_1:usize = const() {"value":469373}
  _ = buffer.copy_range(t2,s2,dest2_1,at2_1,n2_1)
  dest2_2:usize = const() {"value":469437}
  at2_2:usize = const() {"value":1102474}
  n2_2:usize = const() {"value":492565}
  _ = buffer.copy_range(t2,s2,dest2_2,at2_2,n2_2)
  dest2_3:usize = const() {"value":962002}
  at2_3:usize = const() {"value":1595597}
  n2_3:usize = const() {"value":214558}
  _ = buffer.copy_range(t2,s2,dest2_3,at2_3,n2_3)
  dest2_4:usize = const() {"value":1176560}
  at2_4:usize = const() {"value":622}
  n2_4:usize = const() {"value":596576}
  _ = buffer.copy_range(t2,s2,dest2_4,at2_4,n2_4)
  dest2_5:usize = const() {"value":1773136}
  at2_5:usize = const() {"value":1066587}
  n2_5:usize = const() {"value":35329}
  _ = buffer.copy_range(t2,s2,dest2_5,at2_5,n2_5)
  result2:u32 = const() {"value":1808465}
  ret(result2)
block check3(input3:readbuf,hash3:mutbuf)
  digest3_0:u64 = const() {"value":1698743152540846037}
  digest3_1:u64 = const() {"value":4642965719052863633}
  digest3_2:u64 = const() {"value":7608721820616879406}
  digest3_3:u64 = const() {"value":10580822952755439369}
  digest3_r:u64 = call(hash3,digest3_0,digest3_1,digest3_2,digest3_3) {"function":"f6"}
  one3:u64 = const() {"value":1}
  match3:bool = compare.eq(digest3_r,one3)
  branch match3 capacity3(input3,hash3) check4(input3,hash3)
block capacity3(x3:readbuf,y3:mutbuf)
  room3:usize = buffer.len(y3)
  total3:usize = const() {"value":374322}
  fits3:bool = compare.ge(room3,total3)
  branch fits3 emit3(x3,y3) reject()
block emit3(s3:readbuf,t3:mutbuf)
  dest3_0:usize = const() {"value":0}
  at3_0:usize = const() {"value":380353}
  n3_0:usize = const() {"value":1863}
  _ = buffer.copy_range(t3,s3,dest3_0,at3_0,n3_0)
  dest3_1:usize = const() {"value":1863}
  at3_1:usize = const() {"value":1943}
  n3_1:usize = const() {"value":363815}
  _ = buffer.copy_range(t3,s3,dest3_1,at3_1,n3_1)
  dest3_2:usize = const() {"value":365678}
  at3_2:usize = const() {"value":371693}
  n3_2:usize = const() {"value":8644}
  _ = buffer.copy_range(t3,s3,dest3_2,at3_2,n3_2)
  result3:u32 = const() {"value":374322}
  ret(result3)
block check4(input4:readbuf,hash4:mutbuf)
  digest4_0:u64 = const() {"value":4450536743801041308}
  digest4_1:u64 = const() {"value":7936454514850265351}
  digest4_2:u64 = const() {"value":472515480214203364}
  digest4_3:u64 = const() {"value":5801734070479922318}
  digest4_r:u64 = call(hash4,digest4_0,digest4_1,digest4_2,digest4_3) {"function":"f6"}
  one4:u64 = const() {"value":1}
  match4:bool = compare.eq(digest4_r,one4)
  branch match4 capacity4(input4,hash4) check5(input4,hash4)
block capacity4(x4:readbuf,y4:mutbuf)
  room4:usize = buffer.len(y4)
  total4:usize = const() {"value":504702}
  fits4:bool = compare.ge(room4,total4)
  branch fits4 emit4(x4,y4) reject()
block emit4(s4:readbuf,t4:mutbuf)
  dest4_0:usize = const() {"value":0}
  at4_0:usize = const() {"value":434156}
  n4_0:usize = const() {"value":72284}
  _ = buffer.copy_range(t4,s4,dest4_0,at4_0,n4_0)
  dest4_1:usize = const() {"value":72284}
  at4_1:usize = const() {"value":622}
  n4_1:usize = const() {"value":397089}
  _ = buffer.copy_range(t4,s4,dest4_1,at4_1,n4_1)
  dest4_2:usize = const() {"value":469373}
  at4_2:usize = const() {"value":398269}
  n4_2:usize = const() {"value":35329}
  _ = buffer.copy_range(t4,s4,dest4_2,at4_2,n4_2)
  result4:u32 = const() {"value":504702}
  ret(result4)
block check5(input5:readbuf,hash5:mutbuf)
  digest5_0:u64 = const() {"value":8060170126356827609}
  digest5_1:u64 = const() {"value":2458218687973720661}
  digest5_2:u64 = const() {"value":14043033408075627811}
  digest5_3:u64 = const() {"value":720469591521530426}
  digest5_r:u64 = call(hash5,digest5_0,digest5_1,digest5_2,digest5_3) {"function":"f6"}
  one5:u64 = const() {"value":1}
  match5:bool = compare.eq(digest5_r,one5)
  branch match5 capacity5(input5,hash5) check6(input5,hash5)
block capacity5(x5:readbuf,y5:mutbuf)
  room5:usize = buffer.len(y5)
  total5:usize = const() {"value":1808465}
  fits5:bool = compare.ge(room5,total5)
  branch fits5 emit5(x5,y5) reject()
block emit5(s5:readbuf,t5:mutbuf)
  offset5_0_0:usize = const() {"value":0}
  word5_0_0:u64 = const() {"value":3544421156343859528}
  _ = buffer.store.u64.le(t5,offset5_0_0,word5_0_0)
  offset5_0_8:usize = const() {"value":8}
  word5_0_8:u64 = const() {"value":397089}
  _ = buffer.store.u64.le(t5,offset5_0_8,word5_0_8)
  offset5_0_16:usize = const() {"value":16}
  word5_0_16:u64 = const() {"value":492565}
  _ = buffer.store.u64.le(t5,offset5_0_16,word5_0_16)
  offset5_0_24:usize = const() {"value":24}
  word5_0_24:u64 = const() {"value":214558}
  _ = buffer.store.u64.le(t5,offset5_0_24,word5_0_24)
  offset5_0_32:usize = const() {"value":32}
  word5_0_32:u64 = const() {"value":596576}
  _ = buffer.store.u64.le(t5,offset5_0_32,word5_0_32)
  offset5_0_40:usize = const() {"value":40}
  word5_0_40:u64 = const() {"value":2}
  _ = buffer.store.u64.le(t5,offset5_0_40,word5_0_40)
  offset5_0_48:usize = const() {"value":48}
  word5_0_48:u64 = const() {"value":72284}
  _ = buffer.store.u64.le(t5,offset5_0_48,word5_0_48)
  offset5_0_56:usize = const() {"value":56}
  word5_0_56:u64 = const() {"value":35329}
  _ = buffer.store.u64.le(t5,offset5_0_56,word5_0_56)
  dest5_1:usize = const() {"value":64}
  at5_1:usize = const() {"value":708319}
  n5_1:usize = const() {"value":469373}
  _ = buffer.copy_range(t5,s5,dest5_1,at5_1,n5_1)
  dest5_2:usize = const() {"value":469437}
  at5_2:usize = const() {"value":215738}
  n5_2:usize = const() {"value":492565}
  _ = buffer.copy_range(t5,s5,dest5_2,at5_2,n5_2)
  dest5_3:usize = const() {"value":962002}
  at5_3:usize = const() {"value":622}
  n5_3:usize = const() {"value":214558}
  _ = buffer.copy_range(t5,s5,dest5_3,at5_3,n5_3)
  dest5_4:usize = const() {"value":1176560}
  at5_4:usize = const() {"value":1213579}
  n5_4:usize = const() {"value":596576}
  _ = buffer.copy_range(t5,s5,dest5_4,at5_4,n5_4)
  dest5_5:usize = const() {"value":1773136}
  at5_5:usize = const() {"value":1177692}
  n5_5:usize = const() {"value":35329}
  _ = buffer.copy_range(t5,s5,dest5_5,at5_5,n5_5)
  result5:u32 = const() {"value":1808465}
  ret(result5)
block check6(input6:readbuf,hash6:mutbuf)
  digest6_0:u64 = const() {"value":13633462228058455887}
  digest6_1:u64 = const() {"value":10849808007067239291}
  digest6_2:u64 = const() {"value":13721898769212314241}
  digest6_3:u64 = const() {"value":10838273003644138794}
  digest6_r:u64 = call(hash6,digest6_0,digest6_1,digest6_2,digest6_3) {"function":"f6"}
  one6:u64 = const() {"value":1}
  match6:bool = compare.eq(digest6_r,one6)
  branch match6 capacity6(input6,hash6) check7(input6,hash6)
block capacity6(x6:readbuf,y6:mutbuf)
  room6:usize = buffer.len(y6)
  total6:usize = const() {"value":35756}
  fits6:bool = compare.ge(room6,total6)
  branch fits6 emit6(x6,y6) reject()
block emit6(s6:readbuf,t6:mutbuf)
  dest6_0:usize = const() {"value":0}
  at6_0:usize = const() {"value":64}
  n6_0:usize = const() {"value":32}
  _ = buffer.copy_range(t6,s6,dest6_0,at6_0,n6_0)
  offset6_1_0:usize = const() {"value":32}
  word6_1_0:u64 = const() {"value":8391173024907027827}
  _ = buffer.store.u64.le(t6,offset6_1_0,word6_1_0)
  offset6_1_8:usize = const() {"value":40}
  word6_1_8:u8 = const() {"value":95}
  _ = buffer.store(t6,offset6_1_8,word6_1_8)
  offset6_1_9:usize = const() {"value":41}
  word6_1_9:u8 = const() {"value":101}
  _ = buffer.store(t6,offset6_1_9,word6_1_9)
  offset6_1_10:usize = const() {"value":42}
  word6_1_10:u8 = const() {"value":120}
  _ = buffer.store(t6,offset6_1_10,word6_1_10)
  offset6_1_11:usize = const() {"value":43}
  word6_1_11:u8 = const() {"value":101}
  _ = buffer.store(t6,offset6_1_11,word6_1_11)
  offset6_1_12:usize = const() {"value":44}
  word6_1_12:u8 = const() {"value":99}
  _ = buffer.store(t6,offset6_1_12,word6_1_12)
  dest6_2:usize = const() {"value":45}
  at6_2:usize = const() {"value":109}
  n6_2:usize = const() {"value":35711}
  _ = buffer.copy_range(t6,s6,dest6_2,at6_2,n6_2)
  result6:u32 = const() {"value":35756}
  ret(result6)
block check7(input7:readbuf,hash7:mutbuf)
  digest7_0:u64 = const() {"value":11073392836468982618}
  digest7_1:u64 = const() {"value":16962265330931257454}
  digest7_2:u64 = const() {"value":5326674101672716277}
  digest7_3:u64 = const() {"value":14538381779458303408}
  digest7_r:u64 = call(hash7,digest7_0,digest7_1,digest7_2,digest7_3) {"function":"f6"}
  one7:u64 = const() {"value":1}
  match7:bool = compare.eq(digest7_r,one7)
  branch match7 capacity7(input7,hash7) check8(input7,hash7)
block capacity7(x7:readbuf,y7:mutbuf)
  room7:usize = buffer.len(y7)
  total7:usize = const() {"value":1808465}
  fits7:bool = compare.ge(room7,total7)
  branch fits7 emit7(x7,y7) reject()
block emit7(s7:readbuf,t7:mutbuf)
  dest7_0:usize = const() {"value":0}
  at7_0:usize = const() {"value":64}
  n7_0:usize = const() {"value":1808465}
  _ = buffer.copy_range(t7,s7,dest7_0,at7_0,n7_0)
  result7:u32 = const() {"value":1808465}
  ret(result7)
block check8(input8:readbuf,hash8:mutbuf)
  digest8_0:u64 = const() {"value":2360174627793074323}
  digest8_1:u64 = const() {"value":17164872043114325501}
  digest8_2:u64 = const() {"value":8795548198099634469}
  digest8_3:u64 = const() {"value":15409879268139775484}
  digest8_r:u64 = call(hash8,digest8_0,digest8_1,digest8_2,digest8_3) {"function":"f6"}
  one8:u64 = const() {"value":1}
  match8:bool = compare.eq(digest8_r,one8)
  branch match8 capacity8(input8,hash8) check9(input8,hash8)
block capacity8(x8:readbuf,y8:mutbuf)
  room8:usize = buffer.len(y8)
  total8:usize = const() {"value":377087}
  fits8:bool = compare.ge(room8,total8)
  branch fits8 emit8(x8,y8) reject()
block emit8(s8:readbuf,t8:mutbuf)
  dest8_0:usize = const() {"value":0}
  at8_0:usize = const() {"value":383118}
  n8_0:usize = const() {"value":1863}
  _ = buffer.copy_range(t8,s8,dest8_0,at8_0,n8_0)
  dest8_1:usize = const() {"value":1863}
  at8_1:usize = const() {"value":13368}
  n8_1:usize = const() {"value":363815}
  _ = buffer.copy_range(t8,s8,dest8_1,at8_1,n8_1)
  dest8_2:usize = const() {"value":365678}
  at8_2:usize = const() {"value":80}
  n8_2:usize = const() {"value":11409}
  _ = buffer.copy_range(t8,s8,dest8_2,at8_2,n8_2)
  result8:u32 = const() {"value":377087}
  ret(result8)
block check9(input9:readbuf,hash9:mutbuf)
  digest9_0:u64 = const() {"value":11449996109315432525}
  digest9_1:u64 = const() {"value":17002841112027052159}
  digest9_2:u64 = const() {"value":9449579192585467143}
  digest9_3:u64 = const() {"value":1314980361446244938}
  digest9_r:u64 = call(hash9,digest9_0,digest9_1,digest9_2,digest9_3) {"function":"f6"}
  one9:u64 = const() {"value":1}
  match9:bool = compare.eq(digest9_r,one9)
  branch match9 capacity9(input9,hash9) check10(input9,hash9)
block capacity9(x9:readbuf,y9:mutbuf)
  room9:usize = buffer.len(y9)
  total9:usize = const() {"value":506899}
  fits9:bool = compare.ge(room9,total9)
  branch fits9 emit9(x9,y9) reject()
block emit9(s9:readbuf,t9:mutbuf)
  dest9_0:usize = const() {"value":0}
  at9_0:usize = const() {"value":622}
  n9_0:usize = const() {"value":72284}
  _ = buffer.copy_range(t9,s9,dest9_0,at9_0,n9_0)
  dest9_1:usize = const() {"value":72284}
  at9_1:usize = const() {"value":73464}
  n9_1:usize = const() {"value":398241}
  _ = buffer.copy_range(t9,s9,dest9_1,at9_1,n9_1)
  dest9_2:usize = const() {"value":470525}
  at9_2:usize = const() {"value":472263}
  n9_2:usize = const() {"value":36374}
  _ = buffer.copy_range(t9,s9,dest9_2,at9_2,n9_2)
  result9:u32 = const() {"value":506899}
  ret(result9)
block check10(input10:readbuf,hash10:mutbuf)
  digest10_0:u64 = const() {"value":13137174438565073554}
  digest10_1:u64 = const() {"value":12056395492211169997}
  digest10_2:u64 = const() {"value":18067232426018675566}
  digest10_3:u64 = const() {"value":12937006991645543337}
  digest10_r:u64 = call(hash10,digest10_0,digest10_1,digest10_2,digest10_3) {"function":"f6"}
  one10:u64 = const() {"value":1}
  match10:bool = compare.eq(digest10_r,one10)
  branch match10 capacity10(input10,hash10) check11(input10,hash10)
block capacity10(x10:readbuf,y10:mutbuf)
  room10:usize = buffer.len(y10)
  total10:usize = const() {"value":1810662}
  fits10:bool = compare.ge(room10,total10)
  branch fits10 emit10(x10,y10) reject()
block emit10(s10:readbuf,t10:mutbuf)
  offset10_0_0:usize = const() {"value":0}
  word10_0_0:u64 = const() {"value":3544421156343859528}
  _ = buffer.store.u64.le(t10,offset10_0_0,word10_0_0)
  offset10_0_8:usize = const() {"value":8}
  word10_0_8:u64 = const() {"value":398241}
  _ = buffer.store.u64.le(t10,offset10_0_8,word10_0_8)
  offset10_0_16:usize = const() {"value":16}
  word10_0_16:u64 = const() {"value":492565}
  _ = buffer.store.u64.le(t10,offset10_0_16,word10_0_16)
  offset10_0_24:usize = const() {"value":24}
  word10_0_24:u64 = const() {"value":214558}
  _ = buffer.store.u64.le(t10,offset10_0_24,word10_0_24)
  offset10_0_32:usize = const() {"value":32}
  word10_0_32:u64 = const() {"value":596576}
  _ = buffer.store.u64.le(t10,offset10_0_32,word10_0_32)
  offset10_0_40:usize = const() {"value":40}
  word10_0_40:u64 = const() {"value":2}
  _ = buffer.store.u64.le(t10,offset10_0_40,word10_0_40)
  offset10_0_48:usize = const() {"value":48}
  word10_0_48:u64 = const() {"value":72284}
  _ = buffer.store.u64.le(t10,offset10_0_48,word10_0_48)
  offset10_0_56:usize = const() {"value":56}
  word10_0_56:u64 = const() {"value":36374}
  _ = buffer.store.u64.le(t10,offset10_0_56,word10_0_56)
  dest10_1:usize = const() {"value":64}
  at10_1:usize = const() {"value":80}
  n10_1:usize = const() {"value":470525}
  _ = buffer.copy_range(t10,s10,dest10_1,at10_1,n10_1)
  dest10_2:usize = const() {"value":470589}
  at10_2:usize = const() {"value":1104671}
  n10_2:usize = const() {"value":492565}
  _ = buffer.copy_range(t10,s10,dest10_2,at10_2,n10_2)
  dest10_3:usize = const() {"value":963154}
  at10_3:usize = const() {"value":1597794}
  n10_3:usize = const() {"value":214558}
  _ = buffer.copy_range(t10,s10,dest10_3,at10_3,n10_3)
  dest10_4:usize = const() {"value":1177712}
  at10_4:usize = const() {"value":507537}
  n10_4:usize = const() {"value":596576}
  _ = buffer.copy_range(t10,s10,dest10_4,at10_4,n10_4)
  dest10_5:usize = const() {"value":1774288}
  at10_5:usize = const() {"value":470605}
  n10_5:usize = const() {"value":36374}
  _ = buffer.copy_range(t10,s10,dest10_5,at10_5,n10_5)
  result10:u32 = const() {"value":1810662}
  ret(result10)
block check11(input11:readbuf,hash11:mutbuf)
  digest11_0:u64 = const() {"value":8157888380942474277}
  digest11_1:u64 = const() {"value":5477311740423476897}
  digest11_2:u64 = const() {"value":1287488820651731227}
  digest11_3:u64 = const() {"value":17393816522543879248}
  digest11_r:u64 = call(hash11,digest11_0,digest11_1,digest11_2,digest11_3) {"function":"f6"}
  one11:u64 = const() {"value":1}
  match11:bool = compare.eq(digest11_r,one11)
  branch match11 capacity11(input11,hash11) check12(input11,hash11)
block capacity11(x11:readbuf,y11:mutbuf)
  room11:usize = buffer.len(y11)
  total11:usize = const() {"value":377087}
  fits11:bool = compare.ge(room11,total11)
  branch fits11 emit11(x11,y11) reject()
block emit11(s11:readbuf,t11:mutbuf)
  dest11_0:usize = const() {"value":0}
  at11_0:usize = const() {"value":80}
  n11_0:usize = const() {"value":1863}
  _ = buffer.copy_range(t11,s11,dest11_0,at11_0,n11_0)
  dest11_1:usize = const() {"value":1863}
  at11_1:usize = const() {"value":3822}
  n11_1:usize = const() {"value":363815}
  _ = buffer.copy_range(t11,s11,dest11_1,at11_1,n11_1)
  dest11_2:usize = const() {"value":365678}
  at11_2:usize = const() {"value":373572}
  n11_2:usize = const() {"value":11409}
  _ = buffer.copy_range(t11,s11,dest11_2,at11_2,n11_2)
  result11:u32 = const() {"value":377087}
  ret(result11)
block check12(input12:readbuf,hash12:mutbuf)
  digest12_0:u64 = const() {"value":6849356841801739010}
  digest12_1:u64 = const() {"value":1666467400844283966}
  digest12_2:u64 = const() {"value":14346272791279760208}
  digest12_3:u64 = const() {"value":5992494252081935228}
  digest12_r:u64 = call(hash12,digest12_0,digest12_1,digest12_2,digest12_3) {"function":"f6"}
  one12:u64 = const() {"value":1}
  match12:bool = compare.eq(digest12_r,one12)
  branch match12 capacity12(input12,hash12) check13(input12,hash12)
block capacity12(x12:readbuf,y12:mutbuf)
  room12:usize = buffer.len(y12)
  total12:usize = const() {"value":506899}
  fits12:bool = compare.ge(room12,total12)
  branch fits12 emit12(x12,y12) reject()
block emit12(s12:readbuf,t12:mutbuf)
  dest12_0:usize = const() {"value":0}
  at12_0:usize = const() {"value":436353}
  n12_0:usize = const() {"value":72284}
  _ = buffer.copy_range(t12,s12,dest12_0,at12_0,n12_0)
  dest12_1:usize = const() {"value":72284}
  at12_1:usize = const() {"value":37554}
  n12_1:usize = const() {"value":398241}
  _ = buffer.copy_range(t12,s12,dest12_1,at12_1,n12_1)
  dest12_2:usize = const() {"value":470525}
  at12_2:usize = const() {"value":622}
  n12_2:usize = const() {"value":36374}
  _ = buffer.copy_range(t12,s12,dest12_2,at12_2,n12_2)
  result12:u32 = const() {"value":506899}
  ret(result12)
block check13(input13:readbuf,hash13:mutbuf)
  digest13_0:u64 = const() {"value":8821466620048190187}
  digest13_1:u64 = const() {"value":799222801629913621}
  digest13_2:u64 = const() {"value":7139051265784549276}
  digest13_3:u64 = const() {"value":10982016659382086469}
  digest13_r:u64 = call(hash13,digest13_0,digest13_1,digest13_2,digest13_3) {"function":"f6"}
  one13:u64 = const() {"value":1}
  match13:bool = compare.eq(digest13_r,one13)
  branch match13 capacity13(input13,hash13) check14(input13,hash13)
block capacity13(x13:readbuf,y13:mutbuf)
  room13:usize = buffer.len(y13)
  total13:usize = const() {"value":1810662}
  fits13:bool = compare.ge(room13,total13)
  branch fits13 emit13(x13,y13) reject()
block emit13(s13:readbuf,t13:mutbuf)
  offset13_0_0:usize = const() {"value":0}
  word13_0_0:u64 = const() {"value":3544421156343859528}
  _ = buffer.store.u64.le(t13,offset13_0_0,word13_0_0)
  offset13_0_8:usize = const() {"value":8}
  word13_0_8:u64 = const() {"value":398241}
  _ = buffer.store.u64.le(t13,offset13_0_8,word13_0_8)
  offset13_0_16:usize = const() {"value":16}
  word13_0_16:u64 = const() {"value":492565}
  _ = buffer.store.u64.le(t13,offset13_0_16,word13_0_16)
  offset13_0_24:usize = const() {"value":24}
  word13_0_24:u64 = const() {"value":214558}
  _ = buffer.store.u64.le(t13,offset13_0_24,word13_0_24)
  offset13_0_32:usize = const() {"value":32}
  word13_0_32:u64 = const() {"value":596576}
  _ = buffer.store.u64.le(t13,offset13_0_32,word13_0_32)
  offset13_0_40:usize = const() {"value":40}
  word13_0_40:u64 = const() {"value":2}
  _ = buffer.store.u64.le(t13,offset13_0_40,word13_0_40)
  offset13_0_48:usize = const() {"value":48}
  word13_0_48:u64 = const() {"value":72284}
  _ = buffer.store.u64.le(t13,offset13_0_48,word13_0_48)
  offset13_0_56:usize = const() {"value":56}
  word13_0_56:u64 = const() {"value":36374}
  _ = buffer.store.u64.le(t13,offset13_0_56,word13_0_56)
  dest13_1:usize = const() {"value":64}
  at13_1:usize = const() {"value":1305453}
  n13_1:usize = const() {"value":470525}
  _ = buffer.copy_range(t13,s13,dest13_1,at13_1,n13_1)
  dest13_2:usize = const() {"value":470589}
  at13_2:usize = const() {"value":215738}
  n13_2:usize = const() {"value":492565}
  _ = buffer.copy_range(t13,s13,dest13_2,at13_2,n13_2)
  dest13_3:usize = const() {"value":963154}
  at13_3:usize = const() {"value":622}
  n13_3:usize = const() {"value":214558}
  _ = buffer.copy_range(t13,s13,dest13_3,at13_3,n13_3)
  dest13_4:usize = const() {"value":1177712}
  at13_4:usize = const() {"value":708861}
  n13_4:usize = const() {"value":596576}
  _ = buffer.copy_range(t13,s13,dest13_4,at13_4,n13_4)
  dest13_5:usize = const() {"value":1774288}
  at13_5:usize = const() {"value":1775978}
  n13_5:usize = const() {"value":36374}
  _ = buffer.copy_range(t13,s13,dest13_5,at13_5,n13_5)
  result13:u32 = const() {"value":1810662}
  ret(result13)
block check14(input14:readbuf,hash14:mutbuf)
  digest14_0:u64 = const() {"value":16517047726093890661}
  digest14_1:u64 = const() {"value":3062450635243361863}
  digest14_2:u64 = const() {"value":13652330867554067811}
  digest14_3:u64 = const() {"value":6765280454664884337}
  digest14_r:u64 = call(hash14,digest14_0,digest14_1,digest14_2,digest14_3) {"function":"f6"}
  one14:u64 = const() {"value":1}
  match14:bool = compare.eq(digest14_r,one14)
  branch match14 capacity14(input14,hash14) check15(input14,hash14)
block capacity14(x14:readbuf,y14:mutbuf)
  room14:usize = buffer.len(y14)
  total14:usize = const() {"value":1810662}
  fits14:bool = compare.ge(room14,total14)
  branch fits14 emit14(x14,y14) reject()
block emit14(s14:readbuf,t14:mutbuf)
  dest14_0:usize = const() {"value":0}
  at14_0:usize = const() {"value":64}
  n14_0:usize = const() {"value":1810662}
  _ = buffer.copy_range(t14,s14,dest14_0,at14_0,n14_0)
  result14:u32 = const() {"value":1810662}
  ret(result14)
block check15(input15:readbuf,hash15:mutbuf)
  digest15_0:u64 = const() {"value":7593193876387487710}
  digest15_1:u64 = const() {"value":5151010658185975997}
  digest15_2:u64 = const() {"value":7131125585675588771}
  digest15_3:u64 = const() {"value":4049774457802551249}
  digest15_r:u64 = call(hash15,digest15_0,digest15_1,digest15_2,digest15_3) {"function":"f6"}
  one15:u64 = const() {"value":1}
  match15:bool = compare.eq(digest15_r,one15)
  branch match15 capacity15(input15,hash15) check16(input15,hash15)
block capacity15(x15:readbuf,y15:mutbuf)
  room15:usize = buffer.len(y15)
  total15:usize = const() {"value":334196}
  fits15:bool = compare.ge(room15,total15)
  branch fits15 emit15(x15,y15) reject()
block emit15(s15:readbuf,t15:mutbuf)
  dest15_0:usize = const() {"value":0}
  at15_0:usize = const() {"value":64}
  n15_0:usize = const() {"value":32}
  _ = buffer.copy_range(t15,s15,dest15_0,at15_0,n15_0)
  offset15_1_0:usize = const() {"value":32}
  word15_1_0:u64 = const() {"value":8391173024907027827}
  _ = buffer.store.u64.le(t15,offset15_1_0,word15_1_0)
  offset15_1_8:usize = const() {"value":40}
  word15_1_8:u8 = const() {"value":95}
  _ = buffer.store(t15,offset15_1_8,word15_1_8)
  offset15_1_9:usize = const() {"value":41}
  word15_1_9:u8 = const() {"value":101}
  _ = buffer.store(t15,offset15_1_9,word15_1_9)
  offset15_1_10:usize = const() {"value":42}
  word15_1_10:u8 = const() {"value":120}
  _ = buffer.store(t15,offset15_1_10,word15_1_10)
  offset15_1_11:usize = const() {"value":43}
  word15_1_11:u8 = const() {"value":101}
  _ = buffer.store(t15,offset15_1_11,word15_1_11)
  offset15_1_12:usize = const() {"value":44}
  word15_1_12:u8 = const() {"value":99}
  _ = buffer.store(t15,offset15_1_12,word15_1_12)
  dest15_2:usize = const() {"value":45}
  at15_2:usize = const() {"value":113}
  n15_2:usize = const() {"value":334151}
  _ = buffer.copy_range(t15,s15,dest15_2,at15_2,n15_2)
  result15:u32 = const() {"value":334196}
  ret(result15)
block check16(input16:readbuf,hash16:mutbuf)
  digest16_0:u64 = const() {"value":15986353393503407961}
  digest16_1:u64 = const() {"value":5817988805958648703}
  digest16_2:u64 = const() {"value":6136144595331304332}
  digest16_3:u64 = const() {"value":5869045077263022639}
  digest16_r:u64 = call(hash16,digest16_0,digest16_1,digest16_2,digest16_3) {"function":"f6"}
  one16:u64 = const() {"value":1}
  match16:bool = compare.eq(digest16_r,one16)
  branch match16 capacity16(input16,hash16) reject()
block capacity16(x16:readbuf,y16:mutbuf)
  room16:usize = buffer.len(y16)
  total16:usize = const() {"value":184963}
  fits16:bool = compare.ge(room16,total16)
  branch fits16 emit16(x16,y16) reject()
block emit16(s16:readbuf,t16:mutbuf)
  dest16_0:usize = const() {"value":0}
  at16_0:usize = const() {"value":64}
  n16_0:usize = const() {"value":32}
  _ = buffer.copy_range(t16,s16,dest16_0,at16_0,n16_0)
  offset16_1_0:usize = const() {"value":32}
  word16_1_0:u64 = const() {"value":8391173024907027827}
  _ = buffer.store.u64.le(t16,offset16_1_0,word16_1_0)
  offset16_1_8:usize = const() {"value":40}
  word16_1_8:u8 = const() {"value":95}
  _ = buffer.store(t16,offset16_1_8,word16_1_8)
  offset16_1_9:usize = const() {"value":41}
  word16_1_9:u8 = const() {"value":101}
  _ = buffer.store(t16,offset16_1_9,word16_1_9)
  offset16_1_10:usize = const() {"value":42}
  word16_1_10:u8 = const() {"value":120}
  _ = buffer.store(t16,offset16_1_10,word16_1_10)
  offset16_1_11:usize = const() {"value":43}
  word16_1_11:u8 = const() {"value":101}
  _ = buffer.store(t16,offset16_1_11,word16_1_11)
  offset16_1_12:usize = const() {"value":44}
  word16_1_12:u8 = const() {"value":99}
  _ = buffer.store(t16,offset16_1_12,word16_1_12)
  dest16_2:usize = const() {"value":45}
  at16_2:usize = const() {"value":117}
  n16_2:usize = const() {"value":184918}
  _ = buffer.copy_range(t16,s16,dest16_2,at16_2,n16_2)
  result16:u32 = const() {"value":184963}
  ret(result16)
end
