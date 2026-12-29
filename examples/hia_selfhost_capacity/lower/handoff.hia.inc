105662 105820 185
  branch normal2 command(p2,o2,t2,s2,d2,f2,r2,w2,e2,after2) reject()
block command(p3:readbuf,o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,w3:mutbuf,e3:readbuf,i3:usize)
106020 106192 199
  branch valid3 select(p3,o3,t3,s3,d3,f3,r3,w3,e3,after3,extent3) reject()
block select(p4:readbuf,o4:mutbuf,t4:mutbuf,s4:mutbuf,d4:mutbuf,f4:mutbuf,r4:mutbuf,w4:mutbuf,e4:readbuf,i4:usize,n4:usize)
106497 106654 184
  branch valid4 advance(p4,o4,t4,s4,d4,f4,r4,w4,e4,after4) reject()
block advance(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,f5:mutbuf,r5:mutbuf,w5:mutbuf,e5:readbuf,i5:usize)
106722 106736 105
  next_size:u32 = call(p5,o5,t5,s5,d5,f5,r5,w5,e5,status) {"function":"continue_first"}
  ret(next_size)
113791 114420 0
