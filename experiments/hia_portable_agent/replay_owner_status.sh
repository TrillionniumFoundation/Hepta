#!/bin/sh
# Only from a trusted, private, pre-verified local fixture directory.
# This script contains no discovery, connection, package or service steps.
set -eu
umask 077
case "$#" in
  1) test "$1" = arm64
     test "$(uname -m)" = aarch64
     emulator='' ;;
  2) test "$1" = qemu
     emulator=$2
     case "$emulator" in /*) : ;; *) exit 2 ;; esac
     hash="$(sha256sum "$emulator")"
     test "${hash%% *}" = 532b2c75f44749d4c6db3e5f578a76488bfcd7a261289a89675d2ced24a0bd3c ;;
  *) exit 2 ;;
esac

hash="$(sha256sum SHA256SUMS)"
test "${hash%% *}" = d3a5bd7db6261329aa2885a4145e17e9d6d7ac981c700b8d914d6b6374a15303
sha256sum -c SHA256SUMS >/dev/null
run_arm() {
    if [ -n "$emulator" ]; then
        "$emulator" "./$1"
    else
        "./$1"
    fi
}
invalid() {
    status=0
    run_arm "$1" < "$2" > refused || status=$?
    test "$status" = 2
    test ! -s refused
}

# A collision aborts before installing cleanup. All writes are to our own
# child directory. Input files are never made executable or changed.
tmp=".hia-arm-$$"
mkdir "$tmp"
trap 'rmdir "$tmp"' 0
(
    cd "$tmp"
    cleanup() {
        rm -f capacity owner_status_probe assembler rebuilt inspect_loop_pair recommend_loop standalone_x86_loop \
              standalone_arm_loop choice candidate.x86 candidate.arm frame decision \
              primary boundary invalid refused empty
    }
    trap cleanup 0
    trap 'exit 1' HUP INT TERM
    cp ../seed-a assembler
    cmp assembler ../seed-a
    chmod 500 assembler
    run_arm assembler < ../owner_status.hepta > rebuilt
    cmp rebuilt ../seed-a
    chmod 500 rebuilt
    for tool in owner_status_probe inspect_loop_pair recommend_loop standalone_x86_loop standalone_arm_loop
    do
        run_arm rebuilt < "../$tool.hepta" > "$tool"
        cmp "$tool" "../$tool.arm"
        chmod 500 "$tool"
    done
    # The probe writes byte 0x5a across the requested in-range extent.
    printf '\000\000\020\000\000\000\000\000' > capacity
    run_arm owner_status_probe < capacity > boundary
    exact="$(sha256sum boundary)"
    test "${exact%% *}" = bf63d8a95fcc2e64619813aae35fdcbe871fdd9264caa3f365eb3aed0f679129
    printf '\001\000\020\000\000\000\000\000' > capacity
    status=0
    run_arm owner_status_probe < capacity > refused || status=$?
    test "$status" = 3
    test ! -s refused
    printf '\376\377\377\377\000\000\000\000' > capacity
    status=0
    run_arm owner_status_probe < capacity > refused || status=$?
    test "$status" = 3
    test ! -s refused
    printf '\377\377\377\377\000\000\000\000' > capacity
    invalid owner_status_probe capacity
    printf '%s\n' "capacity ok"
    : > empty
    for case_name in chain32 stream64 chain64
    do
        input="../$case_name.query"
        run_arm recommend_loop < "$input" > choice
        cmp choice "../$case_name.answer"
        run_arm standalone_x86_loop < "$input" > candidate.x86
        run_arm standalone_arm_loop < "$input" > candidate.arm
        cmp candidate.x86 "../$case_name.x86"
        cmp candidate.arm "../$case_name.arm"
        cat "$input" candidate.x86 candidate.arm > frame
        run_arm inspect_loop_pair < frame > decision
        cmp decision choice
        cat choice candidate.x86 candidate.arm > invalid
        invalid inspect_loop_pair invalid
        cat "$input" candidate.arm candidate.x86 > invalid
        invalid inspect_loop_pair invalid
        invalid standalone_x86_loop choice
        invalid standalone_arm_loop choice
        # Only the byte-identical, admitted ARM program may run.
        cmp candidate.arm "../$case_name.arm"
        chmod 500 candidate.arm
        run_arm candidate.arm < ../primary.bin > primary
        run_arm candidate.arm < ../boundary.bin > boundary
        cmp primary "../$case_name.primary"
        cmp boundary "../$case_name.boundary"
        invalid candidate.arm empty
        rm -f candidate.arm
        printf '%s\n' "$case_name ok"
    done
)
trap - 0
rmdir "$tmp"
sha256sum -c SHA256SUMS >/dev/null
printf '%s\n' "private replay complete"
