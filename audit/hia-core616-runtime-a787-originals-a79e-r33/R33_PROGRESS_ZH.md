# Core 616 / Runtime a787：实际源码与原件检查点

当前产品候选已发表为 Core `616daa53ec42f0e155ece0bd0d0af9f102ffdbbc` 与 Runtime `a787e29f70a38a722ed809cbedf1e46af55a7b19`。源生成完成，原产品矩阵正在执行；旧 b931/db57 的安装失败、Mac 与 Android 结果保留各自版本身份。

Core 修改保留完整源码全读、明确后端、原证明模型与拒绝控制，改善ARM源码枚举和普通声明导入路径。Runtime发表原生成器的实际输出：27原命令、470外层控制、7452 Core文件及12530 Runtime文件闭合；19个实际Git叶变化。原180秒owner、3秒清理与570秒整体预算保持。

同一Core六组formal已通过。普通安装仍被系统工具来源分类阻塞，专用读取候选已通过116项局部控制及实际只读检查，尚待组合和新foundation。模块source-map的普通CLI入口正在补齐，复用原模块图和SDK。未把局部通过写成全部blocker闭合。

新产品矩阵：https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53173316601

源生成原运行：https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53171837760

六组formal：https://github.com/TrillionniumFoundation/Hepta/actions/runs/53170399452

## 已发表的产品候选

完整审件：`RUNTIME_GENERATED_PRODUCT_PUBLICATION.json`。

