# R24：实际生成的新 Core / Runtime 固定组合

固定组合已发布：Core `b9319740f37d115735655490a5f3a89a5132cd19`，Runtime `a568484798b8236f026b3cb557c928326d7aef75`。Runtime 的二十个变更文件来自 [53135579488 attempt 1](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53135579488) 的实际生成产物；完整 119 个原件成员、全部源码前后表、进程回执和生成文件均已核验。原作业耗时 221.431414767 秒，原 180 秒 owner、3 秒 cleanup、570 秒总预算保持不变。

## 实际结果

Core 官方生成链完成 121 条维护命令、102 个 Core 作者、288 份输出重放，原 126 项源码控制全部通过。同一 Core 提交的 [formal run 53135461083](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53135461083) 六项作业全部成功；[module MCP run 53135461084](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53135461084) 十五个步骤全部成功。

Runtime 原 119 项公共控制、20 项注册控制、18 项来源拒绝控制、16 项历史控制，以及 ARM 55＋117 项全部通过。新子提交进入自己的完整产品检查；快照时身份、Rust、storage 与 hygiene 作业正在排队或运行。

ARM 诊断分支 445444b1 的原 373 项 hygiene，以及 117＋55＋16 项元数据控制通过。完整 Rust/CLI 检查继续执行。原本地 373 项中的 ENOENT 失败保持原样，实际 descriptor/owner 方法未修改。

## R23 统计口径更正

R23 将 121 写成作者数量。完整 H4cf 与 H783 原件均显示：121 是维护命令数量，Core 作者数量为 102，重放输出为 288。R23 原快照保持不变，本文件追加更正。

## 原件与资格范围

本包包括成功 Runtime 生成作业的完整 ZIP、原始日志、源码核验、精确提交的 GitHub 作业元数据和 ARM 派生检查。ARM 完整 13,837,426 字节原包已逐成员校验并保存；其 33 个分片已锚定 Runtime 审计提交 3e5abfc30eb83572db0706c0bdeff8ed96a94d40，可恢复全部 202 个成员。

旧 C7/R4 的已通过 release 53122020415 与新固定组合各有独立证据。源码生成、实际执行、安装和恢复保留各自真实状态。跨主机、Android、通用证明与完整 NDU 成本继续推进。

ORIGINALS_MANIFEST.json 列出完整大小与摘要。分片按清单顺序连接并 Base64 解码即可恢复 ZIP。容器使用固定时间戳，原始时间字段逐字保留。临时签名地址、凭据与私有 Library 标识不收录。
