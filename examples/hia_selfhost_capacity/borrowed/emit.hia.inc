fn borrow_arguments(o:mutbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(o:mutbuf,w:mutbuf)
  field:u64 = const() {"value":1200}
  mode:u64 = call(w,field) {"function":"f37"}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  seed:bool = compare.eq(mode,three)
  index:bool = compare.eq(mode,four)
  parameters:bool = bool.or(seed,index)
  branch parameters packed(o,w,seed) remaining(o,w,mode)
block packed(dst:mutbuf,state:mutbuf,low:bool)
  check_parameters:u64 = const() {"value":796858352162931529}
  check_parameters_length:u64 = const() {"value":8}
  check_parameters_written:u64 = call(dst,state,check_parameters,check_parameters_length) {"function":"f45"}
  read_parameters:u64 = const() {"value":35657}
  read_parameters_length:u64 = const() {"value":3}
  read_parameters_written:u64 = call(dst,state,read_parameters,read_parameters_length) {"function":"f45"}
  branch low seeded(dst,state) indexed(dst,state)
block seeded(sink:mutbuf,scratch:mutbuf)
  seed_low_word:u64 = const() {"value":49289}
  seed_low_word_length:u64 = const() {"value":2}
  seed_low_word_written:u64 = call(sink,scratch,seed_low_word,seed_low_word_length) {"function":"f45"}
  store_seed:u64 = const() {"value":3762653512}
  store_seed_length:u64 = const() {"value":4}
  store_seed_written:u64 = call(sink,scratch,store_seed,store_seed_length) {"function":"f45"}
  jump done()
block indexed(target:mutbuf,aux:mutbuf)
  store_position:u64 = const() {"value":3494218056}
  store_position_length:u64 = const() {"value":4}
  store_position_written:u64 = call(target,aux,store_position,store_position_length) {"function":"f45"}
  jump done()
block remaining(buffer:mutbuf,data:mutbuf,kind:u64)
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  edit:bool = compare.eq(kind,five)
  word:bool = compare.eq(kind,six)
  branch edit update(buffer,data) other(buffer,data,word)
block update(output:mutbuf,budget:mutbuf)
  check_packet:u64 = const() {"value":796858352196813640}
  check_packet_length:u64 = const() {"value":8}
  check_packet_written:u64 = call(output,budget,check_packet,check_packet_length) {"function":"f45"}
  read_flag:u64 = const() {"value":155694607}
  read_flag_length:u64 = const() {"value":4}
  read_flag_written:u64 = call(output,budget,read_flag,read_flag_length) {"function":"f45"}
  validate_flag:u64 = const() {"value":125174076}
  validate_flag_length:u64 = const() {"value":4}
  validate_flag_written:u64 = call(output,budget,validate_flag,validate_flag_length) {"function":"f45"}
  invalid_packet:u64 = const() {"value":55109721807388600}
  invalid_packet_length:u64 = const() {"value":7}
  invalid_packet_written:u64 = call(output,budget,invalid_packet,invalid_packet_length) {"function":"f45"}
  store_flag:u64 = const() {"value":4031088968}
  store_flag_length:u64 = const() {"value":4}
  store_flag_written:u64 = call(output,budget,store_flag,store_flag_length) {"function":"f45"}
  read_delta:u64 = const() {"value":138917391}
  read_delta_length:u64 = const() {"value":4}
  read_delta_written:u64 = call(output,budget,read_delta,read_delta_length) {"function":"f45"}
  store_delta:u64 = const() {"value":3762653512}
  store_delta_length:u64 = const() {"value":4}
  store_delta_written:u64 = call(output,budget,store_delta,store_delta_length) {"function":"f45"}
  read_offset:u64 = const() {"value":494408}
  read_offset_length:u64 = const() {"value":3}
  read_offset_written:u64 = call(output,budget,read_offset,read_offset_length) {"function":"f45"}
  store_offset:u64 = const() {"value":3494218056}
  store_offset_length:u64 = const() {"value":4}
  store_offset_written:u64 = call(output,budget,store_offset,store_offset_length) {"function":"f45"}
  jump mutable(output,budget)
block other(image:mutbuf,work:mutbuf,mutable_first:bool)
  branch mutable_first mutable(image,work) done()
block mutable(code:mutbuf,record:mutbuf)
  input_pointer:u64 = const() {"value":3226831176}
  input_pointer_length:u64 = const() {"value":4}
  input_pointer_written:u64 = call(code,record,input_pointer,input_pointer_length) {"function":"f45"}
  input_size:u64 = const() {"value":3360524616}
  input_size_length:u64 = const() {"value":4}
  input_size_written:u64 = call(code,record,input_size,input_size_length) {"function":"f45"}
  jump done()
block done()
  ok:u64 = const() {"value":0}
  ret(ok)
end
fn borrow_result(o:mutbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(o:mutbuf,w:mutbuf)
  field:u64 = const() {"value":1200}
  kind:u64 = call(w,field) {"function":"f37"}
  six:u64 = const() {"value":6}
  word:bool = compare.eq(kind,six)
  branch word emit(o,w) done()
block emit(dst:mutbuf,state:mutbuf)
  load_pointer:u64 = const() {"value":3763702600}
  load_pointer_length:u64 = const() {"value":4}
  load_pointer_written:u64 = call(dst,state,load_pointer,load_pointer_length) {"function":"f45"}
  load_length:u64 = const() {"value":3897396040}
  load_length_length:u64 = const() {"value":4}
  load_length_written:u64 = call(dst,state,load_length,load_length_length) {"function":"f45"}
  clear_index:u64 = const() {"value":63025}
  clear_index_length:u64 = const() {"value":2}
  clear_index_written:u64 = call(dst,state,clear_index,clear_index_length) {"function":"f45"}
  check_byte:u64 = const() {"value":3112727934286152}
  check_byte_length:u64 = const() {"value":7}
  check_byte_written:u64 = call(dst,state,check_byte,check_byte_length) {"function":"f45"}
  write_byte:u64 = const() {"value":3277960}
  write_byte_length:u64 = const() {"value":3}
  write_byte_written:u64 = call(dst,state,write_byte,write_byte_length) {"function":"f45"}
  consume_byte:u64 = const() {"value":149471560}
  consume_byte_length:u64 = const() {"value":4}
  consume_byte_written:u64 = call(dst,state,consume_byte,consume_byte_length) {"function":"f45"}
  advance:u64 = const() {"value":13041480}
  advance_length:u64 = const() {"value":3}
  advance_written:u64 = call(dst,state,advance,advance_length) {"function":"f45"}
  next_byte:u64 = const() {"value":256675986441032}
  next_byte_length:u64 = const() {"value":6}
  next_byte_written:u64 = call(dst,state,next_byte,next_byte_length) {"function":"f45"}
  written:u64 = const() {"value":2232}
  written_length:u64 = const() {"value":5}
  written_written:u64 = call(dst,state,written,written_length) {"function":"f45"}
  jump done()
block done()
  ok:u64 = const() {"value":0}
  ret(ok)
end
