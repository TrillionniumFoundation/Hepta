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
  branch match7 capacity7(input7,hash7) reject()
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
end
