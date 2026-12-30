# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Shared, explicit source and object identities for local reconstruction."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_entries import need
from hashlib import sha256


def digest(data):
    return sha256(data).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    need(digest(raw)==expected,path.name)
    return raw


SOURCE={
    "seed":"7105c85c0ddcb2ef97a713bb689b43746a40299b6a409f4688600a441a586a19",
    "host":"2e7dc263200a2f22f945be0ff5fe6a47ad9507f4640afdf80fd2a62b6b22649c",
    "cross":"f6948470a0132840dc6130eea5b540e61b2b490c2f6b7887d8a7abd12516c60b",
}
RAW={
    "seed":"a22cfa5f389ed80d5628af6df77991e6e20e946c54d36df55a6a46f69f60f2b8",
    "host":"c7d5036cd52ac6d8596c0ed574c17826ea8b49a572cd5069508c49d7e43531ef",
    "cross":"c67424ae75f19f2568f20a84ad1d3b41bd2180a5de6767bdd646a5a2104f9e79",
}
OBJECT={
    "host.o":"c8a0a83c934e5b7f2b4fe1fa242d8af2ef8f869685128b8d7fbc41b1262b414c",
    "cross.o":"307864767abe0261863c3b21b3b2c222fa2111f07bbfd51d013755713c7dbc4e",
    "modules.o":"37ed51795ff5ec9a0969f53f175f061c55ba00998ca8f71cf3e1267b86c8c19c",
    "targets.o":"de2f60ad7921ce483f86524e51b41d8d60d1d404c48f7fbafe7e6df9797eb395",
}
TAGS={"host":b"HIARUN01","cross":b"HIARUN02"}
PACKETS={
    "mac.self":"aa84137fe5b2ae8d603bb03f55088ad5d52a7366d62b5e48b590b7707dff4e4d",
    "linux.self":"f536afaad3a037bb0909a2caf300fbca972ff5624505f1cef49b55ffb35f1cc4",
    "mac.cross":"61fe9aee3be61ea65dc38ec0edb9b00aec3ad7a37e99fbe20051153d5b6dc5a9",
    "linux.cross":"0e61cdfd6e765f11be9b1851d5330914aae798fb175b0b1150f933ffd914784a",
}
PRODUCTION={
    "mac.self":OBJECT["modules.o"],"mac.cross":OBJECT["targets.o"],
    "linux.self":"a71868a1b5cb3cf7f2723ca209c63bfdbbf9bc118f5cb96cc2cfecc93cdb176b",
    "linux.cross":"7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3",
}
ADAPTER="968da46cadf3cbb59affffefd1731ddbde71b6b7098f3662cf615aab64a62063"
BULK="5c094bca85653be4ef145ee560764c7fc2a9d894ac224770fe4c817f911c0055"
MANIFEST="bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12"
