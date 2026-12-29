# 原生校验早期 primitive Core，再以 v6 发射

这个 Linux x86-64 实验在[普通输入命令](../inputs/README.md)之外提供一行显式请求 `upgrade-v6`。请求正文只接受 primitive v1、v3、v4、v5 JSON。需要补充标量入口时，在第二行写 `exports(...)`，保留真实原文。已有导出的程序省略第二行。早期 v2 有歧义，复合类型和当前 primitive 也不走这一入口。

```bash
set -euo pipefail
{ printf 'upgrade-v6\nexports(calculate)\n'; cat examples/hia_safe_core/scalar_add.core.hepta; } |
    env -i PATH= "$V/second/compiler" > calculate.o
```

[入口](entry.hia.inc)先把原始 JSON 交给 HIA Core 检查器，调用[历史版本检查与渲染](../historical/README.md)，再把得到的 v6 汇编及所选导出交给原请求层重新解析、校验和发射。输入 JSON 上限为 147,456 字节，转换阶段保持 15,360 个节点、128 层深度和 1 MiB 输出缓冲区限制，原始和目标 Core 还须满足各自的独立检查。版本转换不放宽调用、资源、效果或借用规则。

[构建脚本](rebuild.sh)重建原历史转换器，从中只保留 5 个函数。[重命名程序](rebind.hepta)避免与已有渲染器冲突。其他渲染助手沿用已校验的公共实现，其中 f19 具有较大的全局上限，但仍检查本次传入的 1 MiB 缓冲区。原输入命令的函数体未改。

## 复现

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录运行。S 是本目录，I 是 inputs 的构建目录，P 指向 [63dedc1](https://github.com/TrillionniumFoundation/Hepta/commit/63dedc1fc604fa67689e3f9a2f886557629d824b) 的 examples/hia_selfhost_capacity。V 是工作区外尚不存在的新目录。COLD 和 SHA 是冻结根的可信冷启动报告及外部摘要。

```bash
set -euo pipefail
bash "$S/rebuild.sh" "$I" "$P" . "$V"
python3 -IB "$S/check.py" "$V" "$P" "$COLD" "$SHA"
```

两份工具各有 452 个可达函数和 6,220 个基本块。两代后继分别读取完整源码和 JSON 重建两个映像，也逐字节重建了 745 函数应用。

| 命令 | 源码字节 | 映像 SHA-256 |
| --- | ---: | --- |
| compiler | 1,849,973 | `ffbeca85815b1f1305ca5931e929b90826762a7ad789f96ad112408264104955` |
| wide | 1,850,059 | `b88131c43a1c560f6d0d0316a1d0dcd3e27e44f0bf664cba9f894dada208d126` |

[固定的九份旧输入](../historical/plans.list)生成对象均与先转换、再独立组装的对照相同。products.sha256 的摘要为 `14c1c7ea2344fc6ab2e68a8623d8ca9fb3f15de40d1a80316d7e634cebef5be2`。未加显式升级请求仍拒绝。上代命令不识别新前缀，按汇编文本先检查行宽。前八个带前缀的请求退出 2。第九份原文是 143,935 字节的单行 JSON，超过 16,384 字节行宽上限，退出 3。[独立检查](check.py)覆盖这两个紧邻的行宽边界，并按原始 schema 检查输入、对照规范化后的整个 Core。公开发布及默认配置未改，未证明任意机器产物的完整语义精化。

[原生两代重建与逐个样本的核验结果](evidence.json)
