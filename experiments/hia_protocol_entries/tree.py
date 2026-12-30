"""In-memory request-index COW page protocol, with split, rollback and readback."""
from drive import BOOT,digest,need,q,word

P=4096
H=b'HIARIX01'
T=b'HIARIP01'


def entry(i,phase=0):
    name=b'hia_artifact'
    return (f'{i:064x}'.encode()+b'b'*64+name.ljust(64,b'\0')+q(len(name),phase,1000+i)).ljust(384,b'\0')


def header(root,nxt,count,gen):
    return (H+q(1,root,nxt,count,gen)).ljust(P,b'\0')


def leaf(items):
    return (T+q(1,len(items))+bytes(40)+b''.join(items)).ljust(P,b'\0')


def inner(left,pivot,right):
    return (T+q(2,1)+bytes(40)+q(left)+pivot[:64]+q(right)).ljust(P,b'\0')


def tree(d):
    pages={}
    start=True

    def roundtrip(label,op,result,extra=b'',entry_out=b'',*,fresh=False,error=0):
        nonlocal start
        payload=q(op)+bytes(56)+extra
        for step in range(12):
            n,out,state=d(f'{label}-{step}',payload,out=P+64,work=65536,
                          resume=not start and not fresh,denied=bool(error))
            start=False
            fresh=False
            kind,index=word(out),word(out,8)
            facts=dict(kind=kind,value=index,step=step)
            if kind in (0,3):
                expected=q(3,error) if error else q(0,*result)
                need(out[:64]==expected.ljust(64,b'\0') and n==64+len(entry_out) and out[64:n]==entry_out and
                     word(state)==0,(label,'response',n,out[:64]))
                d.facts(**facts,entry=digest(entry_out),view=digest(pages.get(0,b'')))
                return
            need(kind in (1,2) and index<10 and out[16:64]==bytes(48),(label,'page',kind,index,out[:24]))
            if kind==1:
                need(n==64 and (index in pages or not pages and not index),'unknown page')
                page=pages.get(index,b'')
                payload=q(len(page))+bytes(56)+page
            else:
                page=out[64:n]
                need(n==P+64 and page[:8]==(T if index else H),(label,n,index,page[:8]))
                pages[index]=page
                payload=q(P)+bytes(56)
            d.facts(**facts,page=digest(page))
        raise AssertionError('unexpected continuation')

    init=(0,1,2,0,0)
    roundtrip('init',0,init)
    need(pages=={0:header(1,2,0,0),1:leaf([])},'empty header')
    roundtrip('start',3,(0,1,2,0,1))
    rows=[]
    for i in (7,3,10,9,2,5,6,1,8,4,0):
        row=entry(i)
        rows.append(row)
        rows.sort()
        last=len(rows)==11
        roundtrip('insert'+str(i),2,(1,4 if last else 2,5 if last else 3,len(rows),1),row)
        need(pages[2]==leaf(rows[:5] if last else rows),'sorted leaf')
    need(pages[3]==leaf(rows[5:]) and pages[4]==inner(2,rows[5],3) and
         pages[0]==header(1,2,0,0) and pages[1]==leaf([]),'pre-commit')
    committed=(0,4,5,11,0)
    roundtrip('commit',4,committed)
    need(pages[0]==header(4,5,11,1),'committed header')
    roundtrip('reopen',0,committed,fresh=True)
    found=(1,*committed[1:])
    for i in (0,5,10):
        roundtrip('lookup'+str(i),1,found,rows[i][:64],rows[i])
    roundtrip('miss',1,committed,entry(11)[:64])
    before=pages.copy()
    roundtrip('update',3,(0,4,5,11,1))
    changed=entry(3,1)
    roundtrip('pending',2,(1,6,7,11,1),changed)
    need(all(pages[k]==v for k,v in before.items()) and pages[5]==leaf(rows[:3]+[changed,rows[4]]) and
         pages[6]==inner(5,rows[5],3),'preserve old root')
    roundtrip('new-row',1,(1,6,7,11,1),changed[:64],changed)
    roundtrip('abort',5,committed)
    roundtrip('restored',1,found,changed[:64],rows[3])
    roundtrip('outside-batch',2,None,entry(12),error=1)


def tests():
    return {BOOT+'mcp_request_audit_index_tree.hepta':tree}
