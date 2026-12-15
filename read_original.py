"""Read the fixed successful public-proof artifact; execute no native or repository code."""
from pathlib import Path, PurePosixPath
from hashlib import sha1, sha256
import base64, binascii, gzip, io, json, os, stat, struct, time, traceback
import urllib.parse, urllib.request, zipfile
OUT = Path(os.environ["HIA_READBACK_OUTPUT"]).absolute()
OUT.mkdir(parents=True, mode=0o700, exist_ok=False)
START = time.monotonic()
ARCHIVE = {"bytes": 95072138, "sha256": "139fdda56211919c1812cdec0e26f514f1e304c9cc1bb2f0f8b38717128f2234"}
INNER = {"bytes": 202672, "sha256": "33491bac260837ceb59d504a61d2b6414b553811b27305031439610d8567e0b3"}
SOURCE = {"bytes": 6512044, "sha256": "bdfc2d35a1b5f8f92e62eb11718c201ffef5234818908621736af512c2799f3a"}
COMPILER = {"bytes": 650214, "sha256": "66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a"}
BUILDER = {"bytes": 823345, "sha256": "5e1228727bb9e72077defc5b2bf8fe818b5440361e7b3442372a19bc0fe7b624"}
MODULES = ["examples/hia_bootstrap/bounded_unroll_interface.hepta","examples/hia_bootstrap/bounded_unroll_receipt.hepta","examples/hia_bootstrap/bounded_unroll_solver.hepta","examples/hia_bootstrap/bounded_unroll_transform.hepta","examples/hia_bootstrap/bounded_unroll_workflow.hepta","examples/hia_bootstrap/cnf.hepta","examples/hia_bootstrap/cold_sha256_alias_packer.hepta","examples/hia_bootstrap/proof_cold_sha256_nonalias.hepta","examples/hia_bootstrap/cold_sha256_stream.hepta","examples/hia_bootstrap/core_admission.hepta","examples/hia_bootstrap/evaluate_reference_wire.hepta","examples/hia_bootstrap/general_call_cnf.hepta","examples/hia_bootstrap/general_cnf.hepta","examples/hia_bootstrap/json_canonical.hepta","examples/hia_bootstrap/multiversion_prepare_process.hepta","examples/hia_bootstrap/multiversion_proof_graph.hepta","examples/hia_bootstrap/native_call_closure_graph.hepta","examples/hia_bootstrap/native_call_graph_linker.hepta","examples/hia_bootstrap/native_call_proof_packer.hepta","examples/hia_bootstrap/native_call_proof_policy.hepta","examples/hia_bootstrap/native_controller_filter_packer.hepta","examples/hia_bootstrap/native_filter_packer.hepta","examples/hia_bootstrap/native_public_call_proof_receipt.hepta","examples/hia_bootstrap/native_public_proof_json.hepta","examples/hia_bootstrap/native_public_proof_receipt.hepta","examples/hia_bootstrap/native_scalar_proof_hash.hepta","examples/hia_bootstrap/native_scalar_proof_packer.hepta","examples/hia_bootstrap/native_scalar_proof_policy.hepta","examples/hia_bootstrap/public_proof_facade.hepta","examples/hia_bootstrap/public_proof_facade_packer.hepta","examples/hia_bootstrap/public_proof_typed.hepta","examples/hia_bootstrap/public_proof_values.hepta","examples/hia_bootstrap/scalar_reference.hepta","examples/hia_bootstrap/selfhost.hepta","examples/hia_bootstrap/source_build_packer.hepta","examples/hia_bootstrap/source_native_filter_pack.hepta","examples/hia_bootstrap/source_release_kit.hepta"]
PREVIOUS = json.loads("{\"examples/hia_bootstrap/bounded_unroll_interface.hepta\":{\"source\":{\"bytes\":190265,\"sha256\":\"0ecb1cf323b87fe322dddb51cab4d2aa6a2c28c9623e711042f6a5d7ce2e5046\"},\"image\":{\"bytes\":274715,\"sha256\":\"8759eac5bb4d3ef05f809fc2fc86bef35f8e7ed3efb50b3ef476c323ee75c500\"}},\"examples/hia_bootstrap/bounded_unroll_receipt.hepta\":{\"source\":{\"bytes\":345980,\"sha256\":\"aec653959eac0d99ade2823ab08b98cb7555aa7db5bb35ff1c0e233baefa9ec3\"},\"image\":{\"bytes\":409140,\"sha256\":\"4bfdeaee5b8f597c447d595f039f062c6b7dfbf592d2ca32ae9e85c6b4deada3\"}},\"examples/hia_bootstrap/bounded_unroll_solver.hepta\":{\"source\":{\"bytes\":82467,\"sha256\":\"5eb6c5cf8162cf48ada2ff6e7248f2d993d4ddc8972c96ee0b345290f300b96f\"},\"image\":{\"bytes\":112252,\"sha256\":\"3a0986f5257a26670a06221aceb593bedd89c8d6065ce5a41bb45bee0e87e382\"}},\"examples/hia_bootstrap/bounded_unroll_transform.hepta\":{\"source\":{\"bytes\":308910,\"sha256\":\"87617c24c920fc5ae28d43eb11c103f982195d320611c8fed1839bceb8f08078\"},\"image\":{\"bytes\":448072,\"sha256\":\"a8036daa280f5a45080c0c2103bcb90b7702fd31b24fde7b32acea9d6323a902\"}},\"examples/hia_bootstrap/bounded_unroll_workflow.hepta\":{\"source\":{\"bytes\":112371,\"sha256\":\"f9e8ddd86bd252eb66f369b678f23fb7c5e493ed809525534cc1582196c3b581\"},\"image\":{\"bytes\":152890,\"sha256\":\"30bd353f0fd2756b0c5c75043a8f8afd7a9e49a70da6337b5c54516da0087493\"}},\"examples/hia_bootstrap/cnf.hepta\":{\"source\":{\"bytes\":464347,\"sha256\":\"35458bb2e81bb2262172b465db79626e6da871abf139107e8c6d18c1fdaf9e7c\"},\"image\":{\"bytes\":736246,\"sha256\":\"c08b868f02f1a8d679c06942bb720815328eb7bf12f835c927f081712f7f984a\"}},\"examples/hia_bootstrap/cold_sha256_alias_packer.hepta\":{\"source\":{\"bytes\":9032,\"sha256\":\"71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7\"},\"image\":{\"bytes\":7790,\"sha256\":\"b733b562ff7957cc29f84c5560a4451ce34d57718f71bc7323afc6704a9c158e\"}},\"examples/hia_bootstrap/proof_cold_sha256_nonalias.hepta\":{\"source\":{\"bytes\":54403,\"sha256\":\"3c46f59b647de5998f71e995c0496b110bf9138a50f6ade926f445a1345d4ce0\"},\"image\":{\"bytes\":49243,\"sha256\":\"b3732376a4037a5a648fc8c1233dd84dce8d9c8c516dd96c29ce5f0d1279d4ce\"}},\"examples/hia_bootstrap/cold_sha256_stream.hepta\":{\"source\":{\"bytes\":73499,\"sha256\":\"d2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f\"},\"image\":{\"bytes\":57792,\"sha256\":\"4241c180fa75f6f05db80f45bbb0e09a7e029fdec5735b0dc945f004e296b620\"}},\"examples/hia_bootstrap/core_admission.hepta\":{\"source\":{\"bytes\":448506,\"sha256\":\"4b6ccb348425daa48438c761fd412ada38d9adb191ba75211a4ce0670e5bd3b8\"},\"image\":{\"bytes\":561405,\"sha256\":\"3e9bde68624660d0266cafe29fb5d62428afd64b2b282958d82545fa19d232c9\"}},\"examples/hia_bootstrap/evaluate_reference_wire.hepta\":{\"source\":{\"bytes\":335455,\"sha256\":\"5523b76f7d33f6392a1e362d6cf23eb751cad3cc4f2111ee5e862a2c69f87489\"},\"image\":{\"bytes\":481770,\"sha256\":\"a673d1e7563a3a9d9c89206f557e2213e5583c4578cac7c2ebb8180010471327\"}},\"examples/hia_bootstrap/general_call_cnf.hepta\":{\"source\":{\"bytes\":416699,\"sha256\":\"75235b250357625c032f21e976b0c71f82da56686a66c30cdb1d6e0cd7c83a6e\"},\"image\":{\"bytes\":506208,\"sha256\":\"9881f2e28de2500899fc7a14b084f4744267cb38cfff826d3ddfc9ab18b1ffce\"}},\"examples/hia_bootstrap/general_cnf.hepta\":{\"source\":{\"bytes\":375940,\"sha256\":\"cfa0efc88f6ba4d27fb53786c1b0e7cb372051c85f41e5159af97bd21e66d404\"},\"image\":{\"bytes\":444795,\"sha256\":\"e6029f2fb7097cb8932a57b4aa393004b5e519fb70c25ac9412f7b2030085727\"}},\"examples/hia_bootstrap/json_canonical.hepta\":{\"source\":{\"bytes\":111109,\"sha256\":\"c224e05b5f57dae96cd7894438a5097f305a1420eccab035b6f4ee7824274064\"},\"image\":{\"bytes\":162062,\"sha256\":\"c094c139c627571180462cb4b4f529e9f75f3996cba2f0ac67ce1d18d412b935\"}},\"examples/hia_bootstrap/multiversion_prepare_process.hepta\":{\"source\":{\"bytes\":129245,\"sha256\":\"da2082de342ae77e36eb6c374c9c4d77160b6489b0e14fe24380b932c5860ec9\"},\"image\":{\"bytes\":179101,\"sha256\":\"4a99d033921f93314ac8c8c4519d019f10e1d2255c79034c0002b263eeb5368b\"}},\"examples/hia_bootstrap/multiversion_proof_graph.hepta\":{\"source\":{\"bytes\":227439,\"sha256\":\"11dac39ff134cb913f0b92ca7e3def515be9b53c6bedf1a141bd72dd2e758b9f\"},\"image\":{\"bytes\":321301,\"sha256\":\"3777bf0854b19ddd89dea9d0ac49102a4486cf2191f8c49d0d397e16c64aa3a7\"}},\"examples/hia_bootstrap/native_call_closure_graph.hepta\":{\"source\":{\"bytes\":265576,\"sha256\":\"6c0376ed7c77a53e408202a806c879e0d82a9b23d4bd6cf1f2580fe5a5103998\"},\"image\":{\"bytes\":354949,\"sha256\":\"7cbd688f224827b9a82adb2e6d63d6996803f8af470e4a4e654f7eb5f0649fc4\"}},\"examples/hia_bootstrap/native_call_graph_linker.hepta\":{\"source\":{\"bytes\":65596,\"sha256\":\"7c9fe8d29623d966f4c45ecf73fb7fe96051947311a47800b9fe687433813fbd\"},\"image\":{\"bytes\":100835,\"sha256\":\"7843033d79824032e44b6ea22e8fd57b02ea10e15a32a95ecb4540fa7964e4ca\"}},\"examples/hia_bootstrap/native_call_proof_packer.hepta\":{\"source\":{\"bytes\":26501,\"sha256\":\"cd7c8978dfba93b259ec659d9ec69ea9476411ef43ef7dfe5d559c7acfc70676\"},\"image\":{\"bytes\":31378,\"sha256\":\"2f8998c94bd2fb0e478fd509d4867236e2b02678a62fc48965a71f04774bab2d\"}},\"examples/hia_bootstrap/native_call_proof_policy.hepta\":{\"source\":{\"bytes\":425695,\"sha256\":\"29ea0ae86e834389770b3d0e39bdfe28d025fb3295fd96f3e63755e57e3b89b2\"},\"image\":{\"bytes\":470667,\"sha256\":\"d491cfc2dc35ad49fced7fc8894e07e40214e7a00522c6ab1f7cbb44d119507f\"}},\"examples/hia_bootstrap/native_controller_filter_packer.hepta\":{\"source\":{\"bytes\":14276,\"sha256\":\"acacededc72234b76ce53af79ee311d7cd86fda7216e62992653f6ef5263281d\"},\"image\":{\"bytes\":15355,\"sha256\":\"311389a39ab59bde422bf85181eeee0e4f2d72bce87355035304fb5a109b364a\"}},\"examples/hia_bootstrap/native_filter_packer.hepta\":{\"source\":{\"bytes\":14265,\"sha256\":\"63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d\"},\"image\":{\"bytes\":17097,\"sha256\":\"790847e70f63fa0d3af89571586be0dcb31d8ef3e97d384353d9a87995322eea\"}},\"examples/hia_bootstrap/native_public_call_proof_receipt.hepta\":{\"source\":{\"bytes\":445821,\"sha256\":\"a2dd83c120cead9e8b34fd5158cae72c1dd72f6a8ac08585d9a6b933871ce376\"},\"image\":{\"bytes\":521872,\"sha256\":\"06367c338a485bc7f172057c17f911297ac90dede5cb517cd3fdd32fdaf6c939\"}},\"examples/hia_bootstrap/native_public_proof_json.hepta\":{\"source\":{\"bytes\":93843,\"sha256\":\"acaf99643b90a2a9d6108d824c2e7f23263c870f25f6e21eca43aaf07a3f014e\"},\"image\":{\"bytes\":123595,\"sha256\":\"bbb894c08d02cff36080a8dfa3eb3c6846ac1aa2095eb2851414585fb45c4f04\"}},\"examples/hia_bootstrap/native_public_proof_receipt.hepta\":{\"source\":{\"bytes\":442692,\"sha256\":\"83c1681946cb16010a77ee8a17879cb689e52f456e314729e854f26f3abd8fe6\"},\"image\":{\"bytes\":513620,\"sha256\":\"9bd5cc7b00a04cd4710406951d8b07348d83832479591c1168fe56841cb3f324\"}},\"examples/hia_bootstrap/native_scalar_proof_hash.hepta\":{\"source\":{\"bytes\":42570,\"sha256\":\"5a373c2a3f35ad17baa48658f84791aadc59df24332efd2b68d5685686f1d18a\"},\"image\":{\"bytes\":31886,\"sha256\":\"7f3e150360230b75df9988a8b66e63c6c312ebf30c7b8b7bf954e314078e1006\"}},\"examples/hia_bootstrap/native_scalar_proof_packer.hepta\":{\"source\":{\"bytes\":26326,\"sha256\":\"302ec8499851730a8213fe1beedcfc1f438cebb06f489c699c2460b7c063be89\"},\"image\":{\"bytes\":31154,\"sha256\":\"8dbc471438e7317b298ab9eb279a3b733a0c33a96593a38b7071c320616baab1\"}},\"examples/hia_bootstrap/native_scalar_proof_policy.hepta\":{\"source\":{\"bytes\":423307,\"sha256\":\"c6132e6e4d251956086c6e5de2cac49c0fea40a09ed92f8790b25ab58af5063c\"},\"image\":{\"bytes\":466384,\"sha256\":\"8729f659604efcad5a04755947f037f486d4b808950e2ef9b1e214c339c7af0a\"}},\"examples/hia_bootstrap/public_proof_facade.hepta\":{\"source\":{\"bytes\":326798,\"sha256\":\"57eb5b31b6020726bdcdb728d22aa809b34eccc3e25bc08306d4e17b106ea6d0\"},\"image\":{\"bytes\":428054,\"sha256\":\"140df68a2963dbfd0580afa2734f831f12c3221f1d2f3d72547f7e7a246e6afe\"}},\"examples/hia_bootstrap/public_proof_facade_packer.hepta\":{\"source\":{\"bytes\":50592,\"sha256\":\"c0d2ba5b63239afdb37a5a660826b1fd5a309fa61cdb752b10ce55403988dc25\"},\"image\":{\"bytes\":58978,\"sha256\":\"b0376db872fbda9753e88d629fdb32c8912623584eaf0141c5d26f95fdbb3ba1\"}},\"examples/hia_bootstrap/public_proof_typed.hepta\":{\"source\":{\"bytes\":11400,\"sha256\":\"7595a008a89b9a19d8f5608a70a888d9a90ec6c1e7fb6250e56147f0207dc414\"},\"image\":{\"bytes\":15034,\"sha256\":\"fdb43861f73f85e87d32ed52a5d706d5759e11397bcb23a430aa8a43e40404db\"}},\"examples/hia_bootstrap/public_proof_values.hepta\":{\"source\":{\"bytes\":85982,\"sha256\":\"8842ecea7565c24bf067aa0a16b9d9e87b10b120ce95ff383720b8df0b36946d\"},\"image\":{\"bytes\":129454,\"sha256\":\"4584643de857d4238529a484a2f514c6bae13afab583246cc462543ea7a68d8e\"}},\"examples/hia_bootstrap/scalar_reference.hepta\":{\"source\":{\"bytes\":192296,\"sha256\":\"44d8be8654fb415d3426f0d82f4812d8b1d5ceaf1cfaf627a016cab42fd7c999\"},\"image\":{\"bytes\":275131,\"sha256\":\"02248723ae1b1039d24ec83a36f9c5da269f5b4e26f2a678c3119f1d0764399d\"}},\"examples/hia_bootstrap/selfhost.hepta\":{\"source\":{\"bytes\":475486,\"sha256\":\"d128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b\"},\"image\":{\"bytes\":646696,\"sha256\":\"cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03\"}},\"examples/hia_bootstrap/source_build_packer.hepta\":{\"source\":{\"bytes\":23189,\"sha256\":\"7e57561ac5623e662b86549bdcf02c673f1192aadedebb69a7344b0f51616d69\"},\"image\":{\"bytes\":25499,\"sha256\":\"7eff5f94a188d6b47b8a3b826542360ad5c41fb137122201c52df652c073d231\"}},\"examples/hia_bootstrap/source_native_filter_pack.hepta\":{\"source\":{\"bytes\":34539,\"sha256\":\"970e4de3827db0631246415281fcd5a550461bb8cfebb003ffdf917b08d94d89\"},\"image\":{\"bytes\":39267,\"sha256\":\"7aa5eb74a432202a57b3e91fb4f3c0848e2ef6e268cbaf078f8f9c3f9c0950d3\"}},\"examples/hia_bootstrap/source_release_kit.hepta\":{\"source\":{\"bytes\":99472,\"sha256\":\"c7f634307652438f8fa4ded55d6a16fd018adb74b77526de49bdfaefd21c962b\"},\"image\":{\"bytes\":128384,\"sha256\":\"d63b37ddc0c9790dae5051eadd4f572b89cce7a125f79ff9a10ab8d38cda7200\"}}}")
PRODUCTS = json.loads("{\"hia-native-call-proof\":{\"bytes\":3268627,\"sha256\":\"8794d27a8500c29ef48a5d7dac9b23744f633b65ba60ffda1a06154b4e9d416b\"},\"hia-native-scalar-proof\":{\"bytes\":3483371,\"sha256\":\"702d12b391a6d0083a68b533684bd04023caa0a216918e797401dc1ef674c642\"},\"hia-nominal-constructor\":{\"bytes\":6369993,\"sha256\":\"89f26a2bb68837872d47d4323aee5836d6eabc063f2baa6145026d487c33ed8b\"},\"hia-rank-public-proof.bin\":{\"bytes\":16538812,\"sha256\":\"4cf037d1aba3c66798fff91b42df2bf9f5c07d515825b54631f27ab986501056\"}}")
CURRENT = json.loads("{\"examples/hia_bootstrap/bounded_unroll_interface.hepta\":{\"source\":{\"bytes\":190265,\"sha256\":\"0ecb1cf323b87fe322dddb51cab4d2aa6a2c28c9623e711042f6a5d7ce2e5046\"},\"image\":{\"bytes\":274715,\"sha256\":\"8759eac5bb4d3ef05f809fc2fc86bef35f8e7ed3efb50b3ef476c323ee75c500\"}},\"examples/hia_bootstrap/bounded_unroll_receipt.hepta\":{\"source\":{\"bytes\":345980,\"sha256\":\"aec653959eac0d99ade2823ab08b98cb7555aa7db5bb35ff1c0e233baefa9ec3\"},\"image\":{\"bytes\":409140,\"sha256\":\"4bfdeaee5b8f597c447d595f039f062c6b7dfbf592d2ca32ae9e85c6b4deada3\"}},\"examples/hia_bootstrap/bounded_unroll_solver.hepta\":{\"source\":{\"bytes\":82467,\"sha256\":\"5eb6c5cf8162cf48ada2ff6e7248f2d993d4ddc8972c96ee0b345290f300b96f\"},\"image\":{\"bytes\":112252,\"sha256\":\"3a0986f5257a26670a06221aceb593bedd89c8d6065ce5a41bb45bee0e87e382\"}},\"examples/hia_bootstrap/bounded_unroll_transform.hepta\":{\"source\":{\"bytes\":308910,\"sha256\":\"87617c24c920fc5ae28d43eb11c103f982195d320611c8fed1839bceb8f08078\"},\"image\":{\"bytes\":448072,\"sha256\":\"a8036daa280f5a45080c0c2103bcb90b7702fd31b24fde7b32acea9d6323a902\"}},\"examples/hia_bootstrap/bounded_unroll_workflow.hepta\":{\"source\":{\"bytes\":112371,\"sha256\":\"f9e8ddd86bd252eb66f369b678f23fb7c5e493ed809525534cc1582196c3b581\"},\"image\":{\"bytes\":152890,\"sha256\":\"30bd353f0fd2756b0c5c75043a8f8afd7a9e49a70da6337b5c54516da0087493\"}},\"examples/hia_bootstrap/cnf.hepta\":{\"source\":{\"bytes\":464347,\"sha256\":\"35458bb2e81bb2262172b465db79626e6da871abf139107e8c6d18c1fdaf9e7c\"},\"image\":{\"bytes\":736246,\"sha256\":\"c08b868f02f1a8d679c06942bb720815328eb7bf12f835c927f081712f7f984a\"}},\"examples/hia_bootstrap/cold_sha256_alias_packer.hepta\":{\"source\":{\"bytes\":9032,\"sha256\":\"71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7\"},\"image\":{\"bytes\":7790,\"sha256\":\"b733b562ff7957cc29f84c5560a4451ce34d57718f71bc7323afc6704a9c158e\"}},\"examples/hia_bootstrap/cold_sha256_stream.hepta\":{\"source\":{\"bytes\":73499,\"sha256\":\"d2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f\"},\"image\":{\"bytes\":57792,\"sha256\":\"4241c180fa75f6f05db80f45bbb0e09a7e029fdec5735b0dc945f004e296b620\"}},\"examples/hia_bootstrap/core_admission.hepta\":{\"source\":{\"bytes\":451157,\"sha256\":\"f04bd06d91ec335044393f9ca0e15ca4a22d3034ebaa21dde4fcc087d71cfecc\"},\"image\":{\"bytes\":561951,\"sha256\":\"388e89bdac8e1d9e97c234a096bb4ac45094eecce37a813759c18d0a44a3ce2e\"}},\"examples/hia_bootstrap/evaluate_reference_wire.hepta\":{\"source\":{\"bytes\":335455,\"sha256\":\"5523b76f7d33f6392a1e362d6cf23eb751cad3cc4f2111ee5e862a2c69f87489\"},\"image\":{\"bytes\":481770,\"sha256\":\"a673d1e7563a3a9d9c89206f557e2213e5583c4578cac7c2ebb8180010471327\"}},\"examples/hia_bootstrap/general_call_cnf.hepta\":{\"source\":{\"bytes\":416699,\"sha256\":\"75235b250357625c032f21e976b0c71f82da56686a66c30cdb1d6e0cd7c83a6e\"},\"image\":{\"bytes\":506208,\"sha256\":\"9881f2e28de2500899fc7a14b084f4744267cb38cfff826d3ddfc9ab18b1ffce\"}},\"examples/hia_bootstrap/general_cnf.hepta\":{\"source\":{\"bytes\":375940,\"sha256\":\"cfa0efc88f6ba4d27fb53786c1b0e7cb372051c85f41e5159af97bd21e66d404\"},\"image\":{\"bytes\":444795,\"sha256\":\"e6029f2fb7097cb8932a57b4aa393004b5e519fb70c25ac9412f7b2030085727\"}},\"examples/hia_bootstrap/json_canonical.hepta\":{\"source\":{\"bytes\":113760,\"sha256\":\"a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092\"},\"image\":{\"bytes\":162894,\"sha256\":\"6f81a53d2c57532a092433b247e0f5f77cb8d3635924e17f417f36da7b249152\"}},\"examples/hia_bootstrap/multiversion_prepare_process.hepta\":{\"source\":{\"bytes\":129245,\"sha256\":\"da2082de342ae77e36eb6c374c9c4d77160b6489b0e14fe24380b932c5860ec9\"},\"image\":{\"bytes\":179101,\"sha256\":\"4a99d033921f93314ac8c8c4519d019f10e1d2255c79034c0002b263eeb5368b\"}},\"examples/hia_bootstrap/multiversion_proof_graph.hepta\":{\"source\":{\"bytes\":227439,\"sha256\":\"11dac39ff134cb913f0b92ca7e3def515be9b53c6bedf1a141bd72dd2e758b9f\"},\"image\":{\"bytes\":321301,\"sha256\":\"3777bf0854b19ddd89dea9d0ac49102a4486cf2191f8c49d0d397e16c64aa3a7\"}},\"examples/hia_bootstrap/native_call_closure_graph.hepta\":{\"source\":{\"bytes\":265576,\"sha256\":\"6c0376ed7c77a53e408202a806c879e0d82a9b23d4bd6cf1f2580fe5a5103998\"},\"image\":{\"bytes\":354949,\"sha256\":\"7cbd688f224827b9a82adb2e6d63d6996803f8af470e4a4e654f7eb5f0649fc4\"}},\"examples/hia_bootstrap/native_call_graph_linker.hepta\":{\"source\":{\"bytes\":65596,\"sha256\":\"7c9fe8d29623d966f4c45ecf73fb7fe96051947311a47800b9fe687433813fbd\"},\"image\":{\"bytes\":100835,\"sha256\":\"7843033d79824032e44b6ea22e8fd57b02ea10e15a32a95ecb4540fa7964e4ca\"}},\"examples/hia_bootstrap/native_call_proof_packer.hepta\":{\"source\":{\"bytes\":26501,\"sha256\":\"cd7c8978dfba93b259ec659d9ec69ea9476411ef43ef7dfe5d559c7acfc70676\"},\"image\":{\"bytes\":31378,\"sha256\":\"2f8998c94bd2fb0e478fd509d4867236e2b02678a62fc48965a71f04774bab2d\"}},\"examples/hia_bootstrap/native_call_proof_policy.hepta\":{\"source\":{\"bytes\":425695,\"sha256\":\"29ea0ae86e834389770b3d0e39bdfe28d025fb3295fd96f3e63755e57e3b89b2\"},\"image\":{\"bytes\":470667,\"sha256\":\"d491cfc2dc35ad49fced7fc8894e07e40214e7a00522c6ab1f7cbb44d119507f\"}},\"examples/hia_bootstrap/native_controller_filter_packer.hepta\":{\"source\":{\"bytes\":14276,\"sha256\":\"acacededc72234b76ce53af79ee311d7cd86fda7216e62992653f6ef5263281d\"},\"image\":{\"bytes\":15355,\"sha256\":\"311389a39ab59bde422bf85181eeee0e4f2d72bce87355035304fb5a109b364a\"}},\"examples/hia_bootstrap/native_filter_packer.hepta\":{\"source\":{\"bytes\":14265,\"sha256\":\"63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d\"},\"image\":{\"bytes\":17097,\"sha256\":\"790847e70f63fa0d3af89571586be0dcb31d8ef3e97d384353d9a87995322eea\"}},\"examples/hia_bootstrap/native_public_call_proof_receipt.hepta\":{\"source\":{\"bytes\":445821,\"sha256\":\"a2dd83c120cead9e8b34fd5158cae72c1dd72f6a8ac08585d9a6b933871ce376\"},\"image\":{\"bytes\":521872,\"sha256\":\"06367c338a485bc7f172057c17f911297ac90dede5cb517cd3fdd32fdaf6c939\"}},\"examples/hia_bootstrap/native_public_proof_json.hepta\":{\"source\":{\"bytes\":93843,\"sha256\":\"acaf99643b90a2a9d6108d824c2e7f23263c870f25f6e21eca43aaf07a3f014e\"},\"image\":{\"bytes\":123595,\"sha256\":\"bbb894c08d02cff36080a8dfa3eb3c6846ac1aa2095eb2851414585fb45c4f04\"}},\"examples/hia_bootstrap/native_public_proof_receipt.hepta\":{\"source\":{\"bytes\":442692,\"sha256\":\"83c1681946cb16010a77ee8a17879cb689e52f456e314729e854f26f3abd8fe6\"},\"image\":{\"bytes\":513620,\"sha256\":\"9bd5cc7b00a04cd4710406951d8b07348d83832479591c1168fe56841cb3f324\"}},\"examples/hia_bootstrap/native_scalar_proof_hash.hepta\":{\"source\":{\"bytes\":42570,\"sha256\":\"5a373c2a3f35ad17baa48658f84791aadc59df24332efd2b68d5685686f1d18a\"},\"image\":{\"bytes\":31886,\"sha256\":\"7f3e150360230b75df9988a8b66e63c6c312ebf30c7b8b7bf954e314078e1006\"}},\"examples/hia_bootstrap/native_scalar_proof_packer.hepta\":{\"source\":{\"bytes\":26326,\"sha256\":\"302ec8499851730a8213fe1beedcfc1f438cebb06f489c699c2460b7c063be89\"},\"image\":{\"bytes\":31154,\"sha256\":\"8dbc471438e7317b298ab9eb279a3b733a0c33a96593a38b7071c320616baab1\"}},\"examples/hia_bootstrap/native_scalar_proof_policy.hepta\":{\"source\":{\"bytes\":423307,\"sha256\":\"c6132e6e4d251956086c6e5de2cac49c0fea40a09ed92f8790b25ab58af5063c\"},\"image\":{\"bytes\":466384,\"sha256\":\"8729f659604efcad5a04755947f037f486d4b808950e2ef9b1e214c339c7af0a\"}},\"examples/hia_bootstrap/proof_cold_sha256_nonalias.hepta\":{\"source\":{\"bytes\":54403,\"sha256\":\"3c46f59b647de5998f71e995c0496b110bf9138a50f6ade926f445a1345d4ce0\"},\"image\":{\"bytes\":49243,\"sha256\":\"b3732376a4037a5a648fc8c1233dd84dce8d9c8c516dd96c29ce5f0d1279d4ce\"}},\"examples/hia_bootstrap/public_proof_facade.hepta\":{\"source\":{\"bytes\":326798,\"sha256\":\"57eb5b31b6020726bdcdb728d22aa809b34eccc3e25bc08306d4e17b106ea6d0\"},\"image\":{\"bytes\":428054,\"sha256\":\"140df68a2963dbfd0580afa2734f831f12c3221f1d2f3d72547f7e7a246e6afe\"}},\"examples/hia_bootstrap/public_proof_facade_packer.hepta\":{\"source\":{\"bytes\":50592,\"sha256\":\"c0d2ba5b63239afdb37a5a660826b1fd5a309fa61cdb752b10ce55403988dc25\"},\"image\":{\"bytes\":58978,\"sha256\":\"b0376db872fbda9753e88d629fdb32c8912623584eaf0141c5d26f95fdbb3ba1\"}},\"examples/hia_bootstrap/public_proof_typed.hepta\":{\"source\":{\"bytes\":11400,\"sha256\":\"7595a008a89b9a19d8f5608a70a888d9a90ec6c1e7fb6250e56147f0207dc414\"},\"image\":{\"bytes\":15034,\"sha256\":\"fdb43861f73f85e87d32ed52a5d706d5759e11397bcb23a430aa8a43e40404db\"}},\"examples/hia_bootstrap/public_proof_values.hepta\":{\"source\":{\"bytes\":85982,\"sha256\":\"8842ecea7565c24bf067aa0a16b9d9e87b10b120ce95ff383720b8df0b36946d\"},\"image\":{\"bytes\":129454,\"sha256\":\"4584643de857d4238529a484a2f514c6bae13afab583246cc462543ea7a68d8e\"}},\"examples/hia_bootstrap/scalar_reference.hepta\":{\"source\":{\"bytes\":192296,\"sha256\":\"44d8be8654fb415d3426f0d82f4812d8b1d5ceaf1cfaf627a016cab42fd7c999\"},\"image\":{\"bytes\":275131,\"sha256\":\"02248723ae1b1039d24ec83a36f9c5da269f5b4e26f2a678c3119f1d0764399d\"}},\"examples/hia_bootstrap/selfhost.hepta\":{\"source\":{\"bytes\":477114,\"sha256\":\"07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f\"},\"image\":{\"bytes\":650214,\"sha256\":\"66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a\"}},\"examples/hia_bootstrap/source_build_packer.hepta\":{\"source\":{\"bytes\":23189,\"sha256\":\"7e57561ac5623e662b86549bdcf02c673f1192aadedebb69a7344b0f51616d69\"},\"image\":{\"bytes\":25499,\"sha256\":\"7eff5f94a188d6b47b8a3b826542360ad5c41fb137122201c52df652c073d231\"}},\"examples/hia_bootstrap/source_native_filter_pack.hepta\":{\"source\":{\"bytes\":34539,\"sha256\":\"970e4de3827db0631246415281fcd5a550461bb8cfebb003ffdf917b08d94d89\"},\"image\":{\"bytes\":39267,\"sha256\":\"7aa5eb74a432202a57b3e91fb4f3c0848e2ef6e268cbaf078f8f9c3f9c0950d3\"}},\"examples/hia_bootstrap/source_release_kit.hepta\":{\"source\":{\"bytes\":99472,\"sha256\":\"c7f634307652438f8fa4ded55d6a16fd018adb74b77526de49bdfaefd21c962b\"},\"image\":{\"bytes\":128384,\"sha256\":\"d63b37ddc0c9790dae5051eadd4f572b89cce7a125f79ff9a10ab8d38cda7200\"}}}")
DATA_TOKEN = os.environ.pop("HIA_DATA_TOKEN", None)
BUNDLE_MAGIC = int.from_bytes(b"HIAREL01", "little")
report = {"schema": "hepta.audit.current-public-proof-success-artifact-readback.v1",
          "passed": False, "native_executed": False, "construction_reexecuted": False,
          "artifact_id": 16835665859, "original_run": 49445199045,
          "original_job": 152204439280, "semantic_consumers_qualified": False,
          "whole_native_release_qualified": False, "repository_code_executed": False}
