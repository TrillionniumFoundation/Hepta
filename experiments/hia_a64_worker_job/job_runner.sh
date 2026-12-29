# This template is rendered for one target and invoked in a new shell per operation.
set -eu
export LC_ALL=C
umask 077
op=$1
label=$2
event=$3
config=$4
wire=$5
payload=$6
case "$label" in alpha|beta|stopped|invalid) ;; *) exit 38 ;; esac

digest() {
    mark=$(sha256sum "$1") || exit 80
    printf '%.64s' "$mark"
}
run_hia() {
    case "$1" in
        config) exe=./m0; image=@CONFIG@ ;;
        admit) exe=./m1; image=@ADMIT@ ;;
        partition) exe=./m2; image=@PARTITION@ ;;
        terminal) exe=./m3; image=@TERMINAL@ ;;
        *) exit 39 ;;
    esac
    [ "$(digest "$exe")" = "$image" ] || exit 40
    code=0
    "$exe" @AUDIT@ < "$2" > reply 2> side || code=$?
    [ "$(digest "$exe")" = "$image" ] || exit 41
    printf '%04d%03d' "$event" "$code"
    event=$((event+1))
    cat side reply
}
make_receipt() {
    if [ "$1" = unknown ]; then
        printf '{"cancelled":false,"effect_outcome":"unknown","exit_code":null,"output_complete":false,"output_durable":false,"request_sha256":"%s","timed_out":false}' "$request" > staged
    else
        octets=$(wc -c < "$label.out")
        sum=$(digest "$label.out")
        printf '{"cancelled":false,"exit_code":%d,"output_bytes":%d,"output_complete":true,"output_sha256":"%s","request_sha256":"%s","timed_out":false}' "$1" "$octets" "$sum" "$request" > staged
    fi
}

run_hia config "$config"
[ "$code" -eq 0 ] && [ "$(digest reply)" = @METADATA@ ] || exit 42
profile=$(digest "$config")
[ "$profile" = @PROFILE@ ] || exit 43
catalog=$(digest catalog)
[ "$catalog" = @CATALOG@ ] || exit 44
run_hia admit "$wire"
[ "$code" -eq 0 ] || exit 45
# Bind the accepted canonical bytes to the entire finite operation, including the
# actual input bytes, their count, catalog and configuration. No tool from JSON runs.
printf '{"arguments":{"input_bytes":%d,"input_sha256":"%s","parts":4,"request_key":"%s"},"catalog_sha256":"%s","profile_sha256":"%s","schema":"hia-agent-worker-request-v1","tool":"fixture_partition"}' \
    "$(wc -c < "$payload")" "$(digest "$payload")" "$label" "$catalog" "$profile" > required
cmp reply required >/dev/null 2>&1 || exit 46
request=$(digest reply)
case "$op" in
    submit|interrupt)
        # Exclusive creation prevents a second dispatch even if a claim is incomplete.
        if ! (set -C; cat reply > "$label.claim") 2>/dev/null; then
            [ -f "$label.claim" ] || exit 55
            exit 47
        fi
        printf '%s\n' "$label" >> executed
        run_hia partition "$payload"
        case "$code" in 0|@REJECT@) ;; *) exit 48 ;; esac
        if [ "$op" = interrupt ]; then
            # Deterministic stop just after the child exits, before publishing any result.
            exit 49
        fi
        mv reply "$label.out"
        printf '%d' "$code" > "$label.exit"
        make_receipt "$code"
        mv staged "$label.receipt"
        ;;
    read)
        cmp required "$label.claim" >/dev/null 2>&1 || exit 50
        if [ -f "$label.receipt" ]; then
            rc=$(cat "$label.exit")
            case "$rc" in 0|@REJECT@) ;; *) exit 51 ;; esac
            make_receipt "$rc"
            cmp staged "$label.receipt" >/dev/null 2>&1 || exit 52
        else
            make_receipt unknown
            mv staged "$label.unknown"
        fi
        ;;
    *) exit 53 ;;
esac
record=$label.receipt
if [ ! -f "$record" ]; then record=$label.unknown; fi
run_hia terminal "$record"
[ "$code" -eq 0 ] || exit 54
cat "$record" >> journal
printf '\n' >> journal
