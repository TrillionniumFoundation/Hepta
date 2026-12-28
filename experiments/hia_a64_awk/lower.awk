# Translate the retained, pre-verified numbered HIA source to awk basic blocks.
# Emit only fixed operator strings and checked numeric identifiers.
function reject() {
    failed = 1
    exit 61
}
function number(v, prefix, limit,    n) {
    n = substr(v, 2)
    if (substr(v, 1, 1) != prefix || n !~ /^(0|[1-9][0-9]*)$/ || n+0 >= limit) reject()
    return n+0
}
function slot(v) { return number(v, "v", 2240) }
function label(v) { return number(v, "b", 256) }
function functionid(v) { return number(v, "f", 192) }
function opening(v) {
    if (v !~ /^[a-z0-9._]+\([^()]*\)$/) reject()
    return substr(v, 1, index(v, "(")-1)
}
function list(v, a,    args) {
    args = substr(v, index(v, "(")+1, length(v)-index(v, "(")-1)
    return split(args, a, ",")
}
function input(v) { return "v" curr "_" slot(v) }
function high(v) { return "z" curr "_" slot(v) }
function assign(dst, first, second) {
    print input(dst) " = " first
    print high(dst) " = " second
}
function copyout(dst) { assign(dst, "lo", "hi") }
function asword(v,    i, n, a, b, k) {
    if (v !~ /^(0|[1-9][0-9]*)$/ || length(v) > 20) reject()
    a = b = 0
    for (i=1; i<=length(v); ++i) {
        n = a*10 + substr(v,i,1)
        a = n%4294967296
        b = 10*b + int(n/4294967296)
        if (b >= 4294967296) reject()
    }
    c0 = sprintf("%.0f",a)
    c1 = sprintf("%.0f",b)
}
function edge(dst,    t, i, n, a, v) {
    t = label(opening(dst))
    n = list(dst, a)
    if (!((curr,t) in params) || params[curr,t] != n) reject()
    if (t == block) {
        for (i=1; i<=n; ++i) {
            print "t" i " = " input(a[i])
            print "u" i " = " high(a[i])
        }
    }
    for (i=1; i<=n; ++i) {
        v = param[curr,t,i]
        if (t == block) assign(v, "t" i, "u" i)
        else assign(v, input(a[i]), high(a[i]))
    }
    print "pc = " t
}
function term(k,    x) {
    if (k == "jump" && NF == 2) edge($2)
    else if (k == "branch" && NF == 4) {
        print "if (" input($2) ") {"
        edge($3)
        print "} else {"
        edge($4)
        print "}"
    } else if (k ~ /^ret\(v[0-9]+\)$/ && NF == 1) {
        x = substr(k,5,length(k)-5)
        print "lo = " input(x)
        print "hi = " high(x)
        print "active" curr " = 0"
        print "return"
        return
    } else reject()
    print "continue"
}
function op(    tag,n,args,left,right,a,b,c,d,low,up,dst,ty,attr,where,i,k,callee,pair,cmp) {
    if ($2 != "=" || NF < 3 || NF > 4) reject()
    if ($1 != "_") {
        if (split($1,pair,":") != 2) reject()
        dst = pair[1]
        ty = pair[2]
        if (ty !~ /^(u8|bool|u32|u64|usize)$/) reject()
    }
    tag = opening($3)
    n = list($3,args)
    if (n > 0) { a = input(args[1]); b = high(args[1]) }
    if (n > 1) { c = input(args[2]); d = high(args[2]) }
    attr = $4
    if (tag == "const" && n == 0 && attr ~ /^\{"value":[0-9]+\}$/) {
        asword(substr(attr,10,length(attr)-10))
        assign(dst,c0,c1)
    } else if (tag == "call" && attr ~ /^\{"function":"f[0-9]+"\}$/) {
        callee = functionid(substr(attr,14,length(attr)-15))
        if (!((callee,0) in params) || n != params[callee,0]) reject()
        print "if (active" callee ") stop()"
        for (i=1; i<=n; ++i) {
            k = callee "_" slot(param[callee,0,i])
            print "v" k " = " input(args[i])
            print "z" k " = " high(args[i])
        }
        print "F" callee "()"
        copyout(dst)
    } else if (tag == "int.cast" && n == 1 && attr == "{\"mode\":\"wrap\"}") {
        if (ty == "u8") assign(dst,a "%256","0")
        else if (ty == "u32") assign(dst,a,"0")
        else if (ty == "usize" || ty == "u64") assign(dst,a,b)
        else reject()
    } else if (attr != "") reject()
    else if (tag == "buffer.len" && n == 1) assign(dst,"extent[" a "]","0")
    else if (tag == "buffer.load" && n == 2) assign(dst,"readbyte(" a "," c "," d ")","0")
    else if (tag == "buffer.load.u64.le" && n == 2) {
        print "readword(" a "," c "," d ")"
        copyout(dst)
    } else if (tag == "buffer.store" && n == 3 && $1 == "_")
        print "writebyte(" a "," c "," d "," input(args[3]) ")"
    else if (tag == "buffer.store.u64.le" && n == 3 && $1 == "_")
        print "writeword(" a "," c "," d "," input(args[3]) "," high(args[3]) ")"
    else if (tag == "buffer.fill_range" && n == 4 && $1 == "_")
        print "fillbytes(" a "," c "," d "," input(args[3]) "," high(args[3]) "," input(args[4]) ")"
    else if (tag == "select" && n == 3)
        assign(dst, a " ? " c " : " input(args[3]), a " ? " d " : " high(args[3]))
    else if (n != 2) reject()
    else if (tag in compare) {
        cmp = compare[tag]
        if (cmp == "==" || cmp == "!=") low = b cmp d (cmp == "==" ? " && " : " || ") a cmp c
        else low = b " == " d " ? " a cmp c " : " b cmp d
        assign(dst,low,"0")
    } else if (tag == "bool.and" || tag == "bool.or") assign(dst, a (tag=="bool.and" ? " && " : " || ") c,"0")
    else if (tag == "int.add.wrap") {
        print "w = " a "+" c
        assign(dst,"w%base","(" b "+" d "+(w>=base))%base")
    } else if (tag == "int.sub.wrap")
        assign(dst,"(" a "+base-" c ")%base","(" b "+base-" d "-(" a "<" c "))%base")
    else if (tag == "bit.and" || tag == "bit.or" || tag == "bit.xor") {
        left = "both(" a "," c ")"
        right = "both(" b "," d ")"
        if (tag != "bit.and") {
            k = tag == "bit.xor" ? "2*" : ""
            left = a "+" c "-" k left
            right = b "+" d "-" k right
        }
        assign(dst,left,right)
    } else if (tag in numeric && ty == "u64") {
        print numeric[tag] "(" a "," b "," c "," d ")"
        copyout(dst)
    } else reject()
}
BEGIN {
    compare["compare.eq"]="=="
    compare["compare.ne"]="!="
    compare["compare.gt"]=">"
    compare["compare.ge"]=">="
    compare["compare.lt"]="<"
    compare["compare.le"]="<="
    numeric["int.shl.checked"]="left64"
    numeric["int.shr.checked"]="right64"
    numeric["int.mul.wrap"]="product"
    curr = -1
}
NR == 1 {
    if ($0 !~ /^hia-asm.v1 hepta[.]hia[.]program[.]v9 [a-zA-Z0-9_]+$/) reject()
    next
}
$1 == "fn" {
    id = functionid(opening($2))
    if (opened || id != ++curr || $6 != "entry(b0)") reject()
    opened = 1
    block = -1
    next
}
$1 == "block" {
    if (!opened || (block >= 0 && !closed)) reject()
    block = label(opening($2))
    if ((curr,block) in params) reject()
    count = params[curr,block] = list($2,items)
    if (count > 32) reject()
    for (i=1; i<=count; ++i) {
        if (split(items[i],pair,":") != 2) reject()
        slot(pair[1])
        param[curr,block,i] = pair[1]
    }
    line[NR] = $0
    owner[NR] = curr
    closed = 0
    next
}
$1 == "end" {
    if (!opened || !closed) reject()
    line[NR] = "end"
    opened = 0
    next
}
{
    if (!opened || block < 0 || closed) reject()
    line[NR] = $0
    countop[curr,block]++
    if ($2 != "=") closed = 1
    if (NR > 16000) reject()
}
END {
    if (failed || opened || curr < 0) exit 61
    first = 1
    for (row=2; row<=NR; ++row) {
        if (!(row in line)) continue
        $0 = line[row]
        if ($1 == "block") {
            block = label(opening($2))
            curr = owner[row]
            if (first) {
                if (block != 0) reject()
                print "function F" curr "(pc) {"
                print "active" curr " = 1"
                print "pc = 0"
                print "while (1) {"
                first = 0
            } else print "}"
            print "if (pc == " block ") {"
            print "steps += " countop[curr,block]
            print "if (steps > budget) stop()"
        } else if ($1 == "end") {
            print "}"
            print "stop()"
            print "}"
            print "}"
            first = 1
        } else if ($2 == "=") op()
        else term($1)
    }
}
