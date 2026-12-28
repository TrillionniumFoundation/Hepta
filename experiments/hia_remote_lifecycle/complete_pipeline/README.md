# 在两轮真实 Rust MCP 和 SSH 调用间复用原始编译器

固定 [Hepta 93bea8c](https://github.com/TrillionniumFoundation/Hepta/tree/93bea8ccc50e7114404e6299920811e754cd39bd) 与 [Runtime 4268113](https://github.com/TrillionniumFoundation/hepta-runtime/tree/426811329e40b67d2c42b4bfa4bdc373059ae417)。每轮使用新的私有同机 SSH 服务和两次 stdio 会话。原始数据与用户路径留在验收主机。见[审查结果](receipt.json)。

| 场景 | 检查 | 日志 | 用时 | 结果 |
| --- | ---: | ---: | ---: | --- |
| 原始源生产路径 | 7 | 240 行 | 208.277 秒 | 776 字节对象，未执行。封存 90 项原件，外部记录描述文件摘要 |
| 显式独立消费者 | 10 | 130 行 | 98.298 秒 | 新的 1,632 字节对象，复用八种生产输入，链接并观察三个独立程序 |

每轮回读 23 种数据，为候选、Core 准入和发射分别建立真实作业。六个作业身份互异，检查原始请求、输出和重启前后的终态。原请求在同一会话及重启后各重放一次。每轮要求拒绝共享库、空回执、机器级主张和槽位查询四个请求。第二轮用第一轮的生产器和来源，不复用旧候选、证明、作业或输出。

独立消费者只处理本次受审查的循环和调用样例。用相同冷编译器构建 HIA 静态链接器，直接消费交付的完整对象。新检查器独立解析 ELF 符号和代码段，再用固定 Runtime 文件模型复核三个 4,096 字节的最终镜像、原始链接输入和执行记录。三个入口计算 37 加从 0 到 n−1 的和。n 为 0、5、8 时，数学计算、Core VM 和密封原生执行的结果分别一致为 37、47、65。MCP 生产器自身仍然只发射对象。此结果没有授予任意程序执行或部署权限，也未证明机器级精化。

## 复核

使用上述两个干净检出、同一真实原始冷报告、同一已构建 Runtime 和[上级目录](../README.md)的私有回环配置。保持原有工作目录和完整保留文件。取得两个全新目录的过程如下。

```bash
set -eu
umask 077
private=$(mktemp -d "$HOME/.hia-compiler.XXXXXXXX")
driver="$R/tests/hia_complete_pipeline_mcp_integration.py"
run_pipeline() {
    "$PY" -I -B "$driver" --runtime "$BIN" --runtime-source "$R" --hepta "$H" \
        --expected-runtime-source 426811329e40b67d2c42b4bfa4bdc373059ae417 \
        --expected-hepta-source 93bea8ccc50e7114404e6299920811e754cd39bd \
        --cold-report "$COLD" --environment-profile private-local-ssh-v1 \
        --allow-private-local-sshd --private-local-root "$private" "$@"
}
a="$private/first"
b="$private/second"
run_pipeline --output "$a" --prepare-reviewed-continuation
pin=$(sha256sum "$a/prepared-context.json" | cut -c1-64)
run_pipeline --output "$b" --execute-reviewed-object --prepared-context "$a/prepared-context.json" \
    --expected-prepared-context-sha256 "$pin"
"$PY" -I -B check.py "$a" "$b" "$R" --descriptor "$pin" \
    --completed "$(sha256sum "$b/report.json" | cut -c1-64)" --binary "$(sha256sum "$BIN" | cut -c1-64)"
```

[检查器](check.py)默认固定本次原始描述文件、二进制和第二轮报告的外部摘要。新运行需在产生证据时独立记录并保管它们。检查器复用三个固定版本的验证模块，不重新运行工件。[负例](test_check.py)在原主机以默认摘要运行，16 次内存变更全部被拒绝，前后重检原件一致。

先前有两次 SSH 试验在临时存储不足时中断。复查第一轮源生产的 59 项和扩展 ARM64 的 40 项控制端记录，逐一匹配原始请求摘要、作业、启动标识、退出记录和发布见证。前者 59 项退出 0，后者 39 项退出 0、1 项退出 2，均留有完整持久化输出。两个中断的总体验收仍计为失败。
