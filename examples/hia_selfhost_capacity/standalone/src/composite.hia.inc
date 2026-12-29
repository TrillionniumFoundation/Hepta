fn render(src:readbuf,dst:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,work:mutbuf)
  cap:usize = const() {"value":1048576}
  limit:usize = const() {"value":147456}
  n:usize = buffer.len(src)
  m:usize = buffer.len(dst)
  s:usize = buffer.len(work)
  input_ok:bool = compare.le(n,limit)
  output_ok:bool = compare.eq(m,cap)
  work_ok:bool = compare.ge(s,cap)
  buffers:bool = bool.and(output_ok,work_ok)
  ready:bool = bool.and(input_ok,buffers)
  branch ready run(src,dst,work) reject()
block run(text:readbuf,output:mutbuf,arena:mutbuf)
  mode:u64 = const() {"value":40}
  nodes_at:u64 = const() {"value":48}
  depth_at:u64 = const() {"value":56}
  flat:u64 = const() {"value":0}
  nodes:u64 = const() {"value":15360}
  depth:u64 = const() {"value":128}
  set_mode:u64 = call(arena,mode,flat) {"function":"qmodulef0_f21"}
  set_nodes_at:u64 = call(arena,nodes_at,nodes) {"function":"qmodulef0_f21"}
  set_depth_at:u64 = call(arena,depth_at,depth) {"function":"qmodulef0_f21"}
  status:u32 = call(text,output,arena) {"function":"h0"}
  bytes:usize = int.cast(status) {"mode":"wrap"}
  ceiling:usize = buffer.len(output)
  fits:bool = compare.le(bytes,ceiling)
  zero:usize = const() {"value":0}
  present:bool = compare.gt(bytes,zero)
  success:bool = bool.and(fits,present)
  branch success done(status) reject()
block done(length:u32)
  ret(length)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn h0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":128}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967293}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":40}
  v28:u64 = call(v24,v27) {"function":"qmodulef0_f20"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  branch v30 b5(v22,v23,v24) b6(v22,v23,v24)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967291}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":48}
  v40:u64 = call(v36,v39) {"function":"qmodulef0_f20"}
  v41:u64 = call(v35,v39,v40) {"function":"qmodulef0_f21"}
  v42:u64 = const() {"value":56}
  v43:u64 = call(v36,v42) {"function":"qmodulef0_f20"}
  v44:u64 = call(v35,v42,v43) {"function":"qmodulef0_f21"}
  v45:u32 = call(v34,v36,v35) {"function":"qmodulef0_f7"}
  v46:u64 = int.cast(v45) {"mode":"wrap"}
  v47:u64 = call(v46) {"function":"qmodulef0_f8"}
  v48:u64 = const() {"value":4294967292}
  v49:bool = compare.ge(v47,v48)
  branch v49 b7(v34,v35,v36,v47) b8(v34,v35,v36)
block b7(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64)
  v58:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v58)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf)
  v59:u64 = const() {"value":48}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v56,v59,v60) {"function":"qmodulef0_f21"}
  v62:u64 = const() {"value":56}
  v63:u64 = call(v56,v62,v60) {"function":"qmodulef0_f21"}
  v64:u64 = const() {"value":1}
  v65:u64 = const() {"value":2}
  v66:u64 = bit.or(v64,v65)
  v67:u64 = const() {"value":4}
  v68:u64 = bit.or(v66,v67)
  v69:u64 = const() {"value":8}
  v70:u64 = call(v56,v60,v69) {"function":"moduler0_f12"}
  v71:u64 = const() {"value":18446744073709551615}
  v72:bool = compare.ne(v70,v71)
  branch v72 b9(v54,v55,v56,v68,v70) b15(v54,v55,v56,v68,v70)
block b9(v73:readbuf,v74:mutbuf,v75:mutbuf,v77:u64,v78:u64)
  v85:u64 = const() {"value":8}
  v86:u64 = bit.or(v77,v85)
  v87:u64 = call(v75,v78) {"function":"modulea0_f14"}
  v88:u64 = const() {"value":5}
  v89:bool = compare.ne(v87,v88)
  branch v89 b12(v73,v74,v75,v86,v78,v89) b11(v73,v74,v75,v86,v78)
block b11(v90:readbuf,v91:mutbuf,v92:mutbuf,v94:u64,v95:u64)
  v104:u64 = call(v92,v95) {"function":"modulea0_f15"}
  v105:u64 = const() {"value":256}
  v106:bool = compare.gt(v104,v105)
  jump b12(v90,v91,v92,v94,v95,v106)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v101:u64,v102:u64,v103:bool)
  branch v103 b13(v97,v98,v99) b15(v97,v98,v99,v101,v102)
block b13(v107:readbuf,v108:mutbuf,v109:mutbuf)
  v119:u64 = const() {"value":4294967291}
  v120:u32 = int.cast(v119) {"mode":"wrap"}
  ret(v120)
block b15(v121:readbuf,v122:mutbuf,v123:mutbuf,v125:u64,v126:u64)
  v127:u64 = const() {"value":0}
  v128:u64 = call(v123,v127,v125) {"function":"moduler0_f13"}
  v129:bool = compare.eq(v128,v127)
  branch v129 b16(v121,v122,v123) b17(v121,v122,v123,v126)
block b16(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v142:u64 = const() {"value":4294967291}
  v143:u32 = int.cast(v142) {"mode":"wrap"}
  ret(v143)
block b17(v136:readbuf,v137:mutbuf,v138:mutbuf,v141:u64)
  v144:u64 = const() {"value":0}
  v145:u64 = const() {"value":1}
  v146:u64 = call(v138,v144,v145) {"function":"moduler0_f12"}
  version:u64 = call(v138,v146) {"function":"historical_version"}
  allowed:bool = call(v138,version) {"function":"prior_features"}
  branch allowed b28(v136,v137,v138,v141) b24()
block b24()
  v230:u64 = const() {"value":4294967291}
  v231:u32 = int.cast(v230) {"mode":"wrap"}
  ret(v231)
block b28(v246:readbuf,v247:mutbuf,v248:mutbuf,v251:u64)
  v253:u64 = const() {"value":0}
  v254:u64 = const() {"value":2}
  v255:u64 = call(v248,v253,v254) {"function":"moduler0_f12"}
  v256:u64 = const() {"value":11}
  v257:u64 = const() {"value":3345456959416527208}
  v258:u64 = const() {"value":2109814}
  v259:u64 = call(v247,v248,v256,v257,v258,v253) {"function":"moduler0_f16"}
  v260:u64 = const() {"value":1}
  length:u64 = const() {"value":20}
  prefix:u64 = const() {"value":7595371767660569960}
  middle:u64 = const() {"value":7021788497383009889}
  target:u64 = const() {"value":913714797}
  v261:u64 = call(v247,v248,length,prefix,middle,target) {"function":"moduler0_f16"}
  v262:u64 = const() {"value":32}
  v263:u64 = call(v247,v248,v260,v262,v253,v253) {"function":"moduler0_f16"}
  v264:u64 = call(v247,v248,v255,v253) {"function":"moduler0_f7"}
  v265:u64 = const() {"value":10}
  v266:u64 = call(v247,v248,v260,v265,v253,v253) {"function":"moduler0_f16"}
  v267:u64 = const() {"value":18446744073709551615}
  v268:bool = compare.ne(v251,v267)
  branch v268 b29(v246,v247,v248,v251) b31(v246,v247,v248)
block b29(v269:readbuf,v270:mutbuf,v271:mutbuf,v274:u64)
  v285:u64 = const() {"value":8}
  v286:u64 = const() {"value":2914801418683578469}
  v287:u64 = const() {"value":0}
  v288:u64 = call(v270,v271,v285,v286,v287,v287) {"function":"moduler0_f16"}
  v289:u64 = call(v270,v271,v274,v287) {"function":"moduler0_f6"}
  v290:u64 = const() {"value":2}
  v291:u64 = const() {"value":2601}
  v292:u64 = call(v270,v271,v290,v291,v287,v287) {"function":"moduler0_f16"}
  jump b31(v269,v270,v271)
block b31(v293:readbuf,v294:mutbuf,v295:mutbuf)
  v301:u64 = const() {"value":0}
  v302:u64 = const() {"value":4}
  v303:u64 = call(v295,v301,v302) {"function":"moduler0_f12"}
  v304:u64 = call(v295,v303) {"function":"modulea0_f14"}
  v305:u64 = const() {"value":5}
  v306:bool = compare.ne(v304,v305)
  branch v306 b33(v293,v294,v295,v303,v306) b32(v293,v294,v295,v303)
block b32(v307:readbuf,v308:mutbuf,v309:mutbuf,v315:u64)
  v327:u64 = call(v309,v315) {"function":"modulea0_f15"}
  v328:u64 = const() {"value":0}
  v329:bool = compare.eq(v327,v328)
  jump b33(v307,v308,v309,v315,v329)
block b33(v317:readbuf,v318:mutbuf,v319:mutbuf,v325:u64,v326:bool)
  branch v326 b34(v317,v318,v319) b35(v317,v318,v319,v325)
block b34(v330:readbuf,v331:mutbuf,v332:mutbuf)
  v348:u64 = const() {"value":4294967291}
  v349:u32 = int.cast(v348) {"mode":"wrap"}
  ret(v349)
block b35(v339:readbuf,v340:mutbuf,v341:mutbuf,v347:u64)
  v350:u64 = call(v341,v347) {"function":"modulea0_f16"}
  jump b36(v339,v340,v341,v350)
block b36(v351:readbuf,v352:mutbuf,v353:mutbuf,v360:u64)
  v361:u64 = const() {"value":18446744073709551615}
  v362:bool = compare.ne(v360,v361)
  branch v362 b37(v351,v352,v353,v360) b38(v351,v352,v353)
block b37(v363:readbuf,v364:mutbuf,v365:mutbuf,v372:u64)
  v383:u64 = call(v363,v364,v365,v372) {"function":"moduler0_f1"}
  v384:u64 = call(v365,v372) {"function":"modulea0_f26"}
  jump b36(v363,v364,v365,v384)
block b38(v373:readbuf,v374:mutbuf,v375:mutbuf)
  v385:u64 = const() {"value":48}
  v386:u64 = call(v375,v385) {"function":"qmodulef0_f20"}
  v387:u64 = const() {"value":0}
  v388:bool = compare.ne(v386,v387)
  branch v388 b39(v373,v374,v375) b40(v373,v374,v375)
block b39(v389:readbuf,v390:mutbuf,v391:mutbuf)
  v409:u64 = const() {"value":48}
  v410:u64 = call(v391,v409) {"function":"qmodulef0_f20"}
  v411:u32 = int.cast(v410) {"mode":"wrap"}
  ret(v411)
block b40(v399:readbuf,v400:mutbuf,v401:mutbuf)
  v412:u64 = const() {"value":56}
  v413:u64 = call(v401,v412) {"function":"qmodulef0_f20"}
  v414:u32 = int.cast(v413) {"mode":"wrap"}
  ret(v414)
end
fn historical_version(w:mutbuf,node:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,node:u64)
  length:u64 = const() {"value":20}
  first:u64 = const() {"value":7595371767660569960}
  second:u64 = const() {"value":7021788497383009889}
  code1:u64 = const() {"value":829828717}
  code3:u64 = const() {"value":863383149}
  code4:u64 = const() {"value":880160365}
  code5:u64 = const() {"value":896937581}
  v1:u64 = call(w,node,length,first,second,code1) {"function":"modulea0_f20"}
  v3:u64 = call(w,node,length,first,second,code3) {"function":"modulea0_f20"}
  v4:u64 = call(w,node,length,first,second,code4) {"function":"modulea0_f20"}
  v5:u64 = call(w,node,length,first,second,code5) {"function":"modulea0_f20"}
  zero:u64 = const() {"value":0}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  is3:bool = compare.ne(v3,zero)
  is4:bool = compare.ne(v4,zero)
  is5:bool = compare.ne(v5,zero)
  first_pair:u64 = select(is3,three,v1)
  lower:u64 = select(is4,four,first_pair)
  version:u64 = select(is5,five,lower)
  ret(version)
end
fn prior_features(w:mutbuf,version:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,version:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  count_at:u64 = const() {"value":8}
  count:u64 = call(w,count_at) {"function":"qmodulef0_f20"}
  allowed:bool = compare.ne(version,zero)
  branch allowed scan(w,version,one,count) reject()
block scan(mem:mutbuf,schema:u64,i:u64,n:u64)
  more:bool = compare.lt(i,n)
  branch more row(mem,schema,i,n) done()
block row(data:mutbuf,revision:u64,index:u64,end_at:u64)
  key:u64 = call(data,index) {"function":"moduler0_f18"}
  loan_field:u64 = const() {"value":1024}
  loan:bool = compare.eq(key,loan_field)
  branch loan reject() dispatch(data,revision,index,end_at,key)
block dispatch(record:mutbuf,v:u64,current:u64,total:u64,tag:u64)
  op_field:u64 = const() {"value":16384}
  opcode:bool = compare.eq(tag,op_field)
  branch opcode instruction(record,v,current,total) other(record,v,current,total,tag)
block instruction(table:mutbuf,level:u64,number:u64,maximum:u64)
  required:u64 = call(table,number) {"function":"opcode_floor"}
  valid:bool = compare.ge(level,required)
  branch valid advance(table,level,number,maximum) reject()
block other(src:mutbuf,ver:u64,node:u64,bound:u64,field:u64)
  size:u64 = const() {"value":5}
  chain:u64 = const() {"value":474214393955}
  pad:u64 = const() {"value":0}
  equal:u64 = call(src,node,size,chain,pad,pad) {"function":"modulea0_f20"}
  is_chain:bool = compare.ne(equal,pad)
  branch is_chain context(src,ver,node,bound,field) advance(src,ver,node,bound)
block context(store:mutbuf,prior:u64,item:u64,limit:u64,k:u64)
  type_field:u64 = const() {"value":16777216}
  returns_field:u64 = const() {"value":64}
  base:u64 = const() {"value":72}
  stride:u64 = const() {"value":56}
  offset:u64 = int.mul.checked(item,stride)
  parent_at:u64 = int.add.checked(base,offset)
  parent:u64 = call(store,parent_at) {"function":"qmodulef0_f20"}
  parent_key:u64 = call(store,parent) {"function":"moduler0_f18"}
  result:bool = compare.eq(parent_key,returns_field)
  parameter:bool = compare.eq(k,type_field)
  resource:bool = bool.or(result,parameter)
  branch resource reject() advance(store,prior,item,limit)
block advance(arena:mutbuf,rev:u64,pos:u64,length:u64)
  step:u64 = const() {"value":1}
  next:u64 = int.add.checked(pos,step)
  jump scan(arena,rev,next,length)
block done()
  ok:bool = const() {"value":true}
  ret(ok)
block reject()
  no:bool = const() {"value":false}
  ret(no)
end
fn opcode_floor(w:mutbuf,node:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,node:u64)
  none:u64 = const() {"value":0}
  baseline:u64 = const() {"value":1}
  length11:u64 = const() {"value":11}
  buffer_copy_first:u64 = const() {"value":7146775438518809954}
  buffer_copy_second:u64 = const() {"value":7958639}
  v2:u64 = const() {"value":2}
  buffer_copy:u64 = call(w,node,length11,buffer_copy_first,buffer_copy_second,none) {"function":"modulea0_f20"}
  match38:bool = compare.ne(buffer_copy,none)
  required38:u64 = select(match38,v2,baseline)
  buffer_fill_first:u64 = const() {"value":7362948220632593762}
  buffer_fill_second:u64 = const() {"value":7105641}
  buffer_fill:u64 = call(w,node,length11,buffer_fill_first,buffer_fill_second,none) {"function":"modulea0_f20"}
  match39:bool = compare.ne(buffer_fill,none)
  required39:u64 = select(match39,v2,required38)
  length18:u64 = const() {"value":18}
  buffer_move_within_first:u64 = const() {"value":7867351378898089314}
  buffer_move_within_second:u64 = const() {"value":7526756838665451119}
  buffer_move_within_last:u64 = const() {"value":28265}
  v3:u64 = const() {"value":3}
  buffer_move_within:u64 = call(w,node,length18,buffer_move_within_first,buffer_move_within_second,buffer_move_within_last) {"function":"modulea0_f20"}
  match40:bool = compare.ne(buffer_move_within,none)
  required40:u64 = select(match40,v3,required39)
  buffer_swap_first:u64 = const() {"value":8299696943125656930}
  buffer_swap_second:u64 = const() {"value":7364983}
  v4:u64 = const() {"value":4}
  buffer_swap:u64 = call(w,node,length11,buffer_swap_first,buffer_swap_second,none) {"function":"modulea0_f20"}
  match41:bool = compare.ne(buffer_swap,none)
  required41:u64 = select(match41,v4,required40)
  length17:u64 = const() {"value":17}
  buffer_copy_range_second:u64 = const() {"value":7453001577200709743}
  buffer_copy_range_last:u64 = const() {"value":101}
  v5:u64 = const() {"value":5}
  buffer_copy_range:u64 = call(w,node,length17,buffer_copy_first,buffer_copy_range_second,buffer_copy_range_last) {"function":"modulea0_f20"}
  match42:bool = compare.ne(buffer_copy_range,none)
  required42:u64 = select(match42,v5,required41)
  buffer_fill_range_second:u64 = const() {"value":7453001577199856745}
  v6:u64 = const() {"value":6}
  buffer_fill_range:u64 = call(w,node,length17,buffer_fill_first,buffer_fill_range_second,buffer_copy_range_last) {"function":"modulea0_f20"}
  match43:bool = compare.ne(buffer_fill_range,none)
  required43:u64 = select(match43,v6,required42)
  chain_empty_first:u64 = const() {"value":7882757774531192931}
  chain_empty_second:u64 = const() {"value":7959664}
  v7:u64 = const() {"value":7}
  chain_empty:u64 = call(w,node,length11,chain_empty_first,chain_empty_second,none) {"function":"modulea0_f20"}
  match44:bool = compare.ne(chain_empty,none)
  required44:u64 = select(match44,v7,required43)
  length14:u64 = const() {"value":14}
  chain_head_mut_first:u64 = const() {"value":7307141447157901411}
  chain_head_mut_second:u64 = const() {"value":128047694963809}
  chain_head_mut:u64 = call(w,node,length14,chain_head_mut_first,chain_head_mut_second,none) {"function":"modulea0_f20"}
  match45:bool = compare.ne(chain_head_mut,none)
  required45:u64 = select(match45,v7,required44)
  length15:u64 = const() {"value":15}
  chain_head_read_second:u64 = const() {"value":28254586009511009}
  chain_head_read:u64 = call(w,node,length15,chain_head_mut_first,chain_head_read_second,none) {"function":"modulea0_f20"}
  match46:bool = compare.ne(chain_head_read,none)
  required46:u64 = select(match46,v7,required45)
  chain_is_empty_first:u64 = const() {"value":8316229238665603171}
  chain_is_empty_second:u64 = const() {"value":133541009384799}
  chain_is_empty:u64 = call(w,node,length14,chain_is_empty_first,chain_is_empty_second,none) {"function":"modulea0_f20"}
  match47:bool = compare.ne(chain_is_empty,none)
  required47:u64 = select(match47,v7,required46)
  length9:u64 = const() {"value":9}
  chain_pop_first:u64 = const() {"value":8029969187350866019}
  chain_pop_second:u64 = const() {"value":112}
  chain_pop:u64 = call(w,node,length9,chain_pop_first,chain_pop_second,none) {"function":"modulea0_f20"}
  match48:bool = compare.ne(chain_pop,none)
  required48:u64 = select(match48,v7,required47)
  chain_try_push_first:u64 = const() {"value":8247267869371492451}
  chain_try_push_second:u64 = const() {"value":114845100826489}
  chain_try_push:u64 = call(w,node,length14,chain_try_push_first,chain_try_push_second,none) {"function":"modulea0_f20"}
  match49:bool = compare.ne(chain_try_push,none)
  required49:u64 = select(match49,v7,required48)
  buffer_load_u64_be_first:u64 = const() {"value":7795293784860161378}
  buffer_load_u64_be_second:u64 = const() {"value":3329345901451043183}
  buffer_load_u64_be_last:u64 = const() {"value":25954}
  buffer_load_u64_be:u64 = call(w,node,length18,buffer_load_u64_be_first,buffer_load_u64_be_second,buffer_load_u64_be_last) {"function":"modulea0_f20"}
  match50:bool = compare.ne(buffer_load_u64_be,none)
  required50:u64 = select(match50,length9,required49)
  buffer_load_u64_le_last:u64 = const() {"value":25964}
  buffer_load_u64_le:u64 = call(w,node,length18,buffer_load_u64_be_first,buffer_load_u64_be_second,buffer_load_u64_le_last) {"function":"modulea0_f20"}
  match51:bool = compare.ne(buffer_load_u64_le,none)
  required51:u64 = select(match51,length9,required50)
  length19:u64 = const() {"value":19}
  buffer_store_u64_be_second:u64 = const() {"value":3762323380845571956}
  buffer_store_u64_be_last:u64 = const() {"value":6644270}
  buffer_store_u64_be:u64 = call(w,node,length19,buffer_swap_first,buffer_store_u64_be_second,buffer_store_u64_be_last) {"function":"modulea0_f20"}
  match52:bool = compare.ne(buffer_store_u64_be,none)
  required52:u64 = select(match52,length9,required51)
  buffer_store_u64_le_last:u64 = const() {"value":6646830}
  buffer_store_u64_le:u64 = call(w,node,length19,buffer_swap_first,buffer_store_u64_be_second,buffer_store_u64_le_last) {"function":"modulea0_f20"}
  match53:bool = compare.ne(buffer_store_u64_le,none)
  required53:u64 = select(match53,length9,required52)
  ret(required53)
end
fn qhandoff(s:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,dst:mutbuf,tmp:mutbuf)
  count:u32 = call(s,tmp,dst) {"function":"qpacket"}
  length:usize = int.cast(count) {"mode":"wrap"}
  limit:usize = buffer.len(tmp)
  fits:bool = compare.le(length,limit)
  branch fits reserve(dst,tmp,length) reject()
block reserve(out:mutbuf,data:mutbuf,n:usize)
  size:usize = const() {"value":201326592}
  zero:usize = const() {"value":0}
  source:buffer,first:bool = buffer.try_new(n)
  state:buffer,second:bool = buffer.try_new(size)
  empty:buffer,third:bool = buffer.try_new(zero)
  pair:bool = bool.and(first,second)
  ok:bool = bool.and(pair,third)
  branch ok run(out,data,n,source,state,empty) drop(source,state,empty)
block run(target:mutbuf,stage:mutbuf,extent:usize,orig:buffer,store:buffer,nil:buffer)
  src:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(orig)
  _ = buffer.copy(copy,src,extent)
  _ = loan.end(copy)
  _ = loan.end(src)
  p:readbuf = borrow.read(orig)
  w:mutbuf = borrow.mut(store)
  unused:readbuf = borrow.read(nil)
  result:u32 = call(p,target,stage,w,unused) {"function":"qbegin"}
  _ = loan.end(unused)
  _ = loan.end(w)
  _ = loan.end(p)
  _ = owner.drop(nil)
  _ = owner.drop(store)
  _ = owner.drop(orig)
  ret(result)
block drop(dead1:buffer,dead2:buffer,dead3:buffer)
  _ = owner.drop(dead3)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  jump reject()
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn qbegin(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,empty:readbuf) -> (u32) effects(alloc,read,write,trap) entry(first)
block first(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,empty:readbuf)
  n:u32 = call(p,t,w) {"function":"qc0"}
  at:usize = const() {"value":40}
  profile:u64 = buffer.load.u64.le(t,at)
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  four:u64 = const() {"value":4}
  phase:u64 = const() {"value":10}
  low:bool = compare.ge(profile,one)
  high:bool = compare.le(profile,four)
  allowed:bool = bool.and(low,high)
  checked:bool = call(t,n,two,phase,one,profile,one,one) {"function":"qframe"}
  ok:bool = bool.and(checked,allowed)
  branch ok stream(p,o,t,w,empty,profile) reject()
block stream(src:readbuf,dst:mutbuf,tmp:mutbuf,state:mutbuf,nil:readbuf,v:u64)
  h:usize = const() {"value":64}
  size:usize = const() {"value":144}
  zero:usize = const() {"value":0}
  owner:readbuf = borrow.read(tmp)
  _ = buffer.copy(dst,owner,h)
  _ = loan.end(owner)
  bytes:u32 = call(nil,tmp,state) {"function":"qr0"}
  render:readbuf = borrow.read(tmp)
  _ = buffer.copy_range(dst,render,h,zero,size)
  _ = loan.end(render)
  id:u64 = const() {"value":1}
  fields:u64 = const() {"value":4}
  payload:u64 = const() {"value":80}
  zero64:u64 = const() {"value":0}
  good:bool = call(tmp,bytes,id,id,fields,payload,id,zero64) {"function":"qmessage"}
  branch good command(src,dst,tmp,state,nil,v) reject()
block command(s:readbuf,d:mutbuf,a:mutbuf,b:mutbuf,e:readbuf,version:u64)
  length:usize = call(s,a,d,version) {"function":"qcommand"}
  limit:usize = const() {"value":65536}
  z:usize = const() {"value":0}
  positive:bool = compare.gt(length,z)
  small:bool = compare.le(length,limit)
  valid:bool = bool.and(positive,small)
  branch valid start(s,d,a,b,e,version,length) reject()
block start(packet:readbuf,out:mutbuf,temp:mutbuf,arena:mutbuf,unused:readbuf,pf:u64,sz:usize)
  status:u32 = call(packet,out,temp,arena,unused,pf,sz) {"function":"qinitialize"}
  ret(status)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn qframe(s:mutbuf,n:u32,action:u64,phase:u64,stage:u64,profile:u64,request:u64,kind:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,action:u64,phase:u64,stage:u64,profile:u64,request:u64,kind:u64)
  magic:u64 = const() {"value":3544423428599662920}
  c0:u64 = const() {"value":0}
  off0:usize = const() {"value":0}
  word0:u64 = buffer.load.u64.le(s,off0)
  ok0:bool = compare.eq(word0,magic)
  off8:usize = const() {"value":8}
  word8:u64 = buffer.load.u64.le(s,off8)
  ok8:bool = compare.eq(word8,action)
  off16:usize = const() {"value":16}
  word16:u64 = buffer.load.u64.le(s,off16)
  ok16:bool = compare.eq(word16,c0)
  off24:usize = const() {"value":24}
  word24:u64 = buffer.load.u64.le(s,off24)
  ok24:bool = compare.eq(word24,phase)
  off32:usize = const() {"value":32}
  word32:u64 = buffer.load.u64.le(s,off32)
  ok32:bool = compare.eq(word32,stage)
  off40:usize = const() {"value":40}
  word40:u64 = buffer.load.u64.le(s,off40)
  ok40:bool = compare.eq(word40,profile)
  off48:usize = const() {"value":48}
  word48:u64 = buffer.load.u64.le(s,off48)
  ok48:bool = compare.eq(word48,request)
  off56:usize = const() {"value":56}
  word56:u64 = buffer.load.u64.le(s,off56)
  ok56:bool = compare.eq(word56,kind)
  size:u32 = const() {"value":64}
  exact:bool = compare.eq(n,size)
  same0:bool = bool.and(ok0,ok8)
  same1:bool = bool.and(same0,ok16)
  same2:bool = bool.and(same1,ok24)
  same3:bool = bool.and(same2,ok32)
  same4:bool = bool.and(same3,ok40)
  same5:bool = bool.and(same4,ok48)
  same6:bool = bool.and(same5,ok56)
  same7:bool = bool.and(same6,exact)
  ret(same7)
end
fn qmessage(s:mutbuf,n:u32,id:u64,request:u64,fields:u64,payload:u64,item:u64,tag:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,id:u64,request:u64,fields:u64,payload:u64,item:u64,tag:u64)
  magic:u64 = const() {"value":3544415732018268488}
  c0:u64 = const() {"value":0}
  c1:u64 = const() {"value":1}
  c5:u64 = const() {"value":5}
  c2:u64 = const() {"value":2}
  off0:usize = const() {"value":0}
  word0:u64 = buffer.load.u64.le(s,off0)
  ok0:bool = compare.eq(word0,magic)
  off8:usize = const() {"value":8}
  word8:u64 = buffer.load.u64.le(s,off8)
  ok8:bool = compare.eq(word8,id)
  off16:usize = const() {"value":16}
  word16:u64 = buffer.load.u64.le(s,off16)
  ok16:bool = compare.eq(word16,c0)
  off24:usize = const() {"value":24}
  word24:u64 = buffer.load.u64.le(s,off24)
  ok24:bool = compare.eq(word24,c1)
  off32:usize = const() {"value":32}
  word32:u64 = buffer.load.u64.le(s,off32)
  ok32:bool = compare.eq(word32,c0)
  off40:usize = const() {"value":40}
  word40:u64 = buffer.load.u64.le(s,off40)
  ok40:bool = compare.eq(word40,c0)
  off48:usize = const() {"value":48}
  word48:u64 = buffer.load.u64.le(s,off48)
  ok48:bool = compare.eq(word48,request)
  off56:usize = const() {"value":56}
  word56:u64 = buffer.load.u64.le(s,off56)
  ok56:bool = compare.eq(word56,payload)
  off64:usize = const() {"value":64}
  word64:u64 = buffer.load.u64.le(s,off64)
  ok64:bool = compare.eq(word64,c5)
  off72:usize = const() {"value":72}
  word72:u64 = buffer.load.u64.le(s,off72)
  ok72:bool = compare.eq(word72,fields)
  off80:usize = const() {"value":80}
  word80:u64 = buffer.load.u64.le(s,off80)
  ok80:bool = compare.eq(word80,c2)
  off88:usize = const() {"value":88}
  word88:u64 = buffer.load.u64.le(s,off88)
  ok88:bool = compare.eq(word88,item)
  off96:usize = const() {"value":96}
  word96:u64 = buffer.load.u64.le(s,off96)
  ok96:bool = compare.eq(word96,tag)
  header:u64 = const() {"value":64}
  size:u64 = int.add.checked(payload,header)
  count:u64 = int.cast(n) {"mode":"wrap"}
  exact:bool = compare.eq(count,size)
  same0:bool = bool.and(ok0,ok8)
  same1:bool = bool.and(same0,ok16)
  same2:bool = bool.and(same1,ok24)
  same3:bool = bool.and(same2,ok32)
  same4:bool = bool.and(same3,ok40)
  same5:bool = bool.and(same4,ok48)
  same6:bool = bool.and(same5,ok56)
  same7:bool = bool.and(same6,ok64)
  same8:bool = bool.and(same7,ok72)
  same9:bool = bool.and(same8,ok80)
  same10:bool = bool.and(same9,ok88)
  same11:bool = bool.and(same10,ok96)
  same12:bool = bool.and(same11,exact)
  ret(same12)
end
fn qtyped(s:mutbuf,n:u32,session:mutbuf,initial:bool) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,session:mutbuf,initial:bool)
  magic:u64 = const() {"value":3544421251336456520}
  c0:u64 = const() {"value":0}
  off0:usize = const() {"value":0}
  word0:u64 = buffer.load.u64.le(s,off0)
  ok0:bool = compare.eq(word0,magic)
  off8:usize = const() {"value":8}
  word8:u64 = buffer.load.u64.le(s,off8)
  ok8:bool = compare.eq(word8,c0)
  off16:usize = const() {"value":16}
  word16:u64 = buffer.load.u64.le(s,off16)
  ok16:bool = compare.eq(word16,c0)
  off32:usize = const() {"value":32}
  word32:u64 = buffer.load.u64.le(s,off32)
  capacity:u64 = const() {"value":128}
  ok32:bool = compare.le(word32,capacity)
  off40:usize = const() {"value":40}
  word40:u64 = buffer.load.u64.le(s,off40)
  ok40:bool = compare.eq(word40,c0)
  off48:usize = const() {"value":48}
  word48:u64 = buffer.load.u64.le(s,off48)
  ok48:bool = call(session,initial,word32,word48) {"function":"qdeclaration_counts"}
  off56:usize = const() {"value":56}
  word56:u64 = buffer.load.u64.le(s,off56)
  ok56:bool = compare.eq(word56,c0)
  size:usize = const() {"value":24}
  payload:u64 = buffer.load.u64.le(s,size)
  header:u64 = const() {"value":64}
  limit:u64 = const() {"value":131072}
  count:u64 = int.cast(n) {"mode":"wrap"}
  body:u64 = int.sub.wrap(count,header)
  minimum:bool = compare.gt(count,header)
  maximum:bool = compare.le(count,limit)
  exact:bool = compare.eq(body,payload)
  same0:bool = bool.and(ok0,ok8)
  same1:bool = bool.and(same0,ok16)
  same2:bool = bool.and(same1,ok32)
  same3:bool = bool.and(same2,ok40)
  same4:bool = bool.and(same3,ok48)
  same5:bool = bool.and(same4,ok56)
  same6:bool = bool.and(same5,minimum)
  same7:bool = bool.and(same6,maximum)
  same8:bool = bool.and(same7,exact)
  ret(same8)
end
fn qdeclaration_counts(state_0:mutbuf,initial_0:bool,cache_0:u64,steps_0:u64) -> (bool) effects(read,write,trap) entry(start)
block start(state_0:mutbuf,initial_0:bool,cache_0:u64,steps_0:u64)
  size_0:usize = buffer.len(state_0)
  literal1_0:usize = const() {"value":100663368}
  room_0:bool = compare.ge(size_0,literal1_0)
  ok_0:bool = bool.and(initial_0,room_0)
  branch ok_0 inspect(state_0,cache_0,steps_0) reject()
block inspect(w_1:mutbuf,cache_1:u64,steps_1:u64)
  literal2_1:usize = const() {"value":100663296}
  magic_1:u64 = buffer.load.u64.le(w_1,literal2_1)
  literal3_1:usize = const() {"value":100663304}
  error_1:u64 = buffer.load.u64.le(w_1,literal3_1)
  literal4_1:usize = const() {"value":100663312}
  total_1:u64 = buffer.load.u64.le(w_1,literal4_1)
  literal5_1:usize = const() {"value":100663320}
  cached_1:u64 = buffer.load.u64.le(w_1,literal5_1)
  literal6_1:usize = const() {"value":100663328}
  charged_1:u64 = buffer.load.u64.le(w_1,literal6_1)
  literal7_1:usize = const() {"value":100663336}
  partials_1:u64 = buffer.load.u64.le(w_1,literal7_1)
  literal8_1:usize = const() {"value":100663344}
  ready_1:u64 = buffer.load.u64.le(w_1,literal8_1)
  literal9_1:usize = const() {"value":100663360}
  enabled_1:u64 = buffer.load.u64.le(w_1,literal9_1)
  literal10_1:u64 = const() {"value":3544424549871339848}
  signature_1:bool = compare.eq(magic_1,literal10_1)
  literal11_1:u64 = const() {"value":0}
  clean_1:bool = compare.eq(error_1,literal11_1)
  literal12_1:u64 = const() {"value":1}
  done_1:bool = compare.eq(ready_1,literal12_1)
  known_1:bool = bool.and(signature_1,clean_1)
  active_1:bool = bool.and(known_1,done_1)
  literal13_1:u64 = const() {"value":128}
  within_1:bool = compare.le(cache_1,literal13_1)
  literal14_1:u64 = const() {"value":32768}
  budget_1:bool = compare.le(steps_1,literal14_1)
  counted_1:bool = compare.eq(cache_1,cached_1)
  same_1:bool = compare.eq(steps_1,charged_1)
  literal15_1:u64 = const() {"value":16}
  base_1:u64 = int.add.wrap(cache_1,literal15_1)
  complete_1:bool = compare.eq(total_1,base_1)
  cost_1:bool = bool.and(budget_1,same_1)
  bounds_1:bool = bool.and(within_1,counted_1)
  tracked_1:bool = bool.and(bounds_1,complete_1)
  matches_1:bool = bool.and(tracked_1,cost_1)
  valid_1:bool = bool.and(active_1,matches_1)
  zero_cache_1:bool = compare.eq(cache_1,literal11_1)
  zero_steps_1:bool = compare.eq(steps_1,literal11_1)
  absent_1:bool = compare.eq(partials_1,literal11_1)
  empty_1:bool = bool.and(zero_cache_1,zero_steps_1)
  basic_1:bool = bool.and(absent_1,empty_1)
  support_1:bool = compare.eq(enabled_1,literal12_1)
  present_1:bool = compare.gt(partials_1,literal11_1)
  paid_1:bool = compare.ge(steps_1,partials_1)
  charged_work_1:bool = bool.and(present_1,paid_1)
  partial_1:bool = bool.and(charged_work_1,support_1)
  eligible_1:bool = bool.or(basic_1,partial_1)
  schema_1:bool = compare.le(enabled_1,literal12_1)
  permitted_1:bool = bool.and(schema_1,eligible_1)
  accepted_1:bool = bool.and(valid_1,permitted_1)
  ret(accepted_1)
block reject()
  literal16_2:bool = const() {"value":false}
  ret(literal16_2)
end
fn qcommand(s:readbuf,d:mutbuf,t:mutbuf,v:u64) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,t:mutbuf,v:u64)
  ref:usize = const() {"value":104}
  id:u64 = buffer.load.u64.le(d,ref)
  p1:usize = const() {"value":112}
  p2:usize = const() {"value":120}
  p3:usize = const() {"value":128}
  p4:usize = const() {"value":136}
  word1:u64 = buffer.load.u64.le(d,p1)
  flag1:u64 = buffer.load.u64.le(d,p2)
  word2:u64 = buffer.load.u64.le(d,p3)
  flag2:u64 = buffer.load.u64.le(d,p4)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  valid1:bool = compare.eq(word1,three)
  valid2:bool = compare.eq(word2,three)
  chain:bool = compare.ge(v,two)
  partial:bool = compare.ge(v,three)
  want1:u64 = select(chain,one,zero)
  want2:u64 = select(partial,one,zero)
  good1:bool = compare.eq(flag1,want1)
  good2:bool = compare.eq(flag2,want2)
  first:bool = bool.and(valid1,good1)
  second:bool = bool.and(valid2,good2)
  both:bool = bool.and(first,second)
  original:usize = buffer.len(s)
  index:usize = int.cast(id) {"mode":"wrap"}
  header:usize = const() {"value":24}
  room:usize = int.sub.wrap(original,header)
  inside:bool = compare.le(index,room)
  ok:bool = bool.and(both,inside)
  branch ok check(s,d,t,index,chain,partial) reject()
