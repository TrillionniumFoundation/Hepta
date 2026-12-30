# Relabel the reviewed, consecutively numbered modules after the new f0.
# Only declarations and direct call targets have local function numbers.
BEGIN { count = 1 }
FNR == 1 {
    if ($0 != "hia-asm.v1 hepta.hia.program.v8 selfhost_exec") exit 1
    offset = count
    next
}
/^fn f[0-9]+\(/ {
    match($0, /f[0-9]+/)
    if (offset + substr($0, RSTART + 1, RLENGTH - 1) != count) exit 1
    sub(/f[0-9]+/, "f" count)
    count++
}
/"function":"f[0-9]+"/ {
    match($0, /"function":"f[0-9]+"/)
    local_id = substr($0, RSTART + 13, RLENGTH - 14)
    sub(/"function":"f[0-9]+"/, "\"function\":\"f" (offset + local_id) "\"")
}
{ print }
END { if (count != 144) exit 1 }