```json
{
  "schema": "hia.runtime.generated-product-pair.publication.v1",
  "runtime_commit": "a787e29f70a38a722ed809cbedf1e46af55a7b19",
  "runtime_tree": "226cf2f64af2652535531467ac5c1859a69bdcd4",
  "sole_parent": "aee6d010728ff90bca162b042bac357a3e1e6d80",
  "branch": "codex/hia-runtime-frozen-main-pair-a79e-r1",
  "force": false,
  "core_commit": "616daa53ec42f0e155ece0bd0d0af9f102ffdbbc",
  "core_tree": "dbfe82ff7ffb87d2704f807741636a75695217ee",
  "generation_run": 53171837760,
  "generation_attempt": 1,
  "generation_artifact_id": 18413798552,
  "generation_archive": {
    "filename": "HIA_Runtime_aee6d010_Core616_Source_Generation_53171837760.zip",
    "bytes": 8379570,
    "sha256": "02fe09b598e5366ef6e4f6ef3ef9a1913d20c3de423eb7c914faf0631ebcdc4d"
  },
  "source_generation_verified": true,
  "original_commands": 27,
  "outer_control_tests": 470,
  "complete_source_files": {
    "core": 7452,
    "runtime": 12530
  },
  "actual_Git_leaf_changes": 19,
  "published_files": [
    {
      "after": {
        "bytes": 13241,
        "git_blob": "6af59f87c54d5d2037e0b575def18c6073e4f6d5",
        "sha256": "40454c78cf84e2703dd64ba35a859305fb8186fb24aff74fd6b38446bd244964"
      },
      "before": {
        "bytes": 13241,
        "git_blob": "c79243c083b4be0a266f76478d62e119384f4400",
        "sha256": "9b52109ddd34c6fa336b8467ae529467985e31062cff23703136e241fdf64b91"
      },
      "mode": "100644",
      "path": ".github/workflows/hia-arm64-retained-subjects.yml"
    },
    {
      "after": {
        "bytes": 2933,
        "git_blob": "bee46c2d872ae5c52b12e9a05858929c022b78b6",
        "sha256": "3349aa5dd58b556cabe4327ffd37f891dee6352f72b2444d92005e6d6acc7bd1"
      },
      "before": {
        "bytes": 2933,
        "git_blob": "c02f55a69d0e242447701a0d0f65d87f10032517",
        "sha256": "153e3413f427e1a45e1e70300301c1bf0c2210df19d88fd6549247822d5a8af1"
      },
      "mode": "100644",
      "path": ".github/workflows/hia-ubuntu2204-source-pair.yml"
    },
    {
      "after": {
        "bytes": 5758,
        "git_blob": "36c72734e2655ab9de5b0689ebfe7d947080f244",
        "sha256": "375f469699551b6984dae9a1df6d7e7816222e56e09c915c239b88c00207eb62"
      },
      "before": {
        "bytes": 5758,
        "git_blob": "67ec393047c601f4293fb079acac2a68aa9117b1",
        "sha256": "8098d763fc2e9b00a4ea9c235a76ef329df5c4cb84e150d772359db22beb0e3c"
      },
      "mode": "100644",
      "path": ".github/workflows/hia-worker-connected-v2.yml"
    },
    {
      "after": {
        "bytes": 4296,
        "git_blob": "e7a3b8517ab9ee199ced919f79e715e5c3d01efb",
        "sha256": "4b72a12dcb0de0c83c23794a101514d905aed36c714e1486d4c9b0212c18fc82"
      },
      "before": {
        "bytes": 4296,
        "git_blob": "6b7ba262ee22488e272bf0ba2c2e8725aef99e15",
        "sha256": "6ff0aa303208ef9ed829cc96b5e8494ab1ae647cf165699335341d057b610611"
      },
      "mode": "100644",
      "path": ".github/workflows/hia-worker-installed-manager.yml"
    },
    {
      "after": {
        "bytes": 8791,
        "git_blob": "709a8ff9223e4ab1befdd8538b0b0504eb76a15d",
        "sha256": "e0a7ad21677f639a1608b82ebfe875a3a3aa74960bf99355a78b6f4787f2ecba"
      },
      "before": {
        "bytes": 8791,
        "git_blob": "3874af01ed2c56200bc36184ba80ee80d93c3d75",
        "sha256": "bd902e755a3cb39649fd054d5b9e6801c387e76ca8b2ff18c168b99898246f15"
      },
      "mode": "100644",
      "path": ".github/workflows/hia-worker-terminal-native.yml"
    },
    {
      "after": {
        "bytes": 211522,
        "git_blob": "c38c385e7df139f8ae1f682ac7612bb0606c769a",
        "sha256": "36e98da78ac938dce513eac115fb553bc7520efd1e73871b6614f3046d4dba73"
      },
      "before": {
        "bytes": 206345,
        "git_blob": "e4f5ade96bc78bc7eb8953836c45684ba9e2258d",
        "sha256": "829ebd18eb23e3ec10b202f1df19cda8d5f586d75ccc2ba26911df14c6d05df0"
      },
      "mode": "100644",
      "path": "config/hia-product-ancestry.json"
    },
    {
      "after": {
        "bytes": 1233,
        "git_blob": "a1c96988825ac8e4415095f37bee103f6434dc39",
        "sha256": "a13aa84975955b35eb645cb302ffc1ecf8da9718ac2623053ea5d84135b70440"
      },
      "before": {
        "bytes": 1233,
        "git_blob": "87cf6ca8b1712d94de5df09bde41ee0e4b3b5abb",
        "sha256": "93347bdb315c997ac6605d9c76d26c29147aec0ca4b7b75fb2c61b88e862ed3d"
      },
      "mode": "100644",
      "path": "config/hia-source-pair.json"
    },
    {
      "after": {
        "bytes": 1078,
        "git_blob": "416614f2c3f5780120b83902f7956e1b5942f0f6",
        "sha256": "4431c16afefddde3a47494893eaf3443418f9f22dde38a3ce90150989659829a"
      },
      "before": {
        "bytes": 1078,
        "git_blob": "9f140698e50ddcec65f00b2f4bf748742da85c44",
        "sha256": "8b4353ec50cd3d46441767d97e91cfc68b1a5a3945826b0c571117ae82a0f474"
      },
      "mode": "100644",
      "path": "deploy/contracts/hia-release-formal.json"
    },
    {
      "after": {
        "bytes": 1013,
        "git_blob": "c5399c2138ba9547574eec5c5bdfaf6a9e02aea2",
        "sha256": "4300583f0d8d4abad21daf25a88b0596eea6e707469a17442260cb7b801a9b3a"
      },
      "before": {
        "bytes": 1013,
        "git_blob": "f78f59d81646609825680b13e26650bff3ae5c4f",
        "sha256": "bb46f99e58ab96b82ddd28fc5413ab04463b30ffa398e1efa17f8e6a32ce0792"
      },
      "mode": "100644",
      "path": "deploy/contracts/hia-release-pair.json"
    },
    {
      "after": {
        "bytes": 114245,
        "git_blob": "33b3f70b7cb84e735e54395a4327486b8e1ea0eb",
        "sha256": "0b9cfede680e770944079bc73d12689606b4c6da2f8aa51e77f03d179c93a5bc"
      },
      "before": {
        "bytes": 114245,
        "git_blob": "e194a1c641243a907a6d8a3f09d858781c835c32",
        "sha256": "88cdf36a39b60bd9eab650e1a47224ab3082a6e0351be598f1a133e4360971a5"
      },
      "mode": "100644",
      "path": "hia/.github/scripts/hia_native_prepare.py"
    },
    {
      "after": {
        "bytes": 1276488,
        "git_blob": "9487a08a6aacd62f83e63d7a43b335340a2c35e7",
        "sha256": "1648f589830cc129c2d08732e82574b1ba46be3b0c76545998e0fa8f79663ec9"
      },
      "before": {
        "bytes": 1276488,
        "git_blob": "9e1fde945c7ab35a248303f6624fce20590f8808",
        "sha256": "b365f7639542952574708aee019822cc1dc222757cca2df200c10767912dd3f6"
      },
      "mode": "100644",
      "path": "hia/.github/scripts/hia_runtime_public_source_relation.json"
    },
    {
      "after": {
        "bytes": 144554,
        "git_blob": "b929aacb1b4920fca40da14f3a87313e9167f3b4",
        "sha256": "6d41d3ac83515260c56c1398d4dea94b0fad44575146cb1b49d53e1b2459c4c1"
      },
      "before": {
        "bytes": 144554,
        "git_blob": "61fbe728510fd36d2b1c7fb55031dc4fa8d790c5",
        "sha256": "74b8cf586fb1f74885b5b41962393fdfc51e55613fd868812f01d10058b31b04"
      },
      "mode": "100644",
      "path": "hia/authoring/current_registry_source_v2/INPUTS.json"
    },
    {
      "after": {
        "bytes": 1724923,
        "git_blob": "e30a3549e3dc1e4b1a8946fc05cda2a22b35b07a",
        "sha256": "315fc24bac225f8372572d344a6c253e7f804c78984502b93e0d54cda4cbfaa2"
      },
      "before": {
        "bytes": 1724923,
        "git_blob": "a02035687c8763d65de8569d930a8ddd62d75535",
        "sha256": "151a82223ae5d6d12de0990903d14cb0d94aeecca23a389866988a374301a3ae"
      },
      "mode": "100644",
      "path": "hia/authoring/current_registry_source_v2/SOURCE_RELATION.json"
    },
    {
      "after": {
        "bytes": 54838,
        "git_blob": "1a949f9768fd38f6d7bc1628a5bf143e20418397",
        "sha256": "90978e8a964b4df1de05abcdbff5e90fe7057702755f9a2cb1b3f1d25a803b6e"
      },
      "before": {
        "bytes": 54838,
        "git_blob": "3ac8b97675dc9734d1f44f7057fbcac406d3f6fe",
        "sha256": "9a52972048923294c976ae233768a44f78af9e554fdd750c5d4acd1f6d6ae9cd"
      },
      "mode": "100644",
      "path": "hia/authoring/current_registry_source_v2/integrate_source.py"
    },
    {
      "after": {
        "bytes": 3411,
        "git_blob": "17b95bafee6e93bee57c9a4b0c3f89f70ab5329c",
        "sha256": "4ba56eebe699fdccf2feef974f40c455eb55541b4d78583f6803f3e330810f71"
      },
      "before": {
        "bytes": 3411,
        "git_blob": "cf019a7cc9555a65066afdcca7e584efdfc1b55e",
        "sha256": "4c998c219378a7133303c0b5ee0056d4f09494a156f28e96d4a8710c9e533960"
      },
      "mode": "100644",
      "path": "hia/authoring/worker_terminal_failure_v1/source_profiles.py"
    },
    {
      "after": {
        "bytes": 790935,
        "git_blob": "68c0144a7b89a73eab2446f3617a97460a4adb7c",
        "sha256": "ae2a25695b84f314c05e2603c31d847bc47165c8b32840683d3017cb6a48c737"
      },
      "before": {
        "bytes": 790935,
        "git_blob": "0fdeefb359cf61ad5a42d8f1cccc8543fd72b47e",
        "sha256": "9a9b05291c3b22adcf7b0754516996e8aeff9eb051978ee8c98cebf62594fb60"
      },
      "mode": "100644",
      "path": "hia/native/runtime_mcp_sources.json"
    },
    {
      "after": {
        "bytes": 21520,
        "git_blob": "190dd9a4d6dc5628a8111a3ca66ea938d7c6cae9",
        "sha256": "a44cee6e4c162b95d84abfbc529d6ff85713e4d637df98ff0b8f274c4db8fde5"
      },
      "before": {
        "bytes": 21520,
        "git_blob": "fc965b0ea6490fa96cfbcda07b8e1696ba4c1ce6",
        "sha256": "2780ded2e23f7bcd1742b1d2829705d18ce6a36df9a9f4dc6441ac791caf292f"
      },
      "mode": "100644",
      "path": "hia/scripts/hia_native_public_source.py"
    },
    {
      "after": {
        "bytes": 51976,
        "git_blob": "fa2bd83f3f08f4f59d1043e14fdc937d2d7750b6",
        "sha256": "da84409b45c83231a365f37dccc4137a3635296498a66387d2d2f6a8f58e9f19"
      },
      "before": {
        "bytes": 51976,
        "git_blob": "4522d105cde3c32794a908f43f87ec5825dc7b9a",
        "sha256": "361fa364690fc82354a2160f1a12eef2f618346b822843ac1f07778a6335488d"
      },
      "mode": "100644",
      "path": "tests/hia_arm64_github_qualification.py"
    },
    {
      "after": {
        "bytes": 116712,
        "git_blob": "3dddf36a55636d1c88428a6398f4fb0b6c1ab3d6",
        "sha256": "4b4bcf2e1601874e5a55493478ff3fd08406b3db0225dc39695f952c1354b09f"
      },
      "before": {
        "bytes": 116664,
        "git_blob": "d57b2634fccb554db35361461cc5d3d35c075cb3",
        "sha256": "ee6370cfa82c8394b62bf7a620c6fb2ed946d94722b2155c2fd78575b1bed384"
      },
      "mode": "100644",
      "path": "tests/hia_arm64_subject_export.py"
    }
  ],
  "all_changed_blob_sha_and_whole_tree_readback_verified": true,
  "product_qualification_inherited": false
}
```

