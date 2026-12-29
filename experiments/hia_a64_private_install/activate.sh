# One fresh process per request. HIA chooses the action from the frame.
set -eu
umask 077
export LC_ALL=C
names='@NAMES@'
digest() {
    sum=$(sha256sum "$1") || exit 80
    printf '%.64s' "$sum"
}
marker() {
    if [ ! -e "$1" ]; then
        printf '%s' '-'
    elif [ -f "$1" ] && [ ! -L "$1" ] && [ "$(wc -c < "$1")" -eq 1 ]; then
        value=$(cat "$1")
        case "$value" in A|B) printf '%s' "$value" ;; *) printf '?' ;; esac
    else
        printf '?'
    fi
}
{
    printf '%s' "$1"
    marker i-active
    marker i-pending
    for slot in A B; do
        for name in $names; do
            path="$slot.$name"
            if [ -f "$path" ] && [ ! -L "$path" ] && [ -x "$path" ] && [ "$(stat -c %a "$path")" = 500 ]; then
                digest "$path"
            else
                printf '%s' '@MISSING@'
            fi
        done
    done
} > i-request
[ "$(digest i-policy)" = @POLICY@ ] || exit 81
./i-policy @AUDIT@ < i-request > i-decision 2> i-measure
[ "$(digest i-policy)" = @POLICY@ ] || exit 82
cat i-request i-measure i-decision
action=$(cat i-decision)
case "$action" in
    WA|WB)
        tail -c 1 i-decision > i-next
        if [ "$2" = before ]; then exit 49; fi
        mv i-next i-active
        if [ "$2" = after ]; then exit 50; fi
        rm -f i-pending
        ;;
    PB)
        (set -C; printf B > i-pending)
        ;;
    KA|KB) ;;
    XA|XB)
        sh i-test "${action#X}" "$2"
        ;;
    UU)
        rm -f i-active i-pending i-next
        for name in $names; do rm -f "A.$name" "B.$name"; done
        ;;
    '!') exit 48 ;;
    *) exit 83 ;;
esac
