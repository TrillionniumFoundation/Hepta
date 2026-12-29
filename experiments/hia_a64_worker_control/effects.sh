# Appended to the prior verified HIA invocation wrapper. Only observed bytes
# enter a frame. File and process operations follow the controller's tag.
effect() {
    [ "$(digest controller)" = @CONTROL@ ] || exit 70
    ./controller @AUDIT@ < frame > instruction 2> audit
    [ "$(digest controller)" = @CONTROL@ ] || exit 71
    printf '%07d' "$(wc -c < frame)" >> effects
    cat frame audit instruction >> effects
    command=$(head -c 1 instruction)
    tail -c +2 instruction > operand
}

run_hia config "$config"
printf 'A%03d%s%s' "$code" "$(digest "$config")" "$(digest catalog)" > frame
cat reply >> frame
for cycle in 1 2 3 4 5; do
    effect
    case "$command" in
        Q)
            run_hia admit "$wire"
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
        D)
            printf '%s\n' "$label" >> executed
            run_hia partition "$payload"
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
        P|T|U)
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
                T)
                    cmp operand "$record" >/dev/null 2>&1 || exit 72
                    ;;
            esac
            run_hia terminal "$record"
            [ "$code" = 0 ] || exit 73
            cat "$record" >> journal
            printf '\n' >> journal
            exit 0
            ;;
        '!') exit "$(cat operand)" ;;
        *) exit 74 ;;
    esac
done
exit 75
