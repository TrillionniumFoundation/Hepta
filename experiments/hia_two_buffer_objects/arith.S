.text
adds x9,x9,x10
subs x9,x9,x10
umulh x12,x9,x10
cmp x12,#0
mul x9,x9,x10
lsr x12,x9,#8
lsr x12,x9,#32
cmp x9,#0
cset x9,eq
cmp x9,x10
cset x9,lt
cset x9,le
cset x9,gt
cset x9,ge
