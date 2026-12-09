# AI395 原 native18 工具依赖修复方案（尚未执行）

只读作业 1a2590f9cd5-e37d-203e9 在 29.186190 秒完成；46 命令及 47 个 owner 完整收束。原 v2 模拟 exit 100 保留。本次使用 --simulate 的完整解析得到 12 个新安装包、0 升级、0 删除。

全部包的准确版本为 `1:20.1.8-2ubuntu8`，来源是现有 USTC Ubuntu 镜像的 `resolute/universe`。预计归档总量为 139,622,378 字节；尚未下载，下载 URI 是缓存 policy 加 Filename 的推导值。

| 包 | 预计 .deb 字节 | SHA256 |
|---|---:|---|
| libllvm20 | 30383754 | dafe20bf014c02764f72dd8b8188624d8c080dcfef8998202bf0f949843b6c0a |
| libclang-cpp20 | 14185232 | 63aef82d9c90b648a70a9a5fc304ff90c8c4feda83cb1d7108655a3269635bdf |
| libclang-common-20-dev | 780918 | 2d60b3f18127adcfc27b73b6f032635110487f6a5ba7489149e3c1c201aeab05 |
| llvm-20-linker-tools | 1330354 | 425f7cc4e0f99bbd837f5be6e872b17a1e82fd39f4ce612a49444ee7e08c5c9b |
| libclang1-20 | 8269612 | 775f5216bec6b5a1245f35cac6674ec6fba684e003d025e27ab05fbc8676a95b |
| clang-20 | 122950 | 97684fbb858bd849877f1dd1173f8cf6c2429eec9e32f796e1573fe6c8765ab0 |
| clang-tools-20 | 9495738 | 15474c1036e56c6d1fbf6973a2b279878142660bfed30e08b04afb1df26fb6cf |
| libclang-rt-20-dev | 4247176 | 27b77921956812d8a9e33e2716f644e2e5a150a584f776a4c909d3b812f2f943 |
| llvm-20-runtime | 553040 | 0830f46627f31a3940e74f80894193bf8d6a826c71f11a3b1e8646b501437602 |
| llvm-20 | 19595888 | 9960ef59508f8d3608f41d4c6470907a1c3864317d2aff5377bb23275633027c |
| llvm-20-tools | 502610 | bdf4d26ee7015a28eb7b991a41c3e7ec029fbc98a8e15ea9fed2c4add1766da0 |
| llvm-20-dev | 50155106 | 2451a82b35591d4a1b8f8852b6b3605d904588e14b08c1de8c113569c735b27b |

安装前复核 exact solver 集合及包元数据；任一变化即停止。拟使用原已配置仓库和 sudo 权限，只安装固定 12 包并禁止升级/删除。保留现有 LLVM 21，不变更 alternatives、shell 配置或仓库。

Rust 无需安装：现有 stable 实现是 1.99.1，可只在本任务环境 PATH 前加 `/home/qq/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/bin`。cargo/rustc 实际文件身份已核，rustup 代理未执行。

安装后还须完整通过原 readonly readiness（真实 `/usr/bin/clang-20`、原 dpkg 包条件、resource-dir/builtins、全部工具及依赖）；成功后才冻结正式 native18 请求。此方案不授予 F5 native18 资格，也不改原 18 脚本、内层时限或共享 21,600 秒。
