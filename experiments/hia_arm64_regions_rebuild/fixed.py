# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Immutable identities for 419 -> 457. All model and replay inputs are fixed."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack_from

OLD_HIA="26e94bd3c456c1d64376abdbdde97ffe87d853f3d4e11261893463bfa683ec0e"
HIA="a71868a1b5cb3cf7f2723ca209c63bfdbbf9bc118f5cb96cc2cfecc93cdb176b"
CROSS="7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3"
OLD_SOURCE="9e39eabb5f7740e95374d9520fd7e0885a8d3d747f8d13eba72b473cda6b2754"
SOURCE="b81d15e97584ca4e89da7808913b2cb69905265f7af052eee024758240b18256"
PATCH="c911a22e9da1a81716d39a8d3b72ec4b6ed467403eed7489890d59cd2448f430"
OLD_CLI="5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed"
CLI="faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa"
OLD_SELF="e87c06d54a7dce061ee7ec46bb9ebf9a42da7d1c602b695a6dc22a403ce4b383"
SELF="f536afaad3a037bb0909a2caf300fbca972ff5624505f1cef49b55ffb35f1cc4"
TARGETS="0e61cdfd6e765f11be9b1851d5330914aae798fb175b0b1150f933ffd914784a"
OLD_MAC_SELF="932f4cfc5d7523708692c27101f7733c10f21e2d51a246e8e76d9b520c7910cc"
MAC_SELF="aa84137fe5b2ae8d603bb03f55088ad5d52a7366d62b5e48b590b7707dff4e4d"
MAC_OBJ="37ed51795ff5ec9a0969f53f175f061c55ba00998ca8f71cf3e1267b86c8c19c"
MAC_TARGETS="61fe9aee3be61ea65dc38ec0edb9b00aec3ad7a37e99fbe20051153d5b6dc5a9"
MAC_CROSS="de2f60ad7921ce483f86524e51b41d8d60d1d404c48f7fbafe7e6df9797eb395"
RESULTS="bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12"
PROBES="6428557a4d9c7e2ceee9a597b9b3aaa7480831fbaccebfb3bbcd0fecc42ca460"
DELTA="e06de9f11383ca4bcb8e97d52596dd015ae9340c800a97e4a2d26d4af8fef833"


def check(condition,why):
    if not condition:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path,key):
    raw=path.read_bytes()
    check(digest(raw)==key,path.name)
    return raw


def replace(bundle,source,expected):
    n=unpack_from("<Q",bundle,8)[0]
    check(digest(bundle[16:16+n])==OLD_SOURCE,"expected old compiler")
    check(digest(source)==SOURCE,"expected new compiler")
    result=bundle[:8]+pack("<Q",len(source))+source+bundle[16+n:]
    check(digest(result)==expected,"new frame")
    return result


def cases(region):
    records=[json.loads(row) for row in pinned(region/"result.jsonl",RESULTS).splitlines()]
    check(len({(r["group"],r["path"]) for r in records})==len(records)==604,"prior census")
    return records