block check(data:readbuf,buf:mutbuf,work:mutbuf,offset:usize,recursive:bool,records:bool)
  kind:u64 = buffer.load.u64.le(data,offset)
  list:u64 = const() {"value":5}
  array:bool = compare.eq(kind,list)
  branch array write(data,buf,work,offset,recursive,records) reject()
block write(src:readbuf,out:mutbuf,stack:mutbuf,at:usize,allow:bool,advanced:bool)
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  e:usize = const() {"value":24}
  val1:u64 = const() {"value":7575681442780226171}
  val2:u64 = const() {"value":7306002068453747054}
  val3:u64 = const() {"value":7957695015292922214}
  val4:u64 = const() {"value":3809907}
  _ = buffer.store.u64.le(out,a,val1)
  _ = buffer.store.u64.le(out,b,val2)
  _ = buffer.store.u64.le(out,c,val3)
  _ = buffer.store.u64.le(out,e,val4)
  prefix0:usize = const() {"value":27}
  stop:usize = call(src,out,stack,at,prefix0) {"function":"qdefinitions"}
  got:bool = compare.gt(stop,a)
  branch got finish(out,stop,allow,advanced) reject()
block finish(target:mutbuf,pos:usize,x:bool,y:bool)
  next:usize = call(target,pos,x,y) {"function":"qtrailer"}
  ret(next)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qtrailer(d:mutbuf,at:usize,x:bool,y:bool) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,x:bool,y:bool)
  eight:usize = const() {"value":8}
  sixteen:usize = const() {"value":16}
  size:usize = const() {"value":19}
  four:usize = const() {"value":4}
  five:usize = const() {"value":5}
  one:usize = const() {"value":1}
  val1:u64 = const() {"value":8318840531470918188}
  val2:u64 = const() {"value":7593465222734902889}
  val3:u64 = const() {"value":3809902}
  val4:u64 = const() {"value":7019269528843461164}
  val5:u64 = const() {"value":7237970023832248172}
  val6:u64 = const() {"value":3809907}
  yes:u64 = const() {"value":1702195828}
  no:u64 = const() {"value":435728179558}
  close:u8 = const() {"value":125}
  chain:u64 = select(x,yes,no)
  chain_len:usize = select(x,four,five)
  partial:u64 = select(y,yes,no)
  partial_len:usize = select(y,four,five)
  pos2:usize = int.add.checked(at,eight)
  pos3:usize = int.add.checked(at,sixteen)
  pos4:usize = int.add.checked(at,size)
  _ = buffer.store.u64.le(d,at,val1)
  _ = buffer.store.u64.le(d,pos2,val2)
  _ = buffer.store.u64.le(d,pos3,val3)
  _ = buffer.store.u64.le(d,pos4,chain)
  start2:usize = int.add.checked(pos4,chain_len)
  pos6:usize = int.add.checked(start2,eight)
  pos7:usize = int.add.checked(start2,sixteen)
  pos8:usize = int.add.checked(start2,size)
  _ = buffer.store.u64.le(d,start2,val4)
  _ = buffer.store.u64.le(d,pos6,val5)
  _ = buffer.store.u64.le(d,pos7,val6)
  _ = buffer.store.u64.le(d,pos8,partial)
  last:usize = int.add.checked(pos8,partial_len)
  _ = buffer.store(d,last,close)
  done:usize = int.add.checked(last,one)
  ret(done)
end
fn qdefinitions(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize) -> (usize) effects(read,write,trap) entry(init)
block init(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize)
  base:usize = const() {"value":4096}
  n:usize = buffer.len(s)
  jump visit(s,o,w,start,prefix,base,n)
block visit(s1:readbuf,o1:mutbuf,w1:mutbuf,p1:usize,j1:usize,sp1:usize,end1:usize)
  enough1:bool = compare.le(p1,end1)
  remaining1:usize = int.sub.wrap(end1,p1)
  header1:usize = const() {"value":16}
  room1:bool = compare.ge(remaining1,header1)
  limit1:usize = const() {"value":64512}
  space1:bool = compare.lt(j1,limit1)
  input1:bool = bool.and(enough1,room1)
  valid1:bool = bool.and(input1,space1)
  branch valid1 read(s1,o1,w1,p1,j1,sp1,end1) reject()
block read(s2:readbuf,o2:mutbuf,w2:mutbuf,p2:usize,j2:usize,sp2:usize,end2:usize)
  off2:usize = const() {"value":8}
  h2:usize = const() {"value":16}
  at2:usize = int.add.checked(p2,off2)
  data2:usize = int.add.checked(p2,h2)
  tag2:u64 = buffer.load.u64.le(s2,p2)
  extent2:u64 = buffer.load.u64.le(s2,at2)
  size2:usize = int.cast(extent2) {"mode":"wrap"}
  avail2:usize = int.sub.checked(end2,data2)
  fits2:bool = compare.le(size2,avail2)
  branch fits2 node(s2,o2,w2,data2,j2,sp2,tag2,size2) reject()
block node(s3:readbuf,o3:mutbuf,w3:mutbuf,p3:usize,j3:usize,sp3:usize,tag3:u64,n3:usize)
  str3:u64 = const() {"value":4}
  text3:bool = compare.eq(tag3,str3)
  stop3:usize = int.add.checked(p3,n3)
  branch text3 string(s3,o3,w3,p3,j3,sp3,stop3,n3) container(s3,o3,w3,p3,j3,sp3,stop3,n3,tag3)
block string(s4:readbuf,o4:mutbuf,w4:mutbuf,p4:usize,j4:usize,sp4:usize,stop4:usize,n4:usize)
  max4:usize = const() {"value":128}
  small4:bool = compare.le(n4,max4)
  branch small4 copy(s4,o4,w4,p4,j4,sp4,stop4,n4) reject()
block copy(s5:readbuf,o5:mutbuf,w5:mutbuf,p5:usize,j5:usize,sp5:usize,stop5:usize,n5:usize)
  quote5:u8 = const() {"value":34}
  one5:usize = const() {"value":1}
  begin5:usize = int.add.checked(j5,one5)
  last5:usize = int.add.checked(begin5,n5)
  next5:usize = int.add.checked(last5,one5)
  simple5:bool = call(s5,p5,stop5) {"function":"qplain"}
  _ = buffer.store(o5,j5,quote5)
  _ = buffer.copy_range(o5,s5,begin5,p5,n5)
  _ = buffer.store(o5,last5,quote5)
  branch simple5 after(s5,o5,w5,stop5,next5,sp5) reject()
block container(s6:readbuf,o6:mutbuf,w6:mutbuf,p6:usize,j6:usize,sp6:usize,stop6:usize,n6:usize,tag6:u64)
  array6:u64 = const() {"value":5}
  object6:u64 = const() {"value":6}
  list6:bool = compare.eq(tag6,array6)
  map6:bool = compare.eq(tag6,object6)
  known6:bool = bool.or(list6,map6)
  cap6:usize = const() {"value":6144}
  depth6:bool = compare.lt(sp6,cap6)
  h6:usize = const() {"value":8}
  head6:bool = compare.ge(n6,h6)
  bounded6:bool = bool.and(depth6,head6)
  good6:bool = bool.and(known6,bounded6)
  branch good6 push(s6,o6,w6,p6,j6,sp6,stop6,tag6,list6) reject()
block push(s7:readbuf,o7:mutbuf,w7:mutbuf,p7:usize,j7:usize,sp7:usize,stop7:usize,tag7:u64,list7:bool)
  left7:u8 = const() {"value":91}
  brace7:u8 = const() {"value":123}
  open7:u8 = select(list7,left7,brace7)
  one7:usize = const() {"value":1}
  eight7:usize = const() {"value":8}
  step7:usize = const() {"value":16}
  at7:usize = int.add.checked(sp7,eight7)
  next7:usize = int.add.checked(sp7,step7)
  dest7:usize = int.add.checked(j7,one7)
  child7:usize = int.add.checked(p7,eight7)
  end7:u64 = int.cast(stop7) {"mode":"wrap"}
  _ = buffer.store.u64.le(w7,sp7,end7)
  _ = buffer.store.u64.le(w7,at7,tag7)
  _ = buffer.store(o7,j7,open7)
  empty7:bool = compare.eq(child7,stop7)
  branch empty7 close(s7,o7,w7,stop7,dest7,sp7,list7) visit(s7,o7,w7,child7,dest7,next7,stop7)
block after(s8:readbuf,o8:mutbuf,w8:mutbuf,p8:usize,j8:usize,sp8:usize)
  floor8:usize = const() {"value":4096}
  final8:bool = compare.eq(sp8,floor8)
  branch final8 done(j8) top(s8,o8,w8,p8,j8,sp8)
block top(s9:readbuf,o9:mutbuf,w9:mutbuf,p9:usize,j9:usize,sp9:usize)
  step9:usize = const() {"value":16}
  eight9:usize = const() {"value":8}
  before9:usize = int.sub.checked(sp9,step9)
  flag9:usize = int.sub.checked(sp9,eight9)
  bound9:u64 = buffer.load.u64.le(w9,before9)
  stop9:usize = int.cast(bound9) {"mode":"wrap"}
  mode9:u64 = buffer.load.u64.le(w9,flag9)
  end9:bool = compare.eq(stop9,p9)
  array9:u64 = const() {"value":5}
  list9:bool = compare.eq(mode9,array9)
  branch end9 close(s9,o9,w9,p9,j9,before9,list9) next(s9,o9,w9,p9,j9,sp9,stop9,flag9,mode9,list9)
block next(s10:readbuf,o10:mutbuf,w10:mutbuf,p10:usize,j10:usize,sp10:usize,stop10:usize,flag10:usize,mode10:u64,list10:bool)
  colon10:u8 = const() {"value":58}
  comma10:u8 = const() {"value":44}
  key10:u64 = const() {"value":6}
  value10:u64 = const() {"value":7}
  afterkey10:bool = compare.eq(mode10,key10)
  switched10:u64 = select(afterkey10,value10,key10)
  new10:u64 = select(list10,mode10,switched10)
  sep10:u8 = select(afterkey10,colon10,comma10)
  _ = buffer.store.u64.le(w10,flag10,new10)
  _ = buffer.store(o10,j10,sep10)
  one10:usize = const() {"value":1}
  dest10:usize = int.add.checked(j10,one10)
  jump visit(s10,o10,w10,p10,dest10,sp10,stop10)
block close(s11:readbuf,o11:mutbuf,w11:mutbuf,p11:usize,j11:usize,sp11:usize,list11:bool)
  right11:u8 = const() {"value":93}
  brace11:u8 = const() {"value":125}
  char11:u8 = select(list11,right11,brace11)
  _ = buffer.store(o11,j11,char11)
  one11:usize = const() {"value":1}
  dest11:usize = int.add.checked(j11,one11)
  jump after(s11,o11,w11,p11,dest11,sp11)
block done(result:usize)
  ret(result)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qplain(src:readbuf,first:usize,last:usize) -> (bool) effects(read,write,trap) entry(init)
block init(src:readbuf,first:usize,last:usize)
  jump start(src,first,last)
block start(s:readbuf,at:usize,stop:usize)
  done:bool = compare.eq(at,stop)
  branch done accept() test(s,at,stop)
block test(data:readbuf,pos:usize,end:usize)
  c:u8 = buffer.load(data,pos)
  low:u8 = const() {"value":32}
  high:u8 = const() {"value":126}
  quote:u8 = const() {"value":34}
  slash:u8 = const() {"value":92}
  a:bool = compare.ge(c,low)
  b:bool = compare.le(c,high)
  d:bool = compare.ne(c,quote)
  e:bool = compare.ne(c,slash)
  printable:bool = bool.and(a,b)
  safe:bool = bool.and(d,e)
  ok:bool = bool.and(printable,safe)
  one:usize = const() {"value":1}
  next:usize = int.add.checked(pos,one)
  branch ok start(data,next,end) reject()
block accept()
  yes:bool = const() {"value":true}
  ret(yes)
block reject()
  no:bool = const() {"value":false}
  ret(no)
end
fn qpacket(src:readbuf,dst:mutbuf,stage:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,stage:mutbuf)
  length:usize = buffer.len(src)
  limit:usize = const() {"value":49920}
  fits:bool = compare.le(length,limit)
  branch fits reserve(src,dst) reject()
block reserve(raw:readbuf,output:mutbuf)
  size:usize = const() {"value":2097152}
  owner:buffer,allocated:bool = buffer.try_new(size)
  branch allocated encode(raw,output,owner) drop(owner)
block drop(empty:buffer)
  _ = owner.drop(empty)
  jump reject()
