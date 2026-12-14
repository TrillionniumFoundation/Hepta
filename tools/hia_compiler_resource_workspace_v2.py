"""Exact original full selfhost workspace for the independent resource v2.

The125 original bodies, ordered formal parameters and mask14 are unchanged.
One module avoids inventing125 imports/modules beyond the existing64 bound.
This constructs verified private Core and a logical export. It executes no
target and does not grant R/W/W ownership or bootstrap qualification.
"""
from __future__ import annotations
import copy
from hashlib import sha256
from pathlib import Path
import re

from hepta.hia_agent_assembly import assemble_program, _assemble_program_data
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program import verify_program
from hepta.hia_program_tools import bounded_json_wire
from tools.hia_selfhost_capacity import count_nodes

# This immutable source-only fixture is distinct from the active compiler.
# Missing source fixtures fail closed; no installed or active-source fallback.
COMPILER_SOURCE = Path(__file__).resolve().parents[1] / 'tests/fixtures/hia_selfhost_original_afe63724.hepta'
COMPILER_SOURCE_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
FUNCTIONS = {
    "f0": {
        "sha256": "f178286cadd9a54cf42a1c76f0268f0ad746b923e5364410b8f51b94806bdeb2",
        "bytes": 13694,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u32"
        ],
        "entry": "b0",
        "blocks": 49,
        "operations": 224
    },
    "f1": {
        "sha256": "2972d73a2b806aad05a1d42487346ba564b729635b6013f692985460ebde9fc0",
        "bytes": 13426,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 38,
        "operations": 227
    },
    "f2": {
        "sha256": "8d448fef7ae7cc96709f5be1902172936ec9923a9a5af31ee4d53fbb43157e04",
        "bytes": 6487,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 20,
        "operations": 108
    },
    "f3": {
        "sha256": "a67d37804c579cfbd81153e1401b101986fc6b0e391cffcadd0ea6636d5defbc",
        "bytes": 11113,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 31,
        "operations": 197
    },
    "f4": {
        "sha256": "55a518153424e5d82fe1ed3430e35471e72f4f36cf2d33f10cf52955cec3d23b",
        "bytes": 3856,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 14,
        "operations": 63
    },
    "f5": {
        "sha256": "bcc011d42775deddac8ee8c09a27915fd64926a8e9339456dd967e40a78aa6f8",
        "bytes": 7815,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 22,
        "operations": 129
    },
    "f6": {
        "sha256": "1679d95fe292ae6c1e8268cabbd6d225bc6e3b4ed4b7202cd507563509bd1f6d",
        "bytes": 26363,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 62,
        "operations": 426
    },
    "f7": {
        "sha256": "f254bf5a76710cb8f0b172051b160e3fcf1860f3306cd9bd33e12d989411bb67",
        "bytes": 20890,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 57,
        "operations": 364
    },
    "f8": {
        "sha256": "8bec6bfbf78eea50050ac0f37120554ce9a0b800033f8f7079c62ae5ebf9da4c",
        "bytes": 3484,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 10,
        "operations": 79
    },
    "f9": {
        "sha256": "d751b431fdc55b4110f9eb05685edeea1564d42eeb00d2ed8e1afa05f53e2cd7",
        "bytes": 2678,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 13,
        "operations": 53
    },
    "f10": {
        "sha256": "305602c48eeb5e1691099d26d7d24ec679136b0640cfad3d1d842a1bfb046bc0",
        "bytes": 1472,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 7,
        "operations": 27
    },
    "f11": {
        "sha256": "a1638bd684f3a53bd1242a4d944bf81d54a9f2856371bd17679e6d6b324bd84a",
        "bytes": 10412,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 23,
        "operations": 149
    },
    "f12": {
        "sha256": "38e7e40dc87c329ebf6a7bc535a67656e2f3ffbf54b8b542a582382d7e774b76",
        "bytes": 5370,
        "parameters": [
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 26,
        "operations": 82
    },
    "f13": {
        "sha256": "aa3eb9057df5ecd0a793d0f7e3b124b98f11788a38de9f381526578c14c7d950",
        "bytes": 2476,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 54
    },
    "f14": {
        "sha256": "278a04c05a92d455f434e5adbb09549c0ba30dcc48c66bfbb081895a53c9385b",
        "bytes": 5071,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 13,
        "operations": 104
    },
    "f15": {
        "sha256": "0cd70d4d20d3e9fc0b2ac0dc1d60e53c6094b6d0db464d46a57f0ff1b1fabba9",
        "bytes": 678,
        "parameters": [
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 17
    },
    "f16": {
        "sha256": "adb42d33cae3ec761e62e9aad36ee35bf1e502944a16e794f72b428d9aa3afd7",
        "bytes": 1351,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 29
    },
    "f17": {
        "sha256": "2d981d58b78f7d8e7eaa483248d2d139a20abb9f510b52808dd768bbb6038ee8",
        "bytes": 571,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 12
    },
    "f18": {
        "sha256": "c40e739b8622599cd17e623e720e0baaa16f3e2628c4d2b025748bdc43471191",
        "bytes": 555,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 12
    },
    "f19": {
        "sha256": "7aa568e3f9f24d916e4875cb437348e1f8e376c5c056ef0b3c44b97eb1abf920",
        "bytes": 3384,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 17,
        "operations": 53
    },
    "f20": {
        "sha256": "411461dac31239850da12fbaa57b294d4fd84c0a31f196bce393ce1c8aaf3c77",
        "bytes": 584,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 11
    },
    "f21": {
        "sha256": "80c2611d6a1449f00b079c96132dffdea230b47a0ce0e785924da89e2968f426",
        "bytes": 1614,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 5,
        "operations": 31
    },
    "f22": {
        "sha256": "381f96aeb53fd71cb6dfeac2d76079fb57fc43ced8fe228b8b21098e7a566745",
        "bytes": 2455,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 11,
        "operations": 40
    },
    "f23": {
        "sha256": "ba3da395ff8386c6eec2ed255f932d0efb24a1002b8c8bdb5c63a4127f5b7dcd",
        "bytes": 209,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 2
    },
    "f24": {
        "sha256": "b84bda174d7078161d9f5e2cdb799adfd9ce4e067bc6246e3df72819ef15a8c0",
        "bytes": 209,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 2
    },
    "f25": {
        "sha256": "df48eac910e91b6d41f421754d9439ff64bfed59d9912063e62a6de02e805652",
        "bytes": 1069,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 5,
        "operations": 18
    },
    "f26": {
        "sha256": "6e89170f75bea79b0aeb4ce2749b19af95bdaf5544c5cf32c5a19a90244b12ee",
        "bytes": 790,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 4,
        "operations": 14
    },
    "f27": {
        "sha256": "9ca925145453bc92e60517e3d36205fa32af738d17395de4951c14a4ee917d80",
        "bytes": 1347,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 7,
        "operations": 22
    },
    "f28": {
        "sha256": "a7806795adf7cd3cd366429d5afca54064ed2b9b5c2d72115a5c8a265ec0139b",
        "bytes": 384,
        "parameters": [
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 8
    },
    "f29": {
        "sha256": "b12b812fbc0c4af24ec7111f2e9c224ca6d6931d4c0450d16e194e6127ca5102",
        "bytes": 384,
        "parameters": [
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 8
    },
    "f30": {
        "sha256": "62cd9205030adae133adf5e43b59e9c21b3e24799e0b252be0b529fe29b9e48b",
        "bytes": 12495,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 38,
        "operations": 215
    },
    "f31": {
        "sha256": "762aa2db43ffeee7e2d0dff4dc557058429c7c50a7de7e5b0f1210a450dc0393",
        "bytes": 2716,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 8,
        "operations": 47
    },
    "f32": {
        "sha256": "19805a27b31eb23e63b393eeac4bb11172d9f514869f03d623cea50e3cdf53ea",
        "bytes": 737,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 5,
        "operations": 15
    },
    "f33": {
        "sha256": "26511e5378c6526941165488bb3b9dc80873cc8329aca1f2eedde5105bc6cd30",
        "bytes": 27328,
        "parameters": [
            "readbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 49,
        "operations": 584
    },
    "f34": {
        "sha256": "efbfcf49939ae352ee10d47fbdff690e9d418d93b18cdd4f2eaa65408d08897f",
        "bytes": 2943,
        "parameters": [
            "readbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 14,
        "operations": 30
    },
    "f35": {
        "sha256": "d5babe4d820731b017f5479c0c0a7fb52fcac03c8de83d1d02f5cec8bc13ee6e",
        "bytes": 608,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 11
    },
    "f36": {
        "sha256": "89966ad4a14411c6deffc2fe32fba4941f3bb02ef4c8230d16ce79b1b656f606",
        "bytes": 2265,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 62
    },
    "f37": {
        "sha256": "3898922bbb7b9025a33deaae6b28c367151a04a79f3ee395c94b695fb2c14b99",
        "bytes": 2170,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 59
    },
    "f38": {
        "sha256": "9f486c8c25dbc0ca42a0c319aead36e5d257949b792adfcf6d59cc512a63cb6f",
        "bytes": 1153,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 30
    },
    "f39": {
        "sha256": "1efb217133ad6e76722809d839ffbf3983265de11d4c0261410ab48876f59237",
        "bytes": 1050,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 27
    },
    "f40": {
        "sha256": "3aa847b645adb79db19e5d66363c9f3fd53723017497536180f5bb9b48594b03",
        "bytes": 687,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 13
    },
    "f41": {
        "sha256": "f68f45f66ca5a4ec4815d800bd67a5c789b721246c50e08c593e1ec65463d87f",
        "bytes": 4196,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 7,
        "operations": 83
    },
    "f42": {
        "sha256": "14f480d82ee46cee1241b097c6924e6e15e291b08b6ba45d9f89f688367ae924",
        "bytes": 584,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 4,
        "operations": 9
    },
    "f43": {
        "sha256": "aa7c6907226c25fe98987273389324e99d54088796abd7ed3a29aa7e3bd99dea",
        "bytes": 615,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 9
    },
    "f44": {
        "sha256": "3c004a18b42b3807b9edb3e4991bf7cf1490ac12c81d7300ff56cbf0ffdb5756",
        "bytes": 515,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 9
    },
    "f45": {
        "sha256": "ca6d83369d67fc3992a4ca4b43708ddddc80c947d81fb31a865893fed14a9ae5",
        "bytes": 3160,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 14,
        "operations": 47
    },
    "f46": {
        "sha256": "398677f9c52bc6e7f880f1c8a9f5bb7ea9b48af5a2a41d2ca98ae9f4c3e59bea",
        "bytes": 8021,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 21,
        "operations": 152
    },
    "f47": {
        "sha256": "ec4912fbc3dd261905df18eb4ac3b38c44c4644e0d649cd288700a7941a3d072",
        "bytes": 2698,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 9,
        "operations": 39
    },
    "f48": {
        "sha256": "830bdc7bfbfd277706a6c531e289ed37502dec5cf2eb110776329c21dc80ce9a",
        "bytes": 674,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 12
    },
    "f49": {
        "sha256": "eb2b0b6c3dea56e0352069a5631f1aa54a3575398e3b47a97aa00ee313ce68ef",
        "bytes": 16405,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 59,
        "operations": 196
    },
    "f50": {
        "sha256": "eb685681d4ab40e399d67cc55eea7300b99a1f08f3e2f31051c1cd1f1501fc88",
        "bytes": 783,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 7
    },
    "f51": {
        "sha256": "dd73caa8c6bc924bfbe1a9ad7aab6dd8f149b0d2ae0ce55a4befb992e5c1da00",
        "bytes": 1606,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 5,
        "operations": 36
    },
    "f52": {
        "sha256": "fc5e560a1ee8159d95d6178553772d6de11df47fa42233035562b616ae5cb761",
        "bytes": 1999,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 12,
        "operations": 33
    },
    "f53": {
        "sha256": "828048cb6b71bffcbe8ba5ab008d61da91be3bc90994c3817b572120cb0a16c2",
        "bytes": 1333,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 6,
        "operations": 26
    },
    "f54": {
        "sha256": "7d64ffff309e1f81d23f9c1ac1fb7c0d3a3458f7fa64ccfcfa67ce20397af89a",
        "bytes": 3631,
        "parameters": [
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 16,
        "operations": 70
    },
    "f55": {
        "sha256": "7700543df99f0386c3130bb4f3eb92bbe76c5c4434235db84f4c8423c5bed38f",
        "bytes": 1113,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 27
    },
    "f56": {
        "sha256": "46aad220cb3e61b58fa5e603078d340ede424d23dc31bc9d0a958cfd17dc4e2b",
        "bytes": 3330,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 16,
        "operations": 48
    },
    "f57": {
        "sha256": "2c2866d6611401449f9cf95b5f9c976fdcf091a76a2367f67d3ce28d82afee37",
        "bytes": 928,
        "parameters": [
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 6,
        "operations": 17
    },
    "f58": {
        "sha256": "6f5a1bc51f75ee3f96c9788e0d036e52fdc5c520208c339bd42c32c406e30c45",
        "bytes": 3948,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 20,
        "operations": 57
    },
    "f59": {
        "sha256": "ad4f0619ad99e9a719df7a7ebffbeed6a389b31b131e456df4a60e8887d84c09",
        "bytes": 13020,
        "parameters": [
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 37,
        "operations": 248
    },
    "f60": {
        "sha256": "0711de7963cf20b326695b593aadd2bb0811ea3ad6d432ee14a539265edcf663",
        "bytes": 896,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 6,
        "operations": 13
    },
    "f61": {
        "sha256": "c06ee7d9f0610006c81786798f5d33ccf04b36809e9f8029380313e3e7ed850f",
        "bytes": 10594,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 37,
        "operations": 184
    },
    "f62": {
        "sha256": "735b8f8075a7ec6a50ea7feca2fe2e8d8f70dee64efef29b2c16d6f079e67545",
        "bytes": 2141,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 14,
        "operations": 32
    },
    "f63": {
        "sha256": "a5c25163afffd18fd6ef9ed4d5afe35de495da793098f1df5e6bbdd2c87a6a56",
        "bytes": 1053,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 23
    },
    "f64": {
        "sha256": "22c71ed6b1b40882fa8a4cd832c35bd565b4e95a00cdd69c2767407cf740a1ea",
        "bytes": 1514,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 7,
        "operations": 30
    },
    "f65": {
        "sha256": "83d6faf596b07cd340659e1804dcfeb8ad6896c48f6c9c0d12fe3f3990441320",
        "bytes": 1309,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 8,
        "operations": 22
    },
    "f66": {
        "sha256": "14513eb99857c0bb87da0f1795654fd1c225e974ee8c07f75a7b66f20f487a07",
        "bytes": 330,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 8
    },
    "f67": {
        "sha256": "fb03835250bf7d0d333e383d19e986253f292c007dd789680e6034a8685f2070",
        "bytes": 329,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 8
    },
    "f68": {
        "sha256": "3c76b8a4eecd21d3d0992bd82cb636a7c8be7fff8b8f34fa6a18351ed6b754aa",
        "bytes": 3558,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 16,
        "operations": 64
    },
    "f69": {
        "sha256": "2e2817532d7588ab1a16f308a1a19c3167b0c2fa685964dc811396cd0a0af834",
        "bytes": 1633,
        "parameters": [
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 9,
        "operations": 31
    },
    "f70": {
        "sha256": "24027570537da72a3a99a46f13229cddab1198409ec9f57a9ecf225a3bdc204e",
        "bytes": 728,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 4,
        "operations": 11
    },
    "f71": {
        "sha256": "201d03c4d5ef1645f9f6b735a871776d4044b1052aa2f52015d9e42e023f973f",
        "bytes": 717,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 13
    },
    "f72": {
        "sha256": "868db8024d6d6f56bb6433112851d2778114b0eee4f0e1ecd821d3e8c52e4e53",
        "bytes": 398,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 6
    },
    "f73": {
        "sha256": "a303e3e68f6e21b3ba5d1107a551c5c11264d55cb93f0e2bdc8c0004a87770de",
        "bytes": 1152,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 5,
        "operations": 20
    },
    "f74": {
        "sha256": "78dd4f9d7be3d2269f638cd5d6228442cc64279acfb1d7a3d19aa4cae8cf08ad",
        "bytes": 3320,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 8,
        "operations": 53
    },
    "f75": {
        "sha256": "1c8014884c3cfe18440dfe94c0430227034a9e3a30e46470299d4cb3bf6635a6",
        "bytes": 565,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 11
    },
    "f76": {
        "sha256": "d6a19cd612e1947ad14caf1599abb5e77cf573b5bfca2af9ac9cee647dc1ab32",
        "bytes": 404,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 6
    },
    "f77": {
        "sha256": "7102691b50a5f2a7de0433320b16c712c9d75d8f7bb58ddd11c0a9252b4c0b91",
        "bytes": 7038,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 34,
        "operations": 91
    },
    "f78": {
        "sha256": "59702e01ea5fc6973cf5e63f2e2cbb81ef85f76cbacc7b889e2242813d2a0c04",
        "bytes": 3045,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 10,
        "operations": 59
    },
    "f79": {
        "sha256": "a38e6f430296670ebf3d0dadcf5fa2fa3de47ba1582f4f64121243a1e3d254e8",
        "bytes": 4675,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 96
    },
    "f80": {
        "sha256": "52057ac7634d99c253ae87fc7ac66f235ecc253967ee5a2fec22519dc1879f5b",
        "bytes": 513,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 10
    },
    "f81": {
        "sha256": "01bae6b03d8a2ee1d4028cba22a87dd8ebe1594a0ad161db4fa661c8c70d79d1",
        "bytes": 697,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 13
    },
    "f82": {
        "sha256": "5e945e8d70e3cb6f083e6075fb8031d4486ec606191002a422b10623bb50c600",
        "bytes": 851,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 16
    },
    "f83": {
        "sha256": "258d32eec395a00e12ae9a71d24cbfe7d3043d57fb68d1e4821bef906b3899b0",
        "bytes": 9307,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 36,
        "operations": 141
    },
    "f84": {
        "sha256": "8ef2672447230478343926362441304b85a33637d8104ec6f3e6a00f03e60bdb",
        "bytes": 1587,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 32
    },
    "f85": {
        "sha256": "37affb2cdc813be7de28fa681f726bcc75153fc5be03ca5e76bcdac0e1140bd0",
        "bytes": 1511,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 31
    },
    "f86": {
        "sha256": "a88a371f572dcaffa7b6d1a2a82e520cc66cb077b2dfa5b1154e2487d67750fd",
        "bytes": 1541,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 31
    },
    "f87": {
        "sha256": "eec24361dc696308bd077a8b5d94940b797783561ba6c706b3d5c165b081c78b",
        "bytes": 535,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 10
    },
    "f88": {
        "sha256": "19781c3d0a8fd10cd1fd5493c7c3eebdfef8ef6e313dd8101e01087cb12bbc32",
        "bytes": 388,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 7
    },
    "f89": {
        "sha256": "ea5c3b23eea9c14c26a93294856c501f11e623f4c67de548f34cb7084a3da868",
        "bytes": 1163,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 5,
        "operations": 18
    },
    "f90": {
        "sha256": "d13ee2e3ac9698ed54fba3ff866aede95ea6b0f00ad1714c78a459d447340663",
        "bytes": 2898,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 13,
        "operations": 51
    },
    "f91": {
        "sha256": "54fcf156f3f3b601db1dcae42988e7bf5e1b500f76b8dc4f94303c3958d2f6c7",
        "bytes": 744,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 16
    },
    "f92": {
        "sha256": "40d7bb075d182c9efc1229a2313fd4fc20e1888194e35854e0054dea97472a40",
        "bytes": 2162,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 9,
        "operations": 53
    },
    "f93": {
        "sha256": "3bccd4a51929ee2a551fa151bca58f224b93b91d12f5de45373a1dea0638c57c",
        "bytes": 4197,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 16,
        "operations": 70
    },
    "f94": {
        "sha256": "b918a86eb59886341aa6e6768af732616edfa9461a5731d6915af76c4d71bfe2",
        "bytes": 8776,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 28,
        "operations": 143
    },
    "f95": {
        "sha256": "bbab060ff53699b66c00951145e10d4121cc4d07fd61263a7a168fcc8258b93c",
        "bytes": 6570,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 22,
        "operations": 108
    },
    "f96": {
        "sha256": "9b77a9bd0e30e0943b53a500420d474dbb05d8dec4d60594a1c68fbca5030953",
        "bytes": 486,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 13
    },
    "f97": {
        "sha256": "3bfbcafa90be920e96040e9527dcc7c99565e47d8437e87a98a88947e6928a67",
        "bytes": 332,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 8
    },
    "f98": {
        "sha256": "5e2ebb36d0c333fed8c9bb89b68c642b55dd1dd74dcedf9dbba0c119588d10c0",
        "bytes": 430,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 11
    },
    "f99": {
        "sha256": "15deb0176747b803996ad1cb074c357b208df67ab72b8b0400b60f3c9180dc21",
        "bytes": 778,
        "parameters": [
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 22
    },
    "f100": {
        "sha256": "1d3c9f9af31d837756206a97ad451a0b6653ebd7a6fff00d156e6918db143bbd",
        "bytes": 3943,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 23,
        "operations": 58
    },
    "f101": {
        "sha256": "fbc9627de47a344f5f82765f023ccbd64e471edef7bd8d93fd849db9c265e369",
        "bytes": 6257,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 23,
        "operations": 102
    },
    "f102": {
        "sha256": "2a73cacad8134da6e96d5317a6ee152f6722693486a96344d6756f62d346972f",
        "bytes": 984,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 19
    },
    "f103": {
        "sha256": "4a8b9f5638825c00b6b3e942d726b2b847cb688cc98252b323c751453b1d5086",
        "bytes": 6550,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 21,
        "operations": 108
    },
    "f104": {
        "sha256": "5df0caa338c6b16f9ed594b66f11cb679be35162545353cd93e4c174e30e17c2",
        "bytes": 2061,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 10,
        "operations": 41
    },
    "f105": {
        "sha256": "d190adf2e0f1410580b501db476a5bf7ec5560eb375d992efbfc9011bbc56c50",
        "bytes": 1977,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 9,
        "operations": 40
    },
    "f106": {
        "sha256": "efe3c18caf7b2726274f8a93d03604d65136c833fe84bfe938d3135ef1de6f4c",
        "bytes": 1712,
        "parameters": [
            "mutbuf",
            "u64",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 7,
        "operations": 31
    },
    "f107": {
        "sha256": "b1d0aa2804b6b5277c06696796397e42133ca24764c3b0dca5278bf84199ee0a",
        "bytes": 9194,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 1,
        "operations": 199
    },
    "f108": {
        "sha256": "d906f1fea15ae0adbaa8845d6b593f1412b1a6931a10daef69ca7489246a0ed4",
        "bytes": 715,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 12
    },
    "f109": {
        "sha256": "984ae81c6839ee28b0777623093989f4f3617700fd005aa2f983bbf6f10e8000",
        "bytes": 1053,
        "parameters": [
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 22
    },
    "f110": {
        "sha256": "d54e7a14f4b615ce056eae4be9b1153fdcc71a3c89c10c8786c2856041405c23",
        "bytes": 293,
        "parameters": [
            "bool",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 3,
        "operations": 2
    },
    "f111": {
        "sha256": "ad2503215653ca96b83c690da42d5385856dcb3d532b68fc8609a96f4eff542b",
        "bytes": 3778,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 11,
        "operations": 76
    },
    "f112": {
        "sha256": "7c7fdd92a5e913a5d3b92486f21085d74bd8f202f08e08210a40dc5cacfabb7d",
        "bytes": 1754,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 8,
        "operations": 29
    },
    "f113": {
        "sha256": "ba48d822a4bb1bdfde20ffbaa03df4733764e01476d9632fcc25c6e4096693d0",
        "bytes": 1589,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 9,
        "operations": 17
    },
    "f114": {
        "sha256": "9a73abf2be7f01b4179cace0919c4b9e21dcd05b6a43fe74ace3e05109465aed",
        "bytes": 5429,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 21,
        "operations": 99
    },
    "f115": {
        "sha256": "cef875a96a9d404ef0b398d76af3ffc6700fa13a52cb8457ce93e4e2f16a0cc5",
        "bytes": 2686,
        "parameters": [
            "readbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 13,
        "operations": 49
    },
    "f116": {
        "sha256": "68bc8286dac4edf78daf119c15c0c720bfb21102ca3d9da9acec58eb8c09863d",
        "bytes": 4007,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 14,
        "operations": 78
    },
    "f117": {
        "sha256": "eb8925197a7776493d58468a38f0bbc28c088e5ab420da0e9742906edf19e6f1",
        "bytes": 2081,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 13,
        "operations": 32
    },
    "f118": {
        "sha256": "63a786e0a87cbb350fddeebd1735a26a3f1c8029f085ebb46189a435e864d09b",
        "bytes": 2768,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 11,
        "operations": 52
    },
    "f119": {
        "sha256": "fdd7853a1dcaac148983e3c6ab0a466666e774d629f65573e44bd65da4881bf3",
        "bytes": 6905,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 23,
        "operations": 78
    },
    "f120": {
        "sha256": "a617e3ee0264386f44bc9bd738d81b7ea1fa2a3a1fc63606b00976cc81c25780",
        "bytes": 6168,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 24,
        "operations": 112
    },
    "f121": {
        "sha256": "36161d46dc67382be4d54b9f01dab04cc5ad30f7fdd5c3ee8bb3a26605f86cf4",
        "bytes": 5668,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 21,
        "operations": 101
    },
    "f122": {
        "sha256": "7aa3ad26e09cb4ed06ae3a9864680730652c7c23cf4d08c6dbddf969395d0548",
        "bytes": 8038,
        "parameters": [
            "mutbuf",
            "mutbuf",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 21,
        "operations": 127
    },
    "f123": {
        "sha256": "e834565499242f6f085ffb40e36491e40223cac2304e9fd2bd18e8c26a455724",
        "bytes": 10845,
        "parameters": [
            "readbuf",
            "mutbuf",
            "mutbuf"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 21,
        "operations": 178
    },
    "f124": {
        "sha256": "92f311f6f49a0ee5a22fd2d55d48821be40cc108763d47b7494f1c5a1901bbe9",
        "bytes": 5964,
        "parameters": [
            "readbuf",
            "u64",
            "u64"
        ],
        "returns": [
            "u64"
        ],
        "entry": "b0",
        "blocks": 27,
        "operations": 106
    }
}


def _function_span_index(raw):
    """Index original spans without hiding overlapping declarations by name."""
    spans, end_by_name = {}, {}
    body = re.compile(rb'(?ms)^fn [^\n]*\n.*?^end\n')
    for header in re.finditer(rb'(?m)^fn ([^(\n]+)\(', raw):
        name, start = header.group(1), header.start()
        if start < end_by_name.get(name, 0):
            continue
        match = body.match(raw, start)
        if match is not None:
            spans.setdefault(name, []).append(match)
            end_by_name[name] = match.end()
    return spans


def _original():
    raw = COMPILER_SOURCE.read_bytes()
    if len(raw) != 466227 or sha256(raw).hexdigest() != COMPILER_SOURCE_SHA256:
        raise ValueError('the exact original full compiler source changed')
    checked, original = _assemble_program_data(raw)
    functions = original['functions']
    if (original['schema'] != 'hepta.hia.program.v8'
            or original['module'] != 'selfhost' or 'exports' in original
            or [fn['name'] for fn in functions] != list(FUNCTIONS)):
        raise ValueError('original full compiler header/function order changed')
    by_name = {fn['name']: fn for fn in functions}
    spans = {}
    indexed_spans = _function_span_index(raw)
    for name, expected in FUNCTIONS.items():
        matches = indexed_spans.get(name.encode(), ())
        if (len(matches) != 1 or len(matches[0].group()) != expected['bytes']
                or sha256(matches[0].group()).hexdigest() != expected['sha256']):
            raise ValueError('original full compiler function span changed')
        fn = by_name[name]
        if ([param['type'] for param in fn['params']] != expected['parameters']
                or fn['returns'] != expected['returns']
                or fn['effects'] != ['read', 'write', 'trap'] or fn['entry'] != expected['entry']
                or len(fn['blocks']) != expected['blocks']
                or sum(len(block['ops']) for block in fn['blocks']) != expected['operations']):
            raise ValueError('original formal order, result, effect or CFG changed')
        spans[name] = {'original_name': name, 'source_text': matches[0].group().decode('ascii'),
                       'source_bytes': expected['bytes'], 'source_sha256': expected['sha256']}
    if (len(functions) != 125 or sum(len(fn['blocks']) for fn in functions) != 1470
            or sum(len(block['ops']) for fn in functions for block in fn['blocks']) != 8136
            or count_nodes(original) > 262144):
        raise ValueError('full compiler exceeds or differs from unchanged structural limits')
    return raw, checked, original, by_name, spans


def _calls(fn):
    return tuple(dict.fromkeys(op['attrs']['function']
                              for block in fn['blocks'] for op in block['ops']
                              if op['op'] == 'call'))


def _compiler_resource_workspace_snapshot(*, entry='f0'):
    if type(entry) is not str or entry != 'f0':
        raise ValueError('this exact full-source fixture selects only original f0')
    raw, checked, original, by_name, spans = _original()
    calls, self_calls = [], []
    for fn in original['functions']:
        for block in fn['blocks']:
            for index, op in enumerate(block['ops']):
                if op['op'] != 'call':
                    continue
                target = op['attrs']['function']
                calls.append({'caller': fn['name'], 'block': block['id'], 'target': target})
                if target == fn['name']:
                    if (fn['name'] != 'f45' or block['id'] != 'b10'
                            or index != len(block['ops']) - 1 or len(op['out']) != 1
                            or block['term'] != {'op': 'ret', 'values': [op['out'][0]['name']]}):
                        raise ValueError('original direct-self-tail shape changed')
                    self_calls.append(calls[-1])
    if len(self_calls) != 1 or len(calls) != 1849:
        raise ValueError('original call inventory changed')
    order, active, done = [], set(), set()

    def visit(name):
        if name not in by_name or name in active:
            raise ValueError('original full closure has a non-self cycle or missing body')
        if name in done:
            return
        active.add(name)
        for target in _calls(by_name[name]):
            if target != name:
                visit(target)
        active.remove(name)
        done.add(name)
        order.append(name)

    visit('f0')
    if done != set(FUNCTIONS):
        raise ValueError('original f0 no longer reaches all125 exact functions')
    # as_dict() returned this call's fresh private tree; the inventory and
    # closure walks above only read it. Keep the independent second admission
    # below, without copying that same unescaped tree a second time.
    core = original
    if verify_program(core).canonical_bytes != checked.canonical_bytes:
        raise ValueError('whole private Core changed during workspace construction')
    workspace = {
        'schema': WORKSPACE_SCHEMA, 'entry': core['module'],
        'modules': [{'core': core, 'exports': ['f0'], 'imports': []}],
    }
    wire = bounded_json_wire(workspace, 8 << 20)
    provenance = {
        'schema': 'hepta.audit.real-compiler-full-resource.v2',
        'compiler_source_path': 'tests/fixtures/hia_selfhost_original_afe63724.hepta',
        'compiler_origin_revision': '1f42d962952a9ab76ac9d09be453d074e587b7fb',
        'compiler_origin_path': 'examples/hia_bootstrap/selfhost.hepta',
        'compiler_source_bytes': len(raw), 'compiler_source_sha256': COMPILER_SOURCE_SHA256,
        'whole_original_core_sha256': checked.sha256,
        'original_functions': spans, 'original_bodies_and_declarations_preserved': True,
        'new_HIA_function_bodies': [], 'function_dependency_postorder_without_self': order,
        'module_count': 1, 'local_function_count': 125, 'import_declaration_count': 0,
        'function_source_order': list(FUNCTIONS), 'calls': calls, 'direct_self_tail_calls': self_calls,
        'functions': 125, 'blocks': 1470, 'operations': 8136,
        'workspace_sha256': sha256(wire).hexdigest(), 'workspace_bytes': len(wire),
        'logical_entry_source_name': 'f0', 'entry_parameters': ['readbuf', 'mutbuf', 'mutbuf'],
        'entry_returns': ['u32'], 'declared_effects_preserved': ['read', 'write', 'trap'],
        'resource_module_ABI_new_not_HIA_language': True,
        'original_HIA_bodies_already_existed': True,
        'public_boolean_input_qualified': False,
        'pointer_ownership_established': False, 'executed': False,
        'whole_f0_execution_or_bootstrap_qualified': False,
        'general_call_recursion_admitted': False,
        'mutation_semantics': 'ordered-byte-stores-with-exact-prefix-on-later-trap',
    }
    return workspace, provenance, wire


def compiler_resource_workspace(*, entry='f0'):
    """Return this call's fresh workspace and provenance through the original API."""
    workspace, provenance, _wire = _compiler_resource_workspace_snapshot(entry=entry)
    return workspace, provenance


def compiler_resource_workspace_wire(*, entry='f0'):
    """Return the immutable wire already produced by this call's full reconstruction.

    Both original Core admissions and all pinned source/span checks still run.
    The wire is representation only: no cached admission, image or ownership is
    accepted or returned. Each invocation constructs its own complete snapshot.
    """
    _workspace, provenance, wire = _compiler_resource_workspace_snapshot(entry=entry)
    return wire, provenance
