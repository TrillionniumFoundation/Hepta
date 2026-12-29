# Finite local IO adapter. HIA emits the compiler input and determines publication.
set -eu
umask 077
export LC_ALL=C

digest() {
    mark=$(sha256sum "$1") || exit 184
    printf '%.64s' "$mark"
}
invoke() {
    [ "$(digest "$1")" = "$2" ] || exit 185
    result=0
    "$1" @AUDIT@ < "$3" > "$4" 2> q-audit || result=$?
    [ "$(digest "$1")" = "$2" ] || exit 186
    printf '%03d' "$result" >> profile.stream
    cat "$3" q-audit "$4" >> profile.stream
    [ "$result" = 0 ] || exit 187
}
control() {
    invoke ./q-control @CONTROL@ q-frame q-decision
    command=$(head -c 1 q-decision)
    tail -c +2 q-decision > q-operand
}
if [ "$1" = verify ]; then
    printf 'V%s%s%s%s' "$(digest a.artifact)" "$(digest b.artifact)" \
        "$(digest c.artifact)" "$(digest d.artifact)" > q-frame
    invoke ./q-control @CONTROL@ q-frame q-decision
    [ "$(wc -c < q-decision)" -eq 128 ] || exit 188
    cat q-decision
    exit 0
fi
if [ "$1" = probe ]; then
    control
    [ "$command" = '!' ] || exit 189
    exit "$(cat q-operand)"
fi
op=$1
label=$2
wire=$3
source=$4
case "$label" in a|b|c|d) ;; *) exit 190 ;; esac

invoke ./m0 @CONFIG@ q-config q-reply
printf 'A000%s%s' "$(digest q-config)" "$(digest q-catalog)" > q-frame
cat q-reply >> q-frame
for step in 1 2 3 4 5; do
    control
    case "$command" in
        Q)
            invoke ./q-gate @GATE@ "$wire" q-reply
            printf 'Q%.1s%s000' "$op" "$label" > q-frame
            cat q-reply >> q-frame
            printf '\000' >> q-frame
            cat "$source" >> q-frame
            ;;
        C)
            mv q-operand q-request
            locked=0
            (set -C; cat q-request > "$label.claim") 2>/dev/null || locked=1
            printf 'C%03d' "$locked" > q-frame
            cat q-request "$label.claim" "$source" >> q-frame
            ;;
        B)
            invoke @COMPILER@ @BUILDER@ q-operand q-reply
            mv q-audit "$label.build"
            printf 'D' > q-frame
            cat q-request >> q-frame
            printf '000' >> q-frame
            cat q-reply >> q-frame
            ;;
        R)
            printf 'R' > q-frame
            cat q-operand "$label.claim" >> q-frame
            printf '%06d%03d' "$(wc -c < "$label.receipt")" "$(cat "$label.exit")" >> q-frame
            cat "$label.receipt" "$label.out" >> q-frame
            ;;
        P|L)
            if [ "$command" = P ]; then
                mv q-reply "$label.out"
                printf '0' > "$label.exit"
                mv q-operand "$label.receipt"
            else
                cmp q-operand "$label.receipt" || exit 191
            fi
            invoke ./m2 @TERMINAL@ "$label.receipt" q-reply
            if [ "$command" = L ]; then
                [ ! -e "$label.artifact" ] || exit 192
                cp "$label.out" q-publish
                cmp "$label.out" q-publish || exit 193
                mv q-publish "$label.artifact"
                chmod 500 "$label.artifact"
                cat "$label.artifact" >> profile.stream
            fi
            exit 0
            ;;
        '!') exit "$(cat q-operand)" ;;
        *) exit 194 ;;
    esac
done
exit 195
