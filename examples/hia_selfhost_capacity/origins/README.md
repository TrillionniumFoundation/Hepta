# 在 HIA 原生命令中传递 v4 返回借用

在 Linux x86-64 上从[上一代命令](../elaborate/README.md)重建。新增路径使用原有 v4 类型所有者、构造器和函数降低规则。调用方提交原始复合 JSON，不能提交推断过的借用槽位。程序仍须通过原始输入检查和展开后的 Core 检查。

```bash
set -euo pipefail
bash "$S/rebuild.sh" "$E" . "$R"
{ printf 'elaborate\n'; cat "$S/view.v4.fixture"; } |
    env -i PATH= "$R/second/compiler" > view.json
{ printf 'composite\n'; cat "$S/caller.v4.fixture"; } |
    env -i PATH= "$R/second/compiler" > caller.o
python3 -IB "$S/check.py" "$R" "$S/.." "$S/../fold/check.py" "$COLD" "$SHA" > origins.json
python3 -IB "$S/behavior.py" "$R" > behavior.json
```

当前目录用冻结的 `12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992` 源码树。`S` 指本目录，`E` 为上一代的构建目录，`R` 是不存在的输出目录。冷启动回执和 SHA 仅用于独立核验。构建不用 Python。检查器需要仓库依赖，行为测试另用系统链接器装载固定的测试对象。

[仅有 view 的输入](view.v4.fixture)可返回已检查的 primitive v8 程序。原语言只将参数与结果全部为标量的复合函数导出，因此该程序的导出表为空。直接对象入口仍对空导出表返回 2 并且不写对象。[包含调用者的输入](caller.v4.fixture)导出 `length_after_forward`，它分配缓冲区，把只读视图交给私有函数，读取返回借用的长度，依次结束子、父借用并释放缓冲区。

## 源码改动与独立对照

[编辑配方](protocol.hia.inc)仅触及八个既有函数，另加[十个 HIA 辅助函数](origins.hia.inc)。构造阶段的种类 4 对应返回来源，类型服务的另一阶段用同一编号表示部分初始化。只有构造循环调用新适配器，其他请求和回复仍走原处理器。已有类型所有者核对参数、类型、可变权限和字段路径。适配器核对帧长度、数量、原名和偏移，将登记表连同函数送给原有降低器。最终仍经过同一 Core 准入、渲染和直接对象发射。

[复核](check.py)重放十二处有序编辑、检查旧函数差集及新增调用关系，分别从汇编和 JSON 重新生成两代映像，复核历史命令、B3、五个原始复合程序及明确的拒绝对照。[语言对照](controls.py)同时调用公开源检查器，核对十一份 v4 正例及排序版本。每份展开结果都比较完整 Core。存在标量导出时比较对象字节，空导出时核对两条对象路径的拒绝。另有二十份 v4 相关错误输入和三十份先前的错误输入。

该配置仍保留深度 64 的部分初始化声明拒绝例。独立行为测试只检查指定对象在 265 个输入上的返回值并核对入口可见性，没有证明任意机器码、内存行为或所有调用者的安全性。默认发布路径保持原状。
