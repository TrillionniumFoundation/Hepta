"""Data-only, exact compiler rebinding for fourteen retained native release DAGs.

The old plans remain the structural authority: the complete reverse projection
must reproduce each original byte and SHA256. This does not qualify a release.
New product identities come from an explicit native construction profile; no
historical build receipt is rewritten or treated as a current execution.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.hia_selfhost_compiler_profiles import LINE_SCAN, compiler_profile

ROOT=Path(__file__).resolve().parents[1]
PROFILE="native-release-selfhost-line-scan-v1"
METADATA="docs/HIA_NATIVE_RELEASE_COMPILER_BINDINGS.json"
PLANS={
  "value": {
    "bytes": 29267,
    "sha256": "cc0c1a478573cfe08565069a6596ac1d942eceffce6c1482c77062665f6e7260",
    "nodes": 501,
    "publications": 1
  },
  "value_extension": {
    "bytes": 37499,
    "sha256": "079c56dc26856c182c603428a4d0c683ce0168f4686e44ff102a020890125c69",
    "nodes": 650,
    "publications": 1
  },
  "llvm_engine": {
    "bytes": 26156,
    "sha256": "87e2fed5e3e1c0303b6a86608be44bf9cd55b598bc43a6e96a0699812eb98ac2",
    "nodes": 458,
    "publications": 1
  },
  "llvm_budget": {
    "bytes": 24371,
    "sha256": "b61e03c25851d2568d183bfcb9732fef83c06e11447572ac1c4fa5c9154f48b4",
    "nodes": 427,
    "publications": 1
  },
  "llvm_public": {
    "bytes": 96804,
    "sha256": "e667acc1648f50e7207e8849e69f0013769b7f687f548e377fabaaaa0e312984",
    "nodes": 1650,
    "publications": 1
  },
  "proof": {
    "bytes": 53715,
    "sha256": "bb828c4dc06cb62df8a398fa8e0372be484b53e0b9d275fe219d180892189488",
    "nodes": 935,
    "publications": 4
  },
  "background_core": {
    "bytes": 176889,
    "sha256": "e1b5e10bff9ae929f220e197716ad19c847a0f2d3c09b69e1b4eaab0ab13bff9",
    "nodes": 3135,
    "publications": 2
  },
  "background_rank": {
    "bytes": 53297,
    "sha256": "e965ef45158ca5d9417bdaa035bd0cce187508da8cc0072bee60cfa22dac976b",
    "nodes": 936,
    "publications": 2
  },
  "generation_sidecar": {
    "bytes": 71117,
    "sha256": "e0e5d77934c9dcddfe55245bf918c9b09a8096603fc2e64f07ceff64cc5b38a5",
    "nodes": 1250,
    "publications": 1
  },
  "generation_frontend": {
    "bytes": 42724,
    "sha256": "5c1c07bb105d31ad9175f4666e2547bfa325941b25d61ec521743708a432167b",
    "nodes": 755,
    "publications": 1
  },
  "generation_prepare": {
    "bytes": 44769,
    "sha256": "cd9ff459339b454309c14c93c1e610ec1afc6803e42d88b9faaadb9635f58022",
    "nodes": 768,
    "publications": 1
  },
  "generation_root": {
    "bytes": 107716,
    "sha256": "4ba8a91569b165127654278c21e9763058eb97bae708ee5b42f2475cd43b1abb",
    "nodes": 1867,
    "publications": 1
  },
  "service_slot_lease": {
    "bytes": 42168,
    "sha256": "5cec5d8ed7bcc45c2396dd785e07bed5c1f96320af6c355a818f0a74b1638ee7",
    "nodes": 521,
    "publications": 6
  },
  "service_slot_lease_entry": {
    "bytes": 30307,
    "sha256": "3d590268884596e4bc7726e4bcb8378394027aaa01e2e2d57131f6cfc149b495",
    "nodes": 371,
    "publications": 5
  }
}
LEGACY={
  "source_builder": {
    "bytes": 814475,
    "sha256": "d3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073"
  },
  "selfhost_source": {
    "bytes": 474960,
    "sha256": "4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"
  },
  "selfhost_flat": {
    "bytes": 641344,
    "sha256": "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
  },
  "small_kit_body": {
    "bytes": 698613,
    "sha256": "6294787f6b3a54e049d3a937da67ccbaead07e9ab3859d0dfff7c8e57340cc05"
  },
  "wide_kit_body": {
    "bytes": 696871,
    "sha256": "b6b97858d1f6a6b4c17d02d8c0a71b2bfc889e97ec0fca32bcfc2f68d391dba8"
  },
  "small_kit_frame": {
    "bytes": 698677,
    "sha256": "aefc9320a1f934d6ab5e9572d916357f2f56e94173bf6e4961b1f5f5cecfbb9b"
  },
  "wide_kit_frame": {
    "bytes": 696935
  },
  "small_kit_footer": {
    "hex": "f5a80a0000000000639900000000000040c9090000000000c94200000000000066010000000000004a02000000000000c4020000000000004849414b494d4731"
  }
}
CURRENT={
  "source_builder": {
    "bytes": 812797,
    "sha256": "6cd7d54def674af26ba3ddbb70c5233ace45e1567b708f6ef32e24f9916b13e3"
  },
  "selfhost_source": {
    "bytes": 474369,
    "sha256": "0b0ddafaa053e93023f7aafb91150c55ce3d242044c1a3add8e80f7559223315"
  },
  "selfhost_flat": {
    "bytes": 639666,
    "sha256": "d6e24541d0c922f2de424ed400e8540971d2d76c187410b6dfcbcf6a9896c60c"
  },
  "small_kit_body": {
    "bytes": 696935,
    "sha256": "23a81b915d9994610411e09bb1a7575df445445799ac51381c56bfb8b8dbbb62"
  },
  "wide_kit_body": {
    "bytes": 695193,
    "sha256": "c4ad8078e889a773744808a4f6016abf9738a341b88e4bf65cd05d79a1d7c561"
  },
  "small_kit_frame": {
    "bytes": 696999,
    "sha256": "c95ce794bc5dc3c27427be4c3342aebdc40202fee82215800ecbc6be5275b4e2"
  },
  "wide_kit_frame": {
    "bytes": 695257,
    "sha256": "02cb90a8f5602263baf8cdd8e7f5b9d96aa227e94d269d47aebb8efc4c6f79ec"
  },
  "small_kit_footer": {
    "hex": "67a20a00000000006399000000000000b2c2090000000000c94200000000000066010000000000004a02000000000000c4020000000000004849414b494d4731"
  }
}
SOURCE_INPUTS={
  "native_controller_filter_packer.hepta": {
    "bytes": 14276,
    "sha256": "acacededc72234b76ce53af79ee311d7cd86fda7216e62992653f6ef5263281d"
  },
  "native_filter_packer.hepta": {
    "bytes": 14265,
    "sha256": "63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d"
  },
  "selfhost.hepta": {
    "bytes": 474369,
    "sha256": "0b0ddafaa053e93023f7aafb91150c55ce3d242044c1a3add8e80f7559223315"
  },
  "source_build_packer.hepta": {
    "bytes": 23189,
    "sha256": "7e57561ac5623e662b86549bdcf02c673f1192aadedebb69a7344b0f51616d69"
  },
  "source_build_policy.hepta": {
    "bytes": 95089,
    "sha256": "bb056f13f14f74119fed56a553342c8f77eb1f2fc3b1f90c34f02ee7636f1d1f"
  },
  "source_native_filter_pack.hepta": {
    "bytes": 34539,
    "sha256": "970e4de3827db0631246415281fcd5a550461bb8cfebb003ffdf917b08d94d89"
  },
  "source_release_kit.hepta": {
    "bytes": 99472,
    "sha256": "c7f634307652438f8fa4ded55d6a16fd018adb74b77526de49bdfaefd21c962b"
  }
}
# These ten values were derived by executing the unchanged constructors with
# both explicit compiler profiles.  They are artifact identities, not test
# outcomes: the old and current sidecar each passed their complete fixed DAG.
# No other product guard is eligible for compiler rebinding.
DERIVED_GUARDS={
  "generation_root": [
    {
      "kind": "sha256",
      "literal_identity": 312,
      "literal_ordinal": 451,
      "measure_handle": 311,
      "measure_ordinal": 450,
      "new": "52e066197fcd5d13f188274bd3ca46d0c34cc5066178d6767da521028f6036d0",
      "new_target": {
        "bytes": 6222608,
        "sha256": "52e066197fcd5d13f188274bd3ca46d0c34cc5066178d6767da521028f6036d0"
      },
      "offset": 35550,
      "old": "0690e4a0d77467aca088cb66a803c2857f6c49a37032898a0cf7b82e8430b30b",
      "old_target": {
        "bytes": 6222608,
        "sha256": "0690e4a0d77467aca088cb66a803c2857f6c49a37032898a0cf7b82e8430b30b"
      },
      "target_handle": 310
    }
  ],
  "generation_sidecar": [
    {
      "kind": "sha256",
      "literal_identity": 689,
      "literal_ordinal": 1022,
      "measure_handle": 688,
      "measure_ordinal": 1021,
      "new": "df60a3b3854723f43944a2254f0f21917e244838d1cdd93f85731d4703aae0ad",
      "new_target": {
        "bytes": 908872,
        "sha256": "df60a3b3854723f43944a2254f0f21917e244838d1cdd93f85731d4703aae0ad"
      },
      "offset": 59601,
      "old": "350fae9984882520938b7bf4793d50a845f157df039d21eb7d14157129415875",
      "old_target": {
        "bytes": 910550,
        "sha256": "350fae9984882520938b7bf4793d50a845f157df039d21eb7d14157129415875"
      },
      "target_handle": 687
    },
    {
      "kind": "bytes",
      "literal_identity": 691,
      "literal_ordinal": 1025,
      "measure_handle": 690,
      "measure_ordinal": 1024,
      "new": "48de0d0000000000",
      "new_target": {
        "bytes": 908872,
        "sha256": "df60a3b3854723f43944a2254f0f21917e244838d1cdd93f85731d4703aae0ad"
      },
      "offset": 59753,
      "old": "d6e40d0000000000",
      "old_target": {
        "bytes": 910550,
        "sha256": "350fae9984882520938b7bf4793d50a845f157df039d21eb7d14157129415875"
      },
      "target_handle": 687
    },
    {
      "kind": "sha256",
      "literal_identity": 694,
      "literal_ordinal": 1029,
      "measure_handle": 693,
      "measure_ordinal": 1028,
      "new": "ce7db6ba1e1c64b8fa64f9ca185b276308f7e0316e7cfee5b7638feeab8e0473",
      "new_target": {
        "bytes": 909730,
        "sha256": "ce7db6ba1e1c64b8fa64f9ca185b276308f7e0316e7cfee5b7638feeab8e0473"
      },
      "offset": 59937,
      "old": "5c697d03e0f9308b3ca92052646b5dd7ec542610bcb1b7ff301c239da3b4dc64",
      "old_target": {
        "bytes": 911408,
        "sha256": "5c697d03e0f9308b3ca92052646b5dd7ec542610bcb1b7ff301c239da3b4dc64"
      },
      "target_handle": 692
    },
    {
      "kind": "bytes",
      "literal_identity": 696,
      "literal_ordinal": 1032,
      "measure_handle": 695,
      "measure_ordinal": 1031,
      "new": "a2e10d0000000000",
      "new_target": {
        "bytes": 909730,
        "sha256": "ce7db6ba1e1c64b8fa64f9ca185b276308f7e0316e7cfee5b7638feeab8e0473"
      },
      "offset": 60089,
      "old": "30e80d0000000000",
      "old_target": {
        "bytes": 911408,
        "sha256": "5c697d03e0f9308b3ca92052646b5dd7ec542610bcb1b7ff301c239da3b4dc64"
      },
      "target_handle": 692
    },
    {
      "kind": "sha256",
      "literal_identity": 833,
      "literal_ordinal": 1218,
      "measure_handle": 832,
      "measure_ordinal": 1217,
      "new": "7d7a05fc5ce8c3d8ced744024b9653ee24021cf72023759b13ff2035be0d8f08",
      "new_target": {
        "bytes": 6205747,
        "sha256": "7d7a05fc5ce8c3d8ced744024b9653ee24021cf72023759b13ff2035be0d8f08"
      },
      "offset": 69441,
      "old": "bcb7156dd00aa2328cddd994e8e70699b64900fea3edec0df93e6f31d47c21cf",
      "old_target": {
        "bytes": 6207425,
        "sha256": "bcb7156dd00aa2328cddd994e8e70699b64900fea3edec0df93e6f31d47c21cf"
      },
      "target_handle": 831
    },
    {
      "kind": "bytes",
      "literal_identity": 835,
      "literal_ordinal": 1221,
      "measure_handle": 834,
      "measure_ordinal": 1220,
      "new": "33b15e0000000000",
      "new_target": {
        "bytes": 6205747,
        "sha256": "7d7a05fc5ce8c3d8ced744024b9653ee24021cf72023759b13ff2035be0d8f08"
      },
      "offset": 69593,
      "old": "c1b75e0000000000",
      "old_target": {
        "bytes": 6207425,
        "sha256": "bcb7156dd00aa2328cddd994e8e70699b64900fea3edec0df93e6f31d47c21cf"
      },
      "target_handle": 831
    },
    {
      "kind": "sha256",
      "literal_identity": 838,
      "literal_ordinal": 1225,
      "measure_handle": 837,
      "measure_ordinal": 1224,
      "new": "1d72135af557af4b9184bf6b36a7626cf1138cee48065f3bd5df7be4902282e8",
      "new_target": {
        "bytes": 6212536,
        "sha256": "1d72135af557af4b9184bf6b36a7626cf1138cee48065f3bd5df7be4902282e8"
      },
      "offset": 69777,
      "old": "27438167eaf973e3f42235576fb3d92d4207e32d402fe9eb19e332cd0c90a6ab",
      "old_target": {
        "bytes": 6214200,
        "sha256": "27438167eaf973e3f42235576fb3d92d4207e32d402fe9eb19e332cd0c90a6ab"
      },
      "target_handle": 836
    },
    {
      "kind": "bytes",
      "literal_identity": 840,
      "literal_ordinal": 1228,
      "measure_handle": 839,
      "measure_ordinal": 1227,
      "new": "b8cb5e0000000000",
      "new_target": {
        "bytes": 6212536,
        "sha256": "1d72135af557af4b9184bf6b36a7626cf1138cee48065f3bd5df7be4902282e8"
      },
      "offset": 69929,
      "old": "38d25e0000000000",
      "old_target": {
        "bytes": 6214200,
        "sha256": "27438167eaf973e3f42235576fb3d92d4207e32d402fe9eb19e332cd0c90a6ab"
      },
      "target_handle": 836
    },
    {
      "kind": "sha256",
      "literal_identity": 843,
      "literal_ordinal": 1234,
      "measure_handle": 842,
      "measure_ordinal": 1233,
      "new": "52e066197fcd5d13f188274bd3ca46d0c34cc5066178d6767da521028f6036d0",
      "new_target": {
        "bytes": 6222608,
        "sha256": "52e066197fcd5d13f188274bd3ca46d0c34cc5066178d6767da521028f6036d0"
      },
      "offset": 70209,
      "old": "0690e4a0d77467aca088cb66a803c2857f6c49a37032898a0cf7b82e8430b30b",
      "old_target": {
        "bytes": 6222608,
        "sha256": "0690e4a0d77467aca088cb66a803c2857f6c49a37032898a0cf7b82e8430b30b"
      },
      "target_handle": 841
    }
  ]
}
DERIVED_TARGETS={
  "generation_root": {
    "310": {
      "role": "sidecar_shared_import",
      "node": {
        "args": [],
        "identity": 310,
        "op": 11,
        "ordinal": 449,
        "payload_hex": "6869612d67656e65726174696f6e2d736964656361722d636f6d706f6e656e742e736f"
      },
      "legacy": {
        "bytes": 6222608,
        "sha256": "0690e4a0d77467aca088cb66a803c2857f6c49a37032898a0cf7b82e8430b30b"
      },
      "current": {
        "bytes": 6222608,
        "sha256": "52e066197fcd5d13f188274bd3ca46d0c34cc5066178d6767da521028f6036d0"
      }
    }
  },
  "generation_sidecar": {
    "687": {
      "role": "compiler_wrapper_frame",
      "node": {
        "args": [
          685,
          262,
          270,
          278,
          285,
          686,
          76,
          78,
          75,
          96
        ],
        "identity": 687,
        "op": 16,
        "ordinal": 1020,
        "payload_hex": ""
      },
      "legacy": {
        "bytes": 910550,
        "sha256": "350fae9984882520938b7bf4793d50a845f157df039d21eb7d14157129415875"
      },
      "current": {
        "bytes": 908872,
        "sha256": "df60a3b3854723f43944a2254f0f21917e244838d1cdd93f85731d4703aae0ad"
      }
    },
    "692": {
      "role": "compiler_wrapper_flat",
      "node": {
        "args": [
          665,
          0,
          687
        ],
        "identity": 692,
        "op": 6,
        "ordinal": 1027,
        "payload_hex": ""
      },
      "legacy": {
        "bytes": 911408,
        "sha256": "5c697d03e0f9308b3ca92052646b5dd7ec542610bcb1b7ff301c239da3b4dc64"
      },
      "current": {
        "bytes": 909730,
        "sha256": "ce7db6ba1e1c64b8fa64f9ca185b276308f7e0316e7cfee5b7638feeab8e0473"
      }
    },
    "831": {
      "role": "sidecar_frame",
      "node": {
        "args": [
          830,
          380,
          695,
          739,
          468,
          214,
          222,
          452,
          230,
          238,
          246,
          508,
          254,
          751,
          762,
          773,
          785,
          828,
          1,
          69,
          692,
          736,
          43,
          45,
          27,
          20,
          22,
          21,
          23,
          72,
          73,
          748,
          759,
          770,
          782,
          825
        ],
        "identity": 831,
        "op": 16,
        "ordinal": 1216,
        "payload_hex": ""
      },
      "legacy": {
        "bytes": 6207425,
        "sha256": "bcb7156dd00aa2328cddd994e8e70699b64900fea3edec0df93e6f31d47c21cf"
      },
      "current": {
        "bytes": 6205747,
        "sha256": "7d7a05fc5ce8c3d8ced744024b9653ee24021cf72023759b13ff2035be0d8f08"
      }
    },
    "836": {
      "role": "sidecar_object",
      "node": {
        "args": [
          636,
          0,
          831
        ],
        "identity": 836,
        "op": 6,
        "ordinal": 1223,
        "payload_hex": ""
      },
      "legacy": {
        "bytes": 6214200,
        "sha256": "27438167eaf973e3f42235576fb3d92d4207e32d402fe9eb19e332cd0c90a6ab"
      },
      "current": {
        "bytes": 6212536,
        "sha256": "1d72135af557af4b9184bf6b36a7626cf1138cee48065f3bd5df7be4902282e8"
      }
    },
    "841": {
      "role": "sidecar_shared",
      "node": {
        "args": [
          658,
          0,
          836
        ],
        "identity": 841,
        "op": 6,
        "ordinal": 1232,
        "payload_hex": ""
      },
      "legacy": {
        "bytes": 6222608,
        "sha256": "0690e4a0d77467aca088cb66a803c2857f6c49a37032898a0cf7b82e8430b30b"
      },
      "current": {
        "bytes": 6222608,
        "sha256": "52e066197fcd5d13f188274bd3ca46d0c34cc5066178d6767da521028f6036d0"
      }
    }
  }
}
CONSTRUCTION_EVIDENCE={
    "legacy_compiler_and_kits":{"bytes":51312,"sha256":"d2d1ee721b2b61480c4aa2995e0ae7f414371e7a4a9961000ec9c146dc4f2764"},
    "current_compiler_and_kits":{"bytes":50996,"sha256":"44ecacf82a8bb205e07b20540cd116c272d201cf1f1e0bc589f3b3671d38a631"},
    "legacy_six_fixed_dags":{"bytes":530811,"sha256":"944957dc03dc64268ee02f0b60178f275c529567cd4f714ef5a1bb12d0523205"},
    "current_derived_construction":{"bytes":571684,"sha256":"a6719be3bea09956c0d42dfe34daedc5bdd85b01df49240eb0104bf4c382d16f"},
}
ALLOWED_OPS={1,2,3,4,6,7,8,11,12,13,15,16,17}
PROGRAMS="examples/hia_bootstrap/"

def require(ok, message):
    if not ok: raise ValueError(message)

def pin(raw):
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

@dataclass(frozen=True)
class Node:
    ordinal:int
    offset:int
    payload_offset:int
    operation:int
    identity:int
    args:tuple[int,...]
    payload:bytes

def parse(raw):
    require(type(raw) is bytes and len(raw)>=24,"release DAG needs complete bytes")
    magic,count,published=struct.unpack_from("<8s2Q",raw)
    require(magic==b"HIASTD01" and 0<count<=8192 and published<=count,"release DAG header")
    at=24; result=[]; definitions=set(); publications=0
    arities={1:1,2:1,3:1,4:3,6:3,7:2,8:2,11:0,12:0,13:1,15:3,17:1}
    for ordinal in range(count):
        require(at+32<=len(raw),"truncated release DAG node")
        op,identity,argc,size=struct.unpack_from("<4Q",raw,at)
        require(op in ALLOWED_OPS and argc<=132 and size<=1<<20,"unsupported release DAG node")
        require(op==16 and argc<=128 or op!=16 and argc==arities[op],"release DAG arity")
        po=at+32+argc*8;end=po+size
        require(end<=len(raw),"truncated release DAG arguments or payload")
        args=struct.unpack_from("<%dQ"%argc,raw,at+32)
        if op in (7,8):
            require(identity==0,"release DAG effect identity")
        else:
            require(0<identity<=2048 and identity not in definitions,"release DAG handle identity")
        dependencies=({1:(),2:args,3:args,4:args[:1],6:args[:1]+args[2:3],
                       7:args,8:args,11:(),12:(),13:args,15:args[:1],
                       16:args,17:args})[op]
        require(all(x in definitions or op==7 and x==0 for x in dependencies),"release DAG dependency")
        if identity:definitions.add(identity)
        if op==7:publications+=1
        result.append(Node(ordinal,at,po,op,identity,args,raw[po:end]));at=end
    require(at==len(raw) and publications==published,"release DAG EOF/publication count")
    return tuple(result)

def capture_entries(payload):
    require(len(payload)>=8,"capture inventory header")
    count=struct.unpack_from("<Q",payload)[0];require(0<count<=128,"capture inventory count")
    at=8;rows=[];aliases=set()
    for _ in range(count):
        require(at+16<=len(payload),"capture inventory truncated")
        n,p=struct.unpack_from("<2Q",payload,at);at+=16
        require(0<n<=127 and 0<p<=4096 and at+n+p<=len(payload),"capture inventory extent")
        alias=payload[at:at+n].decode("ascii");at+=n
        path=payload[at:at+p].decode("ascii");at+=p
        require(alias not in aliases and not path.startswith("/") and ".." not in path.split("/"),
                "capture inventory path or alias")
        aliases.add(alias);rows.append((alias,path))
    require(at==len(payload),"capture inventory EOF")
    return tuple(rows)

def kit_role(entries):
    expected_aliases=("source_build_policy.hepta","selfhost.hepta","source_build_packer.hepta")
    require(tuple(x[0] for x in entries)==expected_aliases,"compiler kit aliases or order")
    paths=tuple(x[1] for x in entries)
    require(paths[:2]==(PROGRAMS+"source_native_filter_pack.hepta",PROGRAMS+"selfhost.hepta"),
            "compiler kit source roles")
    if paths[2]==PROGRAMS+"native_filter_packer.hepta":return "small_kit_frame"
    if paths[2]==PROGRAMS+"native_controller_filter_packer.hepta":return "wide_kit_frame"
    raise ValueError("unknown compiler kit packer")

def binding_sites(raw):
    """Discover bindings from actual capture/import/measure/guard dependencies."""
    nodes=parse(raw); values={}; sites={}
    def bind(offset, old, new, node, role, kind):
        require(len(old)==len(new)>0 and raw[offset:offset+len(old)] in (old,new),
                "compiler binding differs from both explicit profiles")
        row={"offset":offset,"bytes":len(old),"old":old.hex(),"new":new.hex(),
             "ordinal":node.ordinal,"role":role,"kind":kind}
        require(offset not in sites or sites[offset]==row,"conflicting compiler binding")
        sites[offset]=row
    for node in nodes:
        op,a,p=node.operation,node.args,node.payload
        value=("opaque",)
        if op==1:value=("capture",capture_entries(p))
        elif op in (2,3):
            capture=values[a[0]]
            require(capture[0]=="capture","native compilation input is not a captured source inventory")
            value=(("compiled",capture[1]) if op==2 else ("kit",capture[1],kit_role(capture[1])))
        elif op==4:
            source=values[a[0]]
            require(source[0] in ("capture","compiled","kit") and a[1]<len(source[1]) and a[2]<=1,
                    "native source/image selection")
            require(a[2]==0 or source[0] in ("compiled","kit"),"uncompiled image selection")
            path=source[1][a[1]][1]
            value=("role",("selfhost_flat" if a[2] else "selfhost_source")) if path==PROGRAMS+"selfhost.hepta" else ("file",path,a[2])
        elif op==11:
            name=p.decode("ascii")
            if name=="hia-source-build":value=("role","source_builder")
            elif name=="selfhost.image.bin":value=("role","selfhost_flat")
        elif op==12:value=("literal",node)
        elif op in (13,17):
            target=values[a[0]]
            role=target[1] if target[0]=="role" else target[2] if target[0]=="kit" else None
            if role is not None:value=("measure",role,"sha256" if op==13 else "bytes")
        elif op==15:
            source=values[a[0]]
            if source[0]=="kit":
                role=source[2].replace("_frame","_body")
                if a[1]==0 and a[2] in (LEGACY[role]["bytes"],CURRENT[role]["bytes"]):
                    bind(node.offset+48,struct.pack("<Q",LEGACY[role]["bytes"]),
                         struct.pack("<Q",CURRENT[role]["bytes"]),node,role,"slice_extent")
                    value=("role",role)
                elif a[2]==64 and a[1] in (LEGACY[role]["bytes"],CURRENT[role]["bytes"]):
                    footer=source[2].replace("_frame","_footer")
                    require(footer in LEGACY and footer in CURRENT,"unregistered compiler kit footer")
                    bind(node.offset+40,struct.pack("<Q",LEGACY[role]["bytes"]),
                         struct.pack("<Q",CURRENT[role]["bytes"]),node,role,"footer_offset")
                    value=("footer",footer)
                else:
                    raise ValueError("compiler kit prefix/footer extent")
        elif op==8:
            left,right=values[a[0]],values[a[1]]
            if right[0] in ("measure","footer"):left,right=right,left
            if left[0]=="footer" and right[0]=="literal":
                role=left[1];literal=right[1]
                bind(literal.payload_offset,bytes.fromhex(LEGACY[role]["hex"]),
                     bytes.fromhex(CURRENT[role]["hex"]),literal,role,"footer")
            if left[0]=="measure" and right[0]=="literal":
                role,kind=left[1:];literal=right[1]
                require(kind in LEGACY[role],"unsupported compiler frame digest")
                old,new=LEGACY[role][kind],CURRENT[role][kind]
                old=struct.pack("<Q",old) if kind=="bytes" else bytes.fromhex(old)
                new=struct.pack("<Q",new) if kind=="bytes" else bytes.fromhex(new)
                bind(literal.payload_offset,old,new,literal,role,kind)
        if node.identity:values[node.identity]=value
    result=tuple(sites[k] for k in sorted(sites))
    require(result,"release DAG has no explicit compiler bindings")
    # Every occurrence of a former compiler digest must be a typed guarded literal.
    known={bytes.fromhex(row["sha256"]) for row in LEGACY.values() if "sha256" in row}
    accounted={row["offset"] for row in result if row["kind"]=="sha256"}
    require(all(node.payload_offset in accounted for node in nodes
                if node.operation==12 and node.payload in known),"unclassified legacy compiler digest")
    return result


def derived_binding_sites(raw,name):
    """Bind only the registered compiler wrapper and its sidecar consumers."""
    rows=DERIVED_GUARDS.get(name,())
    if not rows:return ()
    nodes=parse(raw);definitions={node.identity:node for node in nodes if node.identity}
    sites=[]
    for row in rows:
        literal=nodes[row["literal_ordinal"]]
        measure=nodes[row["measure_ordinal"]]
        target=definitions[row["target_handle"]]
        authority=DERIVED_TARGETS[name][str(row["target_handle"])]
        expected_node=authority["node"]
        require((target.ordinal,target.operation,target.identity,target.args,target.payload)==
                (expected_node["ordinal"],expected_node["op"],expected_node["identity"],
                 tuple(expected_node["args"]),bytes.fromhex(expected_node["payload_hex"])),
                "derived construction target or import differs")
        require(literal.operation==12 and literal.identity==row["literal_identity"]
                and literal.args==() and literal.payload_offset==row["offset"],
                "derived construction literal topology differs")
        require(measure.operation==(13 if row["kind"]=="sha256" else 17)
                and measure.identity==row["measure_handle"]
                and measure.args==(target.identity,),"derived construction measurement differs")
        old=bytes.fromhex(row["old"]);new=bytes.fromhex(row["new"])
        require(len(old)==len(new)==(32 if row["kind"]=="sha256" else 8)
                and old!=new and literal.payload in (old,new),"derived construction profile differs")
        for profile,identity,value in (("legacy",row["old_target"],old),("current",row["new_target"],new)):
            require(identity==authority[profile],"derived construction artifact identity differs")
            wanted=(bytes.fromhex(identity["sha256"]) if row["kind"]=="sha256"
                    else struct.pack("<Q",identity["bytes"]))
            require(value==wanted,"derived construction measure is not its artifact identity")
        equalities=0
        for consumer in nodes:
            args=consumer.args
            dependencies={2:args,3:args,4:args[:1],6:args[:1]+args[2:3],
                          7:args,8:args,13:args,15:args[:1],16:args,17:args}.get(consumer.operation,())
            if literal.identity not in dependencies:continue
            if consumer.operation==7:
                require(row["kind"]=="sha256" and args==(target.identity,literal.identity),
                        "derived publication must guard the identical artifact")
            else:
                require(consumer.operation==8,"derived identity cannot become a construction input")
                other=args[1] if args[0]==literal.identity else args[0]
                definition=definitions[other]
                require(definition.operation==measure.operation and definition.args==(target.identity,),
                        "derived literal guards an unrelated artifact")
                equalities+=1
        require(equalities>0,"derived identity has no fixed equality guard")
        sites.append({"offset":literal.payload_offset,"bytes":len(old),"old":old.hex(),"new":new.hex(),
                      "ordinal":literal.ordinal,"role":authority["role"],"kind":row["kind"],
                      "target_handle":target.identity,"measure_handle":measure.identity})
    require(len({row["offset"] for row in sites})==len(sites),"duplicate derived construction literal")
    return tuple(sites)

def projected(raw,name,*,profile=PROFILE):
    require(profile==PROFILE and name in PLANS,"unknown release compiler or plan profile")
    expected=PLANS[name]
    require(len(raw)==expected["bytes"],"retained release DAG extent differs")
    nodes=parse(raw)
    require(len(nodes)==expected["nodes"] and sum(x.operation==7 for x in nodes)==expected["publications"],
            "retained release DAG shape differs")
    sites=tuple(sorted(binding_sites(raw)+derived_binding_sites(raw,name),key=lambda row:row["offset"]))
    require(len({row["offset"] for row in sites})==len(sites),"overlapping direct and derived bindings")
    old=bytearray(raw);new=bytearray(raw)
    old_flags=[];new_flags=[]
    for row in sites:
        at=row["offset"];size=row["bytes"];before=bytes.fromhex(row["old"]);after=bytes.fromhex(row["new"])
        old_flags.append(raw[at:at+size]==before);new_flags.append(raw[at:at+size]==after)
        old[at:at+size]=before;new[at:at+size]=after
    require(all(old_flags) or all(new_flags),"mixed native compiler binding profiles")
    require(pin(bytes(old))=={"bytes":expected["bytes"],"sha256":expected["sha256"]},
            "full inverse release DAG differs from original authority")
    return bytes(new),bytes(old),sites

def verify_sources(root):
    for name,expected in SOURCE_INPUTS.items():
        require(pin((root/PROGRAMS/name).read_bytes())==expected,"current compiler source differs: "+name)
    compiler_profile((root/PROGRAMS/"selfhost.hepta").read_bytes(),expected=LINE_SCAN)

def render_all(root):
    verify_sources(root);outputs={};records={}
    for name in PLANS:
        path=PROGRAMS+"release_stage_"+name+".hiastd"
        current=(root/path).read_bytes();new,old,sites=projected(current,name)
        outputs[path]=new
        records[name]={"original":pin(old),"current":pin(new),"nodes":PLANS[name]["nodes"],
                       "publications":PLANS[name]["publications"],"bindings":list(sites),
                       "original_complete_inverse":True}
    return outputs,records


def metadata(records):
    """Deterministic source profile; execution qualification remains separate."""
    document={"schema":"hia.native-release-compiler-bindings.v1","profile":PROFILE,
              "selfhost_profile":LINE_SCAN,"source_inputs":SOURCE_INPUTS,
              "legacy_products":LEGACY,"current_products":CURRENT,
              "derived_guards":DERIVED_GUARDS,"derived_targets":DERIVED_TARGETS,
              "construction_evidence":CONSTRUCTION_EVIDENCE,
              "plans":records,"plan_count":14,"nodes":14224,"publications":28,
              "native_source_path_count":1882,"new_native_source_paths":0,
              "qualification_scope":"source_binding_only",
              "matching_cold_qualification":False,"whole_native_release":False,
              "historical_receipts_rewritten":False}
    return (json.dumps(document,sort_keys=True,indent=2)+"\n").encode()

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args(argv)
    require(args.check!=args.write,"choose exactly one of --check/--write")
    outputs,records=render_all(args.root)
    for path,raw in outputs.items():
        if args.check:require((args.root/path).read_bytes()==raw,"stale native release compiler profile: "+path)
        else:(args.root/path).write_bytes(raw)
    document=metadata(records)
    if args.check:require((args.root/METADATA).read_bytes()==document,"stale native release compiler metadata")
    else:(args.root/METADATA).write_bytes(document)
    print(json.dumps({"profile":PROFILE,"plans":len(records),"nodes":sum(x["nodes"] for x in records.values()),
                      "publications":sum(x["publications"] for x in records.values()),
                      "matching_cold_qualification":False,"whole_native_release":False},sort_keys=True))
    return 0

if __name__=="__main__":raise SystemExit(main())
