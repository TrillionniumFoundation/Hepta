# One private supervisor process. HIA determines whether a slot can run.
set -eu
umask 077
export LC_ALL=C
digest() {
    mark=$(sha256sum "$1") || exit 80
    printf '%.64s' "$mark"
}
field() {
    if [ -e "$1" ]; then cat "$1"; else printf '%s' '-'; fi
}
printf '%s' "$1" > slot.input
field active >> slot.input
field pending >> slot.input
printf '%s%s' "$(digest delta.artifact)" "$(digest candidate)" >> slot.input
[ "$(digest policy)" = @POLICY@ ] || exit 81
./policy @AUDIT@ < slot.input > slot.action 2> slot.audit
[ "$(digest policy)" = @POLICY@ ] || exit 82
cat slot.input slot.audit slot.action
action=$(cat slot.action)
case "$action" in
    WA|WB)
        printf '%.1s' "$(tail -c 1 slot.action)" > next
        mv next active
        if [ "$3" = cut ]; then exit 49; fi
        rm -f pending
        ;;
    PB)
        (set -C; printf 'B' > pending)
        ;;
    KA|KB) ;;
    XA|XB)
        case "$action" in
            XA) executable=delta.artifact; pin=@A@; observer=linkedA ;;
            XB) executable=candidate; pin=@B@; observer=linkedB ;;
        esac
        [ "$(digest "$executable")" = "$pin" ] || exit 83
        @CALL@
        [ "$(digest "$executable")" = "$pin" ] || exit 84
        ;;
    '!') exit 48 ;;
    *) exit 85 ;;
esac
