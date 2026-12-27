"""Official VM only. Execute isolated snapshots of correctly selected workers."""
from itertools import permutations,product
from hashlib import sha256
from profile_v5 import CASES,SOURCES,read,digest,require,bundle
from workers import KEYS

MAX=(1<<64)-1
NAMES=[k.split(".")[0] for k in KEYS]


def packed(words):
    owner,base,cap,p0,n0,p1,n1,p2,n2,i2,p3,n3,grants,busy=words
    if grants>15 or busy>15:
        return 0xffffffff
    views=((p0,n0),(p1,n1),(p2,n2),(p3,n3))
    levels=[0]*4
    ready=valid=0
    allowed=True
    current=1
    for i,(ptr,n) in enumerate(views):
        if not (0<owner<2**32 and 0<base<=ptr<=ptr+n<=base+cap<=MAX and grants>>i&1 and
                n<=CASES[NAMES[i]][0] and (i!=2 or i2+8<=n)):
            continue
        if any(levels[j]==current and j<2 and max(ptr,p)<min(ptr+n,p+m)
               for j,(p,m) in enumerate(views[:i])):
            current+=1
        levels[i]=current
        valid|=1<<i
        if busy>>i&1 or current>1:
            allowed=False
        if allowed:
            ready|=1<<i
    return (sum(n<<(4*k) for k,n in enumerate(levels)) | ready<<16 | (valid^ready)<<20 |
            (valid^15)<<24 | (valid&busy)<<28)


def run(tool,program,path,effects):
    from hepta.hia_agent_buffers import reference_observation
    from hepta.hia_program_runtime import execute_program
    core={name:tool.assemble_program(read(path/(name+".hepta"),SOURCES[name])) for name in sorted(set(NAMES))}
    require(all(core[name].sha256==effect["core_sha256"] for name,effect in zip(NAMES,effects,strict=True)),
            "original worker Core subjects")
    chain=sha256()
    count=0
    rows=[]

    def trial(ws):
        nonlocal count
        require(len(ws)==14 and all(type(w) is int and 0<=w<=MAX for w in ws),"input")
        r=execute_program(program,"borrow_batch",ws,max_steps=848,max_heap_bytes=0)
        want=packed(ws)
        require(r["status"]=="returned" and r["steps"]==848 and r["values"]==[want]
                and r["program_sha256"]==program.sha256 and not any(r["resources"].values()),"VM scheduling")
        chain.update(bundle([ws,want]))
        count+=1
        return want

    standard=[1,4096,32,4096,4,4100,4,4104,12,1,4106,5,15,0]
    for grants,busy in product(range(16),repeat=2):
        trial(standard[:-2]+[grants,busy])
    for label,changes in [
        ("adjacent_updates_and_shared_reads",{}),("last_word_lane",{3:4109,4:4,12:5}),
        ("overlap_independent_indices",{5:4097}),("same_write_address",{5:4099}),
        ("touching_empty",{3:4128,4:0,5:4128,6:0}),("zero_allocation",{1:0}),
        ("word_too_short",{8:7}),("invalid_last_lane",{9:5}),("word_offset_wrap",{9:MAX}),
        ("lookup_outside",{10:4128,11:1}),("below_base",{5:4095}),("wrong_owner",{0:2**32}),
        ("missing_authority",{12:11}),("busy_writer",{13:2}),("malformed_busy",{13:16}),
        ("malformed_grants",{12:16}),("stale_base",{1:MAX-31,3:MAX-31,5:MAX-31,7:MAX-31,10:MAX-31}),
        ("end_at_max",{1:MAX-32,3:MAX-32,5:MAX-28,7:MAX-24,10:MAX-22}),
        ("writer_too_long",{2:8192,4:4097}),("word_too_long",{2:64,8:33}),
        ("lookup_too_long",{2:128,11:65}),("writer_at_limit",{2:4096,4:4096,12:1})]:
        words=[changes.get(i,x) for i,x in enumerate(standard)]
        value=trial(words)
        mask=None if value==0xffffffff else (value>>16)&15
        rows.append(dict(name=label,words=words,value=value,ready=mask))
    require(rows[0]["ready"]==15 and all(row["ready"]==1 for row in rows[1:4]),"active controls")

    # No shared mutable VM or native task execution. Each worker VM sees its
    # own snapshot; all returned buffer digests and values must match.
    start=bytes(range(32))
    args=[[3,255,True],[0,19,True],[1,int.from_bytes(start[9:17],"little")],[3]]
    expected=[2,23,1,13]
    cases=[]
    for i,name in enumerate(NAMES):
        pos,extent=[(0,4),(4,4),(8,12),(10,5)][i]
        data=start[pos:pos+extent]
        actual=reference_observation(core[name],dict(function=name,arguments=[dict(bytes_hex=data.hex()),*args[i]]),
                                     ((name,CASES[name][0]),),steps=200,heap=0)
        view,=actual["buffers"]
        after=bytearray(data)
        if i<2:
            after[args[i][0]]=expected[i]
        require(actual["status"]=="returned" and actual["values"]==[expected[i]]
                and view["sha256"]==digest(after) and view["byte_length"]==extent,"worker result")
        cases.append(dict(worker=KEYS[i],input_sha256=digest(data),arguments=args[i],
                          output_sha256=digest(after),returned=expected[i]))
    final=set()
    for order in permutations(range(4)):
        M=bytearray(start)
        for i in order:
            if i<2:
                p=i+3
                M[p]=(M[p]+args[i][1])%256
                result=M[p]
            else:
                result=int(int.from_bytes(M[9:17],"little")==args[2][1]) if i==2 else M[13]
            require(result==expected[i],"serial order")
        final.add(digest(M))
    require(len(final)==1,"one serial result")
    return dict(controllers=count,controller_steps=848,transcript_sha256=chain.hexdigest(),examples=rows,
                worker_snapshots=cases,serial_oracle_orders=24,serial_memory_sha256=final.pop())