def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
def require(ok, message):
    if not ok:
        raise ValueError(message)
def object_pairs(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "duplicate JSON field")
        result[name] = value
    return result
def document(raw):
    return json.loads(raw, object_pairs_hook=object_pairs,
        parse_constant=lambda name: (_ for _ in ()).throw(ValueError(name)))
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
def save(name, raw):
    target = OUT / name
    target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
    require(target.read_bytes() == raw, "complete output readback differs")
    return {**pin(raw), "git_blob": blob(raw)}
def uncompress(raw, maximum):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        result = stream.read(maximum + 1)
        require(len(result) <= maximum and stream.read(1) == b"", "gzip extent differs")
        return result
def _compiled_sources(raw, sources):
    """Read only the admitted source/image pairs from a successful native build."""
    expected = set(sources) | {name + '.bin' for name in sources}
    if (not 24 <= len(raw) <= 64 << 20
            or struct.unpack_from('<3Q', raw) != (BUNDLE_MAGIC, len(expected), 0)):
        raise ValueError('native batch output does not bind the requested inventory')
    cursor, members = 24, {}
    for _ in expected:
        if len(raw) - cursor < 24:
            raise ValueError('truncated native batch member')
        name_size, mode, size = struct.unpack_from('<3Q', raw, cursor)
        cursor += 24
        stop = cursor + name_size + size
        if not (1 <= name_size <= 127 and 0 < size <= 1 << 20
                and mode == 0o400 and stop <= len(raw)):
            raise ValueError('invalid native batch member extent')
        name = raw[cursor:cursor + name_size].decode('ascii')
        if name not in expected or name in members:
            raise ValueError('unexpected or duplicate native batch member')
        members[name] = raw[cursor + name_size:stop]
        cursor = stop
    if (cursor != len(raw) or set(members) != expected
            or any(members[name] != source for name, source in sources.items())):
        raise ValueError('native batch did not return the exact supplied sources')
    return {name: members[name + '.bin'] for name in sources}


