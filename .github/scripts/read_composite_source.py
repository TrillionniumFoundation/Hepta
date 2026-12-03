"""Read the fixed original bootstrap-source candidate outcomes without rerunning a gate."""
import base64,hashlib,io,json,os,pathlib,signal,time,urllib.error,urllib.parse,urllib.request,zipfile
from concurrent.futures import ThreadPoolExecutor
REPO="TrillionniumFoundation/Hepta";HEAD="07964d1a9cd936e1e15c8ed5101df58a5bb39908";RUN=47116289547
ARTIFACTS=[{"id":15725882190,"name":"combined-source-original-gates","bytes":10271406,"sha256":"05e918124e7cedd2ad426a8a402e478478a9b13d449a22c0b32d491d355df33f"}]
SOURCE="a4eb9d0bc65216a7c8639d6092fb718048b499c0"
SOURCE_TREE="149d99ce4d466cf1de7577970edeaea60f30ec48"
KNOWN_131={"hepta/hia_agent_service.py":{"bytes":268278,"sha256":"afc92b555bd0dfa23f25c4f9c2661af30853474342f4e32a036d37c1ce663a57"},"tests/hia_composite_function_fixture.py":{"bytes":22025,"sha256":"c1e14fcee5e77563319e6ec96e536852b63e9813b46640b124858c049a5487b9"},"tests/hia_service_bootstrap_controls.py":{"bytes":26208,"sha256":"cafbfb896879f7679aefe5787b9684c00e364ce01d4acb8586da9b5d67c258ab"},"tests/hia_service_lease_controls.py":{"bytes":35680,"sha256":"1f65b1db4aa29fe0653fd6bc5214ba13ab80dec5e5d38e3f6a1f3a24083cf587"},"tests/hia_slot_operations_component_fixture.py":{"bytes":8904,"sha256":"257c95b3d48ce31f261c075f9ef9b9b704311e20451d476150edece4c748b34d"},"tests/test_hia_agent_installed_resources.py":{"bytes":74769,"sha256":"03ef282856ab2f587a120a4b7e38e55c78c5f74d29dcd3a37716cdf54f8b09da"},"tests/test_hia_agent_journal_extensions.py":{"bytes":16086,"sha256":"41ab738562230155fd7314042e5647c6caf01baf655c92d4d97805e9838564f1"},"tests/test_hia_agent_journal_native.py":{"bytes":48895,"sha256":"ca519da2e7dd577e30a9465544376c0bc5637d21b5a9a3eea5882127121d1933"},"tests/test_hia_agent_stdio.py":{"bytes":44700,"sha256":"fa3c4279373efdb47bfaf71b179014e44f84ef1d4b9e931a5c09a3467a873531"},"tests/test_hia_artifact_delivery.py":{"bytes":13064,"sha256":"11865a8a64addd4a4bbc71674572945f7150ea6d9274209489f30f5fc65d4cba"},"tests/test_hia_artifact_publication_native.py":{"bytes":19607,"sha256":"de92f2dc85c187fb0834de801899801c6cb1c36ab03909dab07554bcf15ee0dc"},"tests/test_hia_artifact_publication_route.py":{"bytes":14826,"sha256":"ed4b466b20e6c7b96c671d56263b0501b1a3d20ff314cf47e5c75e52158af740"},"tests/test_hia_byte_wrapper_native.py":{"bytes":21198,"sha256":"ab6b26012e6c8b669f1ef05c8454f8e39c90a13e024241c767dfffdf41154a29"},"tests/test_hia_candidate_budget_native.py":{"bytes":47663,"sha256":"c57d05e69b9e646bf07f77161f16943d0ea6b3d400216439940e5902bfe994d1"},"tests/test_hia_capability_renaming_native.py":{"bytes":12366,"sha256":"1d29ba34ca01a52230be92250b2e6f10a0fb3e08553e44f185d6f2cd11108004"},"tests/test_hia_cli_native.py":{"bytes":62446,"sha256":"81c45847a2c5f44cbdfee0632dc576954602067587cc8fe0eb35f740206601d6"},"tests/test_hia_composite_native_composition.py":{"bytes":10163,"sha256":"3765cde070080da3b1b89e660d08269f8db9f0a54b47a64860958ad3c5dd99aa"},"tests/test_hia_composite_types_native.py":{"bytes":45857,"sha256":"58c9b06ec4a49f2faed2c7878e451d47f6565e057aef9e382b48efd6ddc4779d"},"tests/test_hia_continuation_native.py":{"bytes":47325,"sha256":"c7de9ccf59c488826350513c7e4197cbf35864817f249d2d6c779ac041f843f6"},"tests/test_hia_core_admission_cli.py":{"bytes":31112,"sha256":"5f5f7f1e40d32353b0503eeb796a0fc35af7a550d532cd2134916ebd95ccf892"},"tests/test_hia_core_admission_native.py":{"bytes":28747,"sha256":"26bdf9a5223ce3e06e9a2d76bbda73213c31efbe166ce784c8e8e69ee4506757"},"tests/test_hia_core_emitter_native.py":{"bytes":24733,"sha256":"e6403926b548e782db6c09ab7b8edd922b58f5b9c8e74050dc1814cff63d3713"},"tests/test_hia_core_json_bytes_native.py":{"bytes":23358,"sha256":"5b5482edee36e46b517a398f852dbc2b00c0616f48a971d36c7ffdbf3f413a8e"},"tests/test_hia_core_lowering_native.py":{"bytes":34348,"sha256":"796e08806a0d633a07b8d509df3d29100042376a26db57a3599eaf10e402bc4d"},"tests/test_hia_core_module_graph_native.py":{"bytes":33305,"sha256":"ae438a098da1b0dc82a5e35271dd198a7e4d7b2f187bd47b85f131655611d640"},"tests/test_hia_core_patch_cli.py":{"bytes":17630,"sha256":"02ef8c624cfcf901e281c3169fb2e2223d495affaf1ff5107ee97aa2c8a294a2"},"tests/test_hia_core_patch_native.py":{"bytes":26329,"sha256":"e28bd4cc0adef96b8c6173cfd51a49cf7e44c151147868e844dd160e8aff5477"},"tests/test_hia_core_patch_result_cli.py":{"bytes":28818,"sha256":"794fdeacc7004dbefc0a6f62544cc98bd9b3896d2d28e5c69b82f5cb3f49b04d"},"tests/test_hia_core_workspace_json_native.py":{"bytes":24628,"sha256":"2b31a3df83f84b86f805cb21549441457766f71a27fda0b15c658ba5e855e608"},"tests/test_hia_core_workspace_pipeline.py":{"bytes":23407,"sha256":"056cc080e82bc10949e119a4922b92748871313df1ed803f9377a855e51c9ab2"},"tests/test_hia_cost_ledger_native.py":{"bytes":26137,"sha256":"13b677939273323814166ae31aa154caa47fa8dccf83dfbf1076296ef54ed7c0"},"tests/test_hia_default_native_release.py":{"bytes":58380,"sha256":"f9552d7acf5ad24a733b8b3a66724aee4a4e591b83377545287f745b79dd6c15"},"tests/test_hia_emission_native.py":{"bytes":59098,"sha256":"1cf70583e3e663b9106e814fc2ba60f63ae7e7d8b94311dd28cb32a3f8a0818c"},"tests/test_hia_evaluation_capture.py":{"bytes":18026,"sha256":"4e129ebb1190425823462d2046a08d79850c1f6c2fb981b473066711ec6e7214"},"tests/test_hia_evaluation_native.py":{"bytes":50228,"sha256":"091164ad78e1d3fab04e9410176b259b4a80f1e3b4b0c92c0da14743f2a43ab2"},"tests/test_hia_execution_budget_native.py":{"bytes":56700,"sha256":"0e78c223a6b905a13497db0090405e81b42d99f75ec321f92c491e4e362b6d36"},"tests/test_hia_execution_observation_native.py":{"bytes":22950,"sha256":"84f775dfe79c3c8a714910a52295e6d7c2521b913c65bea2bbb14cf755613336"},"tests/test_hia_full_cost_native.py":{"bytes":27361,"sha256":"93aa86e3ca9c372cf5dd9b258b631194cbce89ce45d34165ea371031a2f2ea57"},"tests/test_hia_function_shape_native.py":{"bytes":14677,"sha256":"5a09d5d258c4a101c05ad4e6fc20df2da434c1ee9219dbaeef485d58ad5987f0"},"tests/test_hia_generation_retention_native.py":{"bytes":51570,"sha256":"edb25b1a045a27493bea17f0290e60e48af2e019c693cc0aa632f0b61460e85a"},"tests/test_hia_instruction_policy_native.py":{"bytes":12703,"sha256":"22eebadc6d7df2bda771a71ca073d0b6d90e9dca90d2341c1e57d34830954deb"},"tests/test_hia_json_wire_native.py":{"bytes":34001,"sha256":"ee0d0bc9bf0db4104320b6ad89303d8df399b0a7df0cd717e993aa20c6a1fc65"},"tests/test_hia_machine_encoding_native.py":{"bytes":21159,"sha256":"ed314306ce02885c077f5bc0f71277fa00f4e9428bb3d4ae81b4592b9a8fac33"},"tests/test_hia_machine_instructions_native.py":{"bytes":28015,"sha256":"7dbf47f0851b1e145e926763961a17c1cf7b2d62a077d0f47e7b349ba320dff1"},"tests/test_hia_machine_object_native.py":{"bytes":24116,"sha256":"ccd7731d438185b7889c788912c9b0514ca3e07fb6238736cbe49f2172be1b8b"},"tests/test_hia_machine_plan_native.py":{"bytes":22439,"sha256":"cd92bfd7774710d65f75bf1f632bcf361d35a0f74946f6595d618d16c416e40f"},"tests/test_hia_machine_state_native.py":{"bytes":32718,"sha256":"593217dab6ebe1d28b75b6cd4d168e9648c19bfde2896d6e283136f3289e6932"},"tests/test_hia_native_admission_io.py":{"bytes":8421,"sha256":"250898e812fb9de68556a5663c1a05f32fc8e3eea521a40347f59c8a237b1988"},"tests/test_hia_native_build_admission_native.py":{"bytes":47949,"sha256":"397d3466a30bbe4cfab9c9ce66f1554348b04f631feae1ffd9f78d44c9ae818a"},"tests/test_hia_native_build_dispatch.py":{"bytes":18657,"sha256":"84ac9d461b11dd29111c50fdca6d9ed6dd05a76c1e5d5d41c7c055976a3369c9"},"tests/test_hia_native_delivery.py":{"bytes":13403,"sha256":"f3ce861a16923a264becff4002c73c0c198c0579d75eeea8a5b7e92dabf369a8"},"tests/test_hia_native_mapping_native.py":{"bytes":37641,"sha256":"e0dd2b6dbc6ab7131bc7c8e427c715d9d3e8392d5b05455c7060eadfe062c3d9"},"tests/test_hia_native_transport_failures.py":{"bytes":39809,"sha256":"5573ffa450ff517a9193913c9b26dfb95dd7d9c46fd42b81758b4c93f7807ba9"},"tests/test_hia_nominal_json_native.py":{"bytes":23922,"sha256":"91b86e99c69ec41397e4cf7fe0d0daeda9094cc7b7f48f4d547da5272a5182bd"},"tests/test_hia_nominal_tokens_native.py":{"bytes":38422,"sha256":"5615afaeac4458d19177e5124442f310f44758953e9213e170d61e38d02909d8"},"tests/test_hia_patch_impact_native.py":{"bytes":16679,"sha256":"e81b445300f8de9e04f706c995610d22e5bba1209aa41fbbd6a4c38665b8f1c5"},"tests/test_hia_program_selfhost.py":{"bytes":52005,"sha256":"779b1829875aeba75a24d27e6d17414a56b5b0ecc5bc72f94c70d53a4192ed6c"},"tests/test_hia_program_shape_native.py":{"bytes":13271,"sha256":"2518580fd47c6121a3ea4d6bd989132f58a47def044067c7d4af94806e3a9aae"},"tests/test_hia_publication_measurement_native.py":{"bytes":29665,"sha256":"8c1470d60feebda26ce89c153055e1ce731daf9580d1eee8dcb9c89283162af7"},"tests/test_hia_release_install.py":{"bytes":35511,"sha256":"e9066cee6b34ebdf59e68f12a1493c45c57a611860b09c7d18a507b78811a240"},"tests/test_hia_release_selection.py":{"bytes":33303,"sha256":"43c73c9d44afba887f5a60aacb2830b34025c87a27a027e8be88f5f21da7ac07"},"tests/test_hia_retirement_state_native.py":{"bytes":71548,"sha256":"113b0e8dce3c2987d361ba99eacea63f67a69062372a1b65914cf958050693a0"},"tests/test_hia_scalar_profile_native.py":{"bytes":38350,"sha256":"64fb0c87c69919c5e08718b4c4274c4669a1a91e1e34bb52abf3837747558cf3"},"tests/test_hia_selfhost_linked_observer.py":{"bytes":53252,"sha256":"591e3ffb99d78491738ce5b097892723ade7fc0d6f414ea3068d2f9b2dd50cce"},"tests/test_hia_service_artifact_native.py":{"bytes":45734,"sha256":"9f63ae29e9648e833061a09687cabb757a28e8a44b50aa98612a043af91b58e6"},"tests/test_hia_service_context_native.py":{"bytes":35334,"sha256":"bf8d756179772e973661de0bb7e69ba12db7930f6166402fabe1d3636f343156"},"tests/test_hia_service_discovery_native.py":{"bytes":14818,"sha256":"58da73051dcbf74e3d3354ce6c2b2fdcd255025f8b1bee88388a1b324a24549d"},"tests/test_hia_service_inspection_native.py":{"bytes":20563,"sha256":"60d44eb69f4052f4846164460fc6797336e88506b674c50c77f7b3ba94ab24c6"},"tests/test_hia_service_inspection_public_lifetime.py":{"bytes":7814,"sha256":"e6dd5ca741cc87d79339ca31b5711b8086819cbf63dd26d1465330b05c61038e"},"tests/test_hia_service_read_native.py":{"bytes":19336,"sha256":"7bae72c81ce95388840d26a876355607ff86c217ac0fb7c7b801336340627e4a"},"tests/test_hia_service_slot_native.py":{"bytes":19777,"sha256":"fc41f42b79a53aff9b71867a4d6f5c4785661bb62b379c7015eed88bc339d0e8"},"tests/test_hia_service_verification_finalization_native.py":{"bytes":8334,"sha256":"4149700ab5eb480eb901a9b82f5f9a068208469b82c9234929c9018c90bedcf5"},"tests/test_hia_service_verification_native.py":{"bytes":18622,"sha256":"8b665a4d65ddfc11ff52a50882e6f54d08428d1be3b91e2bebee716da3a0a8e8"},"tests/test_hia_sha256_stream_transition_equivalence.py":{"bytes":29313,"sha256":"3ab7b83da5747eea37801c8dd5e543ebdbeb3c0ba00fef281298ab6cb5251782"},"tests/test_hia_slot_ledger_native.py":{"bytes":32390,"sha256":"69a2824787de28d9ff642978ea5fbafd52f5877f5201e0065fb96c419c8e1161"},"tests/test_hia_slot_ledger_native_integration.py":{"bytes":85231,"sha256":"50699c2dacdf503d5d820466ab590a9786dd2023d2d4fa06bedf1c9673d9ff42"},"tests/test_hia_slot_operation_series_native.py":{"bytes":13471,"sha256":"ad33b48304b0c91def0b6c87cf4d9c8cf9a18c91fed4e21f8d26be57879e969f"},"tests/test_hia_source_build.py":{"bytes":47516,"sha256":"19587bd848697c174bbd541a41d9646dab0adf03edc8380121bbfed05d6b80f5"},"tests/test_hia_static_budget_native.py":{"bytes":22042,"sha256":"dce1e171396c26f8ad63c42acd3397bc1dd82e445a558b96d67d0dbadd665a50"},"tests/test_hia_store_artifact_profile_native.py":{"bytes":56361,"sha256":"eb1f915b35f7597f8988a321777c984cdc944f8993805a44f9b3c4462d6c8541"},"tests/test_hia_store_file_capture_native.py":{"bytes":14394,"sha256":"43f3e5655b1a0e4f4e844f5fe28a38b6091263d5b41d86e1819c5f73c6a4685b"},"tests/test_hia_store_file_capture_owned_fd_v2.py":{"bytes":6449,"sha256":"4d0f9562c3549352402ebe320f468dcdf079665e746a00fe03478741c1f49256"},"tests/test_hia_store_lifecycle_native.py":{"bytes":36915,"sha256":"dbdfaa7e6066be64a08c31d461cd2f128dec5daa2564ebc07a8401b08c31d900"},"tests/test_hia_store_native_delivery.py":{"bytes":17260,"sha256":"6e307f7360021c68d2538141f928832396a6cff94e846774487076625e62545b"},"tests/test_hia_store_transaction_native.py":{"bytes":56263,"sha256":"9358259e492e459acd14a42053a01aa7bafcbff6b95cce125e5da2018cce105d"},"tests/test_hia_store_transaction_owner_native.py":{"bytes":28461,"sha256":"5a41c9b37c76d1192d3e0560e21ee50d74662fd229326f523f47d1d08012a1df"},"tests/test_hia_task_helpers_native.py":{"bytes":31002,"sha256":"59cb97d285cc2f5d2e6c7a4bb4e331f8e534123426a88f97594b481025d88ed5"},"tests/test_hia_transaction_journal_cleanup.py":{"bytes":15223,"sha256":"332e0b12912c3d14b90d2bec22cf5f89e077f5a3bab30d3e9596cd3203968515"},"tests/test_hia_worker_native_helpers.py":{"bytes":68571,"sha256":"476d6b99573b27ba9c8ff23a60013f0633dc1fb8246438ed773f3c0444a00fec"},"tests/test_hia_worker_report_native.py":{"bytes":67441,"sha256":"b5f6c70f53259c23ed8aa8edd57ceadf3b49554e2de1ce9bf558fcdb8007239e"},"tests/test_hia_worker_request_native.py":{"bytes":17176,"sha256":"68a4ad3da68ae5b9248623f8227ce3354e0f085568b82740936d486485e1b47b"},"tests/test_hia_worker_scheduling_bundle.py":{"bytes":22471,"sha256":"e5797ee39859f2c4a8b24db40f42f640d400ed36e0202133ea94b545367bdc8f"},"tools/qualify_hia_agent_journal_callers.py":{"bytes":9065,"sha256":"fc2ad819fd36889164a24069bcd77e60849e1f985406e5bbdccd65dca3cfc6a1"},"tools/qualify_hia_artifact_delivery_callers.py":{"bytes":18836,"sha256":"d5d9f8e1ee12e09bc709fb7edadd9bcc67b66d97ce25f946659578a42bfea93a"},"tools/qualify_hia_byte_wrapper_callers.py":{"bytes":42658,"sha256":"7de7f0893323d13f94bbbd2a09f605c735844a9c4e5888622560c8ebc9785cae"},"tools/qualify_hia_continuation_no_child.py":{"bytes":8363,"sha256":"966266942311d5fb793a0c69cea0598d7895836317a46f43cbd0fa1d9a8e5ff6"},"tools/qualify_hia_core_emitter_callers.py":{"bytes":39038,"sha256":"b66b3ddad88a7b82a51d4e118c556da8a6f2cde3c5cd7dabe811f2fbfb1ba8a9"},"tools/qualify_hia_core_lowering_callers.py":{"bytes":36934,"sha256":"497912595108075defcc718befbf3a064a7e615b760c5bb63513e776e7c66e79"},"tools/qualify_hia_cost_ledger_callers.py":{"bytes":10465,"sha256":"bd9682ab67948b2632523b55d595becfed7fe1f860b2544bd8449f1c052a20a1"},"tools/qualify_hia_emission_callers.py":{"bytes":10831,"sha256":"fd676590a944d191d8d06eff1b421ccb183c3d06c43d96445c6f92461453d90d"},"tools/qualify_hia_evaluation_callers.py":{"bytes":15063,"sha256":"29c40723460571b2d336e6f23adec005b3f4a89aead62c826efb391d9de762d9"},"tools/qualify_hia_execution_observation_callers.py":{"bytes":7916,"sha256":"f2cff32b4e9fa84c80c49f2d77d5d76bec71c545e516fd67805c365bf32aad83"},"tools/qualify_hia_full_cost_callers.py":{"bytes":6486,"sha256":"a2933c04474689512da9e1cf9f79b2df3f2b1c897d4e7bc50232e7a246b862e3"},"tools/qualify_hia_generation_retention_callers.py":{"bytes":11777,"sha256":"324fa308d3bc064d878ff5885c1c4214306d2b8e97f4c99d06e79dc813812575"},"tools/qualify_hia_json_wire_native_callers.py":{"bytes":21506,"sha256":"1dcfdd57e8c61a21b60ac238678ed220d6dce9ffa52c0ef48f807717773282c1"},"tools/qualify_hia_machine_encoding_native_callers.py":{"bytes":9529,"sha256":"95217b125d192aafbd0745b8c2a8633c531d33279c8d782cd350f5131ca23f4d"},"tools/qualify_hia_machine_instructions_callers.py":{"bytes":12852,"sha256":"fe3d2bde44e1962de4ceed434b8e378e381bc4bb5f53b27dff8a2047df2f348a"},"tools/qualify_hia_machine_object_callers.py":{"bytes":46294,"sha256":"8c345d59cb08b126efc53a2f79cea238447081c249a05cb551a23b0f313aa131"},"tools/qualify_hia_machine_plan_native_callers.py":{"bytes":7538,"sha256":"4a57b51ed158e98d6a4d5c26d4b371b781203b8c6a4f2b8da1a1f64ae19a32a0"},"tools/qualify_hia_machine_state_callers.py":{"bytes":25885,"sha256":"cdb5bca1f65eb88adc7704d17f6bee6c471fcfde3681ff9dc16e307193f888dd"},"tools/qualify_hia_native_build_admission_callers.py":{"bytes":11036,"sha256":"eece82a138051c392a409c54850997e4104371b3588e8365b0ae3b6b2227d864"},"tools/qualify_hia_native_delivery.py":{"bytes":13055,"sha256":"c8967cc610f07be6e7e2c87d4b1850d2bb201df3a41b637213519acff5fbba16"},"tools/qualify_hia_patch_impact_callers.py":{"bytes":6117,"sha256":"c37a465a78e8a05c94ffca2c009fe36e90fb591acd15917b0100e619249319c5"},"tools/qualify_hia_publication_measurement_callers.py":{"bytes":7044,"sha256":"8cd4d198d0915d154f94723e8beeb5f3279b37e783bdfcf7c8950291f94ec591"},"tools/qualify_hia_scalar_profile_callers.py":{"bytes":9793,"sha256":"2f478c9b1e755ec93f8cb281c86ebff57f083269b183a3f3206d0bc73999f6cf"},"tools/qualify_hia_service_artifact_callers.py":{"bytes":8797,"sha256":"6c4a8f1d514a2421738f004edc51c66a8f4d6184d48e7bcf5d76776abb5b0eee"},"tools/qualify_hia_service_bootstrap_callers.py":{"bytes":20824,"sha256":"898ba13203e4fa31d91f00abd020e4d88f08ad89e72dcf9f4da77e4f4af9b351"},"tools/qualify_hia_service_context_callers.py":{"bytes":11881,"sha256":"c4de90f655d57d0036313f5a454863bfd85b40adfbe73a16efb16ce13eff2d6f"},"tools/qualify_hia_service_discovery_callers.py":{"bytes":13807,"sha256":"5ce31de74cdf638aa420f54ce832c768b5e495ba4817f2fa3c43957c9d9a0b0e"},"tools/qualify_hia_service_inspection_callers.py":{"bytes":11661,"sha256":"223fea4a20e721bec4a24fed3c8821f3d756fff2c68e375de76b9da2c43f9ebe"},"tools/qualify_hia_service_lease_callers.py":{"bytes":11521,"sha256":"768363114e61b4aa315202de59a2f815a5abf5157c95111aebd480404e5a00ca"},"tools/qualify_hia_service_read_callers.py":{"bytes":11046,"sha256":"89506a81ee2cbf39bd4dd9f5efdfbd1264fd516d306242cfd430ccbe441bc4fc"},"tools/qualify_hia_service_slot_callers.py":{"bytes":13136,"sha256":"77b81726ad1777d4e83603c66e5ea678c6362d6505ae206bf29800a5c37aea62"},"tools/qualify_hia_service_verification_callers.py":{"bytes":13569,"sha256":"43504e98dbdac948e28fd547c6006b180636f54139f7110e70289dfdfd4e93d9"},"tools/qualify_hia_slot_operations_callers.py":{"bytes":12798,"sha256":"59a187498a565882fe3bd99a16588131d624e5ea1b218ccd3d05e85f0aa42867"},"tools/qualify_hia_static_budget_callers.py":{"bytes":6420,"sha256":"3e76206cdd4104e1024f8b69fc41f0e575778043f7636db725ad4ea92a9e04cf"},"tools/qualify_hia_store_artifact_profile_callers.py":{"bytes":14867,"sha256":"59e7e38e653a47a4c0780c95f2d073cfa2e714f8e8001c13cf640a7d255857f9"},"tools/qualify_hia_store_file_capture_callers.py":{"bytes":9030,"sha256":"e9ca521a41babd335ae165eb39ea011823d8a1206fce366aaf4a44d993b0aeaa"},"tools/qualify_hia_store_lifecycle_callers.py":{"bytes":10080,"sha256":"2d49a7ae102d1ac11015a394a4bdf5cb71a3642b4d6818755097a699e65c3a04"},"tools/qualify_hia_store_transaction.py":{"bytes":21711,"sha256":"05dd836fd4e1bc8b4d1e556339f3c4caef86e0f8fea1d7404cb5c1e8a5df5802"},"tools/qualify_hia_store_transaction_callers.py":{"bytes":8918,"sha256":"1ee5ae3cf9d14754009ae6652536730aa7b05204cf9513763221e11298adb754"}}
ORIGINAL_FIXTURE_FINAL_SOURCES={"hepta/hia_agent_service.py":{"bytes":268278,"sha256":"afc92b555bd0dfa23f25c4f9c2661af30853474342f4e32a036d37c1ce663a57"},"tests/hia_slot_operations_component_fixture.py":{"bytes":8904,"sha256":"257c95b3d48ce31f261c075f9ef9b9b704311e20451d476150edece4c748b34d"},"tests/test_hia_artifact_publication_route.py":{"bytes":14826,"sha256":"ed4b466b20e6c7b96c671d56263b0501b1a3d20ff314cf47e5c75e52158af740"},"tests/test_hia_evaluation_native.py":{"bytes":50228,"sha256":"091164ad78e1d3fab04e9410176b259b4a80f1e3b4b0c92c0da14743f2a43ab2"},"tests/test_hia_slot_ledger_native.py":{"bytes":32390,"sha256":"69a2824787de28d9ff642978ea5fbafd52f5877f5201e0065fb96c419c8e1161"},"tests/test_hia_slot_ledger_native_integration.py":{"bytes":85231,"sha256":"50699c2dacdf503d5d820466ab590a9786dd2023d2d4fa06bedf1c9673d9ff42"},"tools/qualify_hia_artifact_delivery_callers.py":{"bytes":18836,"sha256":"d5d9f8e1ee12e09bc709fb7edadd9bcc67b66d97ce25f946659578a42bfea93a"},"tools/qualify_hia_cost_ledger_callers.py":{"bytes":10465,"sha256":"bd9682ab67948b2632523b55d595becfed7fe1f860b2544bd8449f1c052a20a1"},"tools/qualify_hia_evaluation_callers.py":{"bytes":15063,"sha256":"29c40723460571b2d336e6f23adec005b3f4a89aead62c826efb391d9de762d9"},"tools/qualify_hia_service_bootstrap_callers.py":{"bytes":20824,"sha256":"898ba13203e4fa31d91f00abd020e4d88f08ad89e72dcf9f4da77e4f4af9b351"},"tools/qualify_hia_service_context_callers.py":{"bytes":11881,"sha256":"c4de90f655d57d0036313f5a454863bfd85b40adfbe73a16efb16ce13eff2d6f"},"tools/qualify_hia_service_discovery_callers.py":{"bytes":13807,"sha256":"5ce31de74cdf638aa420f54ce832c768b5e495ba4817f2fa3c43957c9d9a0b0e"},"tools/qualify_hia_service_verification_callers.py":{"bytes":13569,"sha256":"43504e98dbdac948e28fd547c6006b180636f54139f7110e70289dfdfd4e93d9"},"tools/qualify_hia_slot_operations_callers.py":{"bytes":12798,"sha256":"59a187498a565882fe3bd99a16588131d624e5ea1b218ccd3d05e85f0aa42867"},"tools/qualify_hia_store_lifecycle_callers.py":{"bytes":10080,"sha256":"2d49a7ae102d1ac11015a394a4bdf5cb71a3642b4d6818755097a699e65c3a04"},"hepta/hia_evaluation_native.py":{"bytes":46096,"sha256":"71f6d3be9bd116f3419b552e075113110596124365074d74ccf8855d15dc18e4"},"tools/qualify_hia_service_lease_callers.py":{"bytes":11521,"sha256":"768363114e61b4aa315202de59a2f815a5abf5157c95111aebd480404e5a00ca"}}
def fixed131_diagnostic(value):
 history=value["source_preparation"]["historical_sources"]
 def source_pin(row):return {k:row[k] for k in ("bytes","sha256")}
 if source_pin(history["tools/hia_native_cold_caller_history.py"])!={"bytes":44659,"sha256":"0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1"}:
  raise ValueError("actual retained 131-source reader differs")
 if source_pin(history["tests/fixtures/hia_native_cold_original_test_view_v1.json"])!={"bytes":134652,"sha256":"e95838fab3eaefa788e3166dd3c5a6f7aa200930574d581172c0a1c2608c85f5"}:
  raise ValueError("actual retained original fixture differs")
 projected={name:source_pin(history[name]) for name in KNOWN_131}
 for name,row in ORIGINAL_FIXTURE_FINAL_SOURCES.items():
  if name in projected:projected[name]=row
 differences=[{"path":name,"actual_after_fixed_fixture_inverses":projected[name],"required_131_pin":expected}
              for name,expected in KNOWN_131.items() if projected[name]!=expected]
 return {"scope":"DATA_ONLY_ORIGINAL_131_BOUNDARY_READBACK","complete_131_names":len(projected),
         "original_fixture_final_sources":len(ORIGINAL_FIXTURE_FINAL_SOURCES),
         "differences":differences,"original_failure_reclassified":False}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,message,headers,new_url):return None
