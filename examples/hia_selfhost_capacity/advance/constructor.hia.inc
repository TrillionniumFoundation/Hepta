23656 160955 0
165098 237300 0
238672 270830 0
271587 317510 0
318096 318794 0
320571 321227 0
322195 323414 0
325760 569876 0
580099 645629 0
650227 650315 97
  branch end5 done(p5,d5,o5,size5,t5,s5,e5) prepare(p5,o5,t5,w5,e5,v5,d5,s5,at5,id5,k5,h5,size5)
650673 650737 102
block done(packet:readbuf,tokens:mutbuf,dst:mutbuf,bytes:usize,tmp:mutbuf,types:mutbuf,empty:readbuf)
650845 650986 198
  branch fits write(packet,tokens,dst,bytes,plen,tmp,types,empty) reject()
block write(source:readbuf,message:mutbuf,target:mutbuf,count:usize,offset:usize,work:mutbuf,session:mutbuf,blank:readbuf)
651221 651269 89
  size:u32 = call(source,target,total,work,session,message,blank) {"function":"forward"}
