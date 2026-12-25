"""Neutral per-function original-author descriptor packet, no action labels or eligibility."""
import struct
MAGIC=int.from_bytes(b'HIAACT01','little');HEADER=128;RECEIPT=128;LIMIT=1048576
ACTIONS={1:'STOP',2:'ASSIGN',3:'EXPR',4:'RETURN',5:'IF_GUARD_HELPER',6:'IF_ASSIGN_SELECT',7:'IF_RETURN_SELECT',8:'IF_BRANCH',9:'WHILE',10:'WHILE_BACKEDGE',11:'WHILE_DONE'}
def require(ok,msg):
 if not ok:raise ValueError(msg)
def structural(source,lex,header,stmt_raw,graphs,bindings,flags):
 """Mechanical raw native rows and exact AST totality-root index transfer."""
 _,m,_,_,rs,*z=struct.unpack_from('<8Q',header);require(rs==384 and not any(z) and len(header)==64+m*384,'B1 header')
 _,n,_,_,rs,*z=struct.unpack_from('<8Q',stmt_raw);require(rs==128 and not any(z) and len(stmt_raw)==64+n*128,'B2a header')
 rows=[struct.unpack_from('<16Q',stmt_raw,64+128*i) for i in range(n)]
 tk=set();headers=header[64:]
 for i in range(m):
  h=struct.unpack_from('<48Q',headers,384*i);tk.update([h[0],h[1],h[2],h[3],h[4],h[5],h[6],h[7]]);tk.update(h[16:16+2*h[8]])
 # Include raw function lexical range. No action-dependent records chosen.
 x=min(r[1] for r in rows);y=max(r[2] for r in rows);tk.update(range(x,y+1))
 catalog=[];parts=[];offset=0
 for i,r in enumerate(rows,1):
  if r[0]==6:continue
  g=graphs[i];gbytes=bytes.fromhex(g['actual_output_hex']);head=struct.unpack_from('<8Q',gbytes);require(head[6]==256 and len(gbytes)==64+256*head[1],'B2b graph geometry')
  root=head[2];idx=bindings[(i,root)];require(1<=idx<=len(flags),'raw totality root binding')
  catalog.append(struct.pack('<4Q',i,offset,len(gbytes),idx));parts.append(gbytes);offset+=len(gbytes)
 table=b''.join(struct.pack('<Q',t)+lex[64+32*t:64+32*(t+1)] for t in sorted(tk));require(all(t>0 for t in tk) and len(table)==40*len(tk),'raw token extent')
 return (source,table,headers,stmt_raw[64:],b''.join(catalog),b''.join(parts),flags)
def env_wire(ordered_env):
 rows=[];pool=bytearray()
 for name,value in ordered_env:
  o=[]
  for t in (name,value[0],value[1]):
   b=t.encode('ascii');require(1<=len(b)<=128,'raw env text extent');o.extend((len(pool),len(b)));pool.extend(b)
  rows.append(struct.pack('<6Q',*o))
 return b''.join(rows),bytes(pool)
def frame(structure,function,current,terminated,ordered_env,mode=1):
 source,tokens,headers,statements,catalog,graphs,flags=structure
 env,pool=env_wire(ordered_env)
 require(type(terminated) is bool and len(env)//48<=256,'env extent')
 h=struct.pack('<16Q',MAGIC,mode,function,current,int(terminated),len(source),len(tokens)//40,len(headers)//384,len(statements)//128,len(catalog)//32,len(graphs),len(flags),len(env)//48,len(pool),0,0)
 p=h+b''.join(structure)+env+pool;require(len(p)<=LIMIT,'original raw frame cap');return p
def receipt(raw):
 require(len(raw)==RECEIPT,'output extent');m,a,i,arm,other,target,q,q1,f1,q2,f2,ga,gb,*z=struct.unpack('<16Q',raw)
 require(m==MAGIC and a in ACTIONS and q<=2 and not any(z),'output domain')
 return {'action':ACTIONS[a],'statement':i,'arm':arm,'other':other,'target_token':target,'queries':[(q1,f1),(q2,f2)][:q],'guard_children':[ga,gb]}