## 实际源生成与完整源码闭合

完整审件：`runtime-generated-pair-root-review.json`。

```json
{
  "actual_Git_leaf_changes": 19,
  "actual_whole_seconds": 170.50060062299997,
  "attempt": 1,
  "complete_core_files": 7452,
  "complete_runtime_files": 12530,
  "core_commit": "616daa53ec42f0e155ece0bd0d0af9f102ffdbbc",
  "core_tree": "dbfe82ff7ffb87d2704f807741636a75695217ee",
  "expected_generated_runtime_tree": "226cf2f64af2652535531467ac5c1859a69bdcd4",
  "explicit_projection_files": 13,
  "full_source_closure": true,
  "generation_run": 53171837760,
  "generation_seed": "aee6d010728ff90bca162b042bac357a3e1e6d80",
  "generator_rerun_by_review": false,
  "native_or_MCP_product_qualification_by_generation": false,
  "natural_control_counts": {
    "arm-exporter-controls": [
      117
    ],
    "arm-source-qualification-controls": [
      55
    ],
    "catalog-controls": [
      29
    ],
    "current-registration-controls": [
      20
    ],
    "explicit-product-controls": [
      53
    ],
    "formal-pair-controls": [
      1
    ],
    "module-registry-controls": [
      28
    ],
    "reviewed-source-refusal-controls": [
      16,
      18
    ],
    "source-import-controls": [
      141
    ],
    "source-pair-controls": [
      8
    ]
  },
  "original_cleanup_seconds": 3,
  "original_owner_seconds": 180,
  "original_whole_seconds": 570,
  "outer_control_tests": 470,
  "owners": [
    {
      "ECHILD": true,
      "name": "Prospective cloud generate",
      "returncode": 0,
      "seconds": 22.553031865000094
    },
    {
      "ECHILD": true,
      "name": "Prospective cloud controls",
      "returncode": 0,
      "seconds": 20.552381708999974
    },
    {
      "ECHILD": true,
      "name": "Prospective cloud source-controls",
      "returncode": 0,
      "seconds": 116.1630953990001
    }
  ],
  "product_qualification_inherited": false,
  "regenerated_physical_paths": 20,
  "same_byte_regenerated_path": "hia/native/README.md",
  "schema": "hia.runtime.generated-source-pair.root-review.v1",
  "seed_tree": "04642f979549af3774a5a411c04cbe136b3d3ebe",
  "status": "PASS_ORIGINALS_REVIEW",
  "whole_source_tree_reconstructed": true
}
```

