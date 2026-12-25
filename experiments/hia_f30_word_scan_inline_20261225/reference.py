"""Independent scalar scanner membership and ordered-read trace proof."""
LOW=288054454291267584
HIGH=576460745995190270

def old_word(b):
    if b<64:return (LOW>>b)&1
    if b<128:return (HIGH>>(b-64))&1
    return 0

def independent_ascii_word(b):
    # Expand original literal masks independently into explicit byte set.
    return int(b in set(b'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz._-'))

def new_word(b):
    # Explicit algebraic u64 bit positions only; no out-of-range shift.
    mask=LOW if b<64 else HIGH
    shift=b&63
    assert 0<=shift<=63
    return ((mask>>shift)&1) if b<128 else 0

def old_trace(source,pos):
    reads=[]
    while pos<len(source):
        reads.append(pos)
        if old_word(source[pos])!=1:break
        pos+=1
    return pos,reads

def new_trace(source,pos):
    reads=[];scan=1
    while pos<len(source) and scan==1:
        reads.append(pos);b=source[pos];scan=new_word(b);pos+=scan
    return pos,reads

def prove():
    # Membership direct explicit bit-set report from original literal masks.
    # Do not rely on an asserted spelling alphabet not derived from original.
    members=[i for i in range(256) if old_word(i)]
    rows=[]
    for b in range(256):
        assert old_word(b)==new_word(b)==independent_ascii_word(b)
        rows.append({'byte':b,'old_membership':old_word(b),'new_membership':new_word(b),'shift':b&63})
    count=0
    for b in range(256):
        for n in (0,1,2,7,8,15,16,31,32,33):
            for data in (bytes([b])*n,b'A'*n+bytes([b])+b'Z'):
                for pos in (0,min(1,len(data)),len(data),len(data)+1):
                    assert old_trace(data,pos)==new_trace(data,pos)
                    count+=1
    return {'all_256_membership_equal':True,'members_hex':bytes(members).hex(),'rows':rows,'ordered_trace_cases':count,
            'all_ordered_trace_cursor_equal':True,'induction':'same pos and read, equal bit; nonword stops no extra read; advancing pos<n no wrap'}

def cases():
    # Full raw byte substitution in an already-started word keeps the same
    # word scan entry for every byte, including invalid UTF-8/NUL/quote.
    for b in range(256):
        pos=2 if b&1 else 0;prefix=b'!? '[:pos]
        yield f'word-byte-{b}',prefix+b'A'+bytes([b])+b'B ',pos,1048576,0,0
    # Every first byte, zero/quotes/decimal/punctuation/underscore path.
    for b in range(256):
        yield f'first-byte-{b}',bytes([b])+b'A ',0,1048576,0,0
    for name,source,pos in (
        ('empty',b'',0),('all-space',b'    ',0),('end-of-source',b'abc',3),
        ('past-end',b'abc',4),('max-cursor',b'abc',0xffffffff),
        ('valid-quote',b'"word" ',0),('empty-quote',b'""',0),
        ('unterminated-quote',b'"abc',0),('quote-nonword',b'"ab c"',0),
        ('raw-unicode','a汉字'.encode(),0),('numeric-suffix',b'v123abc ',0),
        ('underscore-standalone',b'_ ',0),('underscore-word',b'_abc ',0),
        ('decimal-overflow',b'18446744073709551616x',0),
        ('decimal-leading-zero',b'001x',0),('size-128',b'a'*128+b'!',0),
        ('size-129',b'a'*129+b'!',0),('quoted-type-keyword',b'"value"',0),
        ('plain-type-keyword',b'value ',0),('valid-quote-kind',b'"function"',0)):
        yield name,source,pos,1048576,0,0
    for size in (0,1,3,4,7,8,11,12,15,16,19,20,23,24,27,28,31,32,33,34,39,40,41,43,44,103,104,105,108,119,120,121,122,123,124,125,1016591,1016592,1022127,1022128):
        for source in (b'A!',b'v1 ',b'"abc',b'1x',b''):
            yield f'short-{size}-{source.hex()}',source,0,size,0,0xa5
    for name,source,pos in (('prior-failed',b'\xff',0),('prior-quote',b'"a!',0),('prior-number',b'01x',0),('dirty-pos',b'AB!',1)):
        for prior in (1,46,0xffffffff):
            yield f'{name}-{prior}',source,pos,1048576,prior,0xa5
