# HIA 汇编器直接汇编自己的源码

在 Linux x86-64 的实验入口，汇编器可以读取自身完整的 HIA 文本，进行解析、Core 准入和渲染，再直接发射下一代机器码。每次自编译只启动一个 HIA ELF，标准输入是源码，标准输出是新 ELF。先前 [Core 入口](../checked/README.md)负责产生第一代。后续两代均从 HIA 文本重建。

[独立检查](check.py)核对源程序、实际 Core、全部函数体、原生发射结果和冷启动来源。[实测结果](evidence.json)涵盖两个汇编器目标和一份大程序。

| 构建目标 | 源码字节 | 函数 | 块 | 操作 | 机器字节 |
|---|---:|---:|---:|---:|---:|
| 普通输出命令 | 1,284,986 | 284 | 4,403 | 20,101 | 1,677,074 |
| 扩容输出命令 | 1,285,072 | 284 | 4,403 | 20,103 | 1,677,085 |
| 多函数处理程序 | 2,038,791 | 745 | 7,683 | 33,136 | 2,505,016 |

扩容命令能生成与自身完全相同的文件，也能生成普通命令。普通命令生成先前的多函数处理程序。两个命令的输出缓冲配置不同，不能互换二者的期望摘要。原始核验规则仍拒绝这三份大程序。

## 从已有 Core 工具继续重建

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录，S 指本目录，B 和 W 分别是 checked 与 whole 构建目录，O 是工作树之外的新目录。P 为带项目依赖的 Python 3.12。COLD 与 SHA 取自同一冷启动。独立检查器还读取前一阶段的 cases.py、whole/check.py 和 checked/check.py。

```bash
set -euo pipefail
ulimit -c 0
bash "$S/rebuild.sh" "$B" "$W" . "$O"
"$P" -IB "$S/check.py" "$O" "$S/.." "$COLD" "$SHA" > "$O/evidence.json"
env -i PATH= "$O/second/wide" < "$O/wide.hepta" > "$O/next"
cmp "$O/next" "$O/second/wide"
env -i PATH= "$O/second/compiler" < "$O/whole.hepta" > "$O/application"
cmp "$O/application" "$W/direct"
```

## 适用范围

仅大容量 v1/v9 路径采用提高后的限制。限制分别测试，包括 8 MiB 源码、65,536 行、16,384 字节行长和 768 个函数。它们不构成所有组合均可处理的承诺。旧版输入、未结束的借用、重复定义、截断、缺失依赖与空输入另有对照。语言覆盖、机器码精化、平台发布和可信种子仍需独立判断。本目录不替换公开产品入口。