## 同一Core六组formal原件

完整审件：`core616-formal-root-review.json`。

```json
{
  "schema": "hepta.audit.root-core616-formal-artifact-review.v1",
  "run_id": 53170399452,
  "head": "616daa53ec42f0e155ece0bd0d0af9f102ffdbbc",
  "tree": "dbfe82ff7ffb87d2704f807741636a75695217ee",
  "all_six_artifact_digests_and_crc_valid": true,
  "proofs_reexecuted_in_this_review": false,
  "whole_language_soundness_proved": false,
  "python_checker_general_soundness_proved": false,
  "machine_or_hardware_refinement_proved": false,
  "combined_new_runtime_release_qualified": false,
  "artifact_summaries": [
    {
      "artifact": {
        "filename": "/tmp/hia-core616-ci-a79e-r1/formal-tail/original-artifacts/Core_616daa_18415165624_Original.zip",
        "artifact_id": 18415165624,
        "artifact_name": "hia-formal-616daa53ec42f0e155ece0bd0d0af9f102ffdbbc-1",
        "bytes": 22461618,
        "sha256": "45eaacf20e6bb8c61fa597550b762237db70c068ca504d74e2cbfdd48d321fb5"
      },
      "report_count": 16,
      "source_identity_bindings_rechecked": 396,
      "retained_file_bindings_rechecked": 0,
      "positive_case_processes": [
        {
          "path": "hia-actual-borrow-traces/case_0/process.json",
          "elapsed_seconds": 1.8042163070000186,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-borrow-traces/case_1/process.json",
          "elapsed_seconds": 3.2112534030000006,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-borrow-traces/case_2/process.json",
          "elapsed_seconds": 2.044610239000008,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-cfg-borrow-traces/case_0/process.json",
          "elapsed_seconds": 2.064306563999992,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-cfg-borrow-traces/case_1/process.json",
          "elapsed_seconds": 2.459646394999993,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-call-borrow-traces/case_0/process.json",
          "elapsed_seconds": 3.3423495460000083,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-call-borrow-traces/case_1/process.json",
          "elapsed_seconds": 4.793559119999998,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-call-borrow-traces/case_2/process.json",
          "elapsed_seconds": 3.8860839980000037,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-call-return-composition/case_0/process.json",
          "elapsed_seconds": 3.7872539840000172,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-call-return-composition/case_1/process.json",
          "elapsed_seconds": 5.322300919000014,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-call-return-composition/case_2/process.json",
          "elapsed_seconds": 4.35077064699999,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-call-cfg-borrow-traces/case_0/process.json",
          "elapsed_seconds": 3.9444458659999952,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-actual-call-cfg-borrow-traces/case_1/process.json",
          "elapsed_seconds": 5.124257856000014,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        }
      ]
    },
    {
      "artifact": {
        "filename": "/tmp/hia-core616-ci-a79e-r1/formal-tail/original-artifacts/Core_616daa_18414876328_Original.zip",
        "artifact_id": 18414876328,
        "artifact_name": "hia-counted-call-cfg-616daa53ec42f0e155ece0bd0d0af9f102ffdbbc-1",
        "bytes": 31621750,
        "sha256": "012b344a79e8509d9bd758589b599b8850e3da69474d200185de5bd883bb9ea6"
      },
      "report_count": 1,
      "source_identity_bindings_rechecked": 431,
      "retained_file_bindings_rechecked": 550,
      "positive_case_processes": [
        {
          "path": "hia-counted-call-cfg/case_0/process.json",
          "elapsed_seconds": 6.089172826000038,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-counted-call-cfg/case_1/process.json",
          "elapsed_seconds": 7.175716635000015,
          "timeout_seconds": 60,
          "original_case_seconds": null,
          "returncode": 0,
          "timed_out": false
        }
      ]
    },
    {
      "artifact": {
        "filename": "/tmp/hia-core616-ci-a79e-r1/original-artifacts/Core_616daa_18414661128_Original.zip",
        "artifact_id": 18414661128,
        "artifact_name": "hia-nested-memory-events-616daa53ec42f0e155ece0bd0d0af9f102ffdbbc-1",
        "bytes": 16683859,
        "sha256": "e7ae52cd55e3bbc8774000c958755f4cee043736176cfb68aeace6333cf6286d"
      },
      "report_count": 1,
      "source_identity_bindings_rechecked": 444,
      "retained_file_bindings_rechecked": 100,
      "positive_case_processes": [
        {
          "path": "hia-nested-memory-events/case_0/process.json",
          "elapsed_seconds": 23.50531618399998,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-nested-memory-events/case_1/process.json",
          "elapsed_seconds": 23.315261507000002,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-nested-memory-events/case_2/process.json",
          "elapsed_seconds": 23.394390079000004,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        }
      ]
    },
    {
      "artifact": {
        "filename": "/tmp/hia-core616-ci-a79e-r1/original-artifacts/Core_616daa_18414606053_Original.zip",
        "artifact_id": 18414606053,
        "artifact_name": "hia-selected-heap-models-616daa53ec42f0e155ece0bd0d0af9f102ffdbbc-1",
        "bytes": 149184,
        "sha256": "475d2e994d5deee1f8e8f2ff59c3b9219b453a84711938d385d3faa9ba890944"
      },
      "report_count": 1,
      "source_identity_bindings_rechecked": 19,
      "retained_file_bindings_rechecked": 0,
      "positive_case_processes": []
    },
    {
      "artifact": {
        "filename": "/tmp/hia-core616-ci-a79e-r1/original-artifacts/Core_616daa_18414247444_Original.zip",
        "artifact_id": 18414247444,
        "artifact_name": "hia-linear-callee-memory-events-616daa53ec42f0e155ece0bd0d0af9f102ffdbbc-1",
        "bytes": 17143785,
        "sha256": "468d5266b19bd7fac79d0db4b5e04445d35ee513498d3a4776352d7c8ba5d599"
      },
      "report_count": 1,
      "source_identity_bindings_rechecked": 458,
      "retained_file_bindings_rechecked": 106,
      "positive_case_processes": [
        {
          "path": "hia-linear-callee-memory-events/case_0/process.json",
          "elapsed_seconds": 17.421487182999982,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-linear-callee-memory-events/case_1/process.json",
          "elapsed_seconds": 17.041407472000003,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-linear-callee-memory-events/case_2/process.json",
          "elapsed_seconds": 17.683330219,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        }
      ]
    },
    {
      "artifact": {
        "filename": "/tmp/hia-core616-ci-a79e-r1/original-artifacts/Core_616daa_18413503491_Original.zip",
        "artifact_id": 18413503491,
        "artifact_name": "hia-branch-callee-memory-events-616daa53ec42f0e155ece0bd0d0af9f102ffdbbc-1",
        "bytes": 18540950,
        "sha256": "1c19406235ad6cff7af1ad210b8436c7ebdadca2439390de8d67daea05d61dd5"
      },
      "report_count": 1,
      "source_identity_bindings_rechecked": 458,
      "retained_file_bindings_rechecked": 123,
      "positive_case_processes": [
        {
          "path": "hia-branch-callee-memory-events/case_0/process.json",
          "elapsed_seconds": 18.760976261999986,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-branch-callee-memory-events/case_1/process.json",
          "elapsed_seconds": 18.54343276,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        },
        {
          "path": "hia-branch-callee-memory-events/case_2/process.json",
          "elapsed_seconds": 18.759424392,
          "timeout_seconds": null,
          "original_case_seconds": 60.0,
          "returncode": 0,
          "timed_out": false
        }
      ]
    }
  ]
}
```