block encode(data:readbuf,target:mutbuf,storage:buffer)
  state:mutbuf = borrow.mut(storage)
  result:u32 = call(data,target,state) {"function":"qwrapped"}
  _ = loan.end(state)
  _ = owner.drop(storage)
  ret(result)
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn qwrapped(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  a:u64 = const() {"value":0}
  b:u64 = const() {"value":8}
  c:u64 = const() {"value":16}
  d:u64 = const() {"value":24}
  e:u64 = const() {"value":32}
  f:u64 = const() {"value":40}
  g:u64 = const() {"value":48}
  h:u64 = const() {"value":56}
  request:u64 = const() {"value":3544422286322911560}
  reply:u64 = const() {"value":3544421186811283784}
  digits:u64 = const() {"value":4300}
  one:u64 = const() {"value":1}
  first:u64 = call(w,a,request) {"function":"qf21"}
  second:u64 = call(w,b,digits) {"function":"qf21"}
  third:u64 = call(w,c,one) {"function":"qf21"}
  fourth:u64 = call(w,d,a) {"function":"qf21"}
  fifth:u64 = call(w,e,a) {"function":"qf21"}
  sixth:u64 = call(w,f,a) {"function":"qf21"}
  seventh:u64 = call(w,g,a) {"function":"qf21"}
  eighth:u64 = call(w,h,a) {"function":"qf21"}
  result:u32 = call(s,o,w) {"function":"qf0"}
  size:u64 = int.cast(result) {"mode":"wrap"}
  in_bytes:usize = buffer.len(s)
  out_bytes:usize = buffer.len(o)
  len:u64 = int.cast(in_bytes) {"mode":"wrap"}
  cap:u64 = int.cast(out_bytes) {"mode":"wrap"}
  enough:bool = compare.ge(size,c)
  fits:bool = compare.le(size,cap)
  valid_size:bool = bool.and(enough,fits)
  magic:u64 = call(w,a) {"function":"qf20"}
  written:u64 = call(w,b) {"function":"qf20"}
  bound:u64 = call(w,c) {"function":"qf20"}
  mode:u64 = call(w,d) {"function":"qf20"}
  legacy:u64 = call(w,e) {"function":"qf20"}
  read:u64 = call(w,f) {"function":"qf20"}
  nodes:u64 = call(w,g) {"function":"qf20"}
  version:u64 = call(w,h) {"function":"qf20"}
  maximum:u64 = const() {"value":262144}
  header:bool = compare.eq(magic,reply)
  output:bool = compare.eq(written,size)
  policy:bool = compare.eq(bound,digits)
  pair:bool = compare.eq(mode,one)
  current:bool = compare.eq(legacy,a)
  input:bool = compare.eq(read,len)
  present:bool = compare.ge(nodes,one)
  within:bool = compare.le(nodes,maximum)
  correct:bool = compare.eq(version,one)
  range:bool = bool.and(present,within)
  extent:bool = bool.and(valid_size,output)
  shape:bool = bool.and(header,correct)
  manifest:bool = bool.and(extent,shape)
  settings:bool = bool.and(policy,pair)
  data:bool = bool.and(current,input)
  identity:bool = bool.and(settings,data)
  accepted:bool = bool.and(manifest,identity)
  ok:bool = bool.and(accepted,range)
  branch ok done(result) reject()
block done(length:u32)
  ret(length)
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn qf20(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u8 = buffer.load(v0,v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v1,v5)
  v7:usize = int.cast(v6) {"mode":"wrap"}
  v8:u8 = buffer.load(v0,v7)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = const() {"value":8}
  v11:u64 = int.shl.checked(v9,v10)
  v12:u64 = bit.or(v4,v11)
  v13:u64 = const() {"value":2}
  v14:u64 = int.add.wrap(v1,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u8 = buffer.load(v0,v15)
  v17:u64 = int.cast(v16) {"mode":"wrap"}
  v18:u64 = const() {"value":16}
  v19:u64 = int.shl.checked(v17,v18)
  v20:u64 = bit.or(v12,v19)
  v21:u64 = const() {"value":3}
  v22:u64 = int.add.wrap(v1,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  v24:u8 = buffer.load(v0,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":24}
  v27:u64 = int.shl.checked(v25,v26)
  v28:u64 = bit.or(v20,v27)
  v29:u64 = const() {"value":4}
  v30:u64 = int.add.wrap(v1,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u8 = buffer.load(v0,v31)
  v33:u64 = int.cast(v32) {"mode":"wrap"}
  v34:u64 = const() {"value":32}
  v35:u64 = int.shl.checked(v33,v34)
  v36:u64 = bit.or(v28,v35)
  v37:u64 = const() {"value":5}
  v38:u64 = int.add.wrap(v1,v37)
  v39:usize = int.cast(v38) {"mode":"wrap"}
  v40:u8 = buffer.load(v0,v39)
  v41:u64 = int.cast(v40) {"mode":"wrap"}
  v42:u64 = const() {"value":40}
  v43:u64 = int.shl.checked(v41,v42)
  v44:u64 = bit.or(v36,v43)
  v45:u64 = const() {"value":6}
  v46:u64 = int.add.wrap(v1,v45)
  v47:usize = int.cast(v46) {"mode":"wrap"}
  v48:u8 = buffer.load(v0,v47)
  v49:u64 = int.cast(v48) {"mode":"wrap"}
  v50:u64 = const() {"value":48}
  v51:u64 = int.shl.checked(v49,v50)
  v52:u64 = bit.or(v44,v51)
  v53:u64 = const() {"value":7}
  v54:u64 = int.add.wrap(v1,v53)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  v56:u8 = buffer.load(v0,v55)
  v57:u64 = int.cast(v56) {"mode":"wrap"}
  v58:u64 = const() {"value":56}
  v59:u64 = int.shl.checked(v57,v58)
  v60:u64 = bit.or(v52,v59)
  ret(v60)
end
fn qf21(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u8 = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store(v0,v3,v4)
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.shr.checked(v2,v7)
  v9:usize = int.cast(v6) {"mode":"wrap"}
  v10:u8 = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store(v0,v9,v10)
  v11:u64 = const() {"value":2}
  v12:u64 = int.add.wrap(v1,v11)
  v13:u64 = const() {"value":16}
  v14:u64 = int.shr.checked(v2,v13)
  v15:usize = int.cast(v12) {"mode":"wrap"}
  v16:u8 = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store(v0,v15,v16)
  v17:u64 = const() {"value":3}
  v18:u64 = int.add.wrap(v1,v17)
  v19:u64 = const() {"value":24}
  v20:u64 = int.shr.checked(v2,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  v22:u8 = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store(v0,v21,v22)
  v23:u64 = const() {"value":4}
  v24:u64 = int.add.wrap(v1,v23)
  v25:u64 = const() {"value":32}
  v26:u64 = int.shr.checked(v2,v25)
  v27:usize = int.cast(v24) {"mode":"wrap"}
  v28:u8 = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store(v0,v27,v28)
  v29:u64 = const() {"value":5}
  v30:u64 = int.add.wrap(v1,v29)
  v31:u64 = const() {"value":40}
  v32:u64 = int.shr.checked(v2,v31)
  v33:usize = int.cast(v30) {"mode":"wrap"}
  v34:u8 = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store(v0,v33,v34)
  v35:u64 = const() {"value":6}
  v36:u64 = int.add.wrap(v1,v35)
  v37:u64 = const() {"value":48}
  v38:u64 = int.shr.checked(v2,v37)
  v39:usize = int.cast(v36) {"mode":"wrap"}
  v40:u8 = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store(v0,v39,v40)
  v41:u64 = const() {"value":7}
  v42:u64 = int.add.wrap(v1,v41)
  v43:u64 = const() {"value":56}
  v44:u64 = int.shr.checked(v2,v43)
  v45:usize = int.cast(v42) {"mode":"wrap"}
  v46:u8 = int.cast(v44) {"mode":"wrap"}
  _ = buffer.store(v0,v45,v46)
  ret(v2)
end
fn qc17(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":100728832}
  v2:u64 = const() {"value":1}
  v3:u64 = int.sub.wrap(v0,v2)
  v4:u64 = const() {"value":40960}
  v5:u64 = int.mul.wrap(v3,v4)
  v6:u64 = int.add.wrap(v1,v5)
  ret(v6)
end
fn qc18(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:bool = compare.eq(v1,v2)
  branch v3 b2(v0,v1,v3) b1(v0,v1)
block b1(v4:readbuf,v5:u64)
  v10:u64 = const() {"value":100663296}
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v4,v12) {"function":"qc39"}
  v14:bool = compare.gt(v5,v13)
  jump b2(v4,v5,v14)
block b2(v7:readbuf,v8:u64,v9:bool)
  branch v9 b4(v7,v8,v9) b3(v7,v8)
block b3(v15:readbuf,v16:u64)
  v21:u64 = const() {"value":144}
  v22:bool = compare.gt(v16,v21)
  jump b4(v15,v16,v22)
block b4(v18:readbuf,v19:u64,v20:bool)
  branch v20 b5(v18) b6(v18,v19)
block b5(v23:readbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b6(v25:readbuf,v26:u64)
  v28:u64 = call(v26) {"function":"qc17"}
  v29:u64 = const() {"value":37872}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = call(v25,v30) {"function":"qc39"}
  v32:u64 = const() {"value":1}
  v33:bool = compare.eq(v31,v32)
  v34:u64 = const() {"value":0}
  v35:u64 = select(v33,v32,v34)
  ret(v35)
end
fn qc39(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v2)
block b1(v3:readbuf,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":8}
  v8:bool = compare.lt(v5,v7)
  branch v8 b2(v3,v4,v5,v6) b3(v3,v6)
block b2(v9:readbuf,v10:u64,v11:u64,v12:u64)
  v17:u64 = int.add.wrap(v10,v11)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u8 = buffer.load(v9,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":8}
  v22:u64 = int.mul.wrap(v11,v21)
  v23:u64 = int.shl.checked(v20,v22)
  v24:u64 = bit.or(v12,v23)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v11,v25)
  jump b1(v9,v10,v26,v24)
block b3(v13:readbuf,v16:u64)
  ret(v16)
end
fn qt4(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":67108864}
  v2:bool = compare.lt(v0,v1)
  v3:u64 = const() {"value":33554432}
  v4:u64 = select(v2,v3,v1)
  ret(v4)
end
fn qt5(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":18446744073709551615}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = call(v6,v7) {"function":"qf20"}
  ret(v9)
end
fn qt8(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qt5"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v4)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qt5"}
  v12:u64 = const() {"value":6}
  v13:bool = compare.ne(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":18446744073709551615}
  ret(v18)
block b4(v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":24}
  v20:u64 = int.add.wrap(v17,v19)
  v21:u64 = call(v16,v20) {"function":"qf20"}
  v22:u64 = const() {"value":18446744073709551615}
  v23:bool = compare.eq(v21,v22)
  v24:u64 = call(v17) {"function":"qt4"}
  v25:u64 = const() {"value":64}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = const() {"value":56}
  v28:u64 = int.mul.wrap(v21,v27)
  v29:u64 = int.add.wrap(v26,v28)
  v30:u64 = select(v23,v22,v29)
  ret(v30)
end
fn qt9(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":18446744073709551615}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = const() {"value":16}
  v10:u64 = int.add.wrap(v7,v9)
  v11:u64 = call(v6,v10) {"function":"qf20"}
  v12:u64 = const() {"value":18446744073709551615}
  v13:bool = compare.eq(v11,v12)
  v14:u64 = call(v7) {"function":"qt4"}
  v15:u64 = const() {"value":64}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = const() {"value":56}
  v18:u64 = int.mul.wrap(v11,v17)
  v19:u64 = int.add.wrap(v16,v18)
  v20:u64 = select(v13,v12,v19)
  ret(v20)
end
fn qt11(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qt5"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":18446744073709551615}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = call(v9,v10) {"function":"qt8"}
  jump b3(v9,v11,v13)
block b3(v14:mutbuf,v16:u64,v17:u64)
  v18:u64 = const() {"value":18446744073709551615}
  v19:bool = compare.ne(v17,v18)
  branch v19 b4(v14,v16,v17) b5(v14)
block b4(v20:mutbuf,v22:u64,v23:u64)
  v28:u64 = call(v20,v23) {"function":"qt75"}
  v29:bool = compare.eq(v28,v22)
  branch v29 b6(v20,v23) b7(v20,v22,v23)
block b5(v24:mutbuf)
  v39:u64 = const() {"value":18446744073709551615}
  ret(v39)
block b6(v30:mutbuf,v33:u64)
  ret(v33)
block b7(v34:mutbuf,v36:u64,v37:u64)
  v38:u64 = call(v34,v37) {"function":"qt9"}
  jump b3(v34,v36,v38)
end
fn qt13(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:bool = compare.ne(v2,v3)
  branch v7 b1(v0) b2(v0,v1,v3,v4,v5,v6)
block b1(v8:mutbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b2(v15:mutbuf,v16:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v23:u64 = const() {"value":0}
  jump b3(v15,v16,v18,v19,v20,v21,v23)
block b3(v24:mutbuf,v25:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v32:bool = compare.lt(v31,v27)
  branch v32 b4(v24,v25,v27,v28,v29,v30,v31) b5(v24)
block b4(v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v49:u64 = const() {"value":8}
  v50:u64 = int.mul.wrap(v40,v49)
  v51:bool = compare.ge(v40,v49)
  branch v51 b6(v33,v34,v36,v37,v38,v39,v40) b8(v33,v34,v36,v37,v38,v39,v40,v37,v50)
block b5(v41:mutbuf)
  v152:u64 = const() {"value":1}
  ret(v152)
block b6(v52:mutbuf,v53:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64)
  v72:u64 = const() {"value":8}
  v73:u64 = int.sub.wrap(v59,v72)
  v74:u64 = int.mul.wrap(v73,v72)
  jump b8(v52,v53,v55,v56,v57,v58,v59,v57,v74)
block b8(v75:mutbuf,v76:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64)
  v85:u64 = const() {"value":16}
  v86:bool = compare.ge(v82,v85)
  branch v86 b9(v75,v76,v78,v79,v80,v81,v82) b11(v75,v76,v78,v79,v80,v81,v82,v83,v84)
block b9(v87:mutbuf,v88:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v107:u64 = const() {"value":16}
  v108:u64 = int.sub.wrap(v94,v107)
  v109:u64 = const() {"value":8}
  v110:u64 = int.mul.wrap(v108,v109)
  jump b11(v87,v88,v90,v91,v92,v93,v94,v93,v110)
block b11(v111:mutbuf,v112:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v121:u64 = int.add.wrap(v112,v118)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  v123:u8 = buffer.load(v111,v122)
  v124:u64 = int.cast(v123) {"mode":"wrap"}
  v125:u64 = int.shr.checked(v119,v120)
  v126:u64 = const() {"value":255}
  v127:u64 = bit.and(v125,v126)
  v128:bool = compare.ne(v124,v127)
  branch v128 b12(v111) b13(v111,v112,v114,v115,v116,v117,v118)
block b12(v129:mutbuf)
  v149:u64 = const() {"value":0}
  ret(v149)
block b13(v139:mutbuf,v140:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64)
  v150:u64 = const() {"value":1}
  v151:u64 = int.add.wrap(v146,v150)
  jump b3(v139,v140,v142,v143,v144,v145,v151)
end
fn qt75(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qt4"}
  v3:u64 = const() {"value":40}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = call(v0,v4) {"function":"qf20"}
  v6:u64 = int.add.wrap(v2,v5)
  v7:u64 = const() {"value":48}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = call(v0,v8) {"function":"qf20"}
  v10:u64 = const() {"value":2}
  v11:u64 = const() {"value":28783}
  v12:u64 = const() {"value":0}
  v13:u64 = call(v0,v6,v9,v10,v11,v12,v12) {"function":"qt13"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.eq(v13,v14)
  branch v15 b1(v0) b2(v0,v6,v9)
block b1(v16:mutbuf)
  v24:u64 = const() {"value":1}
  ret(v24)
block b2(v20:mutbuf,v22:u64,v23:u64)
  v25:u64 = const() {"value":11}
  v26:u64 = const() {"value":7598814394216506724}
  v27:u64 = const() {"value":7564911}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v20,v22,v23,v25,v26,v27,v28) {"function":"qt13"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b3(v20) b4(v20,v22,v23)
block b3(v32:mutbuf)
  v40:u64 = const() {"value":2}
  ret(v40)
block b4(v36:mutbuf,v38:u64,v39:u64)
  v41:u64 = const() {"value":15}
  v42:u64 = const() {"value":8532477904463029618}
  v43:u64 = const() {"value":31078114522259301}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v36,v38,v39,v41,v42,v43,v44) {"function":"qt13"}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v45,v46)
  branch v47 b5(v36) b6(v36,v38,v39)
block b5(v48:mutbuf)
  v56:u64 = const() {"value":4}
  ret(v56)
block b6(v52:mutbuf,v54:u64,v55:u64)
  v57:u64 = const() {"value":15}
  v58:u64 = const() {"value":6875977836641018224}
  v59:u64 = const() {"value":32480064979559794}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v52,v54,v55,v57,v58,v59,v60) {"function":"qt13"}
  v62:u64 = const() {"value":1}
  v63:bool = compare.eq(v61,v62)
  branch v63 b7(v52) b8(v52,v54,v55)
block b7(v64:mutbuf)
  v72:u64 = const() {"value":8}
  ret(v72)
block b8(v68:mutbuf,v70:u64,v71:u64)
  v73:u64 = const() {"value":3}
  v74:u64 = const() {"value":6710642}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v68,v70,v71,v73,v74,v75,v75) {"function":"qt13"}
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v76,v77)
  branch v78 b9(v68) b10(v68,v70,v71)
block b9(v79:mutbuf)
  v87:u64 = const() {"value":16}
  ret(v87)
block b10(v83:mutbuf,v85:u64,v86:u64)
  v88:u64 = const() {"value":4}
  v89:u64 = const() {"value":1702060386}
  v90:u64 = const() {"value":0}
  v91:u64 = call(v83,v85,v86,v88,v89,v90,v90) {"function":"qt13"}
  v92:u64 = const() {"value":1}
  v93:bool = compare.eq(v91,v92)
  branch v93 b11(v83) b12(v83,v85,v86)
block b11(v94:mutbuf)
  v102:u64 = const() {"value":32}
  ret(v102)
block b12(v98:mutbuf,v100:u64,v101:u64)
  v103:u64 = const() {"value":11}
  v104:u64 = const() {"value":7596553777019711081}
  v105:u64 = const() {"value":6579578}
  v106:u64 = const() {"value":0}
  v107:u64 = call(v98,v100,v101,v103,v104,v105,v106) {"function":"qt13"}
  v108:u64 = const() {"value":1}
  v109:bool = compare.eq(v107,v108)
  branch v109 b13(v98) b14(v98,v100,v101)
block b13(v110:mutbuf)
  v118:u64 = const() {"value":64}
  ret(v118)
block b14(v114:mutbuf,v116:u64,v117:u64)
  v119:u64 = const() {"value":4}
  v120:u64 = const() {"value":1684957547}
  v121:u64 = const() {"value":0}
  v122:u64 = call(v114,v116,v117,v119,v120,v121,v121) {"function":"qt13"}
  v123:u64 = const() {"value":1}
  v124:bool = compare.eq(v122,v123)
  branch v124 b15(v114) b16(v114,v116,v117)
block b15(v125:mutbuf)
  v133:u64 = const() {"value":128}
  ret(v133)
block b16(v129:mutbuf,v131:u64,v132:u64)
  v134:u64 = const() {"value":4}
  v135:u64 = const() {"value":1701667182}
  v136:u64 = const() {"value":0}
  v137:u64 = call(v129,v131,v132,v134,v135,v136,v136) {"function":"qt13"}
  v138:u64 = const() {"value":1}
  v139:bool = compare.eq(v137,v138)
  branch v139 b17(v129) b18(v129,v131,v132)
block b17(v140:mutbuf)
  v148:u64 = const() {"value":256}
  ret(v148)
block b18(v144:mutbuf,v146:u64,v147:u64)
  v149:u64 = const() {"value":6}
  v150:u64 = const() {"value":126913623515504}
  v151:u64 = const() {"value":0}
  v152:u64 = call(v144,v146,v147,v149,v150,v151,v151) {"function":"qt13"}
  v153:u64 = const() {"value":1}
  v154:bool = compare.eq(v152,v153)
  branch v154 b19(v144) b20(v144,v146,v147)
block b19(v155:mutbuf)
  v163:u64 = const() {"value":512}
  ret(v163)
block b20(v159:mutbuf,v161:u64,v162:u64)
  v164:u64 = const() {"value":6}
  v165:u64 = const() {"value":126875152509286}
  v166:u64 = const() {"value":0}
  v167:u64 = call(v159,v161,v162,v164,v165,v166,v166) {"function":"qt13"}
  v168:u64 = const() {"value":1}
  v169:bool = compare.eq(v167,v168)
  branch v169 b21(v159) b22(v159,v161,v162)
block b21(v170:mutbuf)
  v178:u64 = const() {"value":1024}
  ret(v178)
block b22(v174:mutbuf,v176:u64,v177:u64)
  v179:u64 = const() {"value":8}
  v180:u64 = const() {"value":8319395776320135542}
  v181:u64 = const() {"value":0}
  v182:u64 = call(v174,v176,v177,v179,v180,v181,v181) {"function":"qt13"}
  v183:u64 = const() {"value":1}
  v184:bool = compare.eq(v182,v183)
  branch v184 b23(v174) b24(v174,v176,v177)
block b23(v185:mutbuf)
  v193:u64 = const() {"value":2048}
  ret(v193)
block b24(v189:mutbuf,v191:u64,v192:u64)
  v194:u64 = const() {"value":5}
  v195:u64 = const() {"value":435744240755}
  v196:u64 = const() {"value":0}
  v197:u64 = call(v189,v191,v192,v194,v195,v196,v196) {"function":"qt13"}
  v198:u64 = const() {"value":1}
  v199:bool = compare.eq(v197,v198)
  branch v199 b25(v189) b26(v189,v191,v192)
block b25(v200:mutbuf)
  v208:u64 = const() {"value":4096}
  ret(v208)
block b26(v204:mutbuf,v206:u64,v207:u64)
  v209:u64 = const() {"value":6}
  v210:u64 = const() {"value":128009175786866}
  v211:u64 = const() {"value":0}
  v212:u64 = call(v204,v206,v207,v209,v210,v211,v211) {"function":"qt13"}
  v213:u64 = const() {"value":1}
  v214:bool = compare.eq(v212,v213)
  branch v214 b27(v204) b28(v204,v206,v207)
block b27(v215:mutbuf)
  v223:u64 = const() {"value":8192}
  ret(v223)
block b28(v219:mutbuf,v221:u64,v222:u64)
  v224:u64 = const() {"value":4}
  v225:u64 = const() {"value":1819045744}
  v226:u64 = const() {"value":0}
  v227:u64 = call(v219,v221,v222,v224,v225,v226,v226) {"function":"qt13"}
  v228:u64 = const() {"value":1}
  v229:bool = compare.eq(v227,v228)
  branch v229 b29(v219) b30(v219,v221,v222)
block b29(v230:mutbuf)
  v238:u64 = const() {"value":16384}
  ret(v238)
block b30(v234:mutbuf,v236:u64,v237:u64)
  v239:u64 = const() {"value":6}
  v240:u64 = const() {"value":119182715674979}
  v241:u64 = const() {"value":0}
  v242:u64 = call(v234,v236,v237,v239,v240,v241,v241) {"function":"qt13"}
  v243:u64 = const() {"value":1}
  v244:bool = compare.eq(v242,v243)
  branch v244 b31(v234) b32(v234,v236,v237)
block b31(v245:mutbuf)
  v253:u64 = const() {"value":32768}
  ret(v253)
block b32(v249:mutbuf,v251:u64,v252:u64)
  v254:u64 = const() {"value":4}
  v255:u64 = const() {"value":1701869940}
  v256:u64 = const() {"value":0}
  v257:u64 = call(v249,v251,v252,v254,v255,v256,v256) {"function":"qt13"}
  v258:u64 = const() {"value":1}
  v259:bool = compare.eq(v257,v258)
  branch v259 b33(v249) b34(v249,v251,v252)
block b33(v260:mutbuf)
  v268:u64 = const() {"value":65536}
  ret(v268)
block b34(v264:mutbuf,v266:u64,v267:u64)
  v269:u64 = const() {"value":4}
  v270:u64 = const() {"value":1936159329}
  v271:u64 = const() {"value":0}
  v272:u64 = call(v264,v266,v267,v269,v270,v271,v271) {"function":"qt13"}
  v273:u64 = const() {"value":1}
  v274:bool = compare.eq(v272,v273)
  branch v274 b35(v264) b36(v264,v266,v267)
block b35(v275:mutbuf)
  v283:u64 = const() {"value":131072}
  ret(v283)
block b36(v279:mutbuf,v281:u64,v282:u64)
  v284:u64 = const() {"value":7}
  v285:u64 = const() {"value":30506403037864304}
  v286:u64 = const() {"value":0}
  v287:u64 = call(v279,v281,v282,v284,v285,v286,v286) {"function":"qt13"}
  v288:u64 = const() {"value":1}
  v289:bool = compare.eq(v287,v288)
  branch v289 b37(v279) b38(v279,v281,v282)
block b37(v290:mutbuf)
  v298:u64 = const() {"value":262144}
  ret(v298)
block b38(v294:mutbuf,v296:u64,v297:u64)
  v299:u64 = const() {"value":7}
  v300:u64 = const() {"value":32491060197614962}
  v301:u64 = const() {"value":0}
  v302:u64 = call(v294,v296,v297,v299,v300,v301,v301) {"function":"qt13"}
  v303:u64 = const() {"value":1}
  v304:bool = compare.eq(v302,v303)
  branch v304 b39(v294) b40(v294,v296,v297)
block b39(v305:mutbuf)
  v313:u64 = const() {"value":524288}
  ret(v313)
block b40(v309:mutbuf,v311:u64,v312:u64)
  v314:u64 = const() {"value":12}
  v315:u64 = const() {"value":7809081716759618930}
  v316:u64 = const() {"value":1936613743}
  v317:u64 = const() {"value":0}
  v318:u64 = call(v309,v311,v312,v314,v315,v316,v317) {"function":"qt13"}
  v319:u64 = const() {"value":1}
  v320:bool = compare.eq(v318,v319)
  branch v320 b41(v309) b42(v309,v311,v312)
block b41(v321:mutbuf)
  v329:u64 = const() {"value":1048576}
  ret(v329)
block b42(v325:mutbuf,v327:u64,v328:u64)
  v330:u64 = const() {"value":5}
  v331:u64 = const() {"value":469786321264}
  v332:u64 = const() {"value":0}
  v333:u64 = call(v325,v327,v328,v330,v331,v332,v332) {"function":"qt13"}
  v334:u64 = const() {"value":1}
  v335:bool = compare.eq(v333,v334)
  branch v335 b43(v325) b44(v325,v327,v328)
block b43(v336:mutbuf)
  v344:u64 = const() {"value":2097152}
  ret(v344)
block b44(v340:mutbuf,v342:u64,v343:u64)
  v345:u64 = const() {"value":4}
  v346:u64 = const() {"value":1802723700}
  v347:u64 = const() {"value":0}
  v348:u64 = call(v340,v342,v343,v345,v346,v347,v347) {"function":"qt13"}
  v349:u64 = const() {"value":1}
  v350:bool = compare.eq(v348,v349)
  branch v350 b45(v340) b46(v340,v342,v343)
block b45(v351:mutbuf)
  v359:u64 = const() {"value":4194304}
  ret(v359)
block b46(v355:mutbuf,v357:u64,v358:u64)
  v360:u64 = const() {"value":9}
  v361:u64 = const() {"value":7957695015192261990}
  v362:u64 = const() {"value":115}
  v363:u64 = const() {"value":0}
  v364:u64 = call(v355,v357,v358,v360,v361,v362,v363) {"function":"qt13"}
  v365:u64 = const() {"value":1}
  v366:bool = compare.eq(v364,v365)
  v367:u64 = const() {"value":8388608}
  v368:u64 = select(v366,v367,v363)
  ret(v368)
end
fn qinitialize(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,n:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,n:usize)
  data:usize = const() {"value":67108864}
  session:usize = const() {"value":134217728}
  result:buffer,ok1:bool = buffer.try_new(data)
  state:buffer,ok2:bool = buffer.try_new(session)
  ok:bool = bool.and(ok1,ok2)
  branch ok begin(p,o,t,w,nil,v,n,result,state) drop(result,state)
block begin(src:readbuf,out:mutbuf,buf:mutbuf,work:mutbuf,empty:readbuf,version:u64,size:usize,reply:buffer,owner:buffer)
  output:mutbuf = borrow.mut(reply)
  types:mutbuf = borrow.mut(owner)
  status:u32 = call(src,out,buf,work,empty,version,output,types,size) {"function":"qcycle"}
  _ = loan.end(types)
  _ = loan.end(output)
  _ = owner.drop(owner)
  _ = owner.drop(reply)
  ret(status)
block drop(dead1:buffer,dead2:buffer)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn qcycle(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,d:mutbuf,state:mutbuf,n:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,w:mutbuf,nil:readbuf,v:u64,d:mutbuf,state:mutbuf,n:usize)
  first:usize = const() {"value":208}
  one:u64 = const() {"value":1}
  ten:u64 = const() {"value":10}
  ctrl:usize = const() {"value":780000}
  control_bytes:usize = const() {"value":100000}
  empty_byte:u8 = const() {"value":0}
  _ = buffer.fill_range(t,ctrl,control_bytes,empty_byte)
  jump send(p,o,t,w,nil,v,d,state,n,first,one,one,ten)
block send(p1:readbuf,o1:mutbuf,t1:mutbuf,w1:mutbuf,e1:readbuf,v1:u64,d1:mutbuf,s1:mutbuf,n1:usize,at1:usize,id1:u64,k1:u64,h1:u64)
  next1:usize = call(o1,at1,t1,n1) {"function":"qappend"}
  typer:bool = const() {"value":true}
  count1:u32 = call(t1,d1,s1,n1,typer) {"function":"qinvoke"}
  length1:usize = int.cast(count1) {"mode":"wrap"}
  after1:usize = call(o1,next1,d1,length1) {"function":"qappend"}
  size1:usize = call(d1,count1,s1,t1,id1,k1) {"function":"qorigin_receive"}
  task_kind:u64 = const() {"value":5}
  task_active:bool = compare.eq(k1,task_kind)
  step_position:usize = const() {"value":780064}
  value_position:usize = const() {"value":16}
  previous_step:u64 = buffer.load.u64.le(t1,step_position)
  issued_step:u64 = buffer.load.u64.le(d1,value_position)
  active_step:u64 = select(task_active,issued_step,previous_step)
  _ = buffer.store.u64.le(t1,step_position,active_step)
  z1:usize = const() {"value":0}
  room1:bool = compare.gt(after1,z1)
  valid1:bool = compare.gt(size1,z1)
  ok1:bool = bool.and(room1,valid1)
  branch ok1 accept(p1,o1,t1,w1,e1,v1,d1,s1,size1,after1,id1,k1,h1) reject()
block accept(p2:readbuf,o2:mutbuf,t2:mutbuf,w2:mutbuf,e2:readbuf,v2:u64,d2:mutbuf,s2:mutbuf,n2:usize,at2:usize,id2:u64,k2:u64,h2:u64)
  next2:usize = call(o2,at2,t2,n2) {"function":"qappend"}
  ctor:bool = const() {"value":false}
  count2:u32 = call(t2,d2,w2,n2,ctor) {"function":"qinvoke"}
  header2:usize = const() {"value":64}
  after2:usize = call(o2,next2,d2,header2) {"function":"qappend"}
  zero2:u64 = const() {"value":0}
  first2:u64 = const() {"value":1}
  second2:u64 = const() {"value":2}
  third2:u64 = const() {"value":3}
  init2:bool = compare.eq(k2,first2)
  stage2:u64 = select(init2,second2,third2)
  ok2:bool = call(d2,count2,zero2,h2,stage2,v2,id2,zero2) {"function":"qframe"}
  branch ok2 resume(p2,o2,t2,w2,e2,v2,d2,s2,after2,id2) reject()
block resume(p3:readbuf,o3:mutbuf,t3:mutbuf,w3:mutbuf,e3:readbuf,v3:u64,d3:mutbuf,s3:mutbuf,at3:usize,id3:u64)
  state3:readbuf = borrow.read(s3)
  count3:u32 = call(state3,t3,w3) {"function":"qc0"}
  _ = loan.end(state3)
  header3:usize = const() {"value":64}
  after3:usize = call(o3,at3,t3,header3) {"function":"qappend"}
  a3:usize = const() {"value":24}
  b3:usize = const() {"value":56}
  phase3:u64 = buffer.load.u64.le(t3,a3)
  kind3:u64 = buffer.load.u64.le(t3,b3)
  one3:u64 = const() {"value":1}
  two3:u64 = const() {"value":2}
  three3:u64 = const() {"value":3}
  zero3:u64 = const() {"value":0}
  done3:bool = compare.eq(kind3,zero3)
  more3:u64 = int.add.checked(id3,one3)
  request3:u64 = select(done3,id3,more3)
  ready3:bool = call(t3,count3,two3,phase3,three3,v3,request3,kind3) {"function":"qframe"}
  phaseok3:bool = call(phase3,kind3,request3) {"function":"qphase"}
  valid3:bool = bool.and(ready3,phaseok3)
  branch valid3 render(p3,o3,t3,w3,e3,v3,d3,s3,after3,request3,kind3,phase3,done3) reject()
block render(p4:readbuf,o4:mutbuf,t4:mutbuf,w4:mutbuf,e4:readbuf,v4:u64,d4:mutbuf,s4:mutbuf,at4:usize,id4:u64,k4:u64,h4:u64,end4:bool)
  count4:u32 = call(e4,d4,w4) {"function":"qr0"}
  size4:usize = int.cast(count4) {"mode":"wrap"}
  after4:usize = call(o4,at4,d4,size4) {"function":"qappend"}
  zero4:usize = const() {"value":0}
  room4:bool = compare.gt(after4,zero4)
  valid4:bool = call(d4,count4,id4,k4,v4) {"function":"qtokens"}
  ok4:bool = bool.and(room4,valid4)
  branch ok4 dispatch(p4,o4,t4,w4,e4,v4,d4,s4,after4,id4,k4,h4,end4,size4) reject()
block dispatch(p5:readbuf,o5:mutbuf,t5:mutbuf,w5:mutbuf,e5:readbuf,v5:u64,d5:mutbuf,s5:mutbuf,at5:usize,id5:u64,k5:u64,h5:u64,end5:bool,size5:usize)
  branch end5 done(p5,d5,o5,size5,t5,s5,e5) prepare(p5,o5,t5,w5,e5,v5,d5,s5,at5,id5,k5,h5,size5)
block prepare(p6:readbuf,o6:mutbuf,t6:mutbuf,w6:mutbuf,e6:readbuf,v6:u64,d6:mutbuf,s6:mutbuf,at6:usize,id6:u64,k6:u64,h6:u64,size6:usize)
  length6:usize = call(p6,d6,t6,k6,size6) {"function":"qorigin_send"}
  zero6:usize = const() {"value":0}
  formed6:bool = compare.gt(length6,zero6)
  saved6:bool = call(t6,d6,length6,k6) {"function":"qpreserve"}
  valid6:bool = bool.and(formed6,saved6)
  branch valid6 send(p6,o6,t6,w6,e6,v6,d6,s6,length6,at6,id6,k6,h6) reject()
block done(packet:readbuf,tokens:mutbuf,dst:mutbuf,bytes:usize,tmp:mutbuf,types:mutbuf,empty:readbuf)
  plen:usize = buffer.len(packet)
  cap:usize = const() {"value":196608}
  fits:bool = compare.le(plen,cap)
  branch fits write(packet,tokens,dst,bytes,plen,tmp,types,empty) reject()
block write(source:readbuf,message:mutbuf,target:mutbuf,count:usize,offset:usize,work:mutbuf,session:mutbuf,blank:readbuf)
  zero:usize = const() {"value":0}
  _ = buffer.copy(target,source,offset)
  view:readbuf = borrow.read(message)
  _ = buffer.copy_range(target,view,offset,zero,count)
  _ = loan.end(view)
  total:usize = int.add.checked(offset,count)
  size:u32 = call(source,target,total,work,session,message,blank) {"function":"qforward"}
  ret(size)
block reject()
  failed:u32 = const() {"value":4294967295}
  ret(failed)
end
fn qphase(h:u64,k:u64,id:u64) -> (bool) effects(read,write,trap) entry(start)
block start(h:u64,k:u64,id:u64)
  a:u64 = const() {"value":30}
  b:u64 = const() {"value":41}
  c:u64 = const() {"value":81}
  d:u64 = const() {"value":82}
  end:u64 = const() {"value":2000}
  z:u64 = const() {"value":0}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  five:u64 = const() {"value":5}
  cap:u64 = const() {"value":256}
  pa:bool = compare.eq(h,a)
  pb:bool = compare.eq(h,b)
  pc:bool = compare.eq(h,c)
  pd:bool = compare.eq(h,d)
  pe:bool = compare.eq(h,end)
  ka:bool = compare.eq(k,two)
  kb:bool = compare.eq(k,three)
  kd:bool = compare.eq(k,five)
  ke:bool = compare.eq(k,z)
  type:bool = bool.or(pb,pc)
  params:bool = bool.and(pa,ka)
  resolve:bool = bool.and(type,kb)
  task:bool = bool.and(pd,kd)
  final:bool = bool.and(pe,ke)
  pair:bool = bool.or(params,resolve)
  other:bool = bool.or(task,final)
  ordinary:bool = bool.or(pair,other)
  four:u64 = const() {"value":4}
  fifty:u64 = const() {"value":50}
  origin_request:bool = compare.eq(k,four)
  origin_phase:bool = compare.eq(h,fifty)
  origins:bool = bool.and(origin_request,origin_phase)
  known:bool = bool.or(ordinary,origins)
  room:bool = compare.le(id,cap)
  ok:bool = bool.and(known,room)
  ret(ok)
end
fn qtokens(s:mutbuf,n:u32,id:u64,k:u64,profile:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,id:u64,k:u64,profile:u64)
  z:u64 = const() {"value":0}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  h:u64 = const() {"value":64}
  fixed:u64 = const() {"value":48}
  count:u64 = int.cast(n) {"mode":"wrap"}
  actual:u64 = int.sub.wrap(count,h)
  min_size:u64 = const() {"value":112}
  enough:bool = compare.ge(count,min_size)
  cap:u64 = const() {"value":65536}
  small:bool = compare.le(count,cap)
  done:bool = compare.eq(k,z)
  task:bool = compare.eq(k,five)
  four:u64 = const() {"value":4}
  origins:bool = compare.eq(k,four)
  new_profile:bool = compare.eq(profile,four)
  ordinary:bool = bool.not(origins)
  enabled:bool = bool.or(ordinary,new_profile)
  previous:bool = bool.or(done,task)
  variable:bool = bool.or(previous,origins)
  usable:bool = bool.and(enough,small)
  chosen:bool = bool.and(usable,variable)
  expected:u64 = select(chosen,actual,fixed)
  legacy_fields:u64 = select(task,three,two)
  normal:u64 = select(origins,four,legacy_fields)
  fields:u64 = select(done,six,normal)
  item:u64 = select(done,three,k)
  other:u64 = select(task,two,z)
  tag:u64 = select(done,two,other)
  header:bool = call(s,n,k,id,fields,expected,item,tag) {"function":"qmessage"}
  final_min:u64 = const() {"value":160}
  p1:usize = const() {"value":104}
  p2:usize = const() {"value":112}
  p3:usize = const() {"value":120}
  p4:usize = const() {"value":128}
  p5:usize = const() {"value":136}
  offset:u64 = const() {"value":24}
  ver:u64 = buffer.load.u64.le(s,p1)
  boolean:u64 = buffer.load.u64.le(s,p2)
  legacy:u64 = buffer.load.u64.le(s,p3)
  source:u64 = buffer.load.u64.le(s,p4)
  index:u64 = buffer.load.u64.le(s,p5)
  match0:bool = compare.ge(count,final_min)
  match1:bool = compare.eq(ver,profile)
  match2:bool = compare.eq(boolean,three)
  match3:bool = compare.eq(legacy,z)
  match4:bool = compare.eq(source,z)
  match5:bool = compare.eq(index,offset)
  pair1:bool = bool.and(match0,match1)
  pair2:bool = bool.and(match2,match3)
  pair3:bool = bool.and(match4,match5)
  shape:bool = bool.and(pair1,pair2)
  complete:bool = bool.and(shape,pair3)
  intermediate:bool = bool.not(done)
  valid:bool = bool.or(intermediate,complete)
  range:bool = bool.and(valid,usable)
  ready:bool = bool.and(range,header)
  ok:bool = bool.and(ready,enabled)
  ret(ok)
end
fn qappend(o:mutbuf,at:usize,s:mutbuf,n:usize) -> (usize) effects(read,write,trap) entry(start)
block start(o:mutbuf,at:usize,s:mutbuf,n:usize)
  zero:usize = const() {"value":0}
  lower:bool = compare.gt(at,zero)
  hdr:usize = const() {"value":8}
  cap:usize = const() {"value":131072}
  valid:bool = compare.le(n,cap)
  extent:usize = buffer.len(o)
  left:usize = int.sub.wrap(extent,at)
  need:usize = int.add.wrap(n,hdr)
  fits:bool = compare.ge(left,need)
  upper:bool = compare.le(at,extent)
  inside:bool = bool.and(lower,upper)
  space:bool = bool.and(fits,inside)
  ok:bool = bool.and(valid,space)
  branch ok write(o,at,s,n,hdr) reject()
block write(out:mutbuf,pos:usize,src:mutbuf,size:usize,head:usize)
  len:u64 = int.cast(size) {"mode":"wrap"}
  _ = buffer.store.u64.le(out,pos,len)
  begin:usize = int.add.checked(pos,head)
  z:usize = const() {"value":0}
  raw:readbuf = borrow.read(src)
  _ = buffer.copy_range(out,raw,begin,z,size)
  _ = loan.end(raw)
  end:usize = int.add.checked(begin,size)
  ret(end)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qinvoke(s:mutbuf,d:mutbuf,w:mutbuf,n:usize,types:bool) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:mutbuf,d:mutbuf,w:mutbuf,n:usize,types:bool)
  copy:buffer,ok:bool = buffer.try_new(n)
  branch ok prepare(s,d,w,n,types,copy) reject(copy)
block prepare(src:mutbuf,dst:mutbuf,work:mutbuf,size:usize,typed:bool,owner:buffer)
  view:readbuf = borrow.read(src)
  exact:mutbuf = borrow.mut(owner)
  _ = buffer.copy(exact,view,size)
  _ = loan.end(exact)
  _ = loan.end(view)
  branch typed type(owner,dst,work) ctor(owner,dst,work)
block type(a:buffer,b:mutbuf,c:mutbuf)
  raw1:readbuf = borrow.read(a)
  count1:u32 = call(raw1,b,c) {"function":"qt0"}
  _ = loan.end(raw1)
  _ = owner.drop(a)
  ret(count1)
block ctor(x:buffer,y:mutbuf,z:mutbuf)
  raw2:readbuf = borrow.read(x)
  count2:u32 = call(raw2,y,z) {"function":"qc0"}
  _ = loan.end(raw2)
  _ = owner.drop(x)
  ret(count2)
block reject(dead:buffer)
  _ = owner.drop(dead)
  failed:u32 = const() {"value":4294967295}
  ret(failed)
end
fn qresponse(d:mutbuf,n:u32,s:mutbuf,t:mutbuf,id:u64,k:u64) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,n:u32,s:mutbuf,t:mutbuf,id:u64,k:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  eight:u64 = const() {"value":8}
  h:u64 = const() {"value":64}
  max:u64 = const() {"value":131072}
  limit:u64 = const() {"value":256}
  types:u64 = const() {"value":3544421251336456520}
  parameters:u64 = const() {"value":3544417922669693256}
  mark:u64 = const() {"value":3544421229576407368}
  first:bool = compare.eq(k,one)
  params:bool = compare.eq(k,two)
  expected:u64 = select(params,parameters,types)
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  b:usize = const() {"value":16}
  c:usize = const() {"value":24}
  e:usize = const() {"value":32}
  f:usize = const() {"value":40}
  g:usize = const() {"value":48}
  j:usize = const() {"value":56}
  magic:u64 = buffer.load.u64.le(d,z)
  code:u64 = buffer.load.u64.le(d,a)
  answer:u64 = buffer.load.u64.le(d,b)
  size:u64 = buffer.load.u64.le(d,c)
  reserved:u64 = buffer.load.u64.le(d,j)
  count:u64 = int.cast(n) {"mode":"wrap"}
  payload:u64 = int.sub.wrap(count,h)
  exact:bool = compare.eq(payload,size)
  bigger:bool = compare.gt(count,h)
  fits:bool = compare.le(count,max)
  good:bool = compare.eq(magic,expected)
  success:bool = compare.eq(code,zero)
  unused:bool = compare.eq(reserved,zero)
  range:bool = bool.and(bigger,fits)
  measured:bool = bool.and(range,exact)
  accepted:bool = bool.and(good,success)
  reserved_ok:bool = bool.and(accepted,unused)
  five:u64 = const() {"value":5}
  expected_size:u64 = const() {"value":12}
  task:bool = compare.eq(k,five)
  other:bool = bool.not(task)
  at1:usize = const() {"value":64}
  at2:usize = const() {"value":68}
  token1:u64 = const() {"value":2482439353359671931}
  token2:u64 = const() {"value":9033476732819301744}
  start1:u64 = buffer.load.u64.le(d,at1)
  start2:u64 = buffer.load.u64.le(d,at2)
  part1:bool = compare.eq(start1,token1)
  part2:bool = compare.eq(start2,token2)
  no_types:bool = compare.eq(size,expected_size)
  body:bool = bool.and(part1,part2)
  stable:bool = bool.and(no_types,body)
  allowed_task:bool = bool.or(other,stable)
  clean:bool = bool.and(reserved_ok,allowed_task)
  defined:bool = call(d,n,s,first) {"function":"qtyped"}
  later:bool = bool.not(first)
  typed:bool = bool.or(later,defined)
  bounded:bool = bool.and(measured,typed)
  scalar:u64 = select(first,zero,one)
  items:u64 = select(params,answer,scalar)
  allowed:bool = compare.le(items,limit)
  valid:bool = bool.and(clean,bounded)
  ok:bool = bool.and(valid,allowed)
  bytes:u64 = int.mul.wrap(items,eight)
  _ = buffer.store.u64.le(t,z,mark)
  _ = buffer.store.u64.le(t,a,id)
  _ = buffer.store.u64.le(t,b,k)
  _ = buffer.store.u64.le(t,c,zero)
  _ = buffer.store.u64.le(t,e,items)
  _ = buffer.store.u64.le(t,f,bytes)
  _ = buffer.store.u64.le(t,g,zero)
  _ = buffer.store.u64.le(t,j,zero)
  branch ok route(s,t,params,first,answer) reject()
block route(data:mutbuf,output:mutbuf,many:bool,init:bool,result:u64)
  branch many list(data,output,result) single(data,output,init,result)
block list(work:mutbuf,dst:mutbuf,number:u64)
  root:u64 = const() {"value":33554496}
  key:u64 = const() {"value":512}
  ref:u64 = call(work,root,key) {"function":"qt11"}
  entry:u64 = call(work,ref) {"function":"qt8"}
  offset:usize = const() {"value":64}
  jump step(work,dst,entry,number,offset)
block step(w1:mutbuf,o1:mutbuf,node:u64,left:u64,pos:usize)
  empty:u64 = const() {"value":18446744073709551615}
  final:bool = compare.eq(node,empty)
  end:u64 = const() {"value":0}
  last:bool = compare.eq(left,end)
  eq:bool = compare.eq(final,last)
  branch eq check(w1,o1,node,left,pos,final) reject()
block check(w2:mutbuf,o2:mutbuf,item:u64,rest:u64,at:usize,done:bool)
  branch done finish(at) write(w2,o2,item,rest,at)
block write(w3:mutbuf,o3:mutbuf,row:u64,remain:u64,index:usize)
  word:u64 = const() {"value":8}
  pointer:u64 = int.add.checked(row,word)
  value:u64 = call(w3,pointer) {"function":"qf20"}
  borrowed:readbuf = borrow.read(w3)
  issued:u64 = call(borrowed,value) {"function":"qc18"}
  _ = loan.end(borrowed)
  step3:u64 = const() {"value":1}
  known:bool = compare.eq(issued,step3)
  _ = buffer.store.u64.le(o3,index,value)
  next:u64 = call(w3,row) {"function":"qt9"}
  remaining:u64 = int.sub.checked(remain,step3)
  width:usize = const() {"value":8}
  after:usize = int.add.checked(index,width)
  branch known step(w3,o3,next,remaining,after) reject()
block single(w4:mutbuf,o4:mutbuf,initial:bool,identifier:u64)
  header:usize = const() {"value":64}
  branch initial finish(header) scalar(w4,o4,identifier,header)
block scalar(w5:mutbuf,o5:mutbuf,type:u64,start:usize)
  view:readbuf = borrow.read(w5)
  status:u64 = call(view,type) {"function":"qc18"}
  _ = loan.end(view)
  want:u64 = const() {"value":1}
  valid5:bool = compare.eq(status,want)
  _ = buffer.store.u64.le(o5,start,type)
  full:usize = const() {"value":72}
  branch valid5 finish(full) reject()
block finish(length:usize)
  ret(length)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qrequest(p:readbuf,d:mutbuf,t:mutbuf,k:u64,n:usize) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,d:mutbuf,t:mutbuf,k:u64,n:usize)
  five:u64 = const() {"value":5}
  task:bool = compare.eq(k,five)
  branch task protocol(p,d,t,n) unary(p,d,t,k)
block protocol(raw:readbuf,tokens:mutbuf,dst:mutbuf,length:usize)
  command:usize = call(raw,tokens,dst,length) {"function":"qtask_command"}
  ret(command)
block unary(s:readbuf,b:mutbuf,out:mutbuf,kind:u64)
  field:usize = const() {"value":104}
  reference:u64 = buffer.load.u64.le(b,field)
  at:usize = int.cast(reference) {"mode":"wrap"}
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  c:usize = const() {"value":16}
  e:usize = const() {"value":24}
  params:u64 = const() {"value":2}
  list:bool = compare.eq(kind,params)
  p1:u64 = const() {"value":8080084601045721723}
  p2:u64 = const() {"value":8243122671947182689}
  p3:u64 = const() {"value":7021781903261573747}
  p4:u64 = const() {"value":975336301}
  r1:u64 = const() {"value":8224199789121577595}
  r2:u64 = const() {"value":3180215846176781157}
  r3:u64 = const() {"value":63919421223458}
  a1:u64 = select(list,p1,r1)
  a2:u64 = select(list,p2,r2)
  a3:u64 = select(list,p3,r3)
  _ = buffer.store.u64.le(out,z,a1)
  _ = buffer.store.u64.le(out,a,a2)
  _ = buffer.store.u64.le(out,c,a3)
  _ = buffer.store.u64.le(out,e,p4)
  many:usize = const() {"value":28}
  single:usize = const() {"value":22}
  prefix:usize = select(list,many,single)
  end:usize = call(s,out,b,at,prefix) {"function":"qdefinitions"}
  valid:bool = compare.gt(end,z)
  branch valid finish(out,end) reject()
block finish(target:mutbuf,pos:usize)
  close:u8 = const() {"value":125}
  _ = buffer.store(target,pos,close)
  step:usize = const() {"value":1}
  size:usize = int.add.checked(pos,step)
  ret(size)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qtask_command(p:readbuf,d:mutbuf,t:mutbuf,n:usize) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,d:mutbuf,t:mutbuf,n:usize)
  idpos:usize = const() {"value":104}
  offset:usize = const() {"value":112}
  cap:usize = const() {"value":4096}
  minimum:usize = const() {"value":128}
  id:u64 = buffer.load.u64.le(d,idpos)
  five:u64 = const() {"value":5}
  list:bool,count:u64 = call(d,offset,five) {"function":"qtoken"}
  limit:u64 = const() {"value":64}
  rows:bool = compare.le(count,limit)
  lower:bool = compare.ge(n,minimum)
  upper:bool = compare.le(n,cap)
  range:bool = bool.and(lower,upper)
  functions:bool = bool.and(list,rows)
  allowed:bool = bool.and(functions,range)
  branch allowed prefix(p,d,t,n,id,count) reject()
block prefix(src:readbuf,stream:mutbuf,output:mutbuf,size:usize,task:u64,entries:u64)
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  e:usize = const() {"value":24}
  start1:usize = const() {"value":29}
  part1:u64 = const() {"value":8368314977197433467}
  part2:u64 = const() {"value":8390050457777304417}
  part3:u64 = const() {"value":8368299583967552367}
  part4:u64 = const() {"value":249685570401}
  _ = buffer.store.u64.le(output,a,part1)
  _ = buffer.store.u64.le(output,b,part2)
  _ = buffer.store.u64.le(output,c,part3)
  _ = buffer.store.u64.le(output,e,part4)
  cursor:usize = call(output,start1,task) {"function":"qnumber"}
  valid:bool = compare.gt(cursor,a)
  branch valid header(src,stream,output,size,entries,cursor) reject()
block header(s:readbuf,r:mutbuf,out:mutbuf,bound:usize,left:u64,pos:usize)
  word:usize = const() {"value":8}
  extent:usize = const() {"value":14}
  next:usize = int.add.checked(pos,word)
  start2:usize = int.add.checked(pos,extent)
  begin:usize = const() {"value":128}
  first:u64 = const() {"value":7598807797348049452}
  second:u64 = const() {"value":100305244221039}
  _ = buffer.store.u64.le(out,pos,first)
  _ = buffer.store.u64.le(out,next,second)
  jump row(s,r,out,bound,left,start2,begin)
block row(p3:readbuf,d3:mutbuf,t3:mutbuf,n3:usize,left3:u64,j3:usize,i3:usize)
  zero3:u64 = const() {"value":0}
  done3:bool = compare.eq(left3,zero3)
  branch done3 end(t3,n3,j3,i3) read(p3,d3,t3,n3,left3,j3,i3)
block read(p4:readbuf,d4:mutbuf,t4:mutbuf,n4:usize,left4:u64,j4:usize,i4:usize)
  five4:u64 = const() {"value":5}
  four4:u64 = const() {"value":4}
  zero4:u64 = const() {"value":0}
  step4:usize = const() {"value":16}
  name4:usize = int.add.checked(i4,step4)
  args4:usize = int.add.checked(name4,step4)
  list4:bool,fields4:u64 = call(d4,i4,five4) {"function":"qtoken"}
  text4:bool,ref4:u64 = call(d4,name4,zero4) {"function":"qtoken"}
  address4:usize = int.cast(ref4) {"mode":"wrap"}
  full4:bool = compare.eq(fields4,four4)
  tags4:bool = bool.and(list4,text4)
  ok4:bool = bool.and(tags4,full4)
  branch ok4 name(p4,d4,t4,n4,left4,j4,args4,address4) reject()
block name(p5:readbuf,d5:mutbuf,t5:mutbuf,n5:usize,left5:u64,j5:usize,i5:usize,ref5:usize)
  one5:usize = const() {"value":1}
  zero5:usize = const() {"value":0}
  open5:u8 = const() {"value":91}
  _ = buffer.store(t5,j5,open5)
  start5:usize = int.add.checked(j5,one5)
  stop5:usize = call(p5,t5,d5,ref5,start5) {"function":"qdefinitions"}
  length5:usize = int.sub.wrap(stop5,start5)
  limit5:usize = const() {"value":130}
  small5:bool = compare.le(length5,limit5)
  nonempty5:bool = compare.gt(stop5,zero5)
  good5:bool = bool.and(small5,nonempty5)
  branch good5 params(p5,d5,t5,n5,left5,stop5,i5) reject()
block params(p6:readbuf,d6:mutbuf,t6:mutbuf,n6:usize,left6:u64,j6:usize,i6:usize)
  names6:bool = const() {"value":true}
  a6:usize,b6:usize = call(d6,t6,i6,j6,names6) {"function":"qvector"}
  z6:usize = const() {"value":0}
  ok6:bool = compare.gt(a6,z6)
  branch ok6 returns(p6,d6,t6,n6,left6,b6,a6) reject()
block returns(p7:readbuf,d7:mutbuf,t7:mutbuf,n7:usize,left7:u64,j7:usize,i7:usize)
  names7:bool = const() {"value":false}
  a7:usize,b7:usize = call(d7,t7,i7,j7,names7) {"function":"qvector"}
  z7:usize = const() {"value":0}
  ref7:u64 = const() {"value":0}
  source7:bool,ignored7:u64 = call(d7,a7,ref7) {"function":"qtoken"}
  valid7:bool = compare.gt(a7,z7)
  ok7:bool = bool.and(valid7,source7)
  branch ok7 close(p7,d7,t7,n7,left7,b7,a7) reject()
block close(p8:readbuf,d8:mutbuf,t8:mutbuf,n8:usize,left8:u64,j8:usize,i8:usize)
  bracket8:u8 = const() {"value":93}
  comma8:u8 = const() {"value":44}
  one8:u64 = const() {"value":1}
  inc8:usize = const() {"value":1}
  double8:usize = const() {"value":2}
  token8:usize = const() {"value":16}
  last8:bool = compare.eq(left8,one8)
  advance8:usize = select(last8,inc8,double8)
  sep8:usize = int.add.checked(j8,inc8)
  _ = buffer.store(t8,j8,bracket8)
  _ = buffer.store(t8,sep8,comma8)
  next8:usize = int.add.checked(j8,advance8)
  following8:usize = int.add.checked(i8,token8)
  rest8:u64 = int.sub.checked(left8,one8)
  jump row(p8,d8,t8,n8,rest8,next8,following8)
block end(dst:mutbuf,total:usize,at:usize,used:usize)
  exact:bool = compare.eq(used,total)
  branch exact finish(dst,at) reject()
block finish(target:mutbuf,stop:usize)
  bracket:u8 = const() {"value":93}
  brace:u8 = const() {"value":125}
  inc:usize = const() {"value":1}
  last:usize = int.add.checked(stop,inc)
  _ = buffer.store(target,stop,bracket)
  _ = buffer.store(target,last,brace)
  length:usize = int.add.checked(last,inc)
  ret(length)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qvector(d:mutbuf,t:mutbuf,i:usize,j:usize,names:bool) -> (usize,usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,t:mutbuf,i:usize,j:usize,names:bool)
  list:u64 = const() {"value":5}
  max:u64 = const() {"value":64}
  tag:bool,count:u64 = call(d,i,list) {"function":"qtoken"}
  small:bool = compare.le(count,max)
  valid:bool = bool.and(tag,small)
  inc:usize = const() {"value":1}
  step:usize = const() {"value":16}
  begin:usize = int.add.checked(j,inc)
  first:usize = int.add.checked(begin,inc)
  item:usize = int.add.checked(i,step)
  comma:u8 = const() {"value":44}
  open:u8 = const() {"value":91}
  _ = buffer.store(t,j,comma)
  _ = buffer.store(t,begin,open)
  branch valid loop(d,t,item,first,names,count) reject()
block loop(d1:mutbuf,t1:mutbuf,i1:usize,j1:usize,n1:bool,left1:u64)
  zero1:u64 = const() {"value":0}
  end1:bool = compare.eq(left1,zero1)
  branch end1 finish(t1,i1,j1) next(d1,t1,i1,j1,n1,left1)
block next(d2:mutbuf,t2:mutbuf,i2:usize,j2:usize,n2:bool,left2:u64)
  branch n2 named(d2,t2,i2,j2,n2,left2) id(d2,t2,i2,j2,n2,left2)
block named(d3:mutbuf,t3:mutbuf,i3:usize,j3:usize,n3:bool,left3:u64)
  list3:u64 = const() {"value":5}
  pair3:u64 = const() {"value":2}
  src3:u64 = const() {"value":0}
  step3:usize = const() {"value":16}
  second3:usize = int.add.checked(i3,step3)
  third3:usize = int.add.checked(second3,step3)
  arr3:bool,arity3:u64 = call(d3,i3,list3) {"function":"qtoken"}
  ref3:bool,value3:u64 = call(d3,second3,src3) {"function":"qtoken"}
  exact3:bool = compare.eq(arity3,pair3)
  shape3:bool = bool.and(arr3,exact3)
  ok3:bool = bool.and(ref3,shape3)
  branch ok3 id(d3,t3,third3,j3,n3,left3) reject()
block id(d4:mutbuf,t4:mutbuf,i4:usize,j4:usize,n4:bool,left4:u64)
  int4:u64 = const() {"value":2}
  valid4:bool,number4:u64 = call(d4,i4,int4) {"function":"qtoken"}
  stop4:usize = call(t4,j4,number4) {"function":"qnumber"}
  z4:usize = const() {"value":0}
  positive4:bool = compare.gt(stop4,z4)
  good4:bool = bool.and(valid4,positive4)
  branch good4 advance(d4,t4,i4,stop4,n4,left4) reject()
block advance(d5:mutbuf,t5:mutbuf,i5:usize,j5:usize,n5:bool,left5:u64)
  comma5:u8 = const() {"value":44}
  _ = buffer.store(t5,j5,comma5)
  one5:u64 = const() {"value":1}
  inc5:usize = const() {"value":1}
  step5:usize = const() {"value":16}
  last5:bool = compare.eq(left5,one5)
  after5:usize = int.add.checked(j5,inc5)
  next5:usize = select(last5,j5,after5)
  item5:usize = int.add.checked(i5,step5)
  rest5:u64 = int.sub.checked(left5,one5)
  jump loop(d5,t5,item5,next5,n5,rest5)
block finish(dst:mutbuf,used:usize,at:usize)
  close:u8 = const() {"value":93}
  one:usize = const() {"value":1}
  _ = buffer.store(dst,at,close)
  end:usize = int.add.checked(at,one)
  ret(used,end)
block reject()
  bad:usize = const() {"value":0}
  ret(bad,bad)
end
fn qtoken(s:mutbuf,at:usize,kind:u64) -> (bool,u64) effects(read,write,trap) entry(start)
block start(s:mutbuf,at:usize,kind:u64)
  eight:usize = const() {"value":8}
  pos:usize = int.add.checked(at,eight)
  tag:u64 = buffer.load.u64.le(s,at)
  value:u64 = buffer.load.u64.le(s,pos)
  control:usize = const() {"value":56}
  count:u64 = buffer.load.u64.le(s,control)
  base:u64 = const() {"value":64}
  cap:u64 = int.add.checked(count,base)
  end:usize = int.add.checked(pos,eight)
  used:u64 = int.cast(end) {"mode":"wrap"}
  matches:bool = compare.eq(tag,kind)
  fits:bool = compare.le(used,cap)
  ok:bool = bool.and(matches,fits)
  ret(ok,value)
end
fn qnumber(out:mutbuf,at:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(out:mutbuf,at:usize,id:u64)
  none:u64 = const() {"value":0}
  limit:u64 = const() {"value":144}
  low:bool = compare.gt(id,none)
  high:bool = compare.le(id,limit)
  ok:bool = bool.and(low,high)
  branch ok emit(out,at,id) reject()
block emit(dst:mutbuf,pos:usize,n:u64)
  full:u64 = const() {"value":100}
  ten:u64 = const() {"value":10}
  ascii:u64 = const() {"value":48}
  one:usize = const() {"value":1}
  z:usize = const() {"value":0}
  a:u64 = int.div.checked(n,full)
  b:u64 = int.div.checked(n,ten)
  c:u64 = int.rem.checked(b,ten)
  d:u64 = int.rem.checked(n,ten)
  h:u64 = int.add.checked(ascii,a)
  t:u64 = int.add.checked(ascii,c)
  u:u64 = int.add.checked(ascii,d)
  byte1:u8 = int.cast(h) {"mode":"wrap"}
  byte2:u8 = int.cast(t) {"mode":"wrap"}
  byte3:u8 = int.cast(u) {"mode":"wrap"}
  three:bool = compare.ge(n,full)
  two:bool = compare.ge(n,ten)
  step1:usize = select(three,one,z)
  step2:usize = select(two,one,z)
  next1:usize = int.add.checked(pos,step1)
  next2:usize = int.add.checked(next1,step2)
  next3:usize = int.add.checked(next2,one)
  _ = buffer.store(dst,pos,byte1)
  _ = buffer.store(dst,next1,byte2)
  _ = buffer.store(dst,next2,byte3)
  ret(next3)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qenvelope(s:readbuf) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf)
  n:usize = buffer.len(s)
  minimum:usize = const() {"value":241}
  enough:bool = compare.ge(n,minimum)
  branch enough split(s,n) reject()
block split(data:readbuf,length:usize)
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  b:usize = const() {"value":16}
  tag:u64 = buffer.load.u64.le(data,z)
  size:u64 = buffer.load.u64.le(data,a)
  fields:u64 = buffer.load.u64.le(data,b)
  two:u64 = const() {"value":2}
  list:u64 = const() {"value":5}
  cap:u64 = const() {"value":196592}
  min:u64 = const() {"value":49}
  smaller:bool = compare.le(size,cap)
  larger:bool = compare.ge(size,min)
  islist:bool = compare.eq(tag,list)
  pair:bool = compare.eq(fields,two)
  bounded:bool = bool.and(smaller,larger)
  named:bool = bool.and(islist,pair)
  ok:bool = bool.and(bounded,named)
  bytes:usize = int.cast(size) {"mode":"wrap"}
  branch ok extent(data,length,bytes) reject()
block extent(src:readbuf,limit:usize,body:usize)
  head:usize = const() {"value":16}
  count:usize = int.add.checked(body,head)
  minframe:usize = const() {"value":176}
  maximum:usize = const() {"value":65536}
  rest:usize = int.sub.wrap(limit,count)
  low:bool = compare.ge(rest,minframe)
  high:bool = compare.le(rest,maximum)
  fits:bool = bool.and(low,high)
  branch fits check(src,count,rest) reject()
block check(input:readbuf,total:usize,frame:usize)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  six:u64 = const() {"value":6}
  m:usize = const() {"value":24}
  h:usize = const() {"value":32}
  bytes1:usize = const() {"value":57}
  bytes2:usize = const() {"value":17}
  before:usize = int.sub.checked(total,bytes1)
  expected:u64 = int.cast(before) {"mode":"wrap"}
  at:usize = int.sub.checked(total,bytes2)
  first:u64 = buffer.load.u64.le(input,m)
  start2:u64 = buffer.load.u64.le(input,h)
  flag:u64 = call(input,at,one) {"function":"qlookup"}
  inc:usize = const() {"value":1}
  position:usize = int.sub.checked(total,inc)
  legacy:u8 = buffer.load(input,position)
  none:u8 = const() {"value":0}
  a1:bool = compare.eq(first,six)
  a2:bool = compare.eq(start2,expected)
  a3:bool = compare.eq(flag,one)
  a4:bool = compare.eq(legacy,none)
  root:bool = bool.and(a1,a2)
  ending:bool = bool.and(a3,a4)
  profile:bool = call(input,total,frame) {"function":"qterminal"}
  source:bool = bool.and(root,ending)
  current:bool = bool.and(source,profile)
  branch current done(total) reject()
block done(size1:usize)
  ret(size1)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qterminal(s:readbuf,at:usize,n:usize) -> (bool) effects(read,write,trap) entry(start)
block start(s:readbuf,at:usize,n:usize)
  magic:u64 = const() {"value":3544415732018268488}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  doc:u64 = const() {"value":24}
  limit:u64 = const() {"value":256}
  w1:usize = const() {"value":16}
  w2:usize = const() {"value":32}
  w3:usize = const() {"value":48}
  w4:usize = const() {"value":64}
  w5:usize = const() {"value":80}
  w6:usize = const() {"value":96}
  w7:usize = const() {"value":112}
  w8:usize = const() {"value":128}
  i1:usize = int.add.checked(at,w1)
  i2:usize = int.add.checked(at,w2)
  i3:usize = int.add.checked(at,w3)
  i4:usize = int.add.checked(at,w4)
  i5:usize = int.add.checked(at,w5)
  i6:usize = int.add.checked(at,w6)
  i7:usize = int.add.checked(at,w7)
  i8:usize = int.add.checked(at,w8)
  request:u64 = buffer.load.u64.le(s,i3)
  extent:usize = int.sub.checked(n,w4)
  payload:u64 = int.cast(extent) {"mode":"wrap"}
  a0:u64 = call(s,at,magic) {"function":"qlookup"}
  a1:u64 = call(s,i1,zero) {"function":"qlookup"}
  a2:u64 = call(s,i2,zero) {"function":"qlookup"}
  a3:u64 = call(s,i3,request) {"function":"qlookup"}
  a4:u64 = call(s,i4,five) {"function":"qlookup"}
  a5:u64 = call(s,i5,two) {"function":"qlookup"}
  a6:u64 = call(s,i6,two) {"function":"qlookup"}
  a7:u64 = call(s,i7,three) {"function":"qlookup"}
  a8:u64 = call(s,i8,zero) {"function":"qlookup"}
  b0:bool = compare.eq(a0,zero)
  b1:bool = compare.eq(a1,one)
  b2:bool = compare.eq(a2,zero)
  b3:bool = compare.eq(a3,payload)
  b4:bool = compare.eq(a4,six)
  b5:bool = compare.eq(a5,three)
  b6:bool = compare.ge(a6,one)
  four:u64 = const() {"value":4}
  b7:bool = compare.le(a6,four)
  b8:bool = compare.eq(a7,zero)
  b9:bool = compare.eq(a8,doc)
  b10:bool = compare.gt(request,zero)
  b11:bool = compare.le(request,limit)
  c0:bool = bool.and(b0,b1)
  c1:bool = bool.and(b2,b3)
  c2:bool = bool.and(b4,b5)
  c3:bool = bool.and(b6,b7)
  c4:bool = bool.and(b8,b9)
  c5:bool = bool.and(b10,b11)
  d0:bool = bool.and(c0,c1)
  d1:bool = bool.and(c2,c3)
  d2:bool = bool.and(c4,c5)
  f:bool = bool.and(d0,d1)
  valid:bool = bool.and(f,d2)
  ret(valid)
end
fn qlookup(s:readbuf,at:usize,kind:u64) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,at:usize,kind:u64)
  n:usize = buffer.len(s)
  width:usize = const() {"value":16}
  left:usize = int.sub.wrap(n,at)
  lower:bool = compare.ge(n,at)
  upper:bool = compare.ge(left,width)
  valid:bool = bool.and(lower,upper)
  branch valid read(s,at,kind) reject()
block read(data:readbuf,pos:usize,k:u64)
  tag:u64 = buffer.load.u64.le(data,pos)
  same:bool = compare.eq(tag,k)
  branch same load(data,pos) reject()
block load(src:readbuf,i:usize)
  eight:usize = const() {"value":8}
  index:usize = int.add.checked(i,eight)
  value:u64 = buffer.load.u64.le(src,index)
  ret(value)
block reject()
  invalid:u64 = const() {"value":18446744073709551615}
  ret(invalid)
end
fn qregistry(s:readbuf,d:mutbuf,n:usize,start:usize) -> (usize) effects(read,write,trap) entry(init)
block init(s:readbuf,d:mutbuf,n:usize,start:usize)
  first:usize = const() {"value":144}
  width:usize = const() {"value":16}
  off:usize = int.add.checked(n,first)
  rows:usize = int.add.checked(off,width)
  list:u64 = const() {"value":5}
  count:u64 = call(s,off,list) {"function":"qlookup"}
  none:u64 = const() {"value":0}
  max:u64 = const() {"value":64}
  low:bool = compare.gt(count,none)
  high:bool = compare.le(count,max)
  valid:bool = bool.and(low,high)
  at:usize = call(d,start,count) {"function":"qarray"}
  branch valid step(s,d,rows,start,at,count) reject()
block step(s1:readbuf,d1:mutbuf,i1:usize,base1:usize,j1:usize,left1:u64)
  zero1:u64 = const() {"value":0}
  done1:bool = compare.eq(left1,zero1)
  branch done1 finish(s1,d1,i1,base1,j1) guard(s1,d1,i1,base1,j1,left1)
block guard(s2:readbuf,d2:mutbuf,i2:usize,base2:usize,j2:usize,left2:u64)
  limit:usize = const() {"value":384000}
  fits:bool = compare.lt(j2,limit)
  branch fits row(s2,d2,i2,base2,j2,left2) reject()
block row(s3:readbuf,d3:mutbuf,i3:usize,base3:usize,j3:usize,left3:u64)
  next3:usize,stop3:usize = call(s3,d3,i3,j3,base3) {"function":"qsignature"}
  one3:u64 = const() {"value":1}
  remaining3:u64 = int.sub.checked(left3,one3)
  ok3:bool = compare.gt(stop3,j3)
  branch ok3 step(s3,d3,next3,base3,stop3,remaining3) reject()
block finish(src:readbuf,out:mutbuf,index:usize,begin:usize,stop:usize)
  tail:usize = call(out,begin,stop) {"function":"qseal"}
  extent:usize = call(src,out,index,tail,begin) {"function":"qorigin_registry"}
  ret(extent)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qsignature(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize)
  kind:u64 = const() {"value":5}
  four:u64 = const() {"value":4}
  fields:u64 = call(s,i,kind) {"function":"qlookup"}
  correct:bool = compare.eq(fields,four)
  three:u64 = const() {"value":3}
  begin:usize = call(d,j,three) {"function":"qarray"}
  step:usize = const() {"value":16}
  name:usize = int.add.checked(i,step)
  args:usize = int.add.checked(name,step)
  stop:usize = call(s,d,name,begin,limit) {"function":"qcopy_name"}
  known:bool = compare.gt(stop,begin)
  valid:bool = bool.and(correct,known)
  branch valid params(s,d,args,j,stop,limit) reject()
block params(s1:readbuf,d1:mutbuf,i1:usize,initial1:usize,j1:usize,limit1:usize)
  names1:bool = const() {"value":true}
  end1:usize,next1:usize = call(s1,d1,i1,j1,limit1,names1) {"function":"qcollect"}
  okay1:bool = compare.gt(next1,j1)
  branch okay1 returns(s1,d1,end1,initial1,next1,limit1) reject()
block returns(s2:readbuf,d2:mutbuf,i2:usize,initial2:usize,j2:usize,limit2:usize)
  names2:bool = const() {"value":false}
  end2:usize,next2:usize = call(s2,d2,i2,j2,limit2,names2) {"function":"qcollect"}
  okay2:bool = compare.gt(next2,j2)
  branch okay2 reference(s2,d2,end2,initial2,next2,limit2) reject()
block reference(src:readbuf,dst:mutbuf,source:usize,base:usize,end:usize,n:usize)
  zero:u64 = const() {"value":0}
  object:u64 = const() {"value":6}
  ref:u64 = call(src,source,zero) {"function":"qlookup"}
  pos:usize = int.cast(ref) {"mode":"wrap"}
  size:u64 = call(src,pos,object) {"function":"qlookup"}
  extent:usize = int.cast(size) {"mode":"wrap"}
  header:usize = const() {"value":16}
  doc:usize = const() {"value":24}
  room:usize = int.sub.checked(n,header)
  lower:bool = compare.ge(pos,doc)
  upper:bool = compare.le(pos,room)
  left:usize = int.sub.wrap(room,pos)
  fits:bool = compare.le(extent,left)
  within:bool = bool.and(lower,upper)
  accepted:bool = bool.and(within,fits)
  after:usize = int.add.checked(source,header)
  done:usize = call(dst,base,end) {"function":"qseal"}
  branch accepted complete(after,done) reject()
block complete(used:usize,written:usize)
  ret(used,written)
block reject()
  bad:usize = const() {"value":0}
  ret(bad,bad)
end
fn qcollect(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize,names:bool) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize,names:bool)
  list:u64 = const() {"value":5}
  count:u64 = call(s,i,list) {"function":"qlookup"}
  maximum:u64 = const() {"value":64}
  fits:bool = compare.le(count,maximum)
  begin:usize = call(d,j,count) {"function":"qarray"}
  step:usize = const() {"value":16}
  first:usize = int.add.checked(i,step)
  branch fits loop(s,d,first,j,begin,limit,names,count) reject()
block loop(s1:readbuf,d1:mutbuf,i1:usize,base1:usize,j1:usize,end1:usize,n1:bool,left1:u64)
  z1:u64 = const() {"value":0}
  stop1:bool = compare.eq(left1,z1)
  branch stop1 finish(d1,i1,base1,j1) dispatch(s1,d1,i1,base1,j1,end1,n1,left1)
block dispatch(s2:readbuf,d2:mutbuf,i2:usize,base2:usize,j2:usize,end2:usize,n2:bool,left2:u64)
  branch n2 pair(s2,d2,i2,base2,j2,end2,n2,left2) id(s2,d2,i2,base2,j2,j2,end2,n2,left2)
block pair(s3:readbuf,d3:mutbuf,i3:usize,base3:usize,j3:usize,end3:usize,n3:bool,left3:u64)
  tag3:u64 = const() {"value":5}
  two3:u64 = const() {"value":2}
  count3:u64 = call(s3,i3,tag3) {"function":"qlookup"}
  correct3:bool = compare.eq(count3,two3)
  start3:usize = call(d3,j3,two3) {"function":"qarray"}
  inc3:usize = const() {"value":16}
  ref3:usize = int.add.checked(i3,inc3)
  next3:usize = int.add.checked(ref3,inc3)
  name3:usize = call(s3,d3,ref3,start3,end3) {"function":"qcopy_name"}
  good3:bool = compare.gt(name3,start3)
  valid3:bool = bool.and(good3,correct3)
  branch valid3 id(s3,d3,next3,base3,j3,name3,end3,n3,left3) reject()
block id(s4:readbuf,d4:mutbuf,i4:usize,base4:usize,start4:usize,j4:usize,end4:usize,n4:bool,left4:u64)
  tag4:u64 = const() {"value":2}
  code4:u64 = call(s4,i4,tag4) {"function":"qlookup"}
  header4:usize = const() {"value":16}
  begin4:usize = int.add.checked(j4,header4)
  _ = buffer.store.u64.le(d4,j4,tag4)
  finish4:usize = call(d4,begin4,code4) {"function":"qnumber"}
  valid4:bool = compare.gt(finish4,begin4)
  branch valid4 pack(s4,d4,i4,base4,start4,j4,finish4,end4,n4,left4) reject()
block pack(s5:readbuf,d5:mutbuf,i5:usize,base5:usize,start5:usize,j5:usize,stop5:usize,end5:usize,n5:bool,left5:u64)
  sealed5:usize = call(d5,j5,stop5) {"function":"qseal"}
  next5:usize = call(d5,start5,sealed5) {"function":"qseal"}
  step5:usize = const() {"value":16}
  pos5:usize = int.add.checked(i5,step5)
  one5:u64 = const() {"value":1}
  rest5:u64 = int.sub.checked(left5,one5)
  jump loop(s5,d5,pos5,base5,next5,end5,n5,rest5)
block finish(out:mutbuf,offset:usize,initial:usize,length:usize)
  sealed:usize = call(out,initial,length) {"function":"qseal"}
  ret(offset,sealed)
block reject()
  bad:usize = const() {"value":0}
  ret(bad,bad)
end
fn qcopy_name(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize)
  zero:u64 = const() {"value":0}
  text:u64 = const() {"value":4}
  address:u64 = call(s,i,zero) {"function":"qlookup"}
  pos:usize = int.cast(address) {"mode":"wrap"}
  n:u64 = call(s,pos,text) {"function":"qlookup"}
  length:usize = int.cast(n) {"mode":"wrap"}
  max:u64 = const() {"value":128}
  nonempty:bool = compare.gt(n,zero)
  bounded:bool = compare.le(n,max)
  valid:bool = bool.and(nonempty,bounded)
  h:usize = const() {"value":16}
  first:usize = const() {"value":24}
  bytes:usize = int.add.wrap(length,h)
  left:usize = int.sub.wrap(limit,pos)
  lower:bool = compare.ge(pos,first)
  upper:bool = compare.le(pos,limit)
  room:bool = compare.ge(left,bytes)
  inside:bool = bool.and(lower,upper)
  complete:bool = bool.and(inside,room)
  ok:bool = bool.and(valid,complete)
  branch ok copy(s,d,pos,j,bytes) reject()
block copy(src:readbuf,dst:mutbuf,offset:usize,at:usize,count:usize)
  _ = buffer.copy_range(dst,src,at,offset,count)
  end:usize = int.add.checked(at,count)
  ret(end)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn qarray(d:mutbuf,at:usize,count:u64) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,count:u64)
  list:u64 = const() {"value":5}
  eight:u64 = const() {"value":8}
  step:usize = const() {"value":8}
  size:usize = int.add.checked(at,step)
  payload:usize = int.add.checked(size,step)
  body:usize = int.add.checked(payload,step)
  _ = buffer.store.u64.le(d,at,list)
  _ = buffer.store.u64.le(d,size,eight)
  _ = buffer.store.u64.le(d,payload,count)
  ret(body)
end
fn qseal(d:mutbuf,begin:usize,stop:usize) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,begin:usize,stop:usize)
  eight:usize = const() {"value":8}
  at:usize = int.add.checked(begin,eight)
  data:usize = int.add.checked(at,eight)
  bytes:usize = int.sub.checked(stop,data)
  size:u64 = int.cast(bytes) {"mode":"wrap"}
  _ = buffer.store.u64.le(d,at,size)
  ret(stop)
end
fn qscalar(d:mutbuf,at:usize,flag:bool) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,flag:bool)
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  zero:u8 = const() {"value":0}
  ascii:u8 = const() {"value":48}
  step:usize = const() {"value":8}
  inc:usize = const() {"value":1}
  tag:u64 = select(flag,one,two)
  value:u8 = select(flag,zero,ascii)
  length:usize = int.add.checked(at,step)
  pos:usize = int.add.checked(length,step)
  next:usize = int.add.checked(pos,inc)
  _ = buffer.store.u64.le(d,at,tag)
  _ = buffer.store.u64.le(d,length,one)
  _ = buffer.store(d,pos,value)
  ret(next)
end
fn qtail(d:mutbuf,at:usize,fn:bool) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,fn:bool)
  seven:u64 = const() {"value":7}
  six:u64 = const() {"value":6}
  count:u64 = select(fn,seven,six)
  zero:usize = const() {"value":0}
  header:usize = call(d,zero,count) {"function":"qarray"}
  branch fn function(d,at) outer(d,at)
block function(b1:mutbuf,i1:usize)
  yes1:bool = const() {"value":true}
  no1:bool = const() {"value":false}
  word1:usize = const() {"value":8}
  field1:usize = int.add.checked(i1,word1)
  body1:usize = int.add.checked(field1,word1)
  length1:u64 = buffer.load.u64.le(b1,field1)
  bytes1:usize = int.cast(length1) {"mode":"wrap"}
  origins:usize = int.add.checked(body1,bytes1)
  serial1:usize = call(b1,origins,no1) {"function":"qscalar"}
  slots1:usize = call(b1,serial1,no1) {"function":"qscalar"}
  legacy:usize = call(b1,slots1,yes1) {"function":"qscalar"}
  index:usize = call(b1,legacy,no1) {"function":"qscalar"}
  jump finish(b1,index)
block outer(b2:mutbuf,i2:usize)
  no2:bool = const() {"value":false}
  z2:u64 = const() {"value":0}
  serial2:usize = call(b2,i2,no2) {"function":"qscalar"}
  slots2:usize = call(b2,serial2,no2) {"function":"qscalar"}
  helpers:usize = call(b2,slots2,z2) {"function":"qarray"}
  names:usize = call(b2,helpers,z2) {"function":"qarray"}
  jump finish(b2,names)
block finish(out:mutbuf,next:usize)
  base:usize = const() {"value":0}
  size:usize = call(out,base,next) {"function":"qseal"}
  ret(size)
end
fn qready(o:mutbuf,n:u32,magic:u64) -> (bool) effects(read,write,trap) entry(start)
block start(o:mutbuf,n:u32,magic:u64)
  zero:usize = const() {"value":0}
  width:u32 = const() {"value":64}
  exact:bool = compare.eq(n,width)
  first:u64 = buffer.load.u64.le(o,zero)
  header:bool = compare.eq(first,magic)
  valid:bool = bool.and(header,exact)
  eight:usize = const() {"value":8}
  branch valid visit(o,eight) reject()
block visit(s:mutbuf,at:usize)
  end:usize = const() {"value":64}
  done:bool = compare.eq(at,end)
  branch done accept() check(s,at)
block check(src:mutbuf,pos:usize)
  z:u64 = const() {"value":0}
  value:u64 = buffer.load.u64.le(src,pos)
  ok:bool = compare.eq(value,z)
  step:usize = const() {"value":8}
  next:usize = int.add.checked(pos,step)
  branch ok visit(src,next) reject()
block accept()
  yes:bool = const() {"value":true}
  ret(yes)
block reject()
  no:bool = const() {"value":false}
  ret(no)
end
fn qforward(p:readbuf,o:mutbuf,n:usize,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,n:usize,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf)
  total:usize = call(o,n,t) {"function":"qprepare"}
  zero:usize = const() {"value":0}
  valid:bool = compare.gt(total,zero)
  branch valid reserve(p,o,t,s,d,nil,total) reject()
block reserve(src:readbuf,dest:mutbuf,tmp:mutbuf,types:mutbuf,result:mutbuf,empty:readbuf,bytes:usize)
  first:usize = const() {"value":201326592}
  second:usize = const() {"value":83886080}
  cap:usize = const() {"value":65536}
  owner1:buffer,ok1:bool = buffer.try_new(first)
  owner2:buffer,ok2:bool = buffer.try_new(second)
  owner3:buffer,ok3:bool = buffer.try_new(cap)
  both:bool = bool.and(ok1,ok2)
  ok:bool = bool.and(both,ok3)
  branch ok run(src,dest,tmp,types,result,empty,bytes,owner1,owner2,owner3) drop(owner1,owner2,owner3)
block run(raw:readbuf,out:mutbuf,stage:mutbuf,state:mutbuf,data:mutbuf,z:readbuf,size:usize,a:buffer,b:buffer,c:buffer)
  functions:mutbuf = borrow.mut(a)
  outer:mutbuf = borrow.mut(b)
  frame:mutbuf = borrow.mut(c)
  status:u32 = call(raw,out,stage,state,data,z,size,functions,outer,frame) {"function":"qissue"}
  _ = loan.end(frame)
  _ = loan.end(outer)
  _ = loan.end(functions)
  _ = owner.drop(c)
  _ = owner.drop(b)
  _ = owner.drop(a)
  ret(status)
block drop(dead1:buffer,dead2:buffer,dead3:buffer)
  _ = owner.drop(dead3)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  jump reject()
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn qprepare(o:mutbuf,n:usize,t:mutbuf) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,n:usize,t:mutbuf)
  owned:buffer,ok:bool = buffer.try_new(n)
  branch ok run(o,n,t,owned) drop(owned)
block run(src:mutbuf,bytes:usize,out:mutbuf,owner:buffer)
  input:readbuf = borrow.read(src)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,input,bytes)
  _ = loan.end(copy)
  _ = loan.end(input)
  packet:readbuf = borrow.read(owner)
  total:usize = call(packet,out) {"function":"qdocument"}
  _ = loan.end(packet)
  _ = owner.drop(owner)
  ret(total)
block drop(empty:buffer)
  _ = owner.drop(empty)
  zero:usize = const() {"value":0}
  ret(zero)
end
fn qdocument(s:readbuf,t:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,t:mutbuf)
  n:usize = call(s) {"function":"qenvelope"}
  z:usize = const() {"value":0}
  good:bool = compare.gt(n,z)
  branch good document(s,t,n) reject()
block document(packet:readbuf,work:mutbuf,count:usize)
  base:usize = const() {"value":24}
  suffix:usize = const() {"value":17}
  before:usize = int.sub.checked(count,suffix)
  body:usize = int.sub.checked(before,base)
  _ = buffer.copy_range(work,packet,base,base,body)
  extent:usize = call(packet,work,count,before) {"function":"qregistry"}
  zero:usize = const() {"value":0}
  maximum:usize = const() {"value":400000}
  small:bool = compare.le(extent,maximum)
  known:bool = compare.gt(extent,zero)
  ok:bool = bool.and(small,known)
  branch ok done(extent) reject()
block done(total:usize)
  ret(total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qsend(s:mutbuf,n:usize,o:mutbuf,w:mutbuf,fn:bool) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:mutbuf,n:usize,o:mutbuf,w:mutbuf,fn:bool)
  exact:buffer,ok:bool = buffer.try_new(n)
  branch ok run(s,n,o,w,fn,exact) reject(exact)
block run(stage:mutbuf,count:usize,out:mutbuf,work:mutbuf,admit:bool,owner:buffer)
  data:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,data,count)
  _ = loan.end(copy)
  _ = loan.end(data)
  branch admit function(owner,out,work) outer(owner,out,work)
block function(a:buffer,b:mutbuf,c:mutbuf)
  input1:readbuf = borrow.read(a)
  result1:u32 = call(input1,b,c) {"function":"qa0"}
  _ = loan.end(input1)
  _ = owner.drop(a)
  ret(result1)
block outer(x:buffer,y:mutbuf,z:mutbuf)
  input2:readbuf = borrow.read(x)
  result2:u32 = call(input2,y,z) {"function":"qb0"}
  _ = loan.end(input2)
  _ = owner.drop(x)
  ret(result2)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
fn qmatches(s:mutbuf,n:u32,magic:u64,action:u64,error:u64,phase:u64,serial:u64,slots:u64,request:u64,tail:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,magic:u64,action:u64,error:u64,phase:u64,serial:u64,slots:u64,request:u64,tail:u64)
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  d:usize = const() {"value":24}
  e:usize = const() {"value":32}
  f:usize = const() {"value":40}
  g:usize = const() {"value":48}
  h:usize = const() {"value":56}
  word1:u64 = buffer.load.u64.le(s,a)
  word2:u64 = buffer.load.u64.le(s,b)
  word3:u64 = buffer.load.u64.le(s,c)
  word4:u64 = buffer.load.u64.le(s,d)
  word5:u64 = buffer.load.u64.le(s,e)
  word6:u64 = buffer.load.u64.le(s,f)
  word7:u64 = buffer.load.u64.le(s,g)
  word8:u64 = buffer.load.u64.le(s,h)
  valid1:bool = compare.eq(word1,magic)
  valid2:bool = compare.eq(word2,action)
  valid3:bool = compare.eq(word3,error)
  valid4:bool = compare.eq(word4,phase)
  valid5:bool = compare.eq(word5,serial)
  valid6:bool = compare.eq(word6,slots)
  valid7:bool = compare.eq(word7,request)
  valid8:bool = compare.eq(word8,tail)
  pair1:bool = bool.and(valid1,valid2)
  pair2:bool = bool.and(valid3,valid4)
  pair3:bool = bool.and(valid5,valid6)
  pair4:bool = bool.and(valid7,valid8)
  upper:bool = bool.and(pair1,pair2)
  lower:bool = bool.and(pair3,pair4)
  ok:bool = bool.and(upper,lower)
  width:u32 = const() {"value":64}
  exact:bool = compare.eq(n,width)
  full:bool = bool.and(ok,exact)
  ret(full)
end
fn qstream(s:mutbuf,n:u32,marker:u64,kind:u64,serial:u64,slots:u64,id:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,marker:u64,kind:u64,serial:u64,slots:u64,id:u64)
  width:u32 = const() {"value":112}
  head:u32 = const() {"value":64}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  bytes:u64 = const() {"value":48}
  fields:bool = call(s,head,marker,kind,zero,one,serial,slots,id,bytes) {"function":"qmatches"}
  exact:bool = compare.eq(n,width)
  valid:bool = bool.and(fields,exact)
  at1:usize = const() {"value":64}
  at2:usize = const() {"value":80}
  at3:usize = const() {"value":96}
  list:u64 = const() {"value":5}
  num:u64 = const() {"value":2}
  ok1:bool,items:u64 = call(s,at1,list) {"function":"qtoken"}
  ok2:bool,code:u64 = call(s,at2,num) {"function":"qtoken"}
  ok3:bool,address:u64 = call(s,at3,zero) {"function":"qtoken"}
  two:bool = compare.eq(items,num)
  same:bool = compare.eq(code,kind)
  lower:bool = compare.ge(address,bytes)
  pair:bool = bool.and(ok1,two)
  command:bool = bool.and(ok2,same)
  ref:bool = bool.and(ok3,lower)
  first:bool = bool.and(valid,pair)
  last:bool = bool.and(command,ref)
  ok:bool = bool.and(first,last)
  ret(ok)
end
fn qselect_name(p:readbuf,t:mutbuf,r:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,t:mutbuf,r:mutbuf)
  offset:usize = const() {"value":104}
  reference:u64 = buffer.load.u64.le(r,offset)
  index:usize = int.cast(reference) {"mode":"wrap"}
  object:u64 = const() {"value":6}
  bytes:u64 = call(p,index,object) {"function":"qlookup"}
  capacity:usize = buffer.len(p)
  header:usize = const() {"value":16}
  body:usize = int.add.wrap(index,header)
  left:usize = int.sub.wrap(capacity,body)
  size:usize = int.cast(bytes) {"mode":"wrap"}
  small:bool = compare.le(size,left)
  step:usize = const() {"value":8}
  large:bool = compare.ge(size,step)
  both:bool = bool.and(small,large)
  index_ok:bool = compare.le(index,capacity)
  body_ok:bool = compare.le(body,capacity)
  inside:bool = bool.and(index_ok,body_ok)
  valid:bool = bool.and(inside,both)
  branch valid begin(p,t,body,size,step) reject()
block begin(raw:readbuf,dst:mutbuf,at:usize,width:usize,skip:usize)
  first:usize = int.add.checked(at,skip)
  stop:usize = int.add.checked(at,width)
  jump key(raw,dst,first,stop)
block key(s1:readbuf,t1:mutbuf,i1:usize,end1:usize)
  avail1:usize = int.sub.checked(end1,i1)
  min1:usize = const() {"value":32}
  room:bool = compare.ge(avail1,min1)
  branch room field(s1,t1,i1,end1,avail1) reject()
block field(s2:readbuf,t2:mutbuf,i2:usize,end2:usize,avail2:usize)
  text:u64 = const() {"value":4}
  len:u64 = call(s2,i2,text) {"function":"qlookup"}
  count2:usize = int.cast(len) {"mode":"wrap"}
  pair2:usize = const() {"value":32}
  limit2:usize = int.sub.checked(avail2,pair2)
  safe:bool = compare.le(count2,limit2)
  delta:usize = const() {"value":16}
  key_at:usize = int.add.checked(i2,delta)
  branch safe value(s2,t2,key_at,count2,end2) reject()
block value(s3:readbuf,t3:mutbuf,i3:usize,n3:usize,end3:usize)
  width3:usize = const() {"value":4}
  mask:u64 = const() {"value":4294967295}
  name:u64 = const() {"value":1701667182}
  key_word:u64 = buffer.load.u64.le(s3,i3)
  chars:u64 = bit.and(key_word,mask)
  match1:bool = compare.eq(chars,name)
  match2:bool = compare.eq(n3,width3)
  selected:bool = bool.and(match1,match2)
  item:usize = int.add.checked(i3,n3)
  eight:usize = const() {"value":8}
  head:usize = const() {"value":16}
  len_at:usize = int.add.checked(item,eight)
  value_at:usize = int.add.checked(item,head)
  length:u64 = buffer.load.u64.le(s3,len_at)
  span:usize = int.cast(length) {"mode":"wrap"}
  available:usize = int.sub.checked(end3,value_at)
  fits:bool = compare.le(span,available)
  branch fits advance(s3,t3,item,value_at,span,end3,selected) reject()
block advance(s4:readbuf,t4:mutbuf,i4:usize,pos4:usize,n4:usize,end4:usize,found4:bool)
  next4:usize = int.add.checked(pos4,n4)
  branch found4 check(s4,t4,i4,pos4,n4) key(s4,t4,next4,end4)
block check(s5:readbuf,t5:mutbuf,i5:usize,pos5:usize,n5:usize)
  four5:u64 = const() {"value":4}
  tag:u64 = buffer.load.u64.le(s5,i5)
  string:bool = compare.eq(tag,four5)
  cap5:usize = const() {"value":128}
  zero5:usize = const() {"value":0}
  ok5:bool = compare.le(n5,cap5)
  positive:bool = compare.gt(n5,zero5)
  range5:bool = bool.and(ok5,positive)
  allowed:bool = bool.and(string,range5)
  branch allowed write(s5,t5,pos5,n5) reject()
block write(src:readbuf,message:mutbuf,pos:usize,n:usize)
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  b:usize = const() {"value":16}
  magic:u64 = const() {"value":3544429999949957448}
  digits:u64 = int.cast(n) {"mode":"wrap"}
  _ = buffer.store.u64.le(message,z,magic)
  _ = buffer.store.u64.le(message,a,digits)
  _ = buffer.copy_range(message,src,b,pos,n)
  total:usize = int.add.checked(n,b)
  ret(total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qinitial(o:mutbuf,t:mutbuf,n:usize,at:usize,w:mutbuf,r:mutbuf,fn:bool) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,n:usize,at:usize,w:mutbuf,r:mutbuf,fn:bool)
  wire:usize = call(t,n,fn) {"function":"qtail"}
  pos:usize = call(o,at,t,wire) {"function":"qappend"}
  result:u32 = call(t,wire,r,w,fn) {"function":"qsend"}
  first:u64 = const() {"value":3544407953882827080}
  second:u64 = const() {"value":3544423428800989512}
  magic:u64 = select(fn,first,second)
  ok:bool = call(r,result,magic) {"function":"qready"}
  branch ok done(o,r,pos) reject()
block done(dst:mutbuf,reply:mutbuf,offset:usize)
  bytes:usize = const() {"value":64}
  after:usize = call(dst,offset,reply,bytes) {"function":"qappend"}
  ret(after)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qissue(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf,n:usize,f:mutbuf,w:mutbuf,r:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf,n:usize,f:mutbuf,w:mutbuf,r:mutbuf)
  flag:u64 = const() {"value":3544424446725015880}
  zero:usize = const() {"value":0}
  begin:usize = const() {"value":8}
  _ = buffer.store.u64.le(o,zero,flag)
  yes:bool = const() {"value":true}
  no:bool = const() {"value":false}
  fn:usize = call(o,t,n,begin,f,r,yes) {"function":"qinitial"}
  pos:usize = call(o,t,n,fn,w,r,no) {"function":"qinitial"}
  ok:bool = compare.gt(pos,begin)
  branch ok begin(p,o,t,s,d,nil,f,w,r,pos) reject()
block begin(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,e1:readbuf,f1:mutbuf,w1:mutbuf,r1:mutbuf,i1:usize)
  status:u32 = call(p1,o1,t1,s1,d1,e1,f1,w1,r1,i1) {"function":"qorchestrate"}
  ret(status)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn qprocess(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,i:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,i:usize)
  initial_id:usize = const() {"value":48}
  initial_serial:usize = const() {"value":32}
  initial_slots:usize = const() {"value":40}
  previous_id:u64 = buffer.load.u64.le(r,initial_id)
  previous_serial:u64 = buffer.load.u64.le(r,initial_serial)
  previous_slots:u64 = buffer.load.u64.le(r,initial_slots)
  jump step(p,o,t,s,d,f,r,i,previous_id,previous_serial,previous_slots)
block step(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,f1:mutbuf,r1:mutbuf,i1:usize,prev1:u64,serial1:u64,slots1:u64)
  types1:readbuf = borrow.read(s1)
  n1:u32 = call(types1,r1,f1) {"function":"qa0"}
  _ = loan.end(types1)
  width1:usize = const() {"value":64}
  after1:usize = call(o1,i1,r1,width1) {"function":"qappend"}
  off1:usize = const() {"value":24}
  at_a:usize = const() {"value":32}
  at_b:usize = const() {"value":40}
  at_id:usize = const() {"value":48}
  h1:u64 = buffer.load.u64.le(r1,off1)
  a1:u64 = buffer.load.u64.le(r1,at_a)
  b1:u64 = buffer.load.u64.le(r1,at_b)
  id1:u64 = buffer.load.u64.le(r1,at_id)
  ok1:bool,end1:bool = call(r1,n1,prev1,serial1,slots1) {"function":"qtransition"}
  branch ok1 check(p1,o1,t1,s1,d1,f1,r1,after1,h1,id1,a1,b1,end1) reject()
block check(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,f2:mutbuf,r2:mutbuf,i2:usize,h2:u64,id2:u64,a2:u64,b2:u64,end2:bool)
  branch end2 finish(i2) render(p2,o2,t2,s2,d2,f2,r2,i2,h2,id2,a2,b2)
block render(p3:readbuf,o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,i3:usize,h3:u64,id3:u64,a3:u64,b3:u64)
  types3:readbuf = borrow.read(s3)
  n3:u32 = call(types3,r3,f3) {"function":"qy0"}
  _ = loan.end(types3)
  marker3:u64 = const() {"value":3544406910205774152}
  kind3:u64 = const() {"value":2}
  valid3:bool = call(r3,n3,marker3,kind3,a3,b3,id3) {"function":"qstream"}
  extent3:usize = const() {"value":112}
  after3:usize = call(o3,i3,r3,extent3) {"function":"qappend"}
  branch valid3 request(p3,o3,t3,s3,d3,f3,r3,after3,h3,id3,a3,b3,kind3,extent3) reject()
block request(p4:readbuf,o4:mutbuf,t4:mutbuf,s4:mutbuf,d4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,h4:u64,id4:u64,a4:u64,b4:u64,k4:u64,size4:usize)
  n4:usize = call(p4,r4,t4,k4,size4) {"function":"qrequest"}
  after4:usize = call(o4,i4,t4,n4) {"function":"qappend"}
  z4:usize = const() {"value":0}
  valid4:bool = compare.gt(n4,z4)
  space4:bool = compare.gt(after4,z4)
  ok4:bool = bool.and(valid4,space4)
  branch ok4 parameters(p4,o4,t4,s4,d4,f4,r4,after4,h4,id4,a4,b4,k4,n4) reject()
block parameters(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,f5:mutbuf,r5:mutbuf,i5:usize,h5:u64,id5:u64,a5:u64,b5:u64,k5:u64,size5:usize)
  yes5:bool = const() {"value":true}
  n5:u32 = call(t5,d5,s5,size5,yes5) {"function":"qinvoke"}
  bytes5:usize = int.cast(n5) {"mode":"wrap"}
  after5:usize = call(o5,i5,d5,bytes5) {"function":"qappend"}
  length5:usize = call(d5,n5,s5,t5,id5,k5) {"function":"qresponse"}
  header5:usize = const() {"value":64}
  valid5:bool = compare.ge(length5,header5)
  branch valid5 deliver(p5,o5,t5,s5,d5,f5,r5,after5,h5,id5,a5,b5,length5,yes5) reject()
block deliver(p6:readbuf,o6:mutbuf,t6:mutbuf,s6:mutbuf,d6:mutbuf,f6:mutbuf,r6:mutbuf,i6:usize,h6:u64,id6:u64,a6:u64,b6:u64,size6:usize,yes6:bool)
  count6:usize = call(t6,size6,id6) {"function":"qack"}
  cursor6:usize = call(o6,i6,t6,count6) {"function":"qappend"}
  n6:u32 = call(t6,count6,r6,f6,yes6) {"function":"qsend"}
  width6:usize = const() {"value":64}
  after6:usize = call(o6,cursor6,r6,width6) {"function":"qappend"}
  marker6:u64 = const() {"value":3544407953882827080}
  z6:u64 = const() {"value":0}
  ready6:bool = call(r6,n6,marker6,z6,z6,h6,a6,b6,id6,z6) {"function":"qmatches"}
  branch ready6 step(p6,o6,t6,s6,d6,f6,r6,after6,id6,a6,b6) reject()
block finish(total:usize)
  zero:usize = const() {"value":0}
  fits:bool = compare.gt(total,zero)
  branch fits accept(total) reject()
block accept(bytes:usize)
  status:u32 = int.cast(bytes) {"mode":"checked"}
  ret(status)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn qtransition(s:mutbuf,n:u32,prev:u64,serial:u64,slots:u64) -> (bool,bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,prev:u64,serial:u64,slots:u64)
  at1:usize = const() {"value":8}
  at2:usize = const() {"value":24}
  at3:usize = const() {"value":32}
  at4:usize = const() {"value":40}
  at5:usize = const() {"value":48}
  action:u64 = buffer.load.u64.le(s,at1)
  phase:u64 = buffer.load.u64.le(s,at2)
  fresh:u64 = buffer.load.u64.le(s,at3)
  used:u64 = buffer.load.u64.le(s,at4)
  id:u64 = buffer.load.u64.le(s,at5)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  four:u64 = const() {"value":4}
  ten:u64 = const() {"value":10}
  final:u64 = const() {"value":100}
  limit:u64 = const() {"value":256}
  max1:u64 = const() {"value":8192}
  max2:u64 = const() {"value":32768}
  marker:u64 = const() {"value":3544407953882827080}
  header:bool = call(s,n,marker,action,zero,phase,fresh,used,id,zero) {"function":"qmatches"}
  lower1:bool = compare.ge(fresh,serial)
  lower2:bool = compare.ge(used,slots)
  upper1:bool = compare.le(fresh,max1)
  upper2:bool = compare.le(used,max2)
  active1:bool = bool.and(lower1,lower2)
  active2:bool = bool.and(upper1,upper2)
  inventory:bool = bool.and(active1,active2)
  valid:bool = bool.and(header,inventory)
  done:bool = compare.eq(action,ten)
  complete:bool = compare.eq(phase,final)
  terminal:bool = bool.and(done,complete)
  ask:bool = compare.eq(action,two)
  params:bool = compare.eq(phase,two)
  output:bool = compare.eq(phase,four)
  phase_ok:bool = bool.or(params,output)
  service:bool = bool.and(ask,phase_ok)
  mode:bool = bool.or(terminal,service)
  next:u64 = int.add.wrap(prev,one)
  expected:u64 = select(done,prev,next)
  same:bool = compare.eq(expected,id)
  small:bool = compare.le(id,limit)
  bounded:bool = compare.le(prev,limit)
  both:bool = bool.and(small,bounded)
  sequence:bool = bool.and(same,both)
  frame:bool = bool.and(valid,mode)
  ok:bool = bool.and(frame,sequence)
  ret(ok,done)
end
fn qack(t:mutbuf,n:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(t:mutbuf,n:usize,id:u64)
  magic:u64 = const() {"value":3544424519571687752}
  zero:u64 = const() {"value":0}
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  d:usize = const() {"value":24}
  e:usize = const() {"value":32}
  h:usize = const() {"value":64}
  count:u64 = buffer.load.u64.le(t,e)
  _ = buffer.store.u64.le(t,a,magic)
  _ = buffer.store.u64.le(t,b,id)
  _ = buffer.store.u64.le(t,c,zero)
  _ = buffer.store.u64.le(t,d,count)
  jump step(t,n,h,e)
block step(w:mutbuf,len:usize,pos:usize,at:usize)
  done:bool = compare.eq(pos,len)
  branch done finish(at) next(w,len,pos,at)
block next(buf:mutbuf,limit:usize,i:usize,j:usize)
  value:u64 = buffer.load.u64.le(buf,i)
  _ = buffer.store.u64.le(buf,j,value)
  width:usize = const() {"value":8}
  src:usize = int.add.checked(i,width)
  dest:usize = int.add.checked(j,width)
  jump step(buf,limit,src,dest)
block finish(end:usize)
  ret(end)
end
fn qpartial(r:mutbuf,n:u32,t:mutbuf,serial:u64,slots:u64,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,t:mutbuf,serial:u64,slots:u64,id:u64)
  bytes:u64 = int.cast(n) {"mode":"wrap"}
  min:u64 = const() {"value":128}
  max:u64 = const() {"value":16384}
  lower:bool = compare.ge(bytes,min)
  upper:bool = compare.le(bytes,max)
  range:bool = bool.and(lower,upper)
  branch range header(r,t,serial,slots,id,bytes) reject()
block header(s1:mutbuf,t1:mutbuf,a1:u64,b1:u64,q1:u64,n1:u64)
  mark:u64 = const() {"value":3544406910205774152}
  one:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  four:u64 = const() {"value":4}
  head:u32 = const() {"value":64}
  width:u64 = const() {"value":64}
  payload:u64 = int.sub.checked(n1,width)
  h1:bool = call(s1,head,mark,four,zero,one,a1,b1,q1,payload) {"function":"qmatches"}
  branch h1 fields(s1,t1,n1) reject()
block fields(s2:mutbuf,t2:mutbuf,n2:u64)
  p1:usize = const() {"value":64}
  p2:usize = const() {"value":80}
  p3:usize = const() {"value":96}
  p4:usize = const() {"value":112}
  list:u64 = const() {"value":5}
  num:u64 = const() {"value":2}
  tag1:bool,count1:u64 = call(s2,p1,list) {"function":"qtoken"}
  tag2:bool,value2:u64 = call(s2,p2,num) {"function":"qtoken"}
  tag3:bool,base:u64 = call(s2,p3,num) {"function":"qtoken"}
  tag4:bool,count4:u64 = call(s2,p4,list) {"function":"qtoken"}
  three:u64 = const() {"value":3}
  kind:u64 = const() {"value":4}
  limit:u64 = const() {"value":64}
  shape:bool = compare.eq(count1,three)
  mode:bool = compare.eq(value2,kind)
  bounded:bool = compare.le(count4,limit)
  list_ok:bool = bool.and(tag1,shape)
  code_ok:bool = bool.and(tag2,mode)
  prefix_ok:bool = bool.and(list_ok,code_ok)
  keys_ok:bool = bool.and(tag4,bounded)
  tail_ok:bool = bool.and(tag3,keys_ok)
  valid:bool = bool.and(prefix_ok,tail_ok)
  branch valid prefix(s2,t2,n2,base,count4) reject()
block prefix(s3:mutbuf,t3:mutbuf,n3:u64,base3:u64,k3:u64)
  off1:usize = const() {"value":0}
  off2:usize = const() {"value":8}
  off3:usize = const() {"value":16}
  prefix1:u64 = const() {"value":8080084601045721723}
  prefix2:u64 = const() {"value":3180223452513858145}
  prefix3:u64 = const() {"value":16363367772021282}
  _ = buffer.store.u64.le(t3,off1,prefix1)
  _ = buffer.store.u64.le(t3,off2,prefix2)
  _ = buffer.store.u64.le(t3,off3,prefix3)
  position:usize = const() {"value":23}
  end:usize = call(t3,position,base3) {"function":"qnumber"}
  issued:bool = compare.gt(end,off1)
  branch issued keys(s3,t3,n3,k3,end) reject()
block keys(s4:mutbuf,t4:mutbuf,n4:u64,k4:u64,pos4:usize)
  part1:u64 = const() {"value":7019269490406400556}
  part2:u64 = const() {"value":6573604420695255404}
  eight:usize = const() {"value":8}
  mid:usize = int.add.checked(pos4,eight)
  after:usize = int.add.checked(mid,eight)
  _ = buffer.store.u64.le(t4,pos4,part1)
  _ = buffer.store.u64.le(t4,mid,part2)
  begin:usize = const() {"value":128}
  extent:usize = int.cast(n4) {"mode":"wrap"}
  first:bool = const() {"value":true}
  raw:readbuf = borrow.read(s4)
  result:usize = call(raw,t4,begin,after,k4,extent,first) {"function":"qfield_names"}
  _ = loan.end(raw)
  ret(result)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qfield_names(s:readbuf,t:mutbuf,i:usize,j:usize,n:u64,bound:usize,new:bool) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,t:mutbuf,i:usize,j:usize,n:u64,bound:usize,new:bool)
  jump step(s,t,i,j,n,bound,new)
block step(s1:readbuf,t1:mutbuf,i1:usize,j1:usize,n1:u64,b1:usize,first1:bool)
  z1:u64 = const() {"value":0}
  done1:bool = compare.eq(n1,z1)
  branch done1 end(t1,j1,i1,b1) read(s1,t1,i1,j1,n1,b1,first1)
block read(s2:readbuf,t2:mutbuf,i2:usize,j2:usize,n2:u64,b2:usize,first2:bool)
  h:usize = const() {"value":16}
  start2:usize = int.add.checked(i2,h)
  valid:bool = compare.le(start2,b2)
  branch valid key(s2,t2,i2,j2,n2,b2,first2,start2) reject()
block key(s3:readbuf,t3:mutbuf,i3:usize,j3:usize,n3:u64,b3:usize,first3:bool,start3:usize)
  text:u64 = const() {"value":1}
  count:u64 = call(s3,i3,text) {"function":"qlookup"}
  size:usize = int.cast(count) {"mode":"wrap"}
  room:usize = int.sub.checked(b3,start3)
  max:usize = const() {"value":128}
  zero:usize = const() {"value":0}
  low:bool = compare.gt(size,zero)
  high:bool = compare.le(size,max)
  fits:bool = compare.le(size,room)
  range:bool = bool.and(low,high)
  ok:bool = bool.and(range,fits)
  branch ok check(s3,t3,start3,j3,n3,b3,first3,size) reject()
block check(s4:readbuf,t4:mutbuf,i4:usize,j4:usize,n4:u64,b4:usize,first4:bool,size4:usize)
  next4:usize = int.add.checked(i4,size4)
  pass:bool = call(s4,i4,next4) {"function":"qplain"}
  branch pass write(s4,t4,i4,j4,n4,b4,first4,size4,next4) reject()
block write(s5:readbuf,t5:mutbuf,i5:usize,j5:usize,n5:u64,b5:usize,first5:bool,size5:usize,next5:usize)
  quote:u8 = const() {"value":34}
  comma:u8 = const() {"value":44}
  empty:usize = const() {"value":0}
  inc:usize = const() {"value":1}
  step:usize = select(first5,empty,inc)
  left:usize = int.add.checked(j5,step)
  pos:usize = int.add.checked(left,inc)
  right:usize = int.add.checked(pos,size5)
  after:usize = int.add.checked(right,inc)
  _ = buffer.store(t5,j5,comma)
  _ = buffer.store(t5,left,quote)
  _ = buffer.copy_range(t5,s5,pos,i5,size5)
  _ = buffer.store(t5,right,quote)
  one:u64 = const() {"value":1}
  no:bool = const() {"value":false}
  rest:u64 = int.sub.checked(n5,one)
  jump step(s5,t5,next5,after,rest,b5,no)
block end(out:mutbuf,at:usize,stop:usize,len:usize)
  exact:bool = compare.eq(stop,len)
  branch exact finish(out,at) reject()
block finish(dst:mutbuf,index:usize)
  close:u64 = const() {"value":32093}
  _ = buffer.store.u64.le(dst,index,close)
  two:usize = const() {"value":2}
  total:usize = int.add.checked(index,two)
  ret(total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qrun_kernel(state:mutbuf,reply:mutbuf,fn:mutbuf,role:u64) -> (u32) effects(read,write,trap) entry(start)
block start(state:mutbuf,reply:mutbuf,fn:mutbuf,role:u64)
  one:u64 = const() {"value":1}
  basic:bool = compare.eq(role,one)
  branch basic records(state,reply,fn) choose(state,reply,fn,role)
block records(s1:mutbuf,r1:mutbuf,f1:mutbuf)
  view1:readbuf = borrow.read(s1)
  n1:u32 = call(view1,r1,f1) {"function":"qg0"}
  _ = loan.end(view1)
  ret(n1)
block choose(s2:mutbuf,r2:mutbuf,f2:mutbuf,k2:u64)
  two:u64 = const() {"value":2}
  next:bool = compare.eq(k2,two)
  branch next advanced(s2,r2,f2) terms(s2,r2,f2)
block advanced(s3:mutbuf,r3:mutbuf,f3:mutbuf)
  view3:readbuf = borrow.read(s3)
  n3:u32 = call(view3,r3,f3) {"function":"qj0"}
  _ = loan.end(view3)
  ret(n3)
block terms(s4:mutbuf,r4:mutbuf,f4:mutbuf)
  view4:readbuf = borrow.read(s4)
  n4:u32 = call(view4,r4,f4) {"function":"qk0"}
  _ = loan.end(view4)
  ret(n4)
end
fn qdeliver(t:mutbuf,n:usize,r:mutbuf,f:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(t:mutbuf,n:usize,r:mutbuf,f:mutbuf)
  owned:buffer,ok:bool = buffer.try_new(n)
  branch ok run(t,n,r,f,owned) reject(owned)
block run(stage:mutbuf,count:usize,out:mutbuf,work:mutbuf,owner:buffer)
  data:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,data,count)
  _ = loan.end(copy)
  _ = loan.end(data)
  input:readbuf = borrow.read(owner)
  result:u32 = call(input,out,work) {"function":"qg0"}
  _ = loan.end(input)
  _ = owner.drop(owner)
  ret(result)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
fn qdirection(role:u64,action:u64,phase:u64) -> (u64) effects() entry(start)
block start(role:u64,action:u64,phase:u64)
  z:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  code1:u64 = const() {"value":20}
  code2:u64 = const() {"value":21}
  code3:u64 = const() {"value":30}
  mode1:bool = compare.eq(role,one)
  mode2:bool = compare.eq(role,two)
  mode3:bool = compare.eq(role,three)
  service:bool = compare.eq(action,two)
  to_terms:bool = compare.eq(action,code1)
  to_records:bool = compare.eq(action,code2)
  to_advanced:bool = compare.eq(action,code3)
  h100:u64 = const() {"value":100}
  h101:u64 = const() {"value":101}
  h102:u64 = const() {"value":102}
  h110:u64 = const() {"value":110}
  h111:u64 = const() {"value":111}
  h120:u64 = const() {"value":120}
  h121:u64 = const() {"value":121}
  h130:u64 = const() {"value":130}
  h150:u64 = const() {"value":150}
  h1000:u64 = const() {"value":1000}
  h2000:u64 = const() {"value":2000}
  p100:bool = compare.eq(phase,h100)
  p101:bool = compare.eq(phase,h101)
  p102:bool = compare.eq(phase,h102)
  p110:bool = compare.eq(phase,h110)
  p111:bool = compare.eq(phase,h111)
  p120:bool = compare.eq(phase,h120)
  p121:bool = compare.eq(phase,h121)
  p130:bool = compare.eq(phase,h130)
  p150:bool = compare.eq(phase,h150)
  p1000:bool = compare.eq(phase,h1000)
  p2000:bool = compare.eq(phase,h2000)
  basic1:bool = bool.or(p102,p111)
  basic2:bool = bool.or(p121,p130)
  basic3:bool = bool.or(basic1,basic2)
  params:bool = bool.or(basic3,p150)
  record:bool = bool.or(p110,p120)
  ask:bool = bool.and(mode1,service)
  part:bool = bool.and(ask,record)
  simple:bool = bool.and(ask,params)
  forward1:bool = bool.and(mode1,to_terms)
  forward2:bool = bool.and(mode1,to_advanced)
  terminal:bool = bool.and(forward1,p1000)
  advanced:bool = bool.and(forward2,p102)
  back1:bool = bool.and(mode2,p101)
  back2:bool = bool.and(mode3,p100)
  back3:bool = bool.or(back1,back2)
  back:bool = bool.and(back3,to_records)
  final1:bool = bool.and(mode3,service)
  final:bool = bool.and(final1,p2000)
  choice1:u64 = select(back,one,z)
  choice2:u64 = select(advanced,two,choice1)
  choice3:u64 = select(terminal,three,choice2)
  choice4:u64 = select(part,four,choice3)
  choice5:u64 = select(simple,five,choice4)
  basic:u64 = select(final,six,choice5)
  take:bool = bool.and(mode2,service)
  extra:u64 = call(phase) {"function":"qextended"}
  result:u64 = select(take,extra,basic)
  ret(result)
end
fn qroute(s:mutbuf,n:u32,role:u64,previous:u64,slots:u64,id:u64) -> (u64,u64,u64) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,role:u64,previous:u64,slots:u64,id:u64)
  a:usize = const() {"value":8}
  b:usize = const() {"value":24}
  c:usize = const() {"value":32}
  action:u64 = buffer.load.u64.le(s,a)
  phase:u64 = buffer.load.u64.le(s,b)
  serial:u64 = buffer.load.u64.le(s,c)
  move:u64 = call(role,action,phase) {"function":"qdirection"}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  limit:u64 = const() {"value":512}
  maximum:u64 = const() {"value":8192}
  magic:u64 = const() {"value":3544407953882827080}
  partial:bool = compare.eq(move,four)
  simple:bool = compare.eq(move,five)
  basic:bool = bool.or(partial,simple)
  seven:u64 = const() {"value":7}
  advanced:bool = compare.ge(move,seven)
  request:bool = bool.or(basic,advanced)
  next:u64 = int.add.wrap(id,one)
  req:u64 = select(request,next,id)
  old:bool = compare.le(id,limit)
  new:bool = compare.le(req,limit)
  bounded:bool = bool.and(old,new)
  lower:bool = compare.ge(serial,previous)
  upper:bool = compare.le(serial,maximum)
  monotone:bool = bool.and(lower,upper)
  valid:bool = call(s,n,magic,action,zero,phase,serial,slots,req,zero) {"function":"qmatches"}
  counts:bool = bool.and(bounded,monotone)
  ok:bool = bool.and(valid,counts)
  result:u64 = select(ok,move,zero)
  ret(result,serial,req)
end
fn qlower(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize)
  off1:usize = const() {"value":32}
  off2:usize = const() {"value":40}
  off3:usize = const() {"value":48}
  serial:u64 = buffer.load.u64.le(r,off1)
  slots:u64 = buffer.load.u64.le(r,off2)
  id:u64 = buffer.load.u64.le(r,off3)
  first:u64 = const() {"value":1}
  jump step(p,o,t,s,d,f,r,w,i,first,serial,slots,id)
block step(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,k1:u64,a1:u64,b1:u64,q1:u64)
  n1:u32 = call(s1,r1,f1,k1) {"function":"qrun_kernel"}
  move1:u64,fresh1:u64,next1:u64 = call(r1,n1,k1,a1,b1,q1) {"function":"qroute"}
  width1:usize = const() {"value":64}
  after1:usize = call(o1,i1,r1,width1) {"function":"qappend"}
  z1:usize = const() {"value":0}
  zero1:u64 = const() {"value":0}
  valid1:bool = compare.gt(move1,zero1)
  room1:bool = compare.gt(after1,z1)
  ok1:bool = bool.and(valid1,room1)
  branch ok1 check(p1,o1,t1,s1,d1,f1,r1,w1,after1,move1,fresh1,b1,next1) reject()
block check(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,f2:mutbuf,r2:mutbuf,w2:mutbuf,i2:usize,k2:u64,a2:u64,b2:u64,q2:u64)
  four2:u64 = const() {"value":4}
  dispatch:bool = compare.lt(k2,four2)
  branch dispatch step(p2,o2,t2,s2,d2,f2,r2,w2,i2,k2,a2,b2,q2) check_service(p2,o2,t2,s2,d2,f2,r2,w2,i2,k2,a2,b2,q2)
block check_service(p3:readbuf,o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,k3:u64,a3:u64,b3:u64,q3:u64)
  six:u64 = const() {"value":6}
  final:bool = compare.eq(k3,six)
  branch final done(i3) render(p3,o3,t3,s3,d3,f3,r3,w3,i3,k3,a3,b3,q3)
block render(p4:readbuf,o4:mutbuf,t4:mutbuf,s4:mutbuf,d4:mutbuf,f4:mutbuf,r4:mutbuf,w4:mutbuf,i4:usize,k4:u64,a4:u64,b4:u64,q4:u64)
  at4:usize = const() {"value":24}
  phase4:u64 = buffer.load.u64.le(r4,at4)
  view4:readbuf = borrow.read(s4)
  n4:u32 = call(view4,r4,f4) {"function":"qy0"}
  _ = loan.end(view4)
  count4:usize = int.cast(n4) {"mode":"wrap"}
  after4:usize = call(o4,i4,r4,count4) {"function":"qappend"}
  z4:usize = const() {"value":0}
  room4:bool = compare.gt(after4,z4)
  branch room4 choose(p4,o4,t4,s4,d4,f4,r4,w4,after4,k4,a4,b4,q4,phase4,n4) reject()
block choose(pa:readbuf,oa:mutbuf,ta:mutbuf,sa:mutbuf,da:mutbuf,fa:mutbuf,ra:mutbuf,wa:mutbuf,ia:usize,ka:u64,aa:u64,ba:u64,qa:u64,ha:u64,na:u32)
  seven:u64 = const() {"value":7}
  advanced:bool = compare.ge(ka,seven)
  branch advanced extra(pa,oa,ta,sa,da,fa,ra,wa,ia,ka,aa,ba,qa,ha,na) query(pa,oa,ta,sa,da,fa,ra,wa,ia,ka,aa,ba,qa,ha,na)
block extra(px:readbuf,ox:mutbuf,tx:mutbuf,sx:mutbuf,dx:mutbuf,fx:mutbuf,rx:mutbuf,wx:mutbuf,ix:usize,kx:u64,ax:u64,bx:u64,qx:u64,hx:u64,nx:u32)
  afterx:usize = call(px,ox,tx,sx,dx,fx,rx,wx,ix,kx,ax,bx,qx,hx,nx) {"function":"qextra"}
  fieldx:usize = const() {"value":32}
  serialx:u64 = buffer.load.u64.le(rx,fieldx)
  two_x:u64 = const() {"value":2}
  validx:bool = compare.gt(afterx,ix)
  branch validx step(px,ox,tx,sx,dx,fx,rx,wx,afterx,two_x,serialx,bx,qx) reject()
block query(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,f5:mutbuf,r5:mutbuf,w5:mutbuf,i5:usize,k5:u64,a5:u64,b5:u64,q5:u64,h5:u64,n5:u32)
  four5:u64 = const() {"value":4}
  two5:u64 = const() {"value":2}
  special:bool = compare.eq(k5,four5)
  kind5:u64 = select(special,four5,two5)
  len5:usize = call(p5,r5,n5,t5,kind5,a5,b5,q5) {"function":"qservice"}
  after5:usize = call(o5,i5,t5,len5) {"function":"qappend"}
  z5:usize = const() {"value":0}
  valid5:bool = compare.gt(len5,z5)
  room5:bool = compare.gt(after5,z5)
  ok5:bool = bool.and(valid5,room5)
  branch ok5 types(p5,o5,t5,s5,d5,f5,r5,w5,after5,kind5,a5,b5,q5,h5,len5) reject()
block types(p6:readbuf,o6:mutbuf,t6:mutbuf,s6:mutbuf,d6:mutbuf,f6:mutbuf,r6:mutbuf,w6:mutbuf,i6:usize,k6:u64,a6:u64,b6:u64,q6:u64,h6:u64,len6:usize)
  yes:bool = const() {"value":true}
  n6:u32 = call(t6,d6,s6,len6,yes) {"function":"qinvoke"}
  size6:usize = int.cast(n6) {"mode":"wrap"}
  after6:usize = call(o6,i6,d6,size6) {"function":"qappend"}
  bytes6:usize = call(d6,n6,s6,t6,q6,k6) {"function":"qresponse"}
  header6:usize = const() {"value":64}
  valid6:bool = compare.ge(bytes6,header6)
  branch valid6 reply(p6,o6,t6,s6,d6,f6,r6,w6,after6,a6,b6,q6,h6,bytes6) reject()
block reply(p7:readbuf,o7:mutbuf,t7:mutbuf,s7:mutbuf,d7:mutbuf,f7:mutbuf,r7:mutbuf,w7:mutbuf,i7:usize,a7:u64,b7:u64,q7:u64,h7:u64,len7:usize)
  mark7:u64 = const() {"value":3544423394290256200}
  zero7:u64 = const() {"value":0}
  first7:usize = const() {"value":0}
  field7:usize = const() {"value":40}
  _ = buffer.store.u64.le(t7,first7,mark7)
  _ = buffer.store.u64.le(t7,field7,zero7)
  pos7:usize = call(o7,i7,t7,len7) {"function":"qappend"}
  n7:u32 = call(t7,len7,r7,f7) {"function":"qdeliver"}
  width7:usize = const() {"value":64}
  after7:usize = call(o7,pos7,r7,width7) {"function":"qappend"}
  expected7:u64 = const() {"value":3544407953882827080}
  valid7:bool = call(r7,n7,expected7,zero7,zero7,h7,a7,b7,q7,zero7) {"function":"qmatches"}
  mode7:u64 = const() {"value":1}
  branch valid7 step(p7,o7,t7,s7,d7,f7,r7,w7,after7,mode7,a7,b7,q7) reject()
block done(end:usize)
  ret(end)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qservice(p:readbuf,r:mutbuf,n:u32,t:mutbuf,kind:u64,a:u64,b:u64,q:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,r:mutbuf,n:u32,t:mutbuf,kind:u64,a:u64,b:u64,q:u64)
  four:u64 = const() {"value":4}
  special:bool = compare.eq(kind,four)
  branch special partial(r,n,t,a,b,q) parameters(p,r,n,t,kind,a,b,q)
block partial(r1:mutbuf,n1:u32,t1:mutbuf,a1:u64,b1:u64,q1:u64)
  length1:usize = call(r1,n1,t1,a1,b1,q1) {"function":"qpartial"}
  ret(length1)
block parameters(p2:readbuf,r2:mutbuf,n2:u32,t2:mutbuf,k2:u64,a2:u64,b2:u64,q2:u64)
  magic:u64 = const() {"value":3544406910205774152}
  valid:bool = call(r2,n2,magic,k2,a2,b2,q2) {"function":"qstream"}
  branch valid write(p2,r2,t2,k2) reject()
block write(src:readbuf,frame:mutbuf,out:mutbuf,action:u64)
  extent:usize = const() {"value":112}
  length:usize = call(src,frame,out,action,extent) {"function":"qrequest"}
  ret(length)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn qobject_frame(r:mutbuf,n:u32,magic:u64,serial:u64,slots:u64,id:u64,minimum:u64,maximum:u64) -> (bool) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,magic:u64,serial:u64,slots:u64,id:u64,minimum:u64,maximum:u64)
  cap:u32 = const() {"value":65536}
  header:u32 = const() {"value":64}
  min:u32 = const() {"value":80}
  first:bool = compare.le(n,cap)
  second:bool = compare.ge(n,min)
  range:bool = bool.and(first,second)
  width:u64 = const() {"value":64}
  full:u64 = int.cast(n) {"mode":"wrap"}
  bytes:u64 = int.sub.wrap(full,width)
  z:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  frame:bool = call(r,header,magic,z,z,one,serial,slots,id,bytes) {"function":"qmatches"}
  valid:bool = bool.and(range,frame)
  at1:usize = const() {"value":64}
  at2:usize = const() {"value":72}
  kind:u64 = buffer.load.u64.le(r,at1)
  fields:u64 = buffer.load.u64.le(r,at2)
  obj:u64 = const() {"value":6}
  table:bool = compare.eq(kind,obj)
  lo:bool = compare.ge(fields,minimum)
  hi:bool = compare.le(fields,maximum)
  count:bool = bool.and(lo,hi)
  record:bool = bool.and(table,count)
  ok:bool = bool.and(valid,record)
  ret(ok)
end
fn qdecimal(o:mutbuf,at:usize,v:u64) -> (usize) effects(read,write,trap) entry(start)
block start(o:mutbuf,at:usize,v:u64)
  jump measure(o,at,v,v)
block measure(o1:mutbuf,i1:usize,q1:u64,n1:u64)
  ten1:u64 = const() {"value":10}
  one1:usize = const() {"value":1}
  after1:usize = int.add.checked(i1,one1)
  next1:u64 = int.div.checked(q1,ten1)
  more1:bool = compare.ge(q1,ten1)
  branch more1 measure(o1,after1,next1,n1) emit(o1,after1,after1,n1)
block emit(o2:mutbuf,i2:usize,end2:usize,n2:u64)
  ten2:u64 = const() {"value":10}
  one2:usize = const() {"value":1}
  base2:u64 = const() {"value":48}
  position:usize = int.sub.checked(i2,one2)
  digit:u64 = int.rem.checked(n2,ten2)
  code:u64 = int.add.checked(base2,digit)
  byte:u8 = int.cast(code) {"mode":"wrap"}
  _ = buffer.store(o2,position,byte)
  next2:u64 = int.div.checked(n2,ten2)
  more2:bool = compare.ge(n2,ten2)
  branch more2 emit(o2,position,end2,next2) done(end2)
block done(length:usize)
  ret(length)
end
fn qorchestrate(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,e:readbuf,f:mutbuf,w:mutbuf,r:mutbuf,i:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,e:readbuf,f:mutbuf,w:mutbuf,r:mutbuf,i:usize)
  jump next(p,o,t,s,d,e,f,w,r,i)
block next(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,e1:readbuf,f1:mutbuf,w1:mutbuf,r1:mutbuf,i1:usize)
  c_1_1:usize = const() {"value":780000}
  count1:u64 = buffer.load.u64.le(t1,c_1_1)
  c_2_1:usize = const() {"value":780008}
  helpers1:u64 = buffer.load.u64.le(t1,c_2_1)
  c_3_1:u64 = const() {"value":1}
  current1:u64 = int.add.checked(count1,c_3_1)
  view_n1:readbuf = borrow.read(s1)
  n1:u32 = call(view_n1,r1,w1) {"function":"qb0"}
  _ = loan.end(view_n1)
  c_4_1:u64 = const() {"value":3544423428800989512}
  c_5_1:u64 = const() {"value":2}
  c_6_1:u64 = const() {"value":0}
  c_7_1:u64 = const() {"value":2000}
  done1:bool = call(r1,n1,c_4_1,c_5_1,c_6_1,c_7_1,count1,c_6_1,count1,helpers1) {"function":"qmatches"}
  c_8_1:u64 = const() {"value":10}
  more1:bool = call(r1,n1,c_4_1,c_5_1,c_6_1,c_8_1,current1,c_6_1,count1,helpers1) {"function":"qmatches"}
  c_9_1:u64 = const() {"value":64}
  bounded1:bool = compare.le(current1,c_9_1)
  open1:bool = bool.and(bounded1,more1)
  valid1:bool = bool.or(done1,open1)
  width_j1:usize = const() {"value":64}
  j1:usize = call(o1,i1,r1,width_j1) {"function":"qappend"}
  room1:bool = compare.gt(j1,i1)
  ok1:bool = bool.and(valid1,room1)
  branch ok1 render(p1,o1,t1,s1,d1,e1,f1,w1,r1,j1,done1,current1,count1) reject()
block render(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,e2:readbuf,f2:mutbuf,w2:mutbuf,r2:mutbuf,i2:usize,done2:bool,current2:u64,count2:u64)
  n2:u32 = call(e2,r2,w2) {"function":"qx0"}
  branch done2 final(o2,r2,i2,count2,n2) resume(p2,o2,t2,s2,d2,e2,f2,w2,r2,i2,n2,current2)
block final(o3:mutbuf,r3:mutbuf,i3:usize,count3:u64,n3:u32)
  c_1_3:u64 = const() {"value":3544415732219595080}
  c_2_3:u64 = const() {"value":0}
  c_3_3:u64 = const() {"value":4}
  valid3:bool = call(r3,n3,c_1_3,c_2_3,c_2_3,count3,c_3_3,c_3_3) {"function":"qobject_frame"}
  size3:usize = int.cast(n3) {"mode":"wrap"}
  j3:usize = call(o3,i3,r3,size3) {"function":"qappend"}
  room3:bool = compare.gt(j3,i3)
  ok3:bool = bool.and(valid3,room3)
  branch ok3 finish(j3) reject()
block finish(i4:usize)
  length4:u32 = int.cast(i4) {"mode":"wrap"}
  ret(length4)
block resume(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,e5:readbuf,f5:mutbuf,w5:mutbuf,r5:mutbuf,i5:usize,n5:u32,current5:u64)
  c_1_5:u64 = const() {"value":3544415732219595080}
  c_2_5:u64 = const() {"value":1}
  c_3_5:u64 = const() {"value":0}
  valid5:bool = call(r5,n5,c_1_5,c_2_5,c_3_5,c_3_5,current5) {"function":"qstream"}
  width_j5:usize = const() {"value":112}
  j5:usize = call(o5,i5,r5,width_j5) {"function":"qappend"}
  branch valid5 prepare(p5,o5,t5,s5,d5,e5,f5,w5,r5,j5) reject()
block prepare(p6:readbuf,o6:mutbuf,t6:mutbuf,s6:mutbuf,d6:mutbuf,e6:readbuf,f6:mutbuf,w6:mutbuf,r6:mutbuf,i6:usize)
  size6:usize = call(p6,t6,r6) {"function":"qselect_name"}
  j6:usize = call(o6,i6,t6,size6) {"function":"qappend"}
  c_1_6:usize = const() {"value":0}
  ok6:bool = compare.gt(size6,c_1_6)
  room6:bool = compare.gt(j6,i6)
  valid6:bool = bool.and(ok6,room6)
  branch valid6 select(p6,o6,t6,s6,d6,e6,f6,w6,r6,j6,size6) reject()
block select(p7:readbuf,o7:mutbuf,t7:mutbuf,s7:mutbuf,d7:mutbuf,e7:readbuf,f7:mutbuf,w7:mutbuf,r7:mutbuf,i7:usize,size7:usize)
  c_1_7:bool = const() {"value":true}
  n7:u32 = call(t7,size7,r7,f7,c_1_7) {"function":"qsend"}
  c_2_7:usize = const() {"value":780016}
  a7:u64 = buffer.load.u64.le(t7,c_2_7)
  c_3_7:usize = const() {"value":780024}
  b7:u64 = buffer.load.u64.le(t7,c_3_7)
  c_4_7:usize = const() {"value":780032}
  q7:u64 = buffer.load.u64.le(t7,c_4_7)
  c_5_7:u64 = const() {"value":3544407953882827080}
  c_6_7:u64 = const() {"value":0}
  ok7:bool = call(r7,n7,c_5_7,c_6_7,c_6_7,c_6_7,a7,b7,q7,c_6_7) {"function":"qmatches"}
  c_7_7:usize = const() {"value":780008}
  helpers7:u64 = buffer.load.u64.le(t7,c_7_7)
  c_8_7:usize = const() {"value":780056}
  _ = buffer.store.u64.le(t7,c_8_7,helpers7)
  width_j7:usize = const() {"value":64}
  j7:usize = call(o7,i7,r7,width_j7) {"function":"qappend"}
  branch ok7 admit(p7,o7,t7,s7,d7,e7,f7,w7,r7,j7) reject()
block admit(p8:readbuf,o8:mutbuf,t8:mutbuf,s8:mutbuf,d8:mutbuf,e8:readbuf,f8:mutbuf,w8:mutbuf,r8:mutbuf,i8:usize)
  n8:u32 = call(p8,o8,t8,s8,d8,f8,r8,i8) {"function":"qprocess"}
  j8:usize = int.cast(n8) {"mode":"wrap"}
  room8:bool = compare.gt(j8,i8)
  c_1_8:usize = const() {"value":1048576}
  fits8:bool = compare.le(j8,c_1_8)
  ok8:bool = bool.and(room8,fits8)
  branch ok8 lower(p8,o8,t8,s8,d8,e8,f8,w8,r8,j8) reject()
block lower(p9:readbuf,o9:mutbuf,t9:mutbuf,s9:mutbuf,d9:mutbuf,e9:readbuf,f9:mutbuf,w9:mutbuf,r9:mutbuf,i9:usize)
  j9:usize = call(p9,o9,t9,s9,d9,f9,r9,w9,i9) {"function":"qlower"}
  ok9:bool = compare.gt(j9,i9)
  branch ok9 complete(p9,o9,t9,s9,d9,e9,f9,w9,r9,j9) reject()
block complete(p10:readbuf,o10:mutbuf,t10:mutbuf,s10:mutbuf,d10:mutbuf,e10:readbuf,f10:mutbuf,w10:mutbuf,r10:mutbuf,i10:usize)
  j10:usize = call(o10,t10,s10,f10,r10,w10,i10) {"function":"qcomplete"}
  ok10:bool = compare.gt(j10,i10)
  branch ok10 next(p10,o10,t10,s10,d10,e10,f10,w10,r10,j10) reject()
block reject()
  invalid11:u32 = const() {"value":4294967295}
  ret(invalid11)
end
fn qcomplete(o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize)
  c_1_:usize = const() {"value":32}
  a:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:usize = const() {"value":40}
  b:u64 = buffer.load.u64.le(r,c_2_)
  c_3_:usize = const() {"value":48}
  q:u64 = buffer.load.u64.le(r,c_3_)
  view_n:readbuf = borrow.read(s)
  n:u32 = call(view_n,r,f) {"function":"qy0"}
  _ = loan.end(view_n)
  j:usize = call(o,i,r,n,s,f,a,b,q) {"function":"qfinish_function"}
  ok:bool = compare.gt(j,i)
  c_7_:usize = const() {"value":780016}
  _ = buffer.store.u64.le(t,c_7_,a)
  c_8_:usize = const() {"value":780024}
  _ = buffer.store.u64.le(t,c_8_,b)
  c_9_:usize = const() {"value":780032}
  _ = buffer.store.u64.le(t,c_9_,q)
  branch ok metadata(o,t,f,r,w,j,a,b,q) reject()
block metadata(o1:mutbuf,t1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,b1:u64,q1:u64)
  c_1_1:usize = const() {"value":0}
  c_2_1:u64 = const() {"value":3544422299073595720}
  _ = buffer.store.u64.le(t1,c_1_1,c_2_1)
  c_3_1:usize = const() {"value":8}
  c_4_1:u64 = const() {"value":0}
  _ = buffer.store.u64.le(t1,c_3_1,c_4_1)
  width_j1:usize = const() {"value":16}
  j1:usize = call(o1,i1,t1,width_j1) {"function":"qappend"}
  width1:usize = const() {"value":16}
  n1:u32 = call(t1,width1,r1,f1) {"function":"qdeliver"}
  ok1:bool = call(t1,r1,n1,a1,b1,q1) {"function":"qmetadata"}
  size1:usize = int.cast(n1) {"mode":"wrap"}
  after1:usize = call(o1,j1,r1,size1) {"function":"qappend"}
  branch ok1 lease(o1,t1,f1,r1,w1,after1) reject()
block lease(o2:mutbuf,t2:mutbuf,f2:mutbuf,r2:mutbuf,w2:mutbuf,i2:usize)
  c_1_2:usize = const() {"value":780000}
  count2:u64 = buffer.load.u64.le(t2,c_1_2)
  c_2_2:usize = const() {"value":780008}
  helpers2:u64 = buffer.load.u64.le(t2,c_2_2)
  c_3_2:u64 = const() {"value":1}
  current2:u64 = int.add.checked(count2,c_3_2)
  c_4_2:u64 = const() {"value":9223372036854775808}
  handle2:u64 = int.add.checked(count2,c_4_2)
  view_n2:readbuf = borrow.read(f2)
  n2:u32 = call(view_n2,r2,w2) {"function":"qb0"}
  _ = loan.end(view_n2)
  c_5_2:u64 = const() {"value":3544423428800989512}
  c_6_2:u64 = const() {"value":4}
  c_7_2:u64 = const() {"value":0}
  c_8_2:u64 = const() {"value":11}
  valid2:bool = call(r2,n2,c_5_2,c_6_2,c_7_2,c_8_2,current2,handle2,current2,helpers2) {"function":"qmatches"}
  width_j2:usize = const() {"value":64}
  j2:usize = call(o2,i2,r2,width_j2) {"function":"qappend"}
  _ = buffer.store.u64.le(t2,c_1_2,current2)
  branch valid2 bind(o2,t2,r2,w2,j2,current2,helpers2,handle2) reject()
block bind(o3:mutbuf,t3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,current3:u64,helpers3:u64,handle3:u64)
  c_1_3:u64 = const() {"value":1}
  c_2_3:u64 = const() {"value":0}
  j3:usize = call(o3,t3,r3,w3,i3,current3,c_1_3,handle3,c_2_3,current3,helpers3) {"function":"qbind"}
  ret(j3)
block reject()
  invalid4:usize = const() {"value":0}
  ret(invalid4)
end
fn qbind(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,current:u64,kind:u64,handle:u64,phase:u64,count:u64,helpers:u64) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,current:u64,kind:u64,handle:u64,phase:u64,count:u64,helpers:u64)
  c_1_:usize = const() {"value":0}
  c_2_:u64 = const() {"value":3544404737103317320}
  _ = buffer.store.u64.le(t,c_1_,c_2_)
  c_3_:usize = const() {"value":8}
  _ = buffer.store.u64.le(t,c_3_,current)
  c_4_:usize = const() {"value":16}
  _ = buffer.store.u64.le(t,c_4_,kind)
  c_5_:usize = const() {"value":24}
  _ = buffer.store.u64.le(t,c_5_,handle)
  width_j:usize = const() {"value":32}
  j:usize = call(o,i,t,width_j) {"function":"qappend"}
  width:usize = const() {"value":32}
  c_6_:bool = const() {"value":false}
  n:u32 = call(t,width,r,w,c_6_) {"function":"qsend"}
  c_7_:u64 = const() {"value":3544423428800989512}
  c_8_:u64 = const() {"value":0}
  ok:bool = call(r,n,c_7_,c_8_,c_8_,phase,current,c_8_,count,helpers) {"function":"qmatches"}
  width_after:usize = const() {"value":64}
  after:usize = call(o,j,r,width_after) {"function":"qappend"}
  result:usize = select(ok,after,c_1_)
  ret(result)
end
fn qmetadata(t:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64) -> (bool) effects(read,write,trap) entry(start)
block start(t:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64)
  c_1_:usize = const() {"value":780056}
  old:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780008}
  total:u64 = buffer.load.u64.le(t,c_2_)
  aok:bool = compare.le(old,total)
  c_3_:u64 = const() {"value":64}
  bok:bool = compare.le(total,c_3_)
  valid:bool = bool.and(aok,bok)
  branch valid check(t,r,n,a,b,q,old,total) reject()
block check(t1:mutbuf,r1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,old1:u64,total1:u64)
  added1:u64 = int.sub.checked(total1,old1)
  size_ok1:u32 = const() {"value":64}
  c_1_1:u64 = const() {"value":3544408005422434632}
  c_2_1:u64 = const() {"value":0}
  ok1:bool = call(r1,size_ok1,c_1_1,a1,b1,total1,added1,c_2_1,q1,c_2_1) {"function":"qmatches"}
  c_3_1:u64 = const() {"value":24}
  width1:u64 = int.mul.checked(total1,c_3_1)
  c_4_1:u64 = const() {"value":64}
  base1:u64 = int.add.checked(width1,c_4_1)
  c_5_1:u64 = const() {"value":8}
  delta1:u64 = int.mul.checked(added1,c_5_1)
  size1:u64 = int.add.checked(base1,delta1)
  bytes1:u64 = int.cast(n1) {"mode":"wrap"}
  exact1:bool = compare.eq(bytes1,size1)
  good1:bool = bool.and(ok1,exact1)
  first1:u64 = const() {"value":0}
  branch good1 next(t1,r1,first1,total1,old1,base1) reject()
block next(t2:mutbuf,r2:mutbuf,row2:u64,total2:u64,old2:u64,base2:u64)
  end2:bool = compare.eq(row2,total2)
  branch end2 success() row(t2,r2,row2,total2,old2,base2)
block row(t3:mutbuf,r3:mutbuf,row3:u64,total3:u64,old3:u64,base3:u64)
  c_1_3:u64 = const() {"value":32}
  stride3:u64 = int.mul.checked(row3,c_1_3)
  c_2_3:u64 = const() {"value":781000}
  entry3:u64 = int.add.checked(stride3,c_2_3)
  source3:usize = int.cast(entry3) {"mode":"wrap"}
  c_3_3:u64 = const() {"value":24}
  width3:u64 = int.mul.checked(row3,c_3_3)
  c_4_3:u64 = const() {"value":64}
  offset3:u64 = int.add.checked(width3,c_4_3)
  target3:usize = int.cast(offset3) {"mode":"wrap"}
  c_5_3:usize = const() {"value":0}
  src_task3:usize = int.add.checked(source3,c_5_3)
  saved_task3:u64 = buffer.load.u64.le(t3,src_task3)
  dst_task3:usize = int.add.checked(target3,c_5_3)
  task3:u64 = buffer.load.u64.le(r3,dst_task3)
  task_ok3:bool = compare.eq(saved_task3,task3)
  c_6_3:usize = const() {"value":8}
  src_operation3:usize = int.add.checked(source3,c_6_3)
  saved_operation3:u64 = buffer.load.u64.le(t3,src_operation3)
  dst_operation3:usize = int.add.checked(target3,c_6_3)
  operation3:u64 = buffer.load.u64.le(r3,dst_operation3)
  operation_ok3:bool = compare.eq(saved_operation3,operation3)
  c_7_3:usize = const() {"value":16}
  src_name3:usize = int.add.checked(source3,c_7_3)
  saved_name3:u64 = buffer.load.u64.le(t3,src_name3)
  dst_name3:usize = int.add.checked(target3,c_7_3)
  name3:u64 = buffer.load.u64.le(r3,dst_name3)
  name_ok3:bool = compare.eq(saved_name3,name3)
  c_8_3:usize = const() {"value":24}
  src_request3:usize = int.add.checked(source3,c_8_3)
  request3:u64 = buffer.load.u64.le(t3,src_request3)
  c_9_3:u64 = const() {"value":1}
  next3:u64 = int.add.checked(row3,c_9_3)
  ok_tmp0_3:bool = bool.and(task_ok3,operation_ok3)
  ok3:bool = bool.and(ok_tmp0_3,name_ok3)
  branch ok3 trace(t3,r3,row3,total3,old3,base3,next3,request3) reject()
block trace(t4:mutbuf,r4:mutbuf,row4:u64,total4:u64,old4:u64,base4:u64,next4:u64,request4:u64)
  known4:bool = compare.lt(row4,old4)
  branch known4 next(t4,r4,next4,total4,old4,base4) check_request(t4,r4,row4,total4,old4,base4,next4,request4)
block check_request(t5:mutbuf,r5:mutbuf,row5:u64,total5:u64,old5:u64,base5:u64,next5:u64,request5:u64)
  delta5:u64 = int.sub.checked(row5,old5)
  c_1_5:u64 = const() {"value":8}
  width5:u64 = int.mul.checked(delta5,c_1_5)
  off5:u64 = int.add.checked(base5,width5)
  at5:usize = int.cast(off5) {"mode":"wrap"}
  reported5:u64 = buffer.load.u64.le(r5,at5)
  ok5:bool = compare.eq(reported5,request5)
  branch ok5 next(t5,r5,next5,total5,old5,base5) reject()
block success()
  c_1_6:bool = const() {"value":true}
  ret(c_1_6)
block reject()
  invalid7:bool = const() {"value":false}
  ret(invalid7)
end
fn qpreserve(t:mutbuf,d:mutbuf,i:usize,k:u64) -> (bool) effects(read,write,trap) entry(start)
block start(t:mutbuf,d:mutbuf,i:usize,k:u64)
  c_1_:u64 = const() {"value":5}
  task:bool = compare.eq(k,c_1_)
  branch task save(t,d,i) success()
block save(t1:mutbuf,d1:mutbuf,i1:usize)
  c_1_1:usize = const() {"value":104}
  id1:u64 = buffer.load.u64.le(d1,c_1_1)
  c_2_1:usize = const() {"value":780040}
  prev1:u64 = buffer.load.u64.le(t1,c_2_1)
  c_3_1:u64 = const() {"value":0}
  known1:bool = compare.gt(id1,c_3_1)
  new1:bool = compare.eq(prev1,c_3_1)
  c_4_1:usize = const() {"value":65536}
  size1:bool = compare.le(i1,c_4_1)
  c_5_1:usize = const() {"value":0}
  nonempty1:bool = compare.gt(i1,c_5_1)
  valid_tmp0_1:bool = bool.and(known1,new1)
  valid_tmp1_1:bool = bool.and(valid_tmp0_1,size1)
  valid1:bool = bool.and(valid_tmp1_1,nonempty1)
  branch valid1 record(t1,d1,i1,id1) reject()
block record(t2:mutbuf,d2:mutbuf,i2:usize,id2:u64)
  c_1_2:usize = const() {"value":780040}
  _ = buffer.store.u64.le(t2,c_1_2,id2)
  extent2:u64 = int.cast(i2) {"mode":"wrap"}
  c_2_2:usize = const() {"value":780048}
  _ = buffer.store.u64.le(t2,c_2_2,extent2)
  raw_t2:readbuf = borrow.read(t2)
  c_3_2:usize = const() {"value":0}
  _ = buffer.copy_range(d2,raw_t2,c_3_2,c_3_2,i2)
  _ = loan.end(raw_t2)
  raw_d2:readbuf = borrow.read(d2)
  c_4_2:usize = const() {"value":800000}
  _ = buffer.copy_range(t2,raw_d2,c_4_2,c_3_2,i2)
  _ = loan.end(raw_d2)
  jump success()
block success()
  c_1_3:bool = const() {"value":true}
  ret(c_1_3)
block reject()
  invalid4:bool = const() {"value":false}
  ret(invalid4)
end
fn qextended(h:u64) -> (u64) effects() entry(start)
block start(h:u64)
  c_1_:u64 = const() {"value":201}
  phase_201:bool = compare.eq(h,c_1_)
  c_2_:u64 = const() {"value":7}
  c_3_:u64 = const() {"value":0}
  move_201:u64 = select(phase_201,c_2_,c_3_)
  c_4_:u64 = const() {"value":210}
  phase_210:bool = compare.eq(h,c_4_)
  move_210:u64 = select(phase_210,c_2_,move_201)
  c_5_:u64 = const() {"value":220}
  phase_220:bool = compare.eq(h,c_5_)
  move_220:u64 = select(phase_220,c_2_,move_210)
  c_6_:u64 = const() {"value":200}
  phase_200:bool = compare.eq(h,c_6_)
  c_7_:u64 = const() {"value":8}
  move_200:u64 = select(phase_200,c_7_,move_220)
  c_8_:u64 = const() {"value":202}
  phase_202:bool = compare.eq(h,c_8_)
  move_202:u64 = select(phase_202,c_7_,move_200)
  c_9_:u64 = const() {"value":190}
  phase_190:bool = compare.eq(h,c_9_)
  c_10_:u64 = const() {"value":9}
  move_190:u64 = select(phase_190,c_10_,move_202)
  c_11_:u64 = const() {"value":211}
  phase_211:bool = compare.eq(h,c_11_)
  move_211:u64 = select(phase_211,c_10_,move_190)
  c_12_:u64 = const() {"value":212}
  phase_212:bool = compare.eq(h,c_12_)
  c_13_:u64 = const() {"value":10}
  move_212:u64 = select(phase_212,c_13_,move_211)
  ret(move_212)
end
fn qenvelope_header(r:mutbuf,n:u32,a:u64,b:u64,q:u64,k:u64,count:u64,length:u64) -> (bool) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,a:u64,b:u64,q:u64,k:u64,count:u64,length:u64)
  size_head:u32 = const() {"value":64}
  c_1_:u64 = const() {"value":3544406910205774152}
  c_2_:u64 = const() {"value":0}
  c_3_:u64 = const() {"value":1}
  head:bool = call(r,size_head,c_1_,k,c_2_,c_3_,a,b,q,length) {"function":"qmatches"}
  bytes:u64 = int.cast(n) {"mode":"wrap"}
  c_4_:u64 = const() {"value":64}
  total:u64 = int.add.checked(length,c_4_)
  exact:bool = compare.eq(bytes,total)
  c_5_:usize = const() {"value":64}
  word_0:u64 = buffer.load.u64.le(r,c_5_)
  c_6_:u64 = const() {"value":5}
  valid_0:bool = compare.eq(word_0,c_6_)
  c_7_:usize = const() {"value":72}
  word_1:u64 = buffer.load.u64.le(r,c_7_)
  valid_1:bool = compare.eq(word_1,count)
  c_8_:usize = const() {"value":80}
  word_2:u64 = buffer.load.u64.le(r,c_8_)
  c_9_:u64 = const() {"value":2}
  valid_2:bool = compare.eq(word_2,c_9_)
  c_10_:usize = const() {"value":88}
  word_3:u64 = buffer.load.u64.le(r,c_10_)
  valid_3:bool = compare.eq(word_3,k)
  valid_tmp0_:bool = bool.and(head,exact)
  valid_tmp1_:bool = bool.and(valid_tmp0_,valid_0)
  valid_tmp2_:bool = bool.and(valid_tmp1_,valid_1)
  valid_tmp3_:bool = bool.and(valid_tmp2_,valid_2)
  valid:bool = bool.and(valid_tmp3_,valid_3)
  ret(valid)
end
fn qrestore(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf)
  c_1_:u64 = const() {"value":5}
  c_2_:u64 = const() {"value":2}
  c_3_:u64 = const() {"value":48}
  valid:bool = call(r,n,a,b,q,c_1_,c_2_,c_3_) {"function":"qenvelope_header"}
  c_4_:usize = const() {"value":780040}
  id:u64 = buffer.load.u64.le(t,c_4_)
  c_5_:usize = const() {"value":780048}
  bytes:u64 = buffer.load.u64.le(t,c_5_)
  c_6_:usize = const() {"value":96}
  kind:u64 = buffer.load.u64.le(r,c_6_)
  typed:bool = compare.eq(kind,c_2_)
  c_7_:usize = const() {"value":104}
  issued:u64 = buffer.load.u64.le(r,c_7_)
  exact:bool = compare.eq(issued,id)
  c_8_:u64 = const() {"value":0}
  defined:bool = compare.gt(id,c_8_)
  some:bool = compare.gt(bytes,c_8_)
  c_9_:u64 = const() {"value":65536}
  bounded:bool = compare.le(bytes,c_9_)
  good_tmp0_:bool = bool.and(valid,typed)
  good_tmp1_:bool = bool.and(good_tmp0_,exact)
  good_tmp2_:bool = bool.and(good_tmp1_,defined)
  good_tmp3_:bool = bool.and(good_tmp2_,some)
  good:bool = bool.and(good_tmp3_,bounded)
  branch good write(t,d,bytes) reject()
block write(t1:mutbuf,d1:mutbuf,bytes1:u64)
  size1:usize = int.cast(bytes1) {"mode":"wrap"}
  raw_t1:readbuf = borrow.read(t1)
  c_1_1:usize = const() {"value":0}
  c_2_1:usize = const() {"value":800000}
  _ = buffer.copy_range(d1,raw_t1,c_1_1,c_2_1,size1)
  _ = loan.end(raw_t1)
  raw_d1:readbuf = borrow.read(d1)
  _ = buffer.copy_range(t1,raw_d1,c_1_1,c_1_1,size1)
  _ = loan.end(raw_d1)
  ret(size1)
block reject()
  invalid2:usize = const() {"value":0}
  ret(invalid2)
end
fn qliteral(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf)
  c_1_:usize = const() {"value":104}
  size:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:usize = const() {"value":96}
  kind:u64 = buffer.load.u64.le(r,c_2_)
  c_3_:u64 = const() {"value":1}
  typed:bool = compare.eq(kind,c_3_)
  c_4_:u64 = const() {"value":0}
  some:bool = compare.gt(size,c_4_)
  c_5_:u64 = const() {"value":128}
  bounded:bool = compare.le(size,c_5_)
  good_tmp0_:bool = bool.and(typed,some)
  good:bool = bool.and(good_tmp0_,bounded)
  branch good check(r,n,a,b,q,t,size) reject()
block check(r1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,t1:mutbuf,size1:u64)
  c_1_1:u64 = const() {"value":48}
  length1:u64 = int.add.checked(size1,c_1_1)
  c_2_1:u64 = const() {"value":3}
  c_3_1:u64 = const() {"value":2}
  valid1:bool = call(r1,n1,a1,b1,q1,c_2_1,c_3_1,length1) {"function":"qenvelope_header"}
  extent1:usize = int.cast(size1) {"mode":"wrap"}
  c_4_1:usize = const() {"value":112}
  stop1:usize = int.add.checked(extent1,c_4_1)
  raw1:readbuf = borrow.read(r1)
  start1:usize = const() {"value":112}
  plain1:bool = call(raw1,start1,stop1) {"function":"qplain"}
  _ = loan.end(raw1)
  ok1:bool = bool.and(valid1,plain1)
  branch ok1 write(r1,t1,extent1) reject()
block write(r2:mutbuf,t2:mutbuf,size2:usize)
  c_1_2:usize = const() {"value":0}
  c_2_2:u64 = const() {"value":8224199789121577595}
  _ = buffer.store.u64.le(t2,c_1_2,c_2_2)
  c_3_2:usize = const() {"value":8}
  c_4_2:u64 = const() {"value":3180215846176781157}
  _ = buffer.store.u64.le(t2,c_3_2,c_4_2)
  c_5_2:usize = const() {"value":16}
  c_6_2:u64 = const() {"value":9634068629385762}
  _ = buffer.store.u64.le(t2,c_5_2,c_6_2)
  raw_r2:readbuf = borrow.read(r2)
  c_7_2:usize = const() {"value":23}
  c_8_2:usize = const() {"value":112}
  _ = buffer.copy_range(t2,raw_r2,c_7_2,c_8_2,size2)
  _ = loan.end(raw_r2)
  next2:usize = int.add.checked(size2,c_7_2)
  c_9_2:u64 = const() {"value":32034}
  _ = buffer.store.u64.le(t2,next2,c_9_2)
  c_10_2:usize = const() {"value":2}
  length2:usize = int.add.checked(next2,c_10_2)
  ret(length2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn qadvanced_type(p:readbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf,k:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf,k:u64)
  c_1_:u64 = const() {"value":2}
  first:bool = compare.eq(k,c_1_)
  branch first param(p,r,n,a,b,q,t,k) other(r,n,a,b,q,t,d,k)
block param(p1:readbuf,r1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,t1:mutbuf,k1:u64)
  length1:usize = call(p1,r1,n1,t1,k1,a1,b1,q1) {"function":"qservice"}
  ret(length1)
block other(r2:mutbuf,n2:u32,a2:u64,b2:u64,q2:u64,t2:mutbuf,d2:mutbuf,k2:u64)
  c_1_2:u64 = const() {"value":3}
  ref2:bool = compare.eq(k2,c_1_2)
  branch ref2 ref(r2,n2,a2,b2,q2,t2) task(r2,n2,a2,b2,q2,t2,d2)
block ref(r3:mutbuf,n3:u32,a3:u64,b3:u64,q3:u64,t3:mutbuf)
  length3:usize = call(r3,n3,a3,b3,q3,t3) {"function":"qliteral"}
  ret(length3)
block task(r4:mutbuf,n4:u32,a4:u64,b4:u64,q4:u64,t4:mutbuf,d4:mutbuf)
  length4:usize = call(r4,n4,a4,b4,q4,t4,d4) {"function":"qrestore"}
  ret(length4)
end
fn qextra(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,k:u64,a:u64,b:u64,q:u64,h:u64,n:u32) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,k:u64,a:u64,b:u64,q:u64,h:u64,n:u32)
  c_1_:u64 = const() {"value":10}
  is_helper:bool = compare.eq(k,c_1_)
  branch is_helper helper(p,o,t,s,f,r,w,i,a,b,q,h,n) type(p,o,t,s,d,f,r,i,k,a,b,q,h,n)
block helper(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,b1:u64,q1:u64,h1:u64,n1:u32)
  j1:usize = call(p1,o1,t1,s1,f1,r1,w1,i1,a1,b1,q1,h1,n1) {"function":"qhelper"}
  ret(j1)
block type(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,f2:mutbuf,r2:mutbuf,i2:usize,k2:u64,a2:u64,b2:u64,q2:u64,h2:u64,n2:u32)
  c_1_2:u64 = const() {"value":8}
  lit2:bool = compare.eq(k2,c_1_2)
  c_2_2:u64 = const() {"value":3}
  c_3_2:u64 = const() {"value":5}
  other2:u64 = select(lit2,c_2_2,c_3_2)
  c_4_2:u64 = const() {"value":7}
  ref2:bool = compare.eq(k2,c_4_2)
  c_5_2:u64 = const() {"value":2}
  kind2:u64 = select(ref2,c_5_2,other2)
  size2:usize = call(p2,r2,n2,a2,b2,q2,t2,d2,kind2) {"function":"qadvanced_type"}
  j2:usize = call(o2,i2,t2,size2) {"function":"qappend"}
  c_6_2:usize = const() {"value":0}
  good2:bool = compare.gt(size2,c_6_2)
  room2:bool = compare.gt(j2,i2)
  ok2:bool = bool.and(good2,room2)
  branch ok2 types(o2,t2,s2,d2,f2,r2,j2,kind2,a2,b2,q2,h2,size2) reject()
block types(o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,i3:usize,k3:u64,a3:u64,b3:u64,q3:u64,h3:u64,size3:usize)
  c_1_3:bool = const() {"value":true}
  n3:u32 = call(t3,d3,s3,size3,c_1_3) {"function":"qinvoke"}
  extent3:usize = int.cast(n3) {"mode":"wrap"}
  j3:usize = call(o3,i3,d3,extent3) {"function":"qappend"}
  bytes3:usize = call(d3,n3,s3,t3,q3,k3) {"function":"qresponse"}
  c_2_3:usize = const() {"value":64}
  ok3:bool = compare.ge(bytes3,c_2_3)
  room3:bool = compare.gt(j3,i3)
  valid3:bool = bool.and(ok3,room3)
  branch valid3 reply(o3,t3,f3,r3,j3,a3,b3,q3,h3,bytes3) reject()
block reply(o4:mutbuf,t4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,a4:u64,b4:u64,q4:u64,h4:u64,size4:usize)
  c_1_4:usize = const() {"value":0}
  c_2_4:u64 = const() {"value":3544423394290256200}
  _ = buffer.store.u64.le(t4,c_1_4,c_2_4)
  c_3_4:usize = const() {"value":40}
  c_4_4:u64 = const() {"value":0}
  _ = buffer.store.u64.le(t4,c_3_4,c_4_4)
  j4:usize = call(o4,t4,r4,f4,i4,a4,b4,q4,h4,size4) {"function":"qacknowledge"}
  ret(j4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
fn qacknowledge(o:mutbuf,t:mutbuf,r:mutbuf,f:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,size:usize) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,r:mutbuf,f:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,size:usize)
  j:usize = call(o,i,t,size) {"function":"qappend"}
  n:u32 = call(t,size,r,f) {"function":"qadvance_ack"}
  c_1_:u64 = const() {"value":3544407953882827080}
  c_2_:u64 = const() {"value":0}
  ok:bool = call(r,n,c_1_,c_2_,c_2_,h,a,b,q,c_2_) {"function":"qmatches"}
  width_after:usize = const() {"value":64}
  after:usize = call(o,j,r,width_after) {"function":"qappend"}
  c_3_:usize = const() {"value":0}
  result:usize = select(ok,after,c_3_)
  ret(result)
end
fn qadvance_ack(t:mutbuf,n:usize,r:mutbuf,f:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(t:mutbuf,n:usize,r:mutbuf,f:mutbuf)
  owned:buffer,ok:bool = buffer.try_new(n)
  branch ok run(t,n,r,f,owned) reject(owned)
block run(stage:mutbuf,count:usize,out:mutbuf,work:mutbuf,owner:buffer)
  data:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,data,count)
  _ = loan.end(copy)
  _ = loan.end(data)
  input:readbuf = borrow.read(owner)
  result:u32 = call(input,out,work) {"function":"qj0"}
  _ = loan.end(input)
  _ = owner.drop(owner)
  ret(result)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
fn qprimitive(t:mutbuf,i:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(t:mutbuf,i:usize,id:u64)
  c_1_:u64 = const() {"value":1}
  is_bool:bool = compare.eq(id,c_1_)
  c_2_:u64 = const() {"value":1819242338}
  c_3_:u64 = const() {"value":0}
  word_bool:u64 = select(is_bool,c_2_,c_3_)
  c_4_:u64 = const() {"value":4}
  length_bool:u64 = select(is_bool,c_4_,c_3_)
  c_5_:u64 = const() {"value":2}
  is_unit:bool = compare.eq(id,c_5_)
  c_6_:u64 = const() {"value":1953066613}
  word_unit:u64 = select(is_unit,c_6_,word_bool)
  length_unit:u64 = select(is_unit,c_4_,length_bool)
  c_7_:u64 = const() {"value":3}
  is_i8:bool = compare.eq(id,c_7_)
  c_8_:u64 = const() {"value":14441}
  word_i8:u64 = select(is_i8,c_8_,word_unit)
  length_i8:u64 = select(is_i8,c_5_,length_unit)
  is_i16:bool = compare.eq(id,c_4_)
  c_9_:u64 = const() {"value":3551593}
  word_i16:u64 = select(is_i16,c_9_,word_i8)
  length_i16:u64 = select(is_i16,c_7_,length_i8)
  c_10_:u64 = const() {"value":5}
  is_i32:bool = compare.eq(id,c_10_)
  c_11_:u64 = const() {"value":3289961}
  word_i32:u64 = select(is_i32,c_11_,word_i16)
  length_i32:u64 = select(is_i32,c_7_,length_i16)
  c_12_:u64 = const() {"value":6}
  is_i64:bool = compare.eq(id,c_12_)
  c_13_:u64 = const() {"value":3421801}
  word_i64:u64 = select(is_i64,c_13_,word_i32)
  length_i64:u64 = select(is_i64,c_7_,length_i32)
  c_14_:u64 = const() {"value":7}
  is_u8:bool = compare.eq(id,c_14_)
  c_15_:u64 = const() {"value":14453}
  word_u8:u64 = select(is_u8,c_15_,word_i64)
  length_u8:u64 = select(is_u8,c_5_,length_i64)
  c_16_:u64 = const() {"value":8}
  is_u16:bool = compare.eq(id,c_16_)
  c_17_:u64 = const() {"value":3551605}
  word_u16:u64 = select(is_u16,c_17_,word_u8)
  length_u16:u64 = select(is_u16,c_7_,length_u8)
  c_18_:u64 = const() {"value":9}
  is_u32:bool = compare.eq(id,c_18_)
  c_19_:u64 = const() {"value":3289973}
  word_u32:u64 = select(is_u32,c_19_,word_u16)
  length_u32:u64 = select(is_u32,c_7_,length_u16)
  c_20_:u64 = const() {"value":10}
  is_u64:bool = compare.eq(id,c_20_)
  c_21_:u64 = const() {"value":3421813}
  word_u64:u64 = select(is_u64,c_21_,word_u32)
  length_u64:u64 = select(is_u64,c_7_,length_u32)
  c_22_:u64 = const() {"value":11}
  is_isize:bool = compare.eq(id,c_22_)
  c_23_:u64 = const() {"value":435845428073}
  word_isize:u64 = select(is_isize,c_23_,word_u64)
  length_isize:u64 = select(is_isize,c_10_,length_u64)
  c_24_:u64 = const() {"value":12}
  is_usize:bool = compare.eq(id,c_24_)
  c_25_:u64 = const() {"value":435845428085}
  word_usize:u64 = select(is_usize,c_25_,word_isize)
  length_usize:u64 = select(is_usize,c_10_,length_isize)
  c_26_:u64 = const() {"value":13}
  is_buffer:bool = compare.eq(id,c_26_)
  c_27_:u64 = const() {"value":125779835254114}
  word_buffer:u64 = select(is_buffer,c_27_,word_usize)
  length_buffer:u64 = select(is_buffer,c_12_,length_usize)
  c_28_:u64 = const() {"value":14}
  is_readbuf:bool = compare.eq(id,c_28_)
  c_29_:u64 = const() {"value":28839513075836274}
  word_readbuf:u64 = select(is_readbuf,c_29_,word_buffer)
  length_readbuf:u64 = select(is_readbuf,c_14_,length_buffer)
  c_30_:u64 = const() {"value":15}
  is_mutbuf:bool = compare.eq(id,c_30_)
  c_31_:u64 = const() {"value":112654349006189}
  word_mutbuf:u64 = select(is_mutbuf,c_31_,word_readbuf)
  length_mutbuf:u64 = select(is_mutbuf,c_12_,length_readbuf)
  c_32_:u64 = const() {"value":16}
  is_chain:bool = compare.eq(id,c_32_)
  c_33_:u64 = const() {"value":474214393955}
  word_chain:u64 = select(is_chain,c_33_,word_mutbuf)
  length_chain:u64 = select(is_chain,c_10_,length_mutbuf)
  _ = buffer.store.u64.le(t,i,c_4_)
  c_34_:usize = const() {"value":8}
  addr:usize = int.add.checked(i,c_34_)
  _ = buffer.store.u64.le(t,addr,length_chain)
  c_35_:usize = const() {"value":16}
  start:usize = int.add.checked(i,c_35_)
  _ = buffer.store.u64.le(t,start,word_chain)
  size:usize = int.cast(length_chain) {"mode":"wrap"}
  stop:usize = int.add.checked(start,size)
  valid:bool = compare.gt(length_chain,c_3_)
  c_36_:usize = const() {"value":0}
  next:usize = select(valid,stop,c_36_)
  ret(next)
end
fn qlayout(src:readbuf,t:mutbuf,i:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,id:u64)
  issued_type:u64 = call(src,id) {"function":"qc18"}
  c_1_:u64 = const() {"value":1}
  valid_type:bool = compare.eq(issued_type,c_1_)
  branch valid_type measure(src,t,i,id) reject()
block measure(src1:readbuf,t1:mutbuf,i1:usize,id1:u64)
  slot1:u64 = call(id1) {"function":"qc17"}
  c_1_1:u64 = const() {"value":152}
  addr_count1:u64 = int.add.checked(slot1,c_1_1)
  count1:u64 = call(src1,addr_count1) {"function":"qc39"}
  c_2_1:u64 = const() {"value":160}
  start1:u64 = int.add.checked(slot1,c_2_1)
  c_3_1:u64 = const() {"value":64}
  fits1:bool = compare.le(count1,c_3_1)
  branch fits1 write(src1,t1,i1,start1,count1) reject()
block write(src2:readbuf,t2:mutbuf,i2:usize,start2:u64,count2:u64)
  j2:usize = call(t2,i2,count2) {"function":"qarray"}
  jump loop(src2,t2,i2,j2,start2,count2)
block loop(src3:readbuf,t3:mutbuf,i3:usize,j3:usize,at3:u64,count3:u64)
  c_1_3:u64 = const() {"value":0}
  done3:bool = compare.eq(count3,c_1_3)
  branch done3 finish(t3,i3,j3) row(src3,t3,i3,j3,at3,count3)
block row(src4:readbuf,t4:mutbuf,i4:usize,j4:usize,at4:u64,count4:u64)
  id4:u64 = call(src4,at4) {"function":"qc39"}
  after4:usize = call(t4,j4,id4) {"function":"qprimitive"}
  c_1_4:u64 = const() {"value":8}
  next4:u64 = int.add.checked(at4,c_1_4)
  c_2_4:u64 = const() {"value":1}
  rest4:u64 = int.sub.checked(count4,c_2_4)
  ok4:bool = compare.gt(after4,j4)
  branch ok4 loop(src4,t4,i4,after4,next4,rest4) reject()
block finish(t5:mutbuf,i5:usize,j5:usize)
  end5:usize = call(t5,i5,j5) {"function":"qseal"}
  ret(end5)
block reject()
  invalid6:usize = const() {"value":0}
  ret(invalid6)
end
fn qnode_name(src:readbuf,t:mutbuf,i:usize,node:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,node:u64)
  c_1_:u64 = const() {"value":67108864}
  past:bool = compare.ge(node,c_1_)
  c_2_:u64 = const() {"value":100663256}
  fits:bool = compare.le(node,c_2_)
  valid:bool = bool.and(past,fits)
  branch valid measure(src,t,i,node) reject()
block measure(src1:readbuf,t1:mutbuf,i1:usize,node1:u64)
  c_1_1:u64 = const() {"value":0}
  addr_kind1:u64 = int.add.checked(node1,c_1_1)
  kind1:u64 = call(src1,addr_kind1) {"function":"qc39"}
  c_2_1:u64 = const() {"value":24}
  addr_offset1:u64 = int.add.checked(node1,c_2_1)
  offset1:u64 = call(src1,addr_offset1) {"function":"qc39"}
  c_3_1:u64 = const() {"value":32}
  addr_count1:u64 = int.add.checked(node1,c_3_1)
  count1:u64 = call(src1,addr_count1) {"function":"qc39"}
  c_4_1:u64 = const() {"value":4}
  text1:bool = compare.eq(kind1,c_4_1)
  c_5_1:u64 = const() {"value":33554304}
  fits1:bool = compare.le(offset1,c_5_1)
  c_6_1:u64 = const() {"value":128}
  size1:bool = compare.le(count1,c_6_1)
  some1:bool = compare.gt(count1,c_1_1)
  ok_tmp0_1:bool = bool.and(text1,fits1)
  ok_tmp1_1:bool = bool.and(ok_tmp0_1,size1)
  ok1:bool = bool.and(ok_tmp1_1,some1)
  branch ok1 write(src1,t1,i1,offset1,count1) reject()
block write(src2:readbuf,t2:mutbuf,i2:usize,offset2:u64,count2:u64)
  c_1_2:u64 = const() {"value":4}
  _ = buffer.store.u64.le(t2,i2,c_1_2)
  c_2_2:usize = const() {"value":8}
  length2:usize = int.add.checked(i2,c_2_2)
  _ = buffer.store.u64.le(t2,length2,count2)
  c_3_2:u64 = const() {"value":67108864}
  data2:u64 = int.add.checked(offset2,c_3_2)
  pos2:usize = int.cast(data2) {"mode":"wrap"}
  width2:usize = int.cast(count2) {"mode":"wrap"}
  c_4_2:usize = const() {"value":16}
  dst2:usize = int.add.checked(i2,c_4_2)
  _ = buffer.copy_range(t2,src2,dst2,pos2,width2)
  stop2:usize = int.add.checked(pos2,width2)
  safe2:bool = call(src2,pos2,stop2) {"function":"qplain"}
  next2:usize = int.add.checked(dst2,width2)
  c_5_2:usize = const() {"value":0}
  after2:usize = select(safe2,next2,c_5_2)
  ret(after2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn qvariant(src:readbuf,t:mutbuf,i:usize,slot:u64,index:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,slot:u64,index:u64)
  record:u64 = int.add.checked(slot,index)
  c_1_:u64 = const() {"value":0}
  addr_node:u64 = int.add.checked(record,c_1_)
  node:u64 = call(src,addr_node) {"function":"qc39"}
  c_2_:u64 = const() {"value":8}
  addr_first:u64 = int.add.checked(record,c_2_)
  first:u64 = call(src,addr_first) {"function":"qc39"}
  c_3_:u64 = const() {"value":16}
  addr_count:u64 = int.add.checked(record,c_3_)
  count:u64 = call(src,addr_count) {"function":"qc39"}
  c_4_:u64 = const() {"value":1}
  ok:bool = compare.eq(count,c_4_)
  c_5_:u64 = const() {"value":2}
  fits:bool = compare.lt(first,c_5_)
  valid:bool = bool.and(ok,fits)
  branch valid write(src,t,i,slot,node,first) reject()
block write(src1:readbuf,t1:mutbuf,i1:usize,slot1:u64,node1:u64,first1:u64)
  c_1_1:u64 = const() {"value":16}
  stride1:u64 = int.mul.checked(first1,c_1_1)
  row1:u64 = int.add.checked(slot1,stride1)
  c_2_1:u64 = const() {"value":4272}
  addr_type1:u64 = int.add.checked(row1,c_2_1)
  type1:u64 = call(src1,addr_type1) {"function":"qc39"}
  c_3_1:u64 = const() {"value":2}
  list1:usize = call(t1,i1,c_3_1) {"function":"qarray"}
  j1:usize = call(src1,t1,list1,node1) {"function":"qnode_name"}
  valid1:bool = compare.gt(j1,list1)
  branch valid1 fields(src1,t1,i1,j1,type1) reject()
block fields(src2:readbuf,t2:mutbuf,i2:usize,j2:usize,type2:u64)
  c_1_2:u64 = const() {"value":1}
  start2:usize = call(t2,j2,c_1_2) {"function":"qarray"}
  end2:usize = call(src2,t2,start2,type2) {"function":"qlayout"}
  valid2:bool = compare.gt(end2,start2)
  branch valid2 finish(t2,i2,j2,end2) reject()
block finish(t3:mutbuf,i3:usize,j3:usize,stop3:usize)
  fields3:usize = call(t3,j3,stop3) {"function":"qseal"}
  variant3:usize = call(t3,i3,fields3) {"function":"qseal"}
  ret(variant3)
block reject()
  invalid4:usize = const() {"value":0}
  ret(invalid4)
end
fn qvariants(src:readbuf,t:mutbuf,i:usize,slot:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,slot:u64)
  c_1_:u64 = const() {"value":2}
  start:usize = call(t,i,c_1_) {"function":"qarray"}
  c_2_:u64 = const() {"value":37040}
  j:usize = call(src,t,start,slot,c_2_) {"function":"qvariant"}
  ok:bool = compare.gt(j,start)
  branch ok second(src,t,i,slot,j) reject()
block second(src1:readbuf,t1:mutbuf,i1:usize,slot1:u64,j1:usize)
  c_1_1:u64 = const() {"value":37064}
  end1:usize = call(src1,t1,j1,slot1,c_1_1) {"function":"qvariant"}
  ok1:bool = compare.gt(end1,j1)
  branch ok1 finish(t1,i1,end1) reject()
block finish(t2:mutbuf,i2:usize,j2:usize)
  end2:usize = call(t2,i2,j2) {"function":"qseal"}
  ret(end2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn qtask_shape(src:readbuf,t:mutbuf,i:usize) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize)
  c_1_:usize = const() {"value":780040}
  task:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780064}
  step:u64 = buffer.load.u64.le(t,c_2_)
  issued_task:u64 = call(src,task) {"function":"qc18"}
  c_3_:u64 = const() {"value":1}
  valid_task:bool = compare.eq(issued_task,c_3_)
  issued_step:u64 = call(src,step) {"function":"qc18"}
  valid_step:bool = compare.eq(issued_step,c_3_)
  ok:bool = bool.and(valid_task,valid_step)
  branch ok lookup(src,t,i,task,step) reject()
block lookup(src1:readbuf,t1:mutbuf,i1:usize,task1:u64,step1:u64)
  outer1:u64 = call(task1) {"function":"qc17"}
  inner1:u64 = call(step1) {"function":"qc17"}
  c_1_1:u64 = const() {"value":0}
  addr_kind1:u64 = int.add.checked(outer1,c_1_1)
  kind1:u64 = call(src1,addr_kind1) {"function":"qc39"}
  c_2_1:u64 = const() {"value":3}
  is_task1:bool = compare.eq(kind1,c_2_1)
  addr_enum1:u64 = int.add.checked(inner1,c_1_1)
  enum1:u64 = call(src1,addr_enum1) {"function":"qc39"}
  c_3_1:u64 = const() {"value":2}
  is_enum1:bool = compare.eq(enum1,c_3_1)
  c_4_1:u64 = const() {"value":37032}
  addr_count1:u64 = int.add.checked(inner1,c_4_1)
  count1:u64 = call(src1,addr_count1) {"function":"qc39"}
  pair1:bool = compare.eq(count1,c_3_1)
  ok_tmp0_1:bool = bool.and(is_task1,is_enum1)
  ok1:bool = bool.and(ok_tmp0_1,pair1)
  c_5_1:u64 = const() {"value":37808}
  addr_state1:u64 = int.add.checked(outer1,c_5_1)
  state1:u64 = call(src1,addr_state1) {"function":"qc39"}
  c_6_1:u64 = const() {"value":37816}
  addr_result1:u64 = int.add.checked(outer1,c_6_1)
  result1:u64 = call(src1,addr_result1) {"function":"qc39"}
  c_7_1:u64 = const() {"value":37824}
  addr_poll1:u64 = int.add.checked(outer1,c_7_1)
  poll1:u64 = call(src1,addr_poll1) {"function":"qc39"}
  c_8_1:u64 = const() {"value":37832}
  addr_cancel1:u64 = int.add.checked(outer1,c_8_1)
  cancel1:u64 = call(src1,addr_cancel1) {"function":"qc39"}
  branch ok1 task(src1,t1,i1,task1,state1,result1,step1,inner1,poll1,cancel1) reject()
block task(src2:readbuf,t2:mutbuf,i2:usize,task2:u64,state2:u64,result2:u64,step2:u64,inner2:u64,poll2:u64,cancel2:u64)
  j2:usize = call(src2,t2,i2,task2) {"function":"qlayout"}
  valid2:bool = compare.gt(j2,i2)
  branch valid2 state(src2,t2,j2,state2,result2,step2,inner2,poll2,cancel2) reject()
block state(src3:readbuf,t3:mutbuf,i3:usize,state3:u64,result3:u64,step3:u64,inner3:u64,poll3:u64,cancel3:u64)
  j3:usize = call(src3,t3,i3,state3) {"function":"qlayout"}
  valid3:bool = compare.gt(j3,i3)
  branch valid3 result(src3,t3,j3,result3,step3,inner3,poll3,cancel3) reject()
block result(src4:readbuf,t4:mutbuf,i4:usize,result4:u64,step4:u64,inner4:u64,poll4:u64,cancel4:u64)
  j4:usize = call(src4,t4,i4,result4) {"function":"qlayout"}
  valid4:bool = compare.gt(j4,i4)
  branch valid4 step(src4,t4,j4,step4,inner4,poll4,cancel4) reject()
block step(src5:readbuf,t5:mutbuf,i5:usize,step5:u64,inner5:u64,poll5:u64,cancel5:u64)
  j5:usize = call(src5,t5,i5,step5) {"function":"qlayout"}
  valid5:bool = compare.gt(j5,i5)
  branch valid5 inner(src5,t5,j5,inner5,poll5,cancel5) reject()
block inner(src6:readbuf,t6:mutbuf,i6:usize,inner6:u64,poll6:u64,cancel6:u64)
  j6:usize = call(src6,t6,i6,inner6) {"function":"qvariants"}
  valid6:bool = compare.gt(j6,i6)
  branch valid6 poll(src6,t6,j6,poll6,cancel6) reject()
block poll(src7:readbuf,t7:mutbuf,i7:usize,poll7:u64,cancel7:u64)
  j7:usize = call(src7,t7,i7,poll7) {"function":"qnode_name"}
  valid7:bool = compare.gt(j7,i7)
  branch valid7 cancel(src7,t7,j7,cancel7) reject()
block cancel(src8:readbuf,t8:mutbuf,i8:usize,cancel8:u64)
  j8:usize = call(src8,t8,i8,cancel8) {"function":"qnode_name"}
  ret(j8)
block reject()
  invalid9:usize = const() {"value":0}
  ret(invalid9)
end
fn qoperation(r:mutbuf,t:mutbuf,size:u64) -> (bool) effects(read,write,trap) entry(start)
block start(r:mutbuf,t:mutbuf,size:u64)
  c_1_:usize = const() {"value":144}
  word:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:u64 = const() {"value":1099511627775}
  bytes_start:u64 = bit.and(word,c_2_)
  c_3_:u64 = const() {"value":500135195763}
  word_start:bool = compare.eq(bytes_start,c_3_)
  c_4_:u64 = const() {"value":5}
  length_start:bool = compare.eq(size,c_4_)
  is_start:bool = bool.and(word_start,length_start)
  c_5_:u64 = const() {"value":0}
  op_start:u64 = select(is_start,c_5_,c_4_)
  c_6_:u64 = const() {"value":4294967295}
  bytes_poll:u64 = bit.and(word,c_6_)
  c_7_:u64 = const() {"value":1819045744}
  word_poll:bool = compare.eq(bytes_poll,c_7_)
  c_8_:u64 = const() {"value":4}
  length_poll:bool = compare.eq(size,c_8_)
  is_poll:bool = bool.and(word_poll,length_poll)
  c_9_:u64 = const() {"value":1}
  op_poll:u64 = select(is_poll,c_9_,op_start)
  c_10_:u64 = const() {"value":281474976710655}
  bytes_cancel:u64 = bit.and(word,c_10_)
  c_11_:u64 = const() {"value":119182715674979}
  word_cancel:bool = compare.eq(bytes_cancel,c_11_)
  c_12_:u64 = const() {"value":6}
  length_cancel:bool = compare.eq(size,c_12_)
  is_cancel:bool = bool.and(word_cancel,length_cancel)
  c_13_:u64 = const() {"value":2}
  op_cancel:u64 = select(is_cancel,c_13_,op_poll)
  bytes_join:u64 = bit.and(word,c_6_)
  c_14_:u64 = const() {"value":1852403562}
  word_join:bool = compare.eq(bytes_join,c_14_)
  length_join:bool = compare.eq(size,c_8_)
  is_join:bool = bool.and(word_join,length_join)
  c_15_:u64 = const() {"value":3}
  op_join:u64 = select(is_join,c_15_,op_cancel)
  bytes_close:u64 = bit.and(word,c_2_)
  c_16_:u64 = const() {"value":435728378979}
  word_close:bool = compare.eq(bytes_close,c_16_)
  length_close:bool = compare.eq(size,c_4_)
  is_close:bool = bool.and(word_close,length_close)
  op_close:u64 = select(is_close,c_8_,op_join)
  c_17_:usize = const() {"value":780072}
  _ = buffer.store.u64.le(t,c_17_,op_close)
  known:bool = compare.lt(op_close,c_4_)
  ret(known)
end
fn qhelper_header(r:mutbuf,t:mutbuf,n:u32,a:u64,b:u64,q:u64) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,t:mutbuf,n:u32,a:u64,b:u64,q:u64)
  c_1_:usize = const() {"value":136}
  size:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:u64 = const() {"value":4}
  first:bool = compare.ge(size,c_2_)
  c_3_:u64 = const() {"value":6}
  last:bool = compare.le(size,c_3_)
  c_4_:usize = const() {"value":780008}
  helpers:u64 = buffer.load.u64.le(t,c_4_)
  c_5_:u64 = const() {"value":64}
  available:bool = compare.lt(helpers,c_5_)
  c_6_:u64 = const() {"value":8192}
  serial:bool = compare.lt(a,c_6_)
  valid_tmp0_:bool = bool.and(first,last)
  valid_tmp1_:bool = bool.and(valid_tmp0_,available)
  valid:bool = bool.and(valid_tmp1_,serial)
  branch valid check(r,t,n,a,b,q,size) reject()
block check(r1:mutbuf,t1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,size1:u64)
  c_1_1:u64 = const() {"value":128}
  payload1:u64 = int.add.checked(size1,c_1_1)
  c_2_1:u64 = const() {"value":6}
  c_3_1:u64 = const() {"value":7}
  shape1:bool = call(r1,n1,a1,b1,q1,c_2_1,c_3_1,payload1) {"function":"qenvelope_header"}
  c_4_1:usize = const() {"value":780040}
  task1:u64 = buffer.load.u64.le(t1,c_4_1)
  c_5_1:usize = const() {"value":780064}
  step1:u64 = buffer.load.u64.le(t1,c_5_1)
  operation1:bool = call(r1,t1,size1) {"function":"qoperation"}
  c_6_1:usize = const() {"value":96}
  field_01:u64 = buffer.load.u64.le(r1,c_6_1)
  c_7_1:u64 = const() {"value":2}
  value_01:bool = compare.eq(field_01,c_7_1)
  c_8_1:usize = const() {"value":104}
  field_11:u64 = buffer.load.u64.le(r1,c_8_1)
  value_11:bool = compare.eq(field_11,task1)
  c_9_1:usize = const() {"value":112}
  field_21:u64 = buffer.load.u64.le(r1,c_9_1)
  value_21:bool = compare.eq(field_21,c_7_1)
  c_10_1:usize = const() {"value":120}
  field_31:u64 = buffer.load.u64.le(r1,c_10_1)
  value_31:bool = compare.eq(field_31,step1)
  c_11_1:usize = const() {"value":128}
  field_41:u64 = buffer.load.u64.le(r1,c_11_1)
  c_12_1:u64 = const() {"value":1}
  value_41:bool = compare.eq(field_41,c_12_1)
  count1:usize = int.cast(size1) {"mode":"wrap"}
  c_13_1:usize = const() {"value":144}
  index_01:usize = int.add.checked(count1,c_13_1)
  token_01:u64 = buffer.load.u64.le(r1,index_01)
  match_01:bool = compare.eq(token_01,c_7_1)
  c_14_1:usize = const() {"value":152}
  index_11:usize = int.add.checked(count1,c_14_1)
  token_11:u64 = buffer.load.u64.le(r1,index_11)
  match_11:bool = compare.eq(token_11,a1)
  c_15_1:usize = const() {"value":160}
  index_21:usize = int.add.checked(count1,c_15_1)
  token_21:u64 = buffer.load.u64.le(r1,index_21)
  c_16_1:u64 = const() {"value":0}
  match_21:bool = compare.eq(token_21,c_16_1)
  c_17_1:usize = const() {"value":168}
  index_31:usize = int.add.checked(count1,c_17_1)
  token_31:u64 = buffer.load.u64.le(r1,index_31)
  c_18_1:usize = const() {"value":176}
  index_41:usize = int.add.checked(count1,c_18_1)
  token_41:u64 = buffer.load.u64.le(r1,index_41)
  match_41:bool = compare.eq(token_41,c_16_1)
  c_19_1:usize = const() {"value":184}
  index_51:usize = int.add.checked(count1,c_19_1)
  token_51:u64 = buffer.load.u64.le(r1,index_51)
  c_20_1:usize = const() {"value":780080}
  _ = buffer.store.u64.le(t1,c_20_1,token_31)
  c_21_1:usize = const() {"value":780088}
  _ = buffer.store.u64.le(t1,c_21_1,token_51)
  valid_tmp0_1:bool = bool.and(shape1,operation1)
  valid_tmp1_1:bool = bool.and(valid_tmp0_1,value_01)
  valid_tmp2_1:bool = bool.and(valid_tmp1_1,value_11)
  valid_tmp3_1:bool = bool.and(valid_tmp2_1,value_21)
  valid_tmp4_1:bool = bool.and(valid_tmp3_1,value_31)
  valid_tmp5_1:bool = bool.and(valid_tmp4_1,value_41)
  valid_tmp6_1:bool = bool.and(valid_tmp5_1,match_01)
  valid_tmp7_1:bool = bool.and(valid_tmp6_1,match_11)
  valid_tmp8_1:bool = bool.and(valid_tmp7_1,match_21)
  valid1:bool = bool.and(valid_tmp8_1,match_41)
  c_22_1:usize = const() {"value":0}
  ok1:usize = select(valid1,count1,c_22_1)
  ret(ok1)
block reject()
  invalid2:usize = const() {"value":0}
  ret(invalid2)
end
fn qeffects(p:readbuf,t:mutbuf,i:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,t:mutbuf,i:usize,id:u64)
  at:usize = int.cast(id) {"mode":"wrap"}
  c_1_:u64 = const() {"value":5}
  length:u64 = call(p,at,c_1_) {"function":"qlookup"}
  c_2_:u64 = const() {"value":4096}
  small:bool = compare.le(length,c_2_)
  c_3_:u64 = const() {"value":8}
  list:bool = compare.ge(length,c_3_)
  ok:bool = bool.and(small,list)
  branch ok measure(p,t,i,at,length) reject()
block measure(p1:readbuf,t1:mutbuf,i1:usize,at1:usize,length1:u64)
  size1:usize = int.cast(length1) {"mode":"wrap"}
  c_1_1:usize = const() {"value":16}
  total1:usize = int.add.checked(size1,c_1_1)
  capacity1:usize = buffer.len(p1)
  stop1:usize = int.add.checked(at1,total1)
  ok1:bool = compare.le(stop1,capacity1)
  branch ok1 write(p1,t1,i1,at1,total1) reject()
block write(p2:readbuf,t2:mutbuf,i2:usize,at2:usize,size2:usize)
  _ = buffer.copy_range(t2,p2,i2,at2,size2)
  end2:usize = int.add.checked(i2,size2)
  ret(end2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn qhelper_wire(p:readbuf,t:mutbuf,s:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,t:mutbuf,s:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64)
  size:usize = call(r,t,n,a,b,q) {"function":"qhelper_header"}
  c_1_:usize = const() {"value":0}
  ok:bool = compare.gt(size,c_1_)
  branch ok write(p,t,s,r,size,a) reject()
block write(p1:readbuf,t1:mutbuf,s1:mutbuf,r1:mutbuf,size1:usize,a1:u64)
  zero1:usize = const() {"value":0}
  c_1_1:u64 = const() {"value":11}
  body1:usize = call(t1,zero1,c_1_1) {"function":"qarray"}
  c_2_1:u64 = const() {"value":2}
  _ = buffer.store.u64.le(t1,body1,c_2_1)
  c_3_1:usize = const() {"value":16}
  begin1:usize = int.add.checked(body1,c_3_1)
  after1:usize = call(t1,begin1,a1) {"function":"qdecimal"}
  c_4_1:usize = const() {"value":8}
  length1:usize = int.add.checked(body1,c_4_1)
  bytes1:usize = int.sub.checked(after1,begin1)
  digits1:u64 = int.cast(bytes1) {"mode":"wrap"}
  _ = buffer.store.u64.le(t1,length1,digits1)
  c_5_1:u64 = const() {"value":4}
  _ = buffer.store.u64.le(t1,after1,c_5_1)
  name1:usize = int.add.checked(after1,c_4_1)
  width1:u64 = int.cast(size1) {"mode":"wrap"}
  _ = buffer.store.u64.le(t1,name1,width1)
  pos1:usize = int.add.checked(after1,c_3_1)
  raw_r1:readbuf = borrow.read(r1)
  c_6_1:usize = const() {"value":144}
  _ = buffer.copy_range(t1,raw_r1,pos1,c_6_1,size1)
  _ = loan.end(raw_r1)
  start1:usize = int.add.checked(pos1,size1)
  src1:readbuf = borrow.read(s1)
  i1:usize = call(src1,t1,start1) {"function":"qtask_shape"}
  _ = loan.end(src1)
  ok1:bool = compare.gt(i1,start1)
  branch ok1 poll(p1,t1,i1) reject()
block poll(p2:readbuf,t2:mutbuf,i2:usize)
  c_1_2:usize = const() {"value":780080}
  id2:u64 = buffer.load.u64.le(t2,c_1_2)
  j2:usize = call(p2,t2,i2,id2) {"function":"qeffects"}
  valid2:bool = compare.gt(j2,i2)
  branch valid2 cancel(p2,t2,j2) reject()
block cancel(p3:readbuf,t3:mutbuf,i3:usize)
  c_1_3:usize = const() {"value":780088}
  id3:u64 = buffer.load.u64.le(t3,c_1_3)
  j3:usize = call(p3,t3,i3,id3) {"function":"qeffects"}
  valid3:bool = compare.gt(j3,i3)
  c_2_3:usize = const() {"value":131072}
  bounded3:bool = compare.le(j3,c_2_3)
  ok3:bool = bool.and(valid3,bounded3)
  branch ok3 finish(t3,j3) reject()
block finish(t4:mutbuf,i4:usize)
  zero4:usize = const() {"value":0}
  result4:usize = call(t4,zero4,i4) {"function":"qseal"}
  ret(result4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
fn qhelper(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,n:u32) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,n:u32)
  size:usize = call(p,t,s,r,n,a,b,q) {"function":"qhelper_wire"}
  c_1_:usize = const() {"value":780000}
  count:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780008}
  helpers:u64 = buffer.load.u64.le(t,c_2_)
  c_3_:u64 = const() {"value":1}
  current:u64 = int.add.checked(count,c_3_)
  view_nbytes:readbuf = borrow.read(f)
  nbytes:u32 = call(view_nbytes,r,w) {"function":"qb0"}
  _ = loan.end(view_nbytes)
  c_4_:u64 = const() {"value":3544423428800989512}
  c_5_:u64 = const() {"value":3}
  c_6_:u64 = const() {"value":0}
  c_7_:u64 = const() {"value":20}
  lease:bool = call(r,nbytes,c_4_,c_5_,c_6_,c_7_,current,c_6_,count,helpers) {"function":"qmatches"}
  width_j:usize = const() {"value":64}
  j:usize = call(o,i,r,width_j) {"function":"qappend"}
  after:usize = call(o,j,t,size) {"function":"qappend"}
  c_8_:usize = const() {"value":0}
  formed:bool = compare.gt(size,c_8_)
  room:bool = compare.gt(after,i)
  ok_tmp0_:bool = bool.and(lease,formed)
  ok:bool = bool.and(ok_tmp0_,room)
  branch ok allocate(o,t,f,r,w,after,a,b,q,h,size) reject()
block allocate(o1:mutbuf,t1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,b1:u64,q1:u64,h1:u64,size1:usize)
  out_size1:usize = const() {"value":4194304}
  output1:buffer,first1:bool = buffer.try_new(out_size1)
  allocation1:usize = const() {"value":2097152}
  work1:buffer,second1:bool = buffer.try_new(allocation1)
  ok1:bool = bool.and(first1,second1)
  branch ok1 generate(o1,t1,f1,r1,w1,i1,a1,b1,q1,h1,size1,output1,work1) drop(output1,work1)
block drop(output2:buffer,work2:buffer)
  _ = owner.drop(output2)
  _ = owner.drop(work2)
  jump reject()
block generate(o3:mutbuf,t3:mutbuf,f3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,a3:u64,b3:u64,q3:u64,h3:u64,size3:usize,output3:buffer,work3:buffer)
  reply3:mutbuf = borrow.mut(output3)
  local3:mutbuf = borrow.mut(work3)
  j3:usize = call(o3,t3,r3,w3,i3,a3,size3,reply3,local3) {"function":"qgenerate"}
  _ = loan.end(local3)
  _ = loan.end(reply3)
  _ = owner.drop(work3)
  _ = owner.drop(output3)
  valid3:bool = compare.gt(j3,i3)
  branch valid3 ack(o3,t3,f3,r3,j3,a3,b3,q3,h3) reject()
block ack(o4:mutbuf,t4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,a4:u64,b4:u64,q4:u64,h4:u64)
  c_1_4:usize = const() {"value":780096}
  serial4:u64 = buffer.load.u64.le(t4,c_1_4)
  c_2_4:u64 = const() {"value":1}
  name4:u64 = int.add.checked(a4,c_2_4)
  j4:usize = call(o4,t4,f4,r4,i4,serial4,b4,q4,h4,name4) {"function":"qhelper_ack"}
  ret(j4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
fn qsubmit(t:mutbuf,n:usize,r:mutbuf,f:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(t:mutbuf,n:usize,r:mutbuf,f:mutbuf)
  owned:buffer,ok:bool = buffer.try_new(n)
  branch ok run(t,n,r,f,owned) reject(owned)
block run(stage:mutbuf,count:usize,out:mutbuf,work:mutbuf,owner:buffer)
  data:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,data,count)
  _ = loan.end(copy)
  _ = loan.end(data)
  input:readbuf = borrow.read(owner)
  result:u32 = call(input,out,work) {"function":"qz0"}
  _ = loan.end(input)
  _ = owner.drop(owner)
  ret(result)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
fn qgenerate(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,size:usize,reply:mutbuf,local:mutbuf) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,size:usize,reply:mutbuf,local:mutbuf)
  n:u32 = call(t,size,reply,local) {"function":"qsubmit"}
  width:usize = int.cast(n) {"mode":"wrap"}
  c_1_:usize = const() {"value":100}
  full:bool = compare.ge(width,c_1_)
  c_2_:usize = const() {"value":131072}
  bounded:bool = compare.le(width,c_2_)
  ok:bool = bool.and(full,bounded)
  branch ok header(o,t,r,w,i,a,width,reply,local) reject()
block header(o1:mutbuf,t1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,width1:usize,reply1:mutbuf,local1:mutbuf)
  c_1_1:usize = const() {"value":16}
  serial1:u64 = buffer.load.u64.le(reply1,c_1_1)
  c_2_1:u64 = const() {"value":1}
  name1:u64 = int.add.checked(a1,c_2_1)
  c_3_1:usize = const() {"value":64}
  payload1:usize = int.sub.checked(width1,c_3_1)
  bytes1:u64 = int.cast(payload1) {"mode":"wrap"}
  size_valid1:u32 = const() {"value":64}
  c_4_1:u64 = const() {"value":3544421178322012488}
  c_5_1:u64 = const() {"value":0}
  valid1:bool = call(reply1,size_valid1,c_4_1,c_5_1,serial1,name1,bytes1,c_5_1,c_5_1,c_5_1) {"function":"qmatches"}
  c_6_1:usize = const() {"value":780096}
  _ = buffer.store.u64.le(t1,c_6_1,serial1)
  named1:bool = call(t1,reply1,name1,width1) {"function":"qname_bound"}
  fresh1:bool = compare.ge(serial1,name1)
  c_7_1:u64 = const() {"value":8192}
  max1:bool = compare.le(serial1,c_7_1)
  ok_tmp0_1:bool = bool.and(valid1,named1)
  ok_tmp1_1:bool = bool.and(ok_tmp0_1,fresh1)
  ok1:bool = bool.and(ok_tmp1_1,max1)
  branch ok1 lease(o1,t1,r1,w1,i1,width1,reply1,local1) reject()
block lease(o2:mutbuf,t2:mutbuf,r2:mutbuf,w2:mutbuf,i2:usize,width2:usize,reply2:mutbuf,local2:mutbuf)
  j2:usize = call(o2,i2,reply2,width2) {"function":"qappend"}
  c_1_2:usize = const() {"value":780000}
  count2:u64 = buffer.load.u64.le(t2,c_1_2)
  c_2_2:usize = const() {"value":780008}
  helpers2:u64 = buffer.load.u64.le(t2,c_2_2)
  c_3_2:u64 = const() {"value":1}
  current2:u64 = int.add.checked(count2,c_3_2)
  view_n2:readbuf = borrow.read(local2)
  n2:u32 = call(view_n2,r2,w2) {"function":"qb0"}
  _ = loan.end(view_n2)
  c_4_2:u64 = const() {"value":3544423428800989512}
  c_5_2:u64 = const() {"value":7}
  c_6_2:u64 = const() {"value":0}
  c_7_2:u64 = const() {"value":22}
  valid2:bool = call(r2,n2,c_4_2,c_5_2,c_6_2,c_7_2,current2,c_6_2,count2,helpers2) {"function":"qmatches"}
  width_after2:usize = const() {"value":64}
  after2:usize = call(o2,j2,r2,width_after2) {"function":"qappend"}
  room2:bool = compare.gt(after2,i2)
  ok2:bool = bool.and(valid2,room2)
  branch ok2 transfer(o2,t2,r2,w2,after2,width2,reply2,current2,count2,helpers2) reject()
block transfer(o3:mutbuf,t3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,width3:usize,reply3:mutbuf,current3:u64,count3:u64,helpers3:u64)
  length3:u64 = int.cast(width3) {"mode":"wrap"}
  c_1_3:usize = const() {"value":0}
  c_2_3:u64 = const() {"value":3544412433684711752}
  _ = buffer.store.u64.le(t3,c_1_3,c_2_3)
  c_3_3:usize = const() {"value":8}
  _ = buffer.store.u64.le(t3,c_3_3,current3)
  c_4_3:usize = const() {"value":16}
  _ = buffer.store.u64.le(t3,c_4_3,length3)
  c_5_3:usize = const() {"value":24}
  c_6_3:u64 = const() {"value":4194304}
  _ = buffer.store.u64.le(t3,c_5_3,c_6_3)
  raw_reply3:readbuf = borrow.read(reply3)
  c_7_3:usize = const() {"value":32}
  c_8_3:usize = const() {"value":64}
  _ = buffer.copy_range(t3,raw_reply3,c_7_3,c_1_3,c_8_3)
  _ = loan.end(raw_reply3)
  width_j3:usize = const() {"value":96}
  j3:usize = call(o3,i3,t3,width_j3) {"function":"qappend"}
  size3:usize = const() {"value":96}
  c_9_3:bool = const() {"value":false}
  n3:u32 = call(t3,size3,r3,w3,c_9_3) {"function":"qsend"}
  c_10_3:u64 = const() {"value":9223372036854776832}
  handle3:u64 = int.add.checked(helpers3,c_10_3)
  c_11_3:u64 = const() {"value":1}
  next3:u64 = int.add.checked(helpers3,c_11_3)
  c_12_3:u64 = const() {"value":3544423428800989512}
  c_13_3:u64 = const() {"value":5}
  c_14_3:u64 = const() {"value":0}
  c_15_3:u64 = const() {"value":21}
  ok3:bool = call(r3,n3,c_12_3,c_13_3,c_14_3,c_15_3,current3,handle3,count3,next3) {"function":"qmatches"}
  width_after3:usize = const() {"value":64}
  after3:usize = call(o3,j3,r3,width_after3) {"function":"qappend"}
  branch ok3 bind(o3,t3,r3,w3,after3,current3,handle3,count3,next3) reject()
block bind(o4:mutbuf,t4:mutbuf,r4:mutbuf,w4:mutbuf,i4:usize,current4:u64,handle4:u64,count4:u64,next4:u64)
  c_1_4:u64 = const() {"value":2}
  c_2_4:u64 = const() {"value":10}
  j4:usize = call(o4,t4,r4,w4,i4,current4,c_1_4,handle4,c_2_4,count4,next4) {"function":"qbind"}
  ret(j4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
fn qname_bound(t:mutbuf,r:mutbuf,name:u64,width:usize) -> (bool) effects(read,write,trap) entry(start)
block start(t:mutbuf,r:mutbuf,name:u64,width:usize)
  c_1_:usize = const() {"value":64}
  head_0:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:u64 = const() {"value":8243118303831663227}
  token_0:bool = compare.eq(head_0,c_2_)
  c_3_:usize = const() {"value":72}
  head_8:u64 = buffer.load.u64.le(r,c_3_)
  c_4_:u64 = const() {"value":7308604895944981026}
  token_8:bool = compare.eq(head_8,c_4_)
  c_5_:usize = const() {"value":80}
  head_16:u64 = buffer.load.u64.le(r,c_5_)
  c_6_:u64 = const() {"value":8389758821054167586}
  token_16:bool = compare.eq(head_16,c_6_)
  c_7_:usize = const() {"value":88}
  head_24:u64 = buffer.load.u64.le(r,c_7_)
  c_8_:u64 = const() {"value":281474976710655}
  tail:u64 = bit.and(head_24,c_8_)
  c_9_:u64 = const() {"value":104919095734885}
  token_24:bool = compare.eq(tail,c_9_)
  first:usize = const() {"value":0}
  end:usize = call(t,first,name) {"function":"qdecimal"}
  c_10_:usize = const() {"value":94}
  limit:usize = int.add.checked(end,c_10_)
  quote:u8 = buffer.load(r,limit)
  c_11_:usize = const() {"value":1}
  last:usize = int.sub.checked(width,c_11_)
  close:u8 = buffer.load(r,last)
  c_12_:u8 = const() {"value":34}
  name_end:bool = compare.eq(quote,c_12_)
  c_13_:u8 = const() {"value":125}
  object_end:bool = compare.eq(close,c_13_)
  valid_tmp0_:bool = bool.and(token_0,token_8)
  valid_tmp1_:bool = bool.and(valid_tmp0_,token_16)
  valid_tmp2_:bool = bool.and(valid_tmp1_,token_24)
  valid_tmp3_:bool = bool.and(valid_tmp2_,name_end)
  valid:bool = bool.and(valid_tmp3_,object_end)
  branch valid loop(t,r,first,end) reject()
block loop(t1:mutbuf,r1:mutbuf,i1:usize,end1:usize)
  done1:bool = compare.eq(i1,end1)
  branch done1 valid() value(t1,r1,i1,end1)
block value(t2:mutbuf,r2:mutbuf,i2:usize,end2:usize)
  digit2:u8 = buffer.load(t2,i2)
  c_1_2:usize = const() {"value":94}
  at2:usize = int.add.checked(i2,c_1_2)
  actual2:u8 = buffer.load(r2,at2)
  c_2_2:usize = const() {"value":1}
  next2:usize = int.add.checked(i2,c_2_2)
  same2:bool = compare.eq(digit2,actual2)
  branch same2 loop(t2,r2,next2,end2) reject()
block valid()
  c_1_3:bool = const() {"value":true}
  ret(c_1_3)
block reject()
  invalid4:bool = const() {"value":false}
  ret(invalid4)
end
fn qhelper_ack(o:mutbuf,t:mutbuf,f:mutbuf,r:mutbuf,i:usize,serial:u64,b:u64,q:u64,h:u64,name:u64) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,f:mutbuf,r:mutbuf,i:usize,serial:u64,b:u64,q:u64,h:u64,name:u64)
  c_1_:usize = const() {"value":780008}
  count:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780040}
  task:u64 = buffer.load.u64.le(t,c_2_)
  c_3_:usize = const() {"value":780072}
  op:u64 = buffer.load.u64.le(t,c_3_)
  c_4_:u64 = const() {"value":32}
  delta:u64 = int.mul.checked(count,c_4_)
  c_5_:u64 = const() {"value":781000}
  offset:u64 = int.add.checked(delta,c_5_)
  slot:usize = int.cast(offset) {"mode":"wrap"}
  c_6_:usize = const() {"value":0}
  field_task:usize = int.add.checked(slot,c_6_)
  _ = buffer.store.u64.le(t,field_task,task)
  c_7_:usize = const() {"value":8}
  field_op:usize = int.add.checked(slot,c_7_)
  _ = buffer.store.u64.le(t,field_op,op)
  c_8_:usize = const() {"value":16}
  field_name:usize = int.add.checked(slot,c_8_)
  _ = buffer.store.u64.le(t,field_name,name)
  c_9_:usize = const() {"value":24}
  field_q:usize = int.add.checked(slot,c_9_)
  _ = buffer.store.u64.le(t,field_q,q)
  c_10_:u64 = const() {"value":1}
  next:u64 = int.add.checked(count,c_10_)
  _ = buffer.store.u64.le(t,c_1_,next)
  c_11_:u64 = const() {"value":3544423394290256200}
  _ = buffer.store.u64.le(t,c_6_,c_11_)
  _ = buffer.store.u64.le(t,c_7_,q)
  c_12_:u64 = const() {"value":6}
  _ = buffer.store.u64.le(t,c_8_,c_12_)
  c_13_:u64 = const() {"value":0}
  _ = buffer.store.u64.le(t,c_9_,c_13_)
  c_14_:usize = const() {"value":32}
  _ = buffer.store.u64.le(t,c_14_,c_13_)
  c_15_:usize = const() {"value":40}
  _ = buffer.store.u64.le(t,c_15_,serial)
  c_16_:usize = const() {"value":48}
  _ = buffer.store.u64.le(t,c_16_,c_13_)
  c_17_:usize = const() {"value":56}
  _ = buffer.store.u64.le(t,c_17_,c_13_)
  c_18_:usize = const() {"value":64}
  c_19_:u64 = const() {"value":7958535042260087400}
  _ = buffer.store.u64.le(t,c_18_,c_19_)
  c_20_:usize = const() {"value":72}
  c_21_:u64 = const() {"value":6253665}
  _ = buffer.store.u64.le(t,c_20_,c_21_)
  start:usize = const() {"value":75}
  length:usize = call(t,start,name) {"function":"qdecimal"}
  bytes:usize = int.sub.checked(length,c_18_)
  size:u64 = int.cast(bytes) {"mode":"wrap"}
  _ = buffer.store.u64.le(t,c_16_,size)
  j:usize = call(o,t,r,f,i,serial,b,q,h,length) {"function":"qacknowledge"}
  ret(j)
end
