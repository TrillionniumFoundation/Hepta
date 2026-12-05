"""Author the explicitly qualified current toolchain pins in retained release DAGs.

This is a development source author, never an installed release coordinator.
The native owner still interprets HIASTD01 and executes every original node.
The profile is based on complete native reconstruction: 21 modules compiled
twice, the whole source compiler rebuilt byte-for-byte, both authenticated kit
frames, and the unchanged Value product. It is not an installation receipt.

Only the enumerated typed constant/slice fields may change. Complete old and
current graph hashes bind both endpoints. Source captures, operations, handles,
node order, all business pins and the original receipt bytes remain fixed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "selfhost-word-read-v1"
SELFHOST_SOURCE = "examples/hia_bootstrap/selfhost.hepta"

# BEGIN QUALIFIED PROFILE
TOOLCHAIN_PINS = {
    'compiler_original': (
        (813129, '494833999e25ac74ea6ad1de41235c01bfa036951f212604026cb8be686c78af'),
        (818691, 'affc4abc4b4ce0415406bce1268169bbed0f619b99d276e7b3e5713b4f95c8cb'),
    ),
    'compiler_previous': (
        (814475, 'd3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073'),
        (818691, 'affc4abc4b4ce0415406bce1268169bbed0f619b99d276e7b3e5713b4f95c8cb'),
    ),
    'kit_composer': (
        (796132, '68f3086de87e964ba93f0d070976f672e7066a4b736cf6575f2c7fa708496ef7'),
        (800348, 'fe02abff84778eea54710a414954095ab67683639142254be81fdd04a13d7dc0'),
    ),
    'selfhost_flat': (
        (641344, 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'),
        (645560, '0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'),
    ),
    'selfhost_source': (
        (474960, '4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359'),
        (474309, '658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e'),
    ),
    'small_kit_body': (
        (698613, '6294787f6b3a54e049d3a937da67ccbaead07e9ab3859d0dfff7c8e57340cc05'),
        (702829, 'dbf6b4ba0ef62ceafd3dab5c6c503f92d305331ef1ae5bef5e67f85a749f4d97'),
    ),
    'small_kit_frame': (
        (698677, 'aefc9320a1f934d6ab5e9572d916357f2f56e94173bf6e4961b1f5f5cecfbb9b'),
        (702893, '1b9a3fe7b05e1222dae30b7ea7c9680d2db2acf1962854871ec06ad3e7800ebe'),
    ),
    'wide_kit_body': (
        (696871, 'b6b97858d1f6a6b4c17d02d8c0a71b2bfc889e97ec0fca32bcfc2f68d391dba8'),
        (701087, 'ba8d728cd835c72184d55e9efffd02275624c7180f6516c4510cc9f4a6131653'),
    ),
}

RECIPE_PROFILES = {
    'examples/hia_bootstrap/release_stage_background_core.hiastd': {
        'old': (176889, 'e1b5e10bff9ae929f220e197716ad19c847a0f2d3c09b69e1b4eaab0ab13bff9'),
        'current': (176889, '305363b432f948a57fb8f79824305fc8d28a93ad88613c8828211d7fa0b398e1'),
        'nodes': 3135,
        'publications': 2,
        'changes': (
            (687, 472, 'compiler_previous', 'bytes'),
            (690, 474, 'compiler_previous', 'sha256'),
            (1909, 1284, 'selfhost_source', 'bytes'),
            (1912, 1286, 'selfhost_source', 'sha256'),
            (1915, 1288, 'selfhost_flat', 'bytes'),
            (1918, 1290, 'selfhost_flat', 'sha256'),
            (2224, 2012, 'small_kit_body', 'framed_bytes'),
            (2226, 2013, 'small_kit_body', 'body_slice'),
            (2228, 1349, 'small_kit_body', 'bytes'),
            (2231, 1351, 'small_kit_body', 'sha256'),
            (2234, 2015, 'wide_kit_body', 'framed_bytes'),
            (2236, 2016, 'wide_kit_body', 'body_slice'),
            (2238, 1353, 'wide_kit_body', 'bytes'),
            (2241, 1355, 'wide_kit_body', 'sha256'),
        ),
        'receipts': (
            'docs/HIA_BACKGROUND_FINAL_NATIVE_RELEASE_CONSTRUCTION.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_background_rank.hiastd': {
        'old': (53297, 'e965ef45158ca5d9417bdaa035bd0cce187508da8cc0072bee60cfa22dac976b'),
        'current': (53297, '4ec8cbb24fff0c10f42517bdf595827ea4eb99a7d8422f36e1545f80e2125dbb'),
        'nodes': 936,
        'publications': 2,
        'changes': (
            (225, 156, 'compiler_previous', 'bytes'),
            (228, 158, 'compiler_previous', 'sha256'),
            (591, 400, 'selfhost_source', 'bytes'),
            (594, 402, 'selfhost_source', 'sha256'),
            (597, 404, 'selfhost_flat', 'bytes'),
            (600, 406, 'selfhost_flat', 'sha256'),
            (812, 588, 'small_kit_body', 'framed_bytes'),
            (814, 589, 'small_kit_body', 'body_slice'),
            (816, 505, 'small_kit_body', 'bytes'),
            (819, 507, 'small_kit_body', 'sha256'),
            (822, 591, 'wide_kit_body', 'framed_bytes'),
            (824, 592, 'wide_kit_body', 'body_slice'),
            (826, 509, 'wide_kit_body', 'bytes'),
            (829, 511, 'wide_kit_body', 'sha256'),
        ),
        'receipts': (
            'docs/HIA_BACKGROUND_FINAL_NATIVE_RELEASE_CONSTRUCTION.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_future.hiastd': {
        'old': (63370, '8c3ca182ef18830960ff2d84ea50742adfbdfe21ca6e9d3b6403f556c4a63e46'),
        'current': (63370, '0d5a509018a9d28d16f6fa3ba8f34274321da658573e1ed5028bed3f221b8193'),
        'nodes': 1075,
        'publications': 7,
        'changes': (
            (283, 196, 'compiler_original', 'sha256'),
            (286, 198, 'compiler_original', 'bytes'),
            (429, 296, 'selfhost_source', 'sha256'),
            (882, 576, 'selfhost_flat', 'sha256'),
            (885, 578, 'selfhost_source', 'bytes'),
            (888, 580, 'selfhost_flat', 'bytes'),
            (935, 609, 'small_kit_frame', 'sha256'),
            (938, 611, 'small_kit_body', 'framed_bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_FUTURE_RELEASE_BUILD.json',
            'docs/HIA_NATIVE_FUTURE_RESOURCE_INTEGRATION_QUALIFICATION.json',
            'docs/HIA_NATIVE_FUTURE_RESOURCE_RETIREMENT_QUALIFICATION.json',
            'docs/HIA_NATIVE_VALUE_RESOURCE_QUALIFICATION.json',
            'docs/HIA_PUBLICATION_CANCELLATION_NATIVE.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_generation_frontend.hiastd': {
        'old': (42724, '5c1c07bb105d31ad9175f4666e2547bfa325941b25d61ec521743708a432167b'),
        'current': (42724, '0bf5232fb03e67295219a376aac9790f8833c8f19fa15520b8cf41c1ca397111'),
        'nodes': 755,
        'publications': 1,
        'changes': (
            (171, 120, 'compiler_previous', 'sha256'),
            (174, 122, 'compiler_previous', 'bytes'),
            (178, 125, 'selfhost_flat', 'sha256'),
            (181, 127, 'selfhost_flat', 'bytes'),
            (448, 305, 'selfhost_source', 'sha256'),
            (451, 307, 'selfhost_source', 'bytes'),
            (523, 520, 'small_kit_body', 'framed_bytes'),
            (525, 521, 'small_kit_body', 'body_slice'),
            (527, 355, 'small_kit_body', 'sha256'),
            (530, 357, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_GENERATION_FRONTEND_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_generation_lease.hiastd': {
        'old': (86499, '40a71c687b24c342366db6258c27229e2ef7f45f85f1d871dc4e9314ed81fc95'),
        'current': (86499, 'eb9ee9aac1ae73fc02b7965e8d7faf5227a348e087d84fd0e50d838776bf5c52'),
        'nodes': 1488,
        'publications': 3,
        'changes': (
            (365, 252, 'compiler_original', 'sha256'),
            (368, 254, 'compiler_original', 'bytes'),
            (983, 664, 'selfhost_source', 'sha256'),
            (986, 666, 'selfhost_source', 'bytes'),
            (989, 668, 'selfhost_flat', 'sha256'),
            (992, 670, 'selfhost_flat', 'bytes'),
            (1388, 873, 'small_kit_body', 'framed_bytes'),
            (1390, 874, 'small_kit_body', 'body_slice'),
            (1392, 876, 'small_kit_body', 'sha256'),
            (1395, 878, 'small_kit_body', 'bytes'),
            (1398, 880, 'wide_kit_body', 'framed_bytes'),
            (1400, 881, 'wide_kit_body', 'body_slice'),
            (1402, 883, 'wide_kit_body', 'sha256'),
            (1405, 885, 'wide_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_GENERATION_LEASE_OWNER_QUALIFICATION.json',
            'docs/HIA_NATIVE_FUTURE_RELEASE_BUILD.json',
            'docs/HIA_NATIVE_GENERATION_LEASE_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_generation_prepare.hiastd': {
        'old': (44769, 'cd9ff459339b454309c14c93c1e610ec1afc6803e42d88b9faaadb9635f58022'),
        'current': (44769, '37be6e7391b80b0daf0ff2ba1bdfce8dc0b552e190dff7738eaa3f09982d3b0c'),
        'nodes': 768,
        'publications': 1,
        'changes': (
            (231, 160, 'compiler_previous', 'sha256'),
            (234, 162, 'compiler_previous', 'bytes'),
            (238, 165, 'selfhost_flat', 'sha256'),
            (241, 167, 'selfhost_flat', 'bytes'),
            (616, 417, 'selfhost_source', 'sha256'),
            (619, 419, 'selfhost_source', 'bytes'),
            (703, 520, 'small_kit_body', 'framed_bytes'),
            (705, 521, 'small_kit_body', 'body_slice'),
            (707, 475, 'small_kit_body', 'sha256'),
            (710, 477, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_GENERATION_PREPARE_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_generation_root.hiastd': {
        'old': (107716, '4ba8a91569b165127654278c21e9763058eb97bae708ee5b42f2475cd43b1abb'),
        'current': (107716, '07d8710f6b0a767aa4bfb5e2ee1feefc06c4d4494aeef5952892625140d25ddf'),
        'nodes': 1867,
        'publications': 1,
        'changes': (
            (479, 332, 'compiler_previous', 'sha256'),
            (482, 334, 'compiler_previous', 'bytes'),
            (486, 337, 'selfhost_flat', 'sha256'),
            (489, 339, 'selfhost_flat', 'bytes'),
            (1212, 821, 'selfhost_source', 'sha256'),
            (1215, 823, 'selfhost_source', 'bytes'),
            (1463, 1284, 'small_kit_body', 'framed_bytes'),
            (1465, 1285, 'small_kit_body', 'body_slice'),
            (1467, 1001, 'small_kit_body', 'sha256'),
            (1470, 1003, 'small_kit_body', 'bytes'),
            (1486, 1287, 'wide_kit_body', 'framed_bytes'),
            (1488, 1288, 'wide_kit_body', 'body_slice'),
            (1490, 1013, 'wide_kit_body', 'sha256'),
            (1493, 1015, 'wide_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json',
            'docs/HIA_NATIVE_GENERATION_ROOT_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_generation_sidecar.hiastd': {
        'old': (71117, 'e0e5d77934c9dcddfe55245bf918c9b09a8096603fc2e64f07ceff64cc5b38a5'),
        'current': (71117, 'f7f0a3fd983154f05b080049db5ea38f9055fc3d36650e212bcea12df486b79f'),
        'nodes': 1250,
        'publications': 1,
        'changes': (
            (289, 200, 'compiler_previous', 'sha256'),
            (292, 202, 'compiler_previous', 'bytes'),
            (296, 205, 'selfhost_flat', 'sha256'),
            (299, 207, 'selfhost_flat', 'bytes'),
            (410, 281, 'selfhost_source', 'sha256'),
            (413, 283, 'selfhost_source', 'bytes'),
            (861, 853, 'small_kit_body', 'framed_bytes'),
            (863, 854, 'small_kit_body', 'body_slice'),
            (865, 581, 'small_kit_body', 'sha256'),
            (868, 583, 'small_kit_body', 'bytes'),
            (884, 856, 'wide_kit_body', 'framed_bytes'),
            (886, 857, 'wide_kit_body', 'body_slice'),
            (888, 593, 'wide_kit_body', 'sha256'),
            (891, 595, 'wide_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_GENERATION_CANONICAL_SIDECAR_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_llvm_budget.hiastd': {
        'old': (24371, 'b61e03c25851d2568d183bfcb9732fef83c06e11447572ac1c4fa5c9154f48b4'),
        'current': (24371, '24fade4817d8f31b376fee405a9cc54fc9b7d21daf7910590f22570c2cb48123'),
        'nodes': 427,
        'publications': 1,
        'changes': (
            (101, 72, 'compiler_previous', 'sha256'),
            (104, 74, 'compiler_previous', 'bytes'),
            (239, 164, 'selfhost_source', 'sha256'),
            (242, 166, 'selfhost_source', 'bytes'),
            (245, 168, 'selfhost_flat', 'sha256'),
            (248, 170, 'selfhost_flat', 'bytes'),
            (347, 274, 'small_kit_body', 'framed_bytes'),
            (349, 275, 'small_kit_body', 'body_slice'),
            (351, 217, 'small_kit_body', 'sha256'),
            (354, 219, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_PROGRAM_LLVM_BUDGET_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_llvm_engine.hiastd': {
        'old': (26156, '87e2fed5e3e1c0303b6a86608be44bf9cd55b598bc43a6e96a0699812eb98ac2'),
        'current': (26156, '9f90dd350309df3d36d8f6a48d81545197da264701cf34de43fad3b3c3fdc797'),
        'nodes': 458,
        'publications': 1,
        'changes': (
            (119, 84, 'compiler_previous', 'sha256'),
            (122, 86, 'compiler_previous', 'bytes'),
            (293, 200, 'selfhost_source', 'sha256'),
            (296, 202, 'selfhost_source', 'bytes'),
            (299, 204, 'selfhost_flat', 'sha256'),
            (302, 206, 'selfhost_flat', 'bytes'),
            (399, 288, 'small_kit_body', 'framed_bytes'),
            (401, 289, 'small_kit_body', 'body_slice'),
            (403, 247, 'small_kit_body', 'sha256'),
            (406, 249, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_LLVM_ENGINE_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_llvm_public.hiastd': {
        'old': (96804, 'e667acc1648f50e7207e8849e69f0013769b7f687f548e377fabaaaa0e312984'),
        'current': (96804, '7b833b465b9c4f62603a9c951b69754b7139886864dcc32ff12cc37c7bf320f9'),
        'nodes': 1650,
        'publications': 1,
        'changes': (
            (441, 304, 'compiler_previous', 'sha256'),
            (444, 306, 'compiler_previous', 'bytes'),
            (1215, 820, 'selfhost_source', 'sha256'),
            (1218, 822, 'selfhost_source', 'bytes'),
            (1221, 824, 'selfhost_flat', 'sha256'),
            (1224, 826, 'selfhost_flat', 'bytes'),
            (1575, 1135, 'small_kit_body', 'framed_bytes'),
            (1577, 1136, 'small_kit_body', 'body_slice'),
            (1579, 1083, 'small_kit_body', 'sha256'),
            (1582, 1085, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_PROGRAM_LLVM_PUBLIC_DEPOT_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_proof.hiastd': {
        'old': (53715, 'bb828c4dc06cb62df8a398fa8e0372be484b53e0b9d275fe219d180892189488'),
        'current': (53715, 'bb5d0b6431402bc262ec996c43ed6d2611af5ed34c2b14bad88c1ee3a00d656d'),
        'nodes': 935,
        'publications': 4,
        'changes': (
            (241, 168, 'compiler_previous', 'bytes'),
            (244, 170, 'compiler_previous', 'sha256'),
            (643, 436, 'selfhost_source', 'bytes'),
            (646, 438, 'selfhost_source', 'sha256'),
            (649, 440, 'selfhost_flat', 'bytes'),
            (652, 442, 'selfhost_flat', 'sha256'),
            (816, 503, 'small_kit_body', 'framed_bytes'),
            (818, 504, 'small_kit_body', 'body_slice'),
            (820, 506, 'small_kit_body', 'bytes'),
            (823, 508, 'small_kit_body', 'sha256'),
            (826, 510, 'wide_kit_body', 'framed_bytes'),
            (828, 511, 'wide_kit_body', 'body_slice'),
            (830, 513, 'wide_kit_body', 'bytes'),
            (833, 515, 'wide_kit_body', 'sha256'),
        ),
        'receipts': (
            'docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_service_slot_lease.hiastd': {
        'old': (42168, '5cec5d8ed7bcc45c2396dd785e07bed5c1f96320af6c355a818f0a74b1638ee7'),
        'current': (42168, 'fe89d7be7b35450ae2e29abecc36acda62f0b9525ba6e9f19d7917ef29de1918'),
        'nodes': 521,
        'publications': 6,
        'changes': (
            (112, 79, 'selfhost_source', 'sha256'),
            (115, 81, 'selfhost_source', 'bytes'),
            (118, 83, 'selfhost_flat', 'sha256'),
            (121, 85, 'selfhost_flat', 'bytes'),
            (355, 245, 'small_kit_body', 'framed_bytes'),
            (357, 246, 'small_kit_body', 'body_slice'),
            (359, 248, 'small_kit_body', 'sha256'),
            (362, 250, 'small_kit_body', 'bytes'),
            (368, 254, 'small_kit_frame', 'sha256'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_SERVICE_SLOT_LEASE_CALL.json',
            'docs/HIA_NATIVE_SERVICE_SLOT_LEASE_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_service_slot_lease_entry.hiastd': {
        'old': (30307, '3d590268884596e4bc7726e4bcb8378394027aaa01e2e2d57131f6cfc149b495'),
        'current': (30307, '214d22a2150abd2110404a91d8920d4a328bd34b18ee0b482c469937a19f6c67'),
        'nodes': 371,
        'publications': 5,
        'changes': (
            (90, 63, 'selfhost_source', 'sha256'),
            (93, 65, 'selfhost_source', 'bytes'),
            (96, 67, 'selfhost_flat', 'sha256'),
            (99, 69, 'selfhost_flat', 'bytes'),
            (258, 176, 'small_kit_frame', 'sha256'),
            (261, 178, 'small_kit_body', 'framed_bytes'),
            (263, 179, 'small_kit_body', 'body_slice'),
            (265, 181, 'small_kit_body', 'sha256'),
            (268, 183, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_SERVICE_SLOT_LEASE_ENTRY_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_value.hiastd': {
        'old': (29267, 'cc0c1a478573cfe08565069a6596ac1d942eceffce6c1482c77062665f6e7260'),
        'current': (29267, 'ccc7f974f9a2fee79ace018e6c00b60689764ec131be8e2f15af8ccfa3d21e40'),
        'nodes': 501,
        'publications': 1,
        'changes': (
            (137, 96, 'compiler_previous', 'sha256'),
            (140, 98, 'compiler_previous', 'bytes'),
            (347, 236, 'selfhost_source', 'sha256'),
            (350, 238, 'selfhost_source', 'bytes'),
            (353, 240, 'selfhost_flat', 'sha256'),
            (356, 242, 'selfhost_flat', 'bytes'),
            (459, 312, 'small_kit_body', 'framed_bytes'),
            (461, 313, 'small_kit_body', 'body_slice'),
            (463, 283, 'small_kit_body', 'sha256'),
            (466, 285, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_VALUE_RELEASE_BUILD.json',
        ),
    },
    'examples/hia_bootstrap/release_stage_value_extension.hiastd': {
        'old': (37499, '079c56dc26856c182c603428a4d0c683ce0168f4686e44ff102a020890125c69'),
        'current': (37499, '59f7142368b0477393c95f44a6bc95dfac3fe3347eb136fa41c7dba5305b2c91'),
        'nodes': 650,
        'publications': 1,
        'changes': (
            (171, 120, 'compiler_previous', 'sha256'),
            (174, 122, 'compiler_previous', 'bytes'),
            (249, 172, 'selfhost_source', 'sha256'),
            (252, 174, 'selfhost_source', 'bytes'),
            (255, 176, 'selfhost_flat', 'sha256'),
            (258, 178, 'selfhost_flat', 'bytes'),
            (571, 409, 'small_kit_body', 'framed_bytes'),
            (573, 410, 'small_kit_body', 'body_slice'),
            (575, 353, 'small_kit_body', 'sha256'),
            (578, 355, 'small_kit_body', 'bytes'),
        ),
        'receipts': (
            'docs/HIA_NATIVE_VALUE_EXTENSION_RELEASE_BUILD.json',
        ),
    },
}

FROZEN_RECEIPTS = {
    'docs/HIA_BACKGROUND_FINAL_NATIVE_RELEASE_CONSTRUCTION.json':
        (548389, '5ea43d79a45dfb3cfc4f2f56f6f6846c1c84665386b7eaec63d247e41deb56e7'),
    'docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json':
        (97135, '1125c22648288ff05e0a6e29af788c525f74a98fc1949c69cc996b6a79015e05'),
    'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json':
        (3370, '1b3e771b90eb4489dd968eb2fd06b6b105ca7afbbd5c98dc21b57d25c796a78a'),
    'docs/HIA_GENERATION_LEASE_OWNER_QUALIFICATION.json':
        (116109, '91b5b49f9bd5864f0b0e1e97be7e34bac268fc599670654a2cd6cdcf37b04817'),
    'docs/HIA_NATIVE_FUTURE_RELEASE_BUILD.json':
        (35042, '2874e0e85c663a651a99deda34fc5973baec71e7ad76d0dc9482bbcfb649b1be'),
    'docs/HIA_NATIVE_FUTURE_RESOURCE_INTEGRATION_QUALIFICATION.json':
        (69010, 'ca6f594d39974c267bf3b18fcdb9ec7eb9033f3d8e456a8d77f4b09a03136a61'),
    'docs/HIA_NATIVE_FUTURE_RESOURCE_RETIREMENT_QUALIFICATION.json':
        (66825, 'c2483fd66891cbd81128a03edb4a25f696109e3713d252b01f60fe872737d924'),
    'docs/HIA_NATIVE_GENERATION_CANONICAL_SIDECAR_RELEASE_BUILD.json':
        (252158, 'cad8a06f55d68600f37eb544923f104b317bbb5832ca2167a3ca5a6dfde3b33b'),
    'docs/HIA_NATIVE_GENERATION_FRONTEND_RELEASE_BUILD.json':
        (105368, '3bc96d018fb3dbf24a8a775c4b5c0ed6d4ea74ad0b80a078de71b89fe6d2e669'),
    'docs/HIA_NATIVE_GENERATION_LEASE_RELEASE_BUILD.json':
        (36926, 'e0c6f18801f436137c28266609072fc8eadd2379ef5868683e5d4bce32ef87d4'),
    'docs/HIA_NATIVE_GENERATION_PREPARE_RELEASE_BUILD.json':
        (46547, '541c8378dfc210aa0e2c9ac16de63e7873d2fed99880c509b5b20ef93742ec68'),
    'docs/HIA_NATIVE_GENERATION_ROOT_RELEASE_BUILD.json':
        (127611, 'd5810cb3f51e4849a798df2d898a073b0a7717b9c7c16cc93c34064c7c837fe8'),
    'docs/HIA_NATIVE_LLVM_ENGINE_RELEASE_BUILD.json':
        (12583, '8fd5c3b0c87e4c1e7fcf3e230629bdc354d0e79c651c91da1ea6afe51a795abd'),
    'docs/HIA_NATIVE_PROGRAM_LLVM_BUDGET_RELEASE_BUILD.json':
        (12111, 'b1e082bfd5ca0b5f79e47e600336917462c190077cb9e1de7bd73ac2741b9c4c'),
    'docs/HIA_NATIVE_PROGRAM_LLVM_PUBLIC_DEPOT_RELEASE_BUILD.json':
        (172217, '06e1a32d354b9763dc38b15738e6d1e57d160e8ce2297b9f3c3f212ee98462b4'),
    'docs/HIA_NATIVE_SERVICE_SLOT_LEASE_CALL.json':
        (8785, 'bd7966c644d31cebbb24a868b8e998d42398782da6ee60cbcb635bfeb2cf6745'),
    'docs/HIA_NATIVE_SERVICE_SLOT_LEASE_ENTRY_RELEASE_BUILD.json':
        (29427, 'd240816e92ddbbf58cb6981d79ae595f5c769a6c6931f65a4275a74b5ada4ef7'),
    'docs/HIA_NATIVE_SERVICE_SLOT_LEASE_RELEASE_BUILD.json':
        (45106, '508978445d7bb7592c6ea6bcb0f0f07b13dd18fd4824ed7e3a3a3f330cc33fbe'),
    'docs/HIA_NATIVE_VALUE_EXTENSION_RELEASE_BUILD.json':
        (22532, 'a74d1fe6356234167243b94227fcd2d9cb961f24c610f2d1b7c9d8587ef25db1'),
    'docs/HIA_NATIVE_VALUE_RELEASE_BUILD.json':
        (17861, 'c49663b6bf704c89f72a0b5a3788869cdd2b2e9755370932d9fd28b68d28eaad'),
    'docs/HIA_NATIVE_VALUE_RESOURCE_QUALIFICATION.json':
        (155014, '2866afb51e8a8b73bcb13419ca5c891eb9ba5d32de3af7af852048c12dc53867'),
    'docs/HIA_PUBLICATION_CANCELLATION_NATIVE.json':
        (10160, 'c17e6b697c125c70440f4c2def8b02a521dfe6debe423a5dfdd37f5445a26135'),
}
# END QUALIFIED PROFILE


def _identity(raw):
    return len(raw), hashlib.sha256(raw).hexdigest()


def _profile_entry(recipe_path, profile):
    if type(profile) is not str or profile != PROFILE:
        raise ValueError("unqualified current construction profile")
    if type(recipe_path) is not str or recipe_path not in RECIPE_PROFILES:
        raise ValueError("unqualified current construction recipe path")
    return RECIPE_PROFILES[recipe_path]


def current_construction_pin(role, historical, *, source_path=None, profile=PROFILE):
    """Return one measured identity only for its exact historical role."""
    if type(profile) is not str or profile != PROFILE:
        raise ValueError("unqualified current construction profile")
    if type(role) is not str or role not in TOOLCHAIN_PINS:
        raise ValueError("unqualified current construction role")
    required_path = SELFHOST_SOURCE if role in ("selfhost_source", "selfhost_flat") else None
    if source_path != required_path:
        raise ValueError("unqualified current construction source path")
    if (type(historical) is not dict or set(historical) != {"bytes", "sha256"}
            or type(historical["bytes"]) is not int
            or type(historical["sha256"]) is not str):
        raise ValueError("malformed historical construction identity")
    previous, current = TOOLCHAIN_PINS[role]
    if (historical["bytes"], historical["sha256"]) != previous:
        raise ValueError("unqualified historical construction identity")
    return {"bytes": current[0], "sha256": current[1]}


def _decode(raw):
    if type(raw) is not bytes or len(raw) < 24:
        raise ValueError("malformed construction recipe")
    magic, count, published = struct.unpack_from("<8s2Q", raw)
    if magic != b"HIASTD01" or not 0 < count <= 8192 or published > count:
        raise ValueError("malformed construction recipe header")
    at, nodes = 24, []
    for _ in range(count):
        if at + 32 > len(raw):
            raise ValueError("truncated construction recipe node")
        operation, identity, argc, size = struct.unpack_from("<4Q", raw, at)
        at += 32
        if argc > (len(raw) - at) // 8:
            raise ValueError("truncated construction recipe arguments")
        args = struct.unpack_from("<" + "Q" * argc, raw, at)
        at += argc * 8
        if size > len(raw) - at:
            raise ValueError("truncated construction recipe payload")
        nodes.append((operation, identity, args, raw[at:at + size]))
        at += size
    if at != len(raw) or sum(node[0] == 7 for node in nodes) != published:
        raise ValueError("construction recipe extent or publication mismatch")
    return published, nodes


def _encode(published, nodes):
    out = bytearray(struct.pack("<8s2Q", b"HIASTD01", len(nodes), published))
    for operation, identity, args, payload in nodes:
        out += struct.pack("<4Q", operation, identity, len(args), len(payload))
        out += struct.pack("<" + "Q" * len(args), *args) + payload
    return bytes(out)


def _changed_node(node, change, *, reverse):
    _, expected_handle, role, field = change
    operation, identity, args, payload = node
    if identity != expected_handle:
        raise ValueError("construction profile handle mismatch")
    previous, current = TOOLCHAIN_PINS[role]
    before, after = (current, previous) if reverse else (previous, current)
    if field == "body_slice":
        if operation != 15 or len(args) != 3 or args[1:] != (0, before[0]) or payload:
            raise ValueError("construction profile slice mismatch")
        return operation, identity, (args[0], 0, after[0]), payload
    if operation != 12 or args:
        raise ValueError("construction profile literal mismatch")
    if field == "sha256":
        old_value, new_value = bytes.fromhex(before[1]), bytes.fromhex(after[1])
    elif field in ("bytes", "framed_bytes"):
        footer = 64 if field == "framed_bytes" else 0
        old_value = struct.pack("<Q", before[0] + footer)
        new_value = struct.pack("<Q", after[0] + footer)
    else:
        raise ValueError("unqualified construction profile field")
    if payload != old_value:
        raise ValueError("construction profile literal identity mismatch")
    return operation, identity, args, new_value


def transform_construction_recipe(raw, *, recipe_path, profile=PROFILE, reverse=False):
    """Map a complete qualified old/current pair without accepting partial edits."""
    entry = _profile_entry(recipe_path, profile)
    if type(raw) is not bytes or type(reverse) is not bool:
        raise ValueError("malformed current construction request")
    source, target = (entry["current"], entry["old"]) if reverse else (entry["old"], entry["current"])
    identity = _identity(raw)
    if identity == target:
        return raw
    if identity != source:
        raise ValueError("unqualified complete construction recipe identity")
    published, nodes = _decode(raw)
    if (len(nodes), published) != (entry["nodes"], entry["publications"]):
        raise ValueError("construction recipe graph shape mismatch")
    changes = entry["changes"]
    if len({change[0] for change in changes}) != len(changes):
        raise ValueError("duplicate construction profile node")
    for change in changes:
        nodes[change[0]] = _changed_node(nodes[change[0]], change, reverse=reverse)
    result = _encode(published, nodes)
    if _identity(result) != target:
        raise ValueError("current construction profile output identity mismatch")
    return result


def _validate_inputs(root, entry):
    if _identity((root / SELFHOST_SOURCE).read_bytes()) != TOOLCHAIN_PINS["selfhost_source"][1]:
        raise ValueError("current selfhost construction source identity mismatch")
    for path in entry["receipts"]:
        if _identity((root / path).read_bytes()) != FROZEN_RECEIPTS[path]:
            raise ValueError("frozen construction receipt identity mismatch: " + path)


def bind_current_construction_profile(
        recipe, *, recipe_path, receipt_path, receipt_bytes, root, profile=PROFILE):
    """Apply the qualified profile after the original author finishes its graph."""
    entry = _profile_entry(recipe_path, profile)
    if (type(receipt_path) is not str or receipt_path not in entry["receipts"]
            or type(receipt_bytes) is not bytes
            or _identity(receipt_bytes) != FROZEN_RECEIPTS[receipt_path]):
        raise ValueError("unqualified frozen construction receipt")
    root = Path(root)
    _validate_inputs(root, entry)
    if (root / receipt_path).read_bytes() != receipt_bytes:
        raise ValueError("frozen construction receipt changed during authoring")
    raw = transform_construction_recipe(
        recipe.binary(), recipe_path=recipe_path, profile=profile)
    published, nodes = _decode(raw)
    if published != len(recipe.published):
        raise ValueError("construction author publication mismatch")
    recipe.nodes[:] = nodes
    # Every replacement keeps its old handle. Keep the author's literal cache
    # consistent as well; graph construction itself has already finished.
    if hasattr(recipe, "constants"):
        recipe.constants = {
            payload: identity for operation, identity, args, payload in nodes
            if operation == 12
        }
    return recipe


def author_current_recipes(root=ROOT, *, write=False, profile=PROFILE):
    """Validate the entire set before writing any updated source recipe."""
    if type(write) is not bool:
        raise ValueError("malformed construction author mode")
    root = Path(root)
    prepared = []
    for path, entry in RECIPE_PROFILES.items():
        _profile_entry(path, profile)
        _validate_inputs(root, entry)
        old = (root / path).read_bytes()
        current = transform_construction_recipe(old, recipe_path=path, profile=profile)
        prepared.append((path, old, current))
    # A moved source tree or concurrently changed receipt is not a new profile.
    for path, old, current in prepared:
        _validate_inputs(root, RECIPE_PROFILES[path])
        if (root / path).read_bytes() != old:
            raise ValueError("construction recipe changed during authoring: " + path)
        if not write and old != current:
            raise ValueError("current construction recipe has not been authored: " + path)
    if write:
        for path, old, current in prepared:
            if old != current:
                (root / path).write_bytes(current)
    return [
        {"path": path, "bytes": len(current), "sha256": hashlib.sha256(current).hexdigest()}
        for path, old, current in prepared
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true",
                        help="author the complete qualified current recipe source set")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps({
        "profile": PROFILE,
        "scope": "development-source-author; no installation qualification",
        "recipes": author_current_recipes(args.root, write=args.write),
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
