# 5526 私有 Python 字节候选：依赖缺口与独立 Core 验证路线

## 结论

现有 Hepta 普通 Source/Native Actions 可以独立推进，不需要先把这批私有 Python 候选变成可运行环境。应优先在 Root 最终冻结的 Hepta commit 上运行既有 `hia-core.yml`，保留它自己的来源、生成、cold、公开构建器与结果门。新 compiler-owned 3 MiB/full-f0 的 Native 资格仍是单独缺口；本次实际81件字节处理也只产生依赖/运行时待审状态。

本报告使用的普通 Hepta workflow 是固定 `1c2ab84be0e53369f4f09b26d4eaab7f8da43315` 下的实际正文，未将它称为当前 main 或未来合并候选的通过结果。[源码](https://github.com/TrillionniumFoundation/Hepta/blob/1c2ab84be0e53369f4f09b26d4eaab7f8da43315/.github/workflows/hia-core.yml)

## 实际字节结果与本次读取边界

固定原 ZIP 为72,197,479 B，SHA-256 `cdc436a2aa35efebd18b86b0a9f853be6ef651b22659c049ad352fe272dccb67`。一次实际 wrapper 在3.8371秒内完成，退出2，状态为 `REQUIRE_DEPENDENCY_AND_RUNTIME_REVIEW`。81件选定原件共60,688,904 B均完整校验；80件只改既有44字节RUNPATH数据域，1件ET_REL保留原字节。162件原后正文共121,377,808 B已封存。原ZIP的11件非选定payload在这次wrapper中没有inflate，未声称原archive全部payload CRC通过。

完整公开验收为 Runtime `fbcca3bd5dbe0a8455241bbc36c0fea21823a090`；结果索引为 `ecadcd9333551785fa7336e2289c83b1869d4146`。私有保全包47,824,873 B、SHA-256 `86914053622ab5654d7ff13140a15aaecd761db6848108bc13acedacc37d7584` 已明确保存成功，包含192任务文件和1个完整inventory；该新保全包的193项CRC及逐件pins均已校验。原始ZIP与新保全包的CRC覆盖范围分别记录。

本次依赖分析使用固定81件解析索引 `1fb93a673ce5653d6f70f19b49181ad816606275`、实际候选manifest `3e4f32859d161a0c909ee1cac187c0470665353d` 和原环境清单的既有pins。未重新运行wrapper、复制解释器、`ldd`、Native或Actions；原环境大清单正文未在本次重复读取。

## 21个 DT_NEEDED 名称

下表“缺身份”表示当前已取得证据没有闭合该文件的同环境完整字节与实际选路，不表示系统没有安装它。引用次数按81件原解析记录逐项重算，与原索引一致。

| DT_NEEDED 名称 | 直接引用数 | 当前完整文件身份 |
|---|---:|---|
| `ld-linux-x86-64.so.2` | 2 | 缺同一环境完整文件身份 |
| `libbz2.so.1.0` | 1 | 缺同一环境完整文件身份 |
| `libc.so.6` | 76 | 缺同一环境完整文件身份 |
| `libcrypto.so.3` | 2 | 缺同一环境完整文件身份 |
| `libffi.so.8` | 1 | 缺同一环境完整文件身份 |
| `libgdbm.so.6` | 1 | 缺同一环境完整文件身份 |
| `libgdbm_compat.so.4` | 1 | 缺同一环境完整文件身份 |
| `liblzma.so.5` | 1 | 缺同一环境完整文件身份 |
| `libm.so.6` | 5 | 缺同一环境完整文件身份 |
| `libncursesw.so.6` | 1 | 缺同一环境完整文件身份 |
| `libpanelw.so.6` | 1 | 缺同一环境完整文件身份 |
| `libpython3.14.so.1.0` | 2 | 完整原文件与候选字节已持有；解析选路仍未批准 |
| `libreadline.so.8` | 1 | 缺同一环境完整文件身份 |
| `libsqlite3.so.0` | 1 | 缺同一环境完整文件身份 |
| `libssl.so.3` | 1 | 缺同一环境完整文件身份 |
| `libtcl8.6.so` | 1 | 缺同一环境完整文件身份 |
| `libtinfo.so.6` | 1 | 缺同一环境完整文件身份 |
| `libtk8.6.so` | 1 | 缺同一环境完整文件身份 |
| `libuuid.so.1` | 1 | 缺同一环境完整文件身份 |
| `libz.so.1` | 2 | 缺同一环境完整文件身份 |
| `libzstd.so.1` | 1 | 缺同一环境完整文件身份 |

唯一已持有完整正文的直接依赖名是 `libpython3.14.so.1.0`，实际路径为prefix内 `lib/libpython3.14.so.1.0`，32,533,400 B：

- 原文件SHA-256：`1efbb819526e2d6cb2e2297843b937f85af2744b5b9ee4f39a9e3271c4349b2c`。
- 数据域改址候选SHA-256：`9f6099d2499d9a99afa73fff383a78da64afab4d77bfb49d8adce97515f03202`。
- 该文件自身仍声明 `libm.so.6`、`libc.so.6`、`ld-linux-x86-64.so.2`。这些文件的同环境完整身份尚未取得，所以单有libpython不能闭合运行时。

主解释器原PT_INTERP仍为 `/lib64/ld-linux-x86-64.so.2`；本次RUNPATH变换未修改它，也未取得该加载器正文。21个直接名称尚不构成传递闭包：其他库自身的DT_NEEDED、实际搜索结果及符号版本需要未来独立数据观察，不能从名字推定。

## stdlib、prefix 和 venv

原stage记录了9,881个prefix条目、361,937,401 B复制量，原source-before/after inventory内容相等；对应inventory pin为 `894b8cc682de492d5acec01e1a0b5db15e43e74e`。本次81件提取是ELF子集，当前候选目录不含构成完整运行前缀所需的全部纯Python标准库、配置、链接及package正文。清单摘要不能补出这些字节。

实际5526 copy workflow（blob `ae4b22302dc8914272c5bb3787ab1e8ba9d18bee`）只完成prefix复制和静态ELF保全，未含private venv创建或jsonschema安装步骤。jsonschema/rpds及其依赖的具体版本、完整包文件、native扩展/ABI、解释器路径和环境绑定仍未闭合。因此候选继续保持 `qualification=false`、`runtime_usable=false`、`approved_environment=null`，不能启用原observer来自动认可它。

## 不依赖这次Python搬迁的最短验证路线

### 1. 普通 Hepta Source/Native：直接使用既有门

固定workflow正文为 `04f6ecc9f42fa4add4b8d05aa2bcccd4228ebe4f`，76,738 B / SHA-256 `fae2e97d5851d560436d6273c40fd4ff44647808bc2f696347cfd4628f36137e`。Source和Native两个job分别配置普通Actions Python **3.14.10**，没有彼此的 `needs`，也没有引用private-copy、RUNPATH或5526环境阶段。

Source job先运行原生成器、checkers及 `git diff --exit-code`，然后按实际loader计数要求完整、无skip/expected-failure且successful。140个字面selector是选择器数量，不能当作实际测试数。其中明确包含：

- `ResourceModuleKernelV2SourceTests`；
- `ResourceModuleV2CompanionSourceTests`；
- `CompilerOwnedProfileSourceTests`。

Native job使用正常安装的工具与Python，运行原 `tools/replay_hia_selfhost_cold.py`，将同一cold报告传给既有原生组，并保留失败与stage证据。它已有 `ResourceModuleNativeTests`、Typed installed/Agent和其他Core原生门；未引用本次迁移候选。

这条路线可对最终固定commit产生新的Source及既有Native结论，不应等待20个迁移依赖缺口关闭。所有旧source/cold/public-builder检查和内层时限保持。

### 2. 新 compiler-owned full-f0：保留独立资格缺口

上述固定workflow的Native部分没有新compiler-owned 3 MiB/full-f0 selector，普通Resource Native组的通过不能转签此profile。它仍需要正规同源cold、四owner、公开 `build_compiler_workspace`、policy/provenance、R/W/W父观察与原2秒边界。这个专项不能借旧二进制、省略 `current_sources`，也不能把完整字节处理或Source通过当成Native通过。

在所读 `1c2` workflow中，新增source-producer的专门selector也尚未出现。后继共同源码若增加它，应核对最终实际workflow选择集合；不要从本文的140个旧字面selector推定未来分母。

### 3. Runtime MCP：先固定实际最终pair

独立读取的 Runtime `b503e211b84365220cc1438ba39a9e7394b54afa` audited workflow 为 `524786d4a1e472968c84fbbbf5aa5133559c1280`。它同样不依赖迁移stage，已有正常cold→Typed/Resource→MCP路线，但声明Python是 **3.14**，并非固定3.14.10；Hepta pair literal仍为 **96c2**，job总限50分钟。这些身份必须如实保留。[源码](https://github.com/TrillionniumFoundation/hepta-runtime/blob/b503e211b84365220cc1438ba39a9e7394b54afa/.github/workflows/hia-audited-candidate-integration.yml)

后继真实pair必须由Root冻结实际Runtime/Hepta提交并使用原有公开准入门，不能把旧96c2 pair或泛3.14标签转成新source-export/full-f0资格。此处只确认既有正常路线可与Python搬迁审阅并行，没有触发或认定新MCP运行成功。

## 后续迁移的最小独立工作

保持现有字节候选和审阅状态，按明确的同环境路径/加载策略取得20个缺失直接依赖（已包含加载器名称）的完整身份，核对PT_INTERP路径及别名，再闭合实际传递依赖；随后补齐完整stdlib、prefix链接及private venv/package文件。未来任何执行须另行审阅具体来源和环境，不能由新观察结果自动批准。该支线不作为普通Hepta Source/Native的前置条件。

机器可复核报告：`8054787614b0e36d97520d212e3167dcaf203cd4`，包含21行完整consumers映射、各输入pins和精确未覆盖项。
