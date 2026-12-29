fn frontend(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf)
  status:u32 = call(s,out,work) {"function":"f0"}
  ret(status)
end
