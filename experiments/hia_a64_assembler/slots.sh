#!/system/bin/sh
# Run in the single private directory containing this reviewed script.
# All inputs are already present. Never write a path outside the directory.
set -eu
umask 077
cd "${0%/*}"
stable=8356f88cd3de729e090564c24e406d8831cd4f73a46eeb3451258f606a8a1376
candidate=95150d2e0c89955adbaae24d353cf7b4ba59f8d48af6ebc669573776aa58d75d
empty=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
toggle=36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb
front=7e88085b993007ee13a0c33991f7db6503fc78911da174a87538853c44d0397c
bridge=0ac3f8ef61e75038c91060e33d2dbf2ad3657eb1178dd538c167578f61210458

digest() {
    sha256sum "$1" | { read -r value rest; printf '%s' "$value"; }
}
choose() {
    printf '%s\n' "$1" > choice.next
    mv -f choice.next choice
}
publish() {
    [ "$(digest "$1")" = "$candidate" ] || return 67
    cp "$1" candidate.next
    [ "$(digest candidate.next)" = "$candidate" ] || return 67
    chmod 500 candidate.next
    mv -f candidate.next candidate
    choose B
}
# Each launch starts a fresh copy of this script and reads the current choice.
# Both the selector and the requested image are pinned.
if [ "${1:-}" = launch ]; then
    case "$(digest choice)" in
        06f961b802bc46ee168555f066d28f4f0e9afdf3f88174c1ee6f9de004fc30a0) image=stable; pin=$stable ;;
        c0cde77fa8fef97d476c10aad3d2d54fcc2f336140d073651c2dcccf1e379fd6) image=candidate; pin=$candidate ;;
        *) exit 65 ;;
    esac
    [ "$(digest "$image")" = "$pin" ] || exit 66
    exec "./$image"
fi

probe() {
    status=0
    sh ./slots.sh launch < "$2" > "$1" || status=$?
    [ "$status" = "$3" ]
    result=$(digest "$1")
    [ "$result" = "$4" ]
    printf '%s %s %s\n' "$1" "$status" "$result"
}

[ "$(digest stable)" = "$stable" ]
choose A
probe initial toggle.hepta 0 "$toggle"
probe oldfront front.hepta 2 "$empty"
probe oldbridge bridge.hepta 2 "$empty"
# A misplaced stable image must never be admitted as a new release.
status=0
publish stable || status=$?
[ "$status" = 67 ]
[ ! -e candidate ]
printf 'wrong-update %s %s\n' "$status" "$(digest stable)"
probe draft0 mixed.hepta 0 "$candidate"
publish draft0
for generation in draft1 draft2 draft3; do
    probe "$generation" mixed.hepta 0 "$candidate"
    publish "$generation"
done
probe updated toggle.hepta 0 "$toggle"
probe newfront front.hepta 0 "$front"
probe newbridge bridge.hepta 0 "$bridge"
# A malformed pointer and a correct pointer with the wrong binary both fail.
choose INVALID
probe badselector toggle.hepta 65 "$empty"
choose B
mv candidate saved
cp stable candidate
probe badimage toggle.hepta 66 "$empty"
mv -f saved candidate
# A staged rollback does not affect the visible choice before rename.
printf 'A\n' > choice.next
probe pending bridge.hepta 0 "$bridge"
mv -f choice.next choice
probe reverted toggle.hepta 0 "$toggle"
probe reversedfront front.hepta 2 "$empty"
probe reversedbridge bridge.hepta 2 "$empty"
[ "$(digest stable)" = "$stable" ]
[ "$(digest candidate)" = "$candidate" ]