def named_input(raw):
    require(16 <= len(raw) <= 64 << 20 and raw[:8] == b"HIANAM01",
            "original proof request domain differs")
    count = struct.unpack_from("<Q", raw, 8)[0]
    require(count == len(MODULES), "complete proof module inventory differs")
    cursor, members = 16, {}
    for _ in range(count):
        require(len(raw) - cursor >= 16, "truncated named request")
        name_size, size = struct.unpack_from("<2Q", raw, cursor)
        cursor += 16
        stop = cursor + name_size + size
        require(1 <= name_size <= 127 and 0 < size <= 1 << 20 and stop <= len(raw),
                "named request member extent differs")
        name = raw[cursor:cursor + name_size].decode("ascii")
        require(name not in members, "duplicate named source")
        members[name] = raw[cursor + name_size:stop]
        cursor = stop
    require(cursor == len(raw) and set(members) == {Path(name).name for name in MODULES},
            "complete requested source set differs")
    return members
def download():
    token = DATA_TOKEN
    require(isinstance(token, str) and bool(token), "missing fixed-data transport access")
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            require(urllib.parse.urlsplit(newurl).scheme == "https", "non-HTTPS redirect")
            selected = super().redirect_request(request, fp, code, msg, headers, newurl)
            if selected is not None:
                selected.remove_header("Authorization")
            return selected
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/16835665859/zip",
        headers={"User-Agent": "Hepta-fixed-data-reader", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + token})
    try:
        with urllib.request.build_opener(Redirect()).open(request, timeout=60) as response:
            raw = response.read(ARCHIVE["bytes"] + 1)
    except Exception:
        raise ValueError("fixed original artifact download failed") from None
    finally:
        request.remove_header("Authorization")
        token = None
    require(pin(raw) == ARCHIVE, "complete original artifact SHA differs")
    return raw

