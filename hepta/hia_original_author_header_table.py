"""Mechanical name/signature projection from the exact closed native lexer/header bytes.
No source parse, syntax traversal or runtime execution; native B1 row order owns ordinal.
"""
import hashlib,struct
S='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
L='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'
H='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b'
sha=lambda x:hashlib.sha256(x).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def project(source,lex,header):
 require(type(source) is type(lex) is type(header) is bytes,'exact immutable native header tuple required')
 require((sha(source),sha(lex),sha(header))==(S,L,H),'closed original native header tuple differs')
 magic,n,size,tn,row,*z=struct.unpack_from('<8Q',header)
 require(magic==int.from_bytes(b'HIAMOD01','little') and (n,size,tn,row)==(126,len(source),32495,384) and not any(z) and len(header)==64+384*n and len(lex)==64+32*tn,'closed native header/lexer extent')
 def spelling(index):
  require(0<=index<tn,'native token index')
  k,b,c,v=struct.unpack_from('<4Q',lex,64+32*index);start=b&0xffffffff;end=b>>32
  require(k&255==1 and start<end<=size and v==0,'native name token')
  word=source[start:end].decode('ascii');require(word.isidentifier(),'native name spelling');return word
 rows=[];names={};sigs={};prior=-1
 for ordinal in range(n):
  m=struct.unpack_from('<48Q',header,64+ordinal*384);a,name,ret,colon,indent,dedent,first,last,count,start,end,*tail=m[:16]
  require(0<=a<name<ret<colon<indent<=first<=last<dedent<tn and a>prior and 0<=start<end<=size and 0<=count<=16 and not any(m[13:16]) and not any(m[16+count*2:]),'native ordered header row')
  prior=dedent;fn=spelling(name);returns=spelling(ret);params=[]
  for j in range(count):
   i,t=m[16+2*j:18+2*j];require(name<i<t<ret,'native parameter token order');params.append((spelling(i),spelling(t)))
  require(fn not in names and len({x[0] for x in params})==len(params),'native names unique')
  require(ordinal!=0 or fn=='compile','original entry name');names[fn]='f'+str(ordinal);sigs[fn]=([x[1] for x in params],returns)
  rows.append({'ordinal':ordinal,'native_row_sha256':sha(header[64+ordinal*384:64+(ordinal+1)*384]),'name_token':name,'return_token':ret,'parameter_tokens':[[m[16+2*j],m[17+2*j]] for j in range(count)],'name':fn,'core_name':names[fn],'param_names_types':params,'return_type':returns})
 return names,sigs,rows
