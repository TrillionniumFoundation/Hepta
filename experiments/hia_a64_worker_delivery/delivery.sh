# Fixed OS adapter. Only HIA's B and D commands launch jobs.
set -eu
umask 077
export LC_ALL=C
op=$1
label=$2
event=$3
config=$4
wire=$5
payload=$6
case "$label" in alpha|beta|gamma|delta|stopped|invalid|refused) ;; *) exit 38 ;; esac

digest() {
    mark=$(sha256sum "$1") || exit 80
    printf '%.64s' "$mark"
}
execute() {
    [ "$(digest "$1")" = "$2" ] || exit 40
    code=0
    "$1" @AUDIT@ < "$3" > reply 2> side || code=$?
    [ "$(digest "$1")" = "$2" ] || exit 41
    printf '%04d%03d' "$event" "$code"
    event=$((event+1))
    cat side reply
}
effect() {
    [ "$(digest m3)" = @CONTROL@ ] || exit 70
    ./m3 @AUDIT@ < frame > instruction 2> audit
    [ "$(digest m3)" = @CONTROL@ ] || exit 71
    printf '%07d' "$(wc -c < frame)" >> effects
    cat frame audit instruction >> effects
    command=$(head -c 1 instruction)
    tail -c +2 instruction > operand
}

execute ./m0 @CONFIG@ "$config"
printf 'A%03d%s%s' "$code" "$(digest "$config")" "$(digest catalog)" > frame
cat reply >> frame
for cycle in 1 2 3 4 5; do
    effect
    case "$command" in
        Q)
            execute ./m1 @ADMIT@ "$wire"
            printf 'Q%.1s%.1s%03d' "$op" "$label" "$code" > frame
            cat reply >> frame
            printf '\000' >> frame
            cat "$payload" >> frame
            ;;
        C)
            mv operand request
            result=0
            (set -C; cat request > "$label.claim") 2>/dev/null || result=1
            printf 'C%03d' "$result" > frame
            cat request "$label.claim" >> frame
            ;;
        B|D)
            printf '%s %s\n' "$command" "$label" >> executed
            case "$command" in
                B) execute @COMPILER@ @BUILDER@ "$payload" ;;
                D)
                    [ "$(digest alpha.artifact)" = @PRODUCT@ ] || exit 60
                    chmod 500 alpha.artifact
                    execute @PLANNER@ @PARTITION@ "$payload"
                    [ "$(digest alpha.artifact)" = @PRODUCT@ ] || exit 61
                    ;;
            esac
            printf 'D%.1s' "$op" > frame
            cat request >> frame
            printf '%03d' "$code" >> frame
            cat reply >> frame
            ;;
        R)
            printf 'R' > frame
            cat operand "$label.claim" >> frame
            if [ -f "$label.receipt" ]; then
                printf '%06d%03d' "$(wc -c < "$label.receipt")" "$(cat "$label.exit")" >> frame
                cat "$label.receipt" "$label.out" >> frame
            else
                printf '000000---' >> frame
                if [ -f "$label.out" ]; then cat "$label.out" >> frame; fi
            fi
            ;;
        P|T|U|L)
            record=$label.receipt
            case "$command" in
                P)
                    mv reply "$label.out"
                    printf '%d' "$code" > "$label.exit"
                    mv operand "$record"
                    ;;
                U)
                    record=$label.unknown
                    mv operand "$record"
                    ;;
                T|L)
                    cmp operand "$record" >/dev/null 2>&1 || exit 72
                    ;;
            esac
            execute ./m2 @TERMINAL@ "$record"
            [ "$code" = 0 ] || exit 73
            if [ "$command" = L ]; then
                (set -C; cat "$label.out" > "$label.artifact")
                cmp "$label.out" "$label.artifact"
            fi
            cat "$record" >> journal
            printf '\n' >> journal
            exit 0
            ;;
        '!') exit "$(cat operand)" ;;
        *) exit 74 ;;
    esac
done
exit 75