def api(path,redirect=False):
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\r" in token or "\n" in token:raise ValueError("invalid credential")
    request=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-fixed-source-failure-readback"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
            if redirect or response.status!=200:raise ValueError("unexpected API response")
            raw=response.read(1048577)
            if len(raw)>1048576:raise ValueError("metadata cap exceeded")
            return json.loads(raw)
    except urllib.error.HTTPError as error:
        if redirect and error.code in (301,302,303,307,308):
            url=error.headers["Location"];p=urllib.parse.urlsplit(url);host=p.hostname or ""
            if not(p.scheme=="https" and p.username is None and p.password is None and p.port in (None,443) and not p.fragment):raise ValueError("invalid signed URL")
            if not(host.endswith((".blob.core.windows.net",".githubusercontent.com",".s3.amazonaws.com")) or host=="objects.githubusercontent.com"):raise ValueError("unexpected official storage")
            return url
        raise RuntimeError("GitHub API status "+str(error.code)) from None
started=time.monotonic();signal.alarm(300);out=pathlib.Path(os.environ["RUNNER_TEMP"])/"bootstrap-proof-original-outcomes-readback";out.mkdir(mode=0o700)
report={"schema":"hepta.original-source-failure-artifact-readback.v1","head":HEAD,"run":RUN,"status":"HOLD","packets":[],"product_execution":False,"original_failures_reclassified":False,"diagnostic_budget_seconds":300}
try:
    for expected in ARTIFACTS:
        meta=api("actions/artifacts/"+str(expected["id"]))
        if (meta["id"],meta["name"],meta["size_in_bytes"],meta["digest"],meta["expired"])!=(expected["id"],expected["name"],expected["bytes"],"sha256:"+expected["sha256"],False):raise ValueError("immutable original artifact metadata differs")
        if (meta["workflow_run"]["id"],meta["workflow_run"]["head_sha"])!=(RUN,HEAD):raise ValueError("original source/run differs")
        url=api("actions/artifacts/"+str(expected["id"])+"/zip",True)
        with urllib.request.urlopen(url,timeout=20) as response:raw=response.read(expected["bytes"]+1)
        if (len(raw),hashlib.sha256(raw).hexdigest())!=(expected["bytes"],expected["sha256"]):raise ValueError("complete original ZIP differs")
        packet={"official":meta,"complete_zip_bytes":len(raw),"complete_zip_sha256":expected["sha256"],"members":[]}
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names=set()
            for item in archive.infolist():
                if item.filename in names:raise ValueError("duplicate member")
                names.add(item.filename)
                content=archive.read(item)
                if len(content)!=item.file_size:raise ValueError("original member size differs")
                row={"path":item.filename,"bytes":len(content),"sha256":hashlib.sha256(content).hexdigest(),"crc32":f"{item.CRC:08x}"}
                wanted = ((item.filename.count("/")==1 and item.filename.endswith(("/tests.stderr", "/tests.stdout", "/consumption.json")))
                          or item.filename.endswith("-source-controls.log"))
                top_result = item.filename.endswith("/result.json") and item.filename.count("/")==1
                if wanted:
                    row["text"]=content.decode("utf-8",errors="strict")
                if top_result:
                    value=json.loads(content)
                    omitted={"source_preparation","original_test_modules","physical_test_modules",
                             "original_selectors","consumption"}
                    row["complete_gate_summary"]={k:v for k,v in value.items() if k not in omitted}
                    row["full_report_json_keys"]=sorted(value)
                    row["full_report_read_and_hash_verified"]=True
                    if value.get("domain")=="original393":
                        row["fixed131_diagnostic"]=fixed131_diagnostic(value)
                        if row["fixed131_diagnostic"]["differences"]:raise ValueError("fixed131 boundary still differs")
                    expected_counts={"original393":393,"caller-qualifier":2,"core-original-inventory":7,"core-caller-inventory":6,"core-delivery-source":9,"evaluation-worker":4}
                    domain=value.get("domain")
                    if domain not in expected_counts:raise ValueError("unexpected original domain")
                    budget=1800 if domain=="caller-qualifier" else 900
                    if not(value["passed"] is True and value["returncode"]==0 and value["timed_out"] is False
                           and value["expected_tests"]==value["reported_tests"]==expected_counts[domain]
                           and value["original_timeout_seconds"]==budget and 0<=value["elapsed_seconds"]<=budget):
                        raise ValueError("original same-budget complete gate did not pass")
                    prefix=item.filename.rsplit("/",1)[0]
                    for label in ("stdout","stderr"):
                        stream=archive.read(prefix+"/tests."+label)
                        actual={"bytes":len(stream),"sha256":hashlib.sha256(stream).hexdigest()}
                        if actual!=value[label]:raise ValueError("original full stream binding differs")
                    if domain=="caller-qualifier":
                        consumed=archive.read(prefix+"/consumption.json")
                        if {"bytes":len(consumed),"sha256":hashlib.sha256(consumed).hexdigest()}!=value["consumption_pin"]:
                            raise ValueError("original caller consumption binding differs")
                        consumption=json.loads(consumed)
                        if not consumption["complete_pass"] or consumption["planned"]!=consumption["finished"]:
                            raise ValueError("original caller methods incomplete")
                if item.filename.startswith("bootstrap-proof-source-custody/"):
                    value=json.loads(content)
                    row["source_inventory_summary"]={k:value[k] for k in
                        ("schema","base","file_count","total_bytes","candidate_overrides","original_product_qualified")}
                    if value["file_count"]!=8595 or value["total_bytes"]!=563111986:
                        raise ValueError("complete source inventory domain differs")
                packet["members"].append(row)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            before=archive.read("bootstrap-proof-source-custody/source-before.json")
            after=archive.read("bootstrap-proof-source-custody/source-after.json")
            if before!=after:raise ValueError("complete source before/after inventories differ")
            inventory=json.loads(before)
            if len(inventory["files"])!=8595 or sum(row["bytes"] for row in inventory["files"].values())!=563111986:
                raise ValueError("complete physical source cardinality differs")
            if inventory["candidate_overrides"] or inventory["base"]!=SOURCE:raise ValueError("an actual unchanged candidate checkout is required")
            for name,expected in inventory["candidate_overrides"].items():
                actual=inventory["files"][name]
                if any(actual[key]!=value for key,value in expected.items()):raise ValueError("physical candidate bytes differ")
            if any(len(row["identity"])!=8 for row in inventory["files"].values()):
                raise ValueError("complete eight-field source identity absent")
            domains=[row["complete_gate_summary"]["domain"] for row in packet["members"] if "complete_gate_summary" in row]
            if len(domains)!=6 or len(set(domains))!=6:raise ValueError("all original six domains required")
            if {"bytes":len(before),"sha256":hashlib.sha256(before).hexdigest()}!={"bytes":2763297,"sha256":"619f0e12d54f4d8aa68536acba0f8efa60b25b1d44e4ec42ce9ec96d6346c80d"}:
                raise ValueError("complete original physical inventory pin differs")
            commit=api("git/commits/"+SOURCE)
            if commit["sha"]!=SOURCE or commit["tree"]["sha"]!=SOURCE_TREE:
                raise ValueError("actual combined source commit/tree differs")
            pending=[("",SOURCE_TREE)]
            git_files={}
            with ThreadPoolExecutor(max_workers=8) as pool:
                while pending:
                    batch,pending=pending,[]
                    for prefix,tree_sha,tree in pool.map(
                            lambda item:(item[0],item[1],api("git/trees/"+item[1])),batch):
                        if tree["sha"]!=tree_sha or tree.get("truncated",False):
                            raise ValueError("incomplete actual Git tree")
                        for entry in tree["tree"]:
                            name=prefix+entry["path"]
                            if entry["type"]=="tree":
                                pending.append((name+"/",entry["sha"]))
                            elif entry["type"]=="blob" and entry["mode"] in ("100644","100755"):
                                if name in git_files:raise ValueError("duplicate Git source")
                                git_files[name]={"git_blob":entry["sha"],"git_mode":entry["mode"],"bytes":entry["size"]}
                            else:raise ValueError("unexpected Git source kind")
            if set(git_files)!=set(inventory["files"]):
                raise ValueError("complete actual Git source inventory differs")
            for name,expected_source in git_files.items():
                if any(inventory["files"][name][key]!=value for key,value in expected_source.items()):
                    raise ValueError("actual Git source bytes/mode differs: "+name)
            custody_raw=archive.read("combined-source-snapshot/custody.json")
            custody=json.loads(custody_raw)
            if custody["source_head"]!=SOURCE or custody["complete_file_count"]!=4905 or len(custody["complete_files"])!=4905 or len(custody["qa_files"])!=16:
                raise ValueError("complete portable source snapshot extent differs")
            if custody["native_contract_complete_bytes_unchanged"] is not True or custody["native_or_installed_qualification"] is not False:
                raise ValueError("portable source authority or qualification scope differs")
            for name,expected_source in custody["complete_files"].items():
                physical=inventory["files"][name]
                if (expected_source["bytes"],expected_source["sha256"],expected_source["mode"])!=(physical["bytes"],physical["sha256"],int(physical["git_mode"],8)&0o777):
                    raise ValueError("portable source differs from complete physical capture: "+name)
            if any(custody["complete_files"].get(name)!=value for name,value in custody["qa_files"].items()):
                raise ValueError("portable QA closure differs")
            control=archive.read("bootstrap-proof-source-controls.log").decode()
            packaging=archive.read("combined-original-packaging-controls.log").decode()
            if "Ran 51 tests in " not in control or "\nOK\n" not in control:
                raise ValueError("complete source controls absent")
            if "Ran 8 tests in " not in packaging or "\nOK\n" not in packaging:
                raise ValueError("complete original packaging controls absent")
            packet["complete_actual_git_source_verified"]={"commit":SOURCE,"tree":SOURCE_TREE,"files":len(git_files)}
            packet["portable_source_custody"]={"bytes":len(custody_raw),"sha256":hashlib.sha256(custody_raw).hexdigest(),"files":4905,"qa_files":16,"all_physical_source_pins_equal":True}
            packet["complete_source_before_after_identical"]=True
            packet["complete_source_inventory_bytes"]=len(before)
            packet["complete_source_inventory_sha256"]=hashlib.sha256(before).hexdigest()
        report["packets"].append(packet)
        print("ORIGINAL_SOURCE_EVIDENCE_PACKET "+json.dumps(packet,sort_keys=True),flush=True)
    report["status"]="ALL_FIXED_ORIGINAL_ARTIFACTS_FULLY_READ"
finally:
    signal.alarm(0);report["elapsed_seconds"]=time.monotonic()-started
    raw=(json.dumps(report,sort_keys=True)+"\n").encode()
    (out/"report.json").write_bytes(raw)
    print("ORIGINAL_SOURCE_EVIDENCE_FINAL "+json.dumps({"status":report["status"],"packets":len(report["packets"]),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"elapsed_seconds":report["elapsed_seconds"]}),flush=True)