## 固定旧pair的Android868独立复核

完整审件：`android-public868-originals-root-review.json`。

```json
{
  "Android_Runtime_release_qualified": false,
  "all_function_ranges_RX_private_nonwritable": true,
  "archive": {
    "bytes": 3933750,
    "expanded_bytes": 23525513,
    "members": 78,
    "sha256": "fd120ff9088b2cf5dbd12e429679f3cdf7aec1064239a41e6ab53bc4a47d07d7"
  },
  "cleanup_grace_seconds": 3,
  "cleanup_reserve_seconds": 45,
  "core": "b9319740f37d115735655490a5f3a89a5132cd19",
  "full_object_text_to_linked_ELF_and_loaded_before_after_equal": true,
  "individual_cases_recomputed": 868,
  "native_integer_observations": [
    "x0",
    "SP before/after and alignment16",
    "x19-x29",
    "x18 before/after"
  ],
  "native_invocations": 1,
  "native_reruns_by_this_review": 0,
  "new_616_combination_qualified_by_this_old_pair_result": false,
  "original_commands": 22,
  "original_job": {
    "exit_code": 0,
    "host": "ai395",
    "job_id": "1a2d233265b-5600-1558",
    "state": "succeeded"
  },
  "original_owner_seconds": 240,
  "original_wall_seconds": 3.5288146560014866,
  "own_device_cleanup_confirmed": true,
  "programs": [
    {
      "cases": 256,
      "function_text": {
        "bytes": 228,
        "sha256": "b4c4f7c087d7bbd0531ff4cf6c34dee55eb0e801176b4971eba9ab1fca388c2c"
      },
      "name": "hia_portable_u8_added",
      "object": {
        "bytes": 928,
        "sha256": "267361c4c98460d26caab2873ba11b40b0c9cbcebb1ee362790ccfcd5ff2d7ea"
      }
    },
    {
      "cases": 256,
      "function_text": {
        "bytes": 228,
        "sha256": "84b32e1b71814abbd289b5339c3e3e3f7b3f790cb3da03d760ae2e5c74ce2926"
      },
      "name": "hia_portable_u8_multiplied",
      "object": {
        "bytes": 936,
        "sha256": "8617598b1dbad09f212cedb8c7160be2e53d9a2a891e09e48bb6406887335685"
      }
    },
    {
      "cases": 256,
      "function_text": {
        "bytes": 228,
        "sha256": "a62a06856ebafa48bb38e3e50a62692333b134ac2762da19f4c937f4d99c3636"
      },
      "name": "hia_portable_u8_subtracted",
      "object": {
        "bytes": 936,
        "sha256": "b77e7d77adb480d31504d29c9ba4f23fd09bc2ee24ba6beab36e4f32653e8b04"
      }
    },
    {
      "cases": 15,
      "function_text": {
        "bytes": 232,
        "sha256": "8a5ae1e7cd1aafe623b450cdc3a9dae382fc1a5135f7b7cd1b60e7c877f2db57"
      },
      "name": "hia_portable_u32_added",
      "object": {
        "bytes": 928,
        "sha256": "2952ab79a95cc4c72afe5267fc3ed45ecddd1b2dfd89d3dfaf1978c31526ca56"
      }
    },
    {
      "cases": 15,
      "function_text": {
        "bytes": 232,
        "sha256": "37fe6d95c2e3bc3de3bf61372654397a1d69f3585af2cb05ea6fa85de7884a49"
      },
      "name": "hia_portable_u32_multiplied",
      "object": {
        "bytes": 936,
        "sha256": "88379b793bd84eca7067acab17b90ec8ebacac5a4b876ee4fbbc7a4d0745d598"
      }
    },
    {
      "cases": 15,
      "function_text": {
        "bytes": 232,
        "sha256": "cc0cfe9bffa1599e7b7aa882c17cb97950ab87137fae8918af293e3ae434e280"
      },
      "name": "hia_portable_u32_subtracted",
      "object": {
        "bytes": 936,
        "sha256": "2452a28f626ccae54936612f8199c3018ef70f043156e54d2312a0794c3b07d3"
      }
    },
    {
      "cases": 15,
      "function_text": {
        "bytes": 176,
        "sha256": "1bfba3049a6cfab8d5a5c5c0fbb6f2a868b949aab1f98408e2d50e0f66302b6f"
      },
      "name": "hia_portable_u64_added",
      "object": {
        "bytes": 872,
        "sha256": "cd1652e27281f6fb32ab80870042b5cbb80be09f7fb0e487060580783fd46ca9"
      }
    },
    {
      "cases": 15,
      "function_text": {
        "bytes": 176,
        "sha256": "291f0b98783fd8e9b6f734e8027a4957c6553fd103b260a16cbb11da39c0f835"
      },
      "name": "hia_portable_u64_multiplied",
      "object": {
        "bytes": 880,
        "sha256": "c70e8c9d409d1c36ca59dc470cb36a150cbe2e629740fee8d9b85fdcb77c4374"
      }
    },
    {
      "cases": 15,
      "function_text": {
        "bytes": 176,
        "sha256": "aaa7aecd8ea0d2648400848b7d4932e6f80e839b00f2df63d7008b139c877c95"
      },
      "name": "hia_portable_u64_subtracted",
      "object": {
        "bytes": 880,
        "sha256": "2f014b8e801b66c81b775d13ffb4954f038c7de82351b9dfb85ca81513c4ea66"
      }
    },
    {
      "cases": 9,
      "function_text": {
        "bytes": 396,
        "sha256": "1318dd7368c174881bf23df82d178693599ad8db77ec5b111b8ae6c3ce3caffc"
      },
      "name": "hia_portable_six_u64",
      "object": {
        "bytes": 1096,
        "sha256": "95d7429e09e0456d4d574c440eeeb1e4ebe1e94bea7672e02fe69728b2621406"
      }
    },
    {
      "cases": 1,
      "function_text": {
        "bytes": 56,
        "sha256": "cb9a06008dfbd32a4040c4538544219c3ae9291ebd720c322a5cea4afbbaed1c"
      },
      "name": "hia_portable_constant_u64",
      "object": {
        "bytes": 760,
        "sha256": "796a3946a0731ffd667a26d5373cf8fcc9d0684c3e36189a1d171de6e7f8581c"
      }
    }
  ],
  "reference_files": 22,
  "request_originals_both_retained_all_Python_integer_values_equal": true,
  "runtime": "db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f",
  "schema": "hia.android.public868.originals.root-review.v1",
  "source_git_python_retained_before_after_byte_equal": true,
  "source_hash_bindings": 7452,
  "status": "PASS_ORIGINALS_REVIEW",
  "whole_ABI_formally_proved": false
}
```