TRANSPORT_PATHS = ["MEMBERS.json","original/RESULT.json","original/construction/report.json","original/construction/native-calls.json","original/construction-owner.json","original/construction-owner.json.request.json","original/SOURCE_BEFORE.json.gz","original/SOURCE_AFTER.json.gz","retained/proof-sources.frame.gz","retained/proof-images.frame.gz","RETAINED_PRODUCTS.zip"]
def publish_blob(raw):
    """Fixed raw-data transport. Never create commits, refs, subprocesses or native execution."""
    require(isinstance(DATA_TOKEN, str) and bool(DATA_TOKEN), "fixed-data token unavailable")
    require(0 <= len(raw) <= 32 << 20, "fixed-data blob exceeds transport bound")
    expected = blob(raw)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise ValueError("Git blob API redirect refused")
    opener = urllib.request.build_opener(NoRedirect())
    headers = {"User-Agent": "Hepta-fixed-data-transport", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + DATA_TOKEN}
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs",
        data=json.dumps({"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}).encode(),
        headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(request, timeout=60) as response:
            response_raw = response.read(65537)
        require(len(response_raw) <= 65536 and document(response_raw)["sha"] == expected,
                "Git blob response identity differs")
        read_request = urllib.request.Request(
            "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/" + expected,
            headers=headers)
        with opener.open(read_request, timeout=60) as response:
            read_raw = response.read((len(raw) * 2) + (1 << 20) + 1)
        require(len(read_raw) <= (len(raw) * 2) + (1 << 20), "Git blob readback exceeds bound")
        value = document(read_raw)
        require(value["sha"] == expected and value["size"] == len(raw) and value["encoding"] == "base64",
                "Git blob readback metadata differs")
        encoded = "".join(value["content"].split())
        actual = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(actual).decode("ascii") == encoded and actual == raw,
                "Git blob full raw data readback differs")
    except Exception:
        raise ValueError("fixed Git blob transport or complete readback failed") from None
    finally:
        request.remove_header("Authorization")
        headers.clear()
    return {**pin(raw), "git_blob": expected, "complete_git_readback": True}

try:
    original = download()
    report["artifact"] = save("ORIGINAL_ARTIFACT.zip", original)
    members, content = {}, {}
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        infos = archive.infolist()
        require(0 < len(infos) <= 4096 and len({item.filename for item in infos}) == len(infos),
                "duplicate or excessive ZIP inventory")
        require(sum(item.file_size for item in infos) <= 2 << 30, "archive total extent differs")
        for item in infos:
            path = PurePosixPath(item.filename)
            require(not path.is_absolute() and str(path) == item.filename
                    and ".." not in path.parts and not item.is_dir(),
                    "archive path is not a canonical regular member")
            require(not (item.flag_bits & 1) and item.compress_type in (0, 8)
                    and stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
                    and 0 <= item.file_size <= 128 << 20, "archive member kind or extent differs")
            raw = archive.read(item)
            require(len(raw) == item.file_size
                    and (binascii.crc32(raw) & 0xffffffff) == item.CRC, "ZIP CRC or size differs")
            members[item.filename] = {**pin(raw), "git_blob": blob(raw), "crc32": item.CRC,
                                      "compressed_bytes": item.compress_size}
            if item.filename.endswith((".json", ".json.gz")) or "/native-cas/" in item.filename:
                content[item.filename] = raw
    report["members"] = save("MEMBERS.json", wire(members))
    report["member_count"] = len(members)
    report["expanded_bytes"] = sum(item["bytes"] for item in members.values())
    outer_raw = content["RESULT.json"]
    outer = document(outer_raw)
    inner_raw = content["construction/report.json"]
    require(pin(inner_raw) == INNER and outer["inner_report"] == INNER, "original terminal report differs")
    inner = document(inner_raw)
    require(outer["passed"] is True and outer["source_unchanged"] is True
            and outer["inputs_unchanged"] is True and outer["run_id"] == "49445199045"
            and outer["source_head"] == "71c50a952343a709ffb2aab74631488ebd627a77"
            and outer["source_tree"] == "0e5e6126a885b6e8ff78e613e77e134f2af76e09"
            and inner["passed"] is True and inner["source_unchanged"] is True
            and inner["native_calls"] == 110 and inner["products"] == [PRODUCTS, PRODUCTS]
            and inner["all_four_complete_products_equal"] is True and inner.get("error") is None,
            "original successful construction domain differs")
    require(len(inner["phases"]) == 2 and all(row["passed"] is True
            and row["original_limit_seconds"] == 180 and 0 < row["seconds"] < 180
            for row in inner["phases"]), "original bounded construction phases differ")
    require(inner["compiler"] == COMPILER and inner["source_builder"] == BUILDER
            and outer["prepared_inputs"]["prerequisite_native_execution_repeated"] is False,
            "original retained prerequisite products or execution scope differs")
    original_records = {}
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        for name in ["RESULT.json", "construction/report.json", "construction/native-calls.json",
                     *outer["original_records"]]:
            raw = archive.read(name)
            if name in outer["original_records"]:
                require(pin(raw) == outer["original_records"][name], "original captured stream differs")
            original_records[name] = save("original/" + name, raw)
    source_views = []
    for side in ("BEFORE", "AFTER"):
        name = "SOURCE_" + side + ".json.gz"
        packed = content[name]
        require(pin(packed) == outer["source_" + side.lower()]["compressed"],
                "original compressed source map differs")
        raw = uncompress(packed, SOURCE["bytes"])
        require(pin(raw) == SOURCE == outer["source_" + side.lower()]["expanded"],
                "original complete source map differs")
        source_views.append(document(raw))
        original_records[name] = save("original/" + name, packed)
    require(source_views[0] == source_views[1] and not source_views[0]["errors"],
            "original complete source or physical map differs")
    source_rows = {row["path"]: row for row in source_views[0]["source"]["files"]}
    require(len(source_rows) == 11229 and sum(row["bytes"] for row in source_rows.values()) == 703923516,
            "original complete source extent differs")
    calls = document(content["construction/native-calls.json"])
    require(len(calls) == 110 and [row["ordinal"] for row in calls] == list(range(110)),
            "original native call inventory differs")
    def cas(row):
        name = "construction/native-cas/" + row["sha256"] + ".gz"
        require(name in content, "original native CAS member absent")
        raw = uncompress(content[name], row["bytes"])
        require(pin(raw) == row, "complete original CAS content differs")
        return raw
    verified = {}
    for row in calls:
        require(row["status"] == "returned" and row["returncode"] == 0,
                "original recorded native call failed")
        for key in ("program", "input", "stdout", "stderr"):
            value = row[key]
            if value["sha256"] not in verified:
                raw = cas(value)
                verified[value["sha256"]] = pin(raw)
        require(row["stderr"]["bytes"] == 0, "original native stderr nonempty")
    selected = []
    for row in calls:
        if row["operation"] == "sources":
            raw = cas(row["input"])
            if len(raw) >= 16 and raw[:8] == b"HIANAM01" and struct.unpack_from("<Q", raw, 8)[0] == 37:
                selected.append(row)
    require(len(selected) == 4 and all(row["program"] == BUILDER for row in selected),
            "four original complete proof module calls differ")
    phases = [row["phase"] for row in selected]
    require(phases == ["current-constructor-and-public-proof-1"] * 2
            + ["current-constructor-and-public-proof-2"] * 2,
            "independent proof construction phase identities differ")
    input_frames = [cas(row["input"]) for row in selected]
    output_frames = [cas(row["stdout"]) for row in selected]
    first_input, first_output = input_frames[0], output_frames[0]
    require(all(raw == first_input for raw in input_frames)
            and all(raw == first_output for raw in output_frames),
            "four original complete source/image frames differ")
    inputs = named_input(first_input)
    images = _compiled_sources(first_output, inputs)
    rows = {}
    for path in MODULES:
        alias = Path(path).name
        require(pin(inputs[alias]) == {key: source_rows[path][key] for key in ("bytes", "sha256")},
                "actual proof source differs from complete original checkout: " + path)
        require(pin(inputs[alias]) == CURRENT[path]["source"] and pin(images[alias]) == CURRENT[path]["image"],
                "complete declared current source/image differs: " + path)
        rows[path] = {"source": pin(inputs[alias]), "image": pin(images[alias]),
                      "previous_source": PREVIOUS[path]["source"], "previous_image": PREVIOUS[path]["image"],
                      "source_changed": pin(inputs[alias]) != PREVIOUS[path]["source"],
                      "image_changed": pin(images[alias]) != PREVIOUS[path]["image"]}
    report["proof_modules"] = rows
    report["changed_source_paths"] = [name for name, row in rows.items() if row["source_changed"]]
    report["changed_image_paths"] = [name for name, row in rows.items() if row["image_changed"]]
    report["original_proof_frames"] = selected
    report["four_complete_original_frames_equal"] = True
    report["native_cas_full_contents_verified"] = len(verified)
    report["complete_source_matches_original_checkout"] = True
    report["construction_phases"] = inner["phases"]
    report["original_construction_error"] = inner.get("error")
    report["original_records"] = original_records
    report["native_inputs"] = {}
    for name, expected in (("B3.flat", COMPILER), ("hia-source-build", BUILDER)):
        raw = cas(expected)
        report["native_inputs"][name] = save("retained/" + name, raw)
    report["frame_members"] = {}
    for name, raw in (("proof-sources.frame", first_input), ("proof-images.frame", first_output)):
        report["frame_members"][name] = save("retained/" + name + ".gz", gzip.compress(raw, compresslevel=6, mtime=0))
    products = {}
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        for name, expected in sorted(PRODUCTS.items()):
            left = archive.read("construction/public-proof-1/" + name)
            right = archive.read("construction/public-proof-2/" + name)
            require(left == right and pin(left) == expected, "two complete actual product bytes differ: " + name)
            products[name] = left
    capsule = io.BytesIO()
    with zipfile.ZipFile(capsule, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, raw in sorted(products.items()):
            entry = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o500) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    raw_capsule = capsule.getvalue()
    with zipfile.ZipFile(io.BytesIO(raw_capsule)) as archive:
        require(set(archive.namelist()) == set(PRODUCTS) and len(archive.namelist()) == 4,
                "retained product capsule inventory differs")
        for name, raw in products.items():
            require(archive.read(name) == raw, "retained product capsule complete readback differs")
    report["actual_products"] = {name: {**pin(raw), "git_blob": blob(raw)} for name, raw in products.items()}
    report["product_capsule"] = save("RETAINED_PRODUCTS.zip", raw_capsule)
    report["original_native_calls"] = len(calls)
    report["complete_product_bytes_equal"] = True
    report["transport"] = {}
    for name in TRANSPORT_PATHS:
        raw = (OUT / name).read_bytes()
        report["transport"][name] = publish_blob(raw)
    report["passed"] = True
except BaseException:
    report["error"] = traceback.format_exc()
finally:
    report["seconds"] = time.monotonic() - START
    save("READBACK.json", wire(report))
    print("HIA_DATA_READBACK " + json.dumps(report, sort_keys=True), flush=True)
    if report["passed"]:
        try:
            final = publish_blob((OUT / "READBACK.json").read_bytes())
            print("HIA_GIT_DATA " + json.dumps({"READBACK.json": final, **report["transport"]},
                  sort_keys=True), flush=True)
        except BaseException:
            report["passed"] = False
            print("HIA_DATA_TRANSPORT_FAILURE", flush=True)
    DATA_TOKEN = None
raise SystemExit(0 if report["passed"] else 1)
