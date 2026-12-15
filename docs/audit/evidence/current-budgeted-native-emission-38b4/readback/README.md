# 当前预算模块的原生机器码生成记录

产品候选：`3dafdf1b1fbe8839121d961bf23e2c81563598a1`。三个 HIA 源文件由正常作者生成；它们的完整 canonical Core 来自另一份明确记录的生成观察。这里记录实际 HIA 汇编器、projector 和直接机器码后端的输入、输出与失败，尚未将候选升级为主分支或整套 core 自举完成。

## 实际结果与连续性

1. `v1/`：九次编译调用，前八次成功。三个 HIA 源均由原生汇编器生成与 canonical Core 完全相同的字节，三个 projector 也成功；frontend 与 object 分别生成 128,666 和 178,344 字节 flat。第九次 linker flat 调用返回 2，stdout/stderr 均为空。该观察器错误地对 linker 统一选用了不支持除法/余数的 bulk-word 后端。不能据空 stderr 声称定位了内部第一条拒绝分支。
2. `div-v1/`：按正常 preseed 的 profile 规则选择既有 div 编译器。原生汇编器实际成功生成 315,476 字节的 v9 Core，但观察器错误地断言其版本应为 v8，因而记录 FAIL。既有 `seed_div_backend.hepta` 本来就声明 v9；产品汇编调用 rc=0。该失败结果保持原样。
3. `div-continuation-v1/`：读取前一步实际成功的 Core，逐字节绑定其原 RESULT；没有复跑成功的 assembly。剩余四次正常调用依次通过 projector、v1 后端、实际 product filter packer、所得 div 编译器。最终 linker flat 为 167,174 字节，SHA-256 `97888d693db5824886611a634d6bcf37fc4aa6bc5055955a15367b6be46665e5`。此观察总墙钟为 0.676006065 秒。

三个最终模块都完成了真实 `HIA → Core → projected wire → machine code`。后两段每个原生调用沿用正常 30 秒上限与 3+3 秒清理窗口；第一段保留其原始 60+3+3 秒观察。没有通过增加编译器容量、修改合法 linker 算术或覆盖失败结果获得通过。

## 证据范围

`readback/check.py` 仅读原件并核对全部 42 个 stdin/stdout/stderr 字节流；它不执行产品。全部 14 次调用记录为 13 次 rc=0、1 次 rc=2，各次根进程均已回收且结束检查未见存活进程组。完整历史后代进程清单仍未被证明，记录明确保留该限制。

没有执行三个最终模块输出，因此这里不声称其完整运行语义、预算耗尽行为、模块 ABI、性能或整套自举已经合格。既有源码控制项和新机器码生成是不同验收阶段。这里也未新增或执行 installed-entry fixture。

首段编译器来自既有原件，后两段来自同源 `27cf72205df9af0c740f13c1f54acc078ee2b0df` 的 normal run `49664052864` / artifact `16939965597`；所用已有编译器字节相同。normal 检查的资格没有被转移给新模块候选。
