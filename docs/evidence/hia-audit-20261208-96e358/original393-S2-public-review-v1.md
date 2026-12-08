# S2 原 393 项已有证据的完整复核

原作业 `1a25590623d-e37d-1c2b4` 已确认 succeeded / exit 0，完整、持久化、无 timeout。完整日志包含 **393 个唯一方法，全部 ok**，47 个原 selector 与冻结 S 的声明及实际 child argv 一致，原 child 预算仍为 **900 秒**。

这是运行时未提交 S2 工作树上的 **original393 历史来源控制域**。它不构成当前产品执行、已发布 S2/F、fresh cold 或 exact-head formal 资格。

## 全量读取及来源绑定

已使用只解析数据的隔离 Python 标准库程序，完整读取 **14,256,954 字节**的 RESULT，严格解析 UTF-8 JSON；拒绝重复对象键、非有限数值及尾随内容。RESULT 全 SHA256 与独立 `h_file_info` 的完整文件哈希一致。先前的短前缀读取仅用于识别字段结构，没有被当作完整读取。

两份 INPUTS 各为 **2,494,526 字节**，完整原始字节与解析后的对象均一致。每份覆盖 **9,323 个唯一路径、600,104,947 字节**；全部记录中的文件长度、SHA256、mode 和原 index blob 字段均保持一致。完整 RESULT 的 before/after 摘要也与两份清单的真实哈希、文件数及总字节匹配。

还完整读取并严格解析了内层 `gate/result.json` 的 **13,018,052 字节**，其实际文件哈希符合外层记录，整个 JSON 对象与外层 RESULT 内嵌值相等。来源 reader 记录的 9,323 项物理输入前后映射相等，并全部匹配独立 INPUTS。

本复核只读取已有证据与 post-run checkpoint；没有读取正在修改的 live source，也没有重新运行测试、HIA 或 Lean。

## 原方法与模块范围

完整 `gate/tests.stderr` 为 83,436 字节，得到 393 个唯一完整方法 ID；所有方法均属于原 47 selector，0 failure、error、skip、expected failure、unexpected success。全部 selector 涉及 46 个模块。

原 qualifier 报告已比较完整原测试模块字节。本复核进一步将 **全部 46 个原模块的记录 pin 与 materialized historical map 逐项比较**，并将全部 46 个物理模块 pin 与实际 INPUTS 比较，均一致。这里区分了原 qualifier 的真实字节比较与本次对已记录证据的复核，没有宣称本次重新读取执行了这些模块。

六个物理模块通过已有来源关系投影到原比较字节，完整路径及全部 46 模块 pin 见配套 JSON。这种历史控制不能自动代表当前产品语义。

## 精确计时

| 层次 | 秒 |
|---|---:|
| 最外层观察作业 | 60.75129523174837 |
| qualifier 外围调用 | 58.706299195066094 |
| child 实际调用 | 46.975724345073104 |
| unittest 原日志 | 46.558 |
| 原 child 限额 | 900 |
| 外层 watchdog | 930 |

这些是控制组的运行计时，不是 HIA 产品性能基准。

## 运行身份与后补 checkpoint

原运行 HEAD 为 `2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5`，index tree 为 `245c8d19029b2c7631643b84d19455e15cf80803`。以下四个实际工作文件的输入 pin 对应通过 31 项局部控制的版本：

| 路径 | 字节 | 实际文件 SHA256 |
|---|---:|---|
| `tests/fixtures/hia_merge_source_predecessors_v1.json` | 889965 | `09cdc4bfc626e6df3e3cc8b09d7cb0b61cff5ca6abc2eedc30b7ccbf59fef5e7` |
| `tests/test_hia_caller_qualifier_source_gate.py` | 15981 | `f5f68f62ec8fc5584a5dbf4f08de81faa35b8b0d0c12f981f04c3ede6f172ebd` |
| `tests/test_hia_merge_source_history.py` | 23124 | `456ec9b54ddd215f1816d571e550b6ccc3c21905070f8b248eed42760cd05adc` |
| `tools/hia_merge_source_history.py` | 27086 | `09a71caa92a54782f83f159984e20eeca561e8062f2c89c827e53dcd72b09122` |

后来建立的私有 checkpoint 为 `574b294b1701b2e9cbcb7a2747279cd0dd4b9967`，tree 为 `fa872b806fb64670048815f44c1c6e1e60bffadb`，ref 为 `refs/heads/codex/hia-s2-controls31-20261208-96e358`。其 CHECKPOINT.json 完整读取 **1,965,215 字节**，SHA256 为 `fa684416cbc32d1b980a6ebe6ce950ae3ba2690b2e54eb024ce7759bb78d0710`；其中全部 9,323 个文件的路径、长度、SHA256 与 mode 与原运行输入完全相同。

这是在运行后建立的字节恢复 checkpoint。原记录明确 `qualification_inherited_to_checkpoint_commit=false`，不能将早先工作树门禁改称该后补 commit 的 exact-HEAD 验收，更不能称为已发布 S2/F 验收。

## 原始证据哈希

| 文件相对路径 | 完整字节数 | SHA256 |
|---|---:|---|
| `RESULT.json` | 14256954 | `4f039dff3cb41a960cfaa6a7fbfb8a2a3b951f9c7cfc305aaea30450dc840add` |
| `INPUTS-before.json` | 2494526 | `a44c1bdf39b9bffc2862e253f4fb37417099762e19e331fcc3cef9af945f45ff` |
| `INPUTS-after.json` | 2494526 | `a44c1bdf39b9bffc2862e253f4fb37417099762e19e331fcc3cef9af945f45ff` |
| `gate/tests.stderr` | 83436 | `903a7e785f6a8f229eddf625726d5ff396b8eb38e096b394a929509c0a6eda25` |
| `gate/result.json` | 13018052 | `401e7f1ac1021e32cc73de32a91b7c4eeb0d9fc47dd8ff3f54fa35b6a1412f02` |

原始 RESULT、清单及日志保持原样。所有新解析结果和本说明另存新文件。原 S native 15 块失败和此前 old19 失败仍保留；本次 393 项通过不会覆盖它们。