## 普通安装链原失败的独立复核

完整审件：`installed-foundation-originals-root-review.json`。

```json
{
  "admission_metadata": [
    {
      "commands": 28,
      "domains": 58,
      "report": "REPORT.json",
      "seconds": 61.85047397
    },
    {
      "commands": 35,
      "domains": 63,
      "report": "CLONE_REPORT.json",
      "seconds": 18.069435757
    }
  ],
  "archives": {
    "admission": {
      "bytes": 2002930,
      "git_blob": "d714c08eb7efaaf60fb1f6e248ac529a211aafc2",
      "members": 56,
      "sha256": "e47cf13ddd0114f140095bc863ceb199510a94fc2c8fb6112a68df4241c2bae4",
      "uncompressed_bytes": 4495738
    },
    "failure": {
      "bytes": 939185,
      "git_blob": "c237561a3808eab02f7cbca65cbdb4e6c1f4d44c",
      "members": 64,
      "sha256": "3c3b5895c846ad620f1363fe8102f7376032f64205eb278b4059c040f2bc8733",
      "uncompressed_bytes": 4511994
    }
  },
  "cold": {
    "checks": 11,
    "modified_generations": 3,
    "original_generations": 3,
    "original_owner_seconds": 180,
    "seconds": 85.187569017,
    "status": "COLD_SELFHOST_REPLAY_PASS"
  },
  "common": {
    "captured_common_paths": [
      "/home/qq/hdb57a79/foundation-r2/scenario/core-chain/admission/ordinary-core/RAW_COMMIT.bin",
      "/home/qq/hdb57a79/foundation-r2/scenario/core-chain/coordination/gates/02-common/CONTEXT.json",
      "/usr/bin/x86_64-linux-gnu-as"
    ],
    "earlier_full_tool_inventory_nlink": 2,
    "error": "ValueError('bounded private regular file required')",
    "first_uncaptured_tool_inferred_from_exact_order": "/usr/bin/git",
    "producer_executions": 0,
    "qualification_inherited": false,
    "status": "FAIL"
  },
  "new_core_pair_qualified": false,
  "original_source_bindings_checked": 7,
  "pair": {
    "Carrier": "7a315b9f953510d6b87e9f45f6f0bec41431d95e",
    "Core": "b9319740f37d115735655490a5f3a89a5132cd19",
    "Runtime": "db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f"
  },
  "physical_object_count": 7903,
  "remote_large_custody_not_in_these_archives": [
    {
      "bytes": 14180204,
      "field": "captured_inputs",
      "path": "/home/qq/hdb57a79/foundation-r2/scenario/core-chain/CAPTURED_INPUTS.json",
      "report": "CORE_CHAIN_REPORT.json",
      "sha256": "7caaf24c237b04c3f8850514ebd7b7ef88485d3bda9aacf9152d637d019b9a6b"
    },
    {
      "bytes": 18739238,
      "field": "python_custody",
      "path": "/home/qq/hdb57a79/foundation-r2/scenario/core-chain/PYTHON_CUSTODY.json",
      "report": "CORE_CHAIN_REPORT.json",
      "sha256": "92d2dd2a8ebd97d71c4a33ff3bde7b2d1e3558456620e7c16eeaf43a1d197d36"
    },
    {
      "bytes": 16301062,
      "field": "captured_inputs",
      "path": "/home/qq/hdb57a79/foundation-r2/scenario/core-chain/coordination/CAPTURED_INPUTS.json",
      "report": "COORDINATION_REPORT.json",
      "sha256": "31d911b268d4f71e1a2fbfb2a362365a6a966695287ccefbf563018c436299de"
    },
    {
      "bytes": 18740440,
      "field": "python_custody",
      "path": "/home/qq/hdb57a79/foundation-r2/scenario/core-chain/coordination/PYTHON_CUSTODY.json",
      "report": "COORDINATION_REPORT.json",
      "sha256": "6d9d6181e3426d7d9c71069bd8642341e71f3f876f10367edf78f2ac6ee6fb19"
    }
  ],
  "review_project_executions": 0,
  "review_system_mutations": 0,
  "schema": "hia.installed-foundation.originals.root-review.v1",
  "status": "PASS_ORIGINALS_REVIEW",
  "terminal": {
    "ECHILD": true,
    "cleanup_seconds": 3,
    "closure": [],
    "owner_seconds": 13920,
    "returncode": 1,
    "seconds": 173.387700451,
    "status": "FAIL",
    "timed_out": false
  },
  "whole_installed_foundation_qualified": false
}
```

## 旧pair的Mac无默认feature完整原件

完整审件：`mac-rust-none-full-physical-root-review.json`。

```json
{
  "schema": "hepta.audit.root-mac-no-default-full-physical-archive-review.v1",
  "job": "1a2d1e44079-5600-1228",
  "core": "b9319740f37d115735655490a5f3a89a5132cd19",
  "runtime": "db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f",
  "archive": {
    "filename": "HIA_Runtime_db57_Mac_No_Default_Features_Originals.zip",
    "bytes": 12560720,
    "sha256": "294767f04d2dd557411d23f91488a9277c0faeede3dcccfc9cdfd1952b46325e",
    "members": 123,
    "expanded_bytes": 112134547
  },
  "all_member_crc_sha_size_mode_verified": true,
  "raw_manifest_preserves_integer_timestamps": true,
  "report_original_sha256": "24c5e91fe23838ba01635b718ef16ecadefce4407ac8025f6b444bf53bd6dc91",
  "new_execution": false,
  "library_identity_read_back": true,
  "prior_root_result_review_sha256": "54710d35380e5f3756a4a2424ed490e4c73390ed89ad5582a2ab4ccdbd1cf993",
  "qualifies_new_core": false
}
```
