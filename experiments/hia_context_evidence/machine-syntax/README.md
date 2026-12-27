# 显式机器计划与逐指令布局检查

[weighted.hiaplan](weighted.hiaplan) 与 [weighted.hepta](../agent-contract/weighted.hepta) 配套。HIA 源仍使用 hia-asm.v2，未改写 v1 或 Core。新增的独立文本描述一份 Agent 已选择的寄存器方案、目标约束和预期布局。不要把该文件附加到普通汇编器输入。

## 声明的含义

- 目标限 Linux x86-64，SysV AMD64 基本指令集。文件只接受所列声明，目标能力和可选寄存器仍由 hia_plan_profile 提供。
- function、source、core 分别绑定函数、原始 UTF-8 字节和规范 Core。源文件不同，即使只改空格，也要重新绑定。
- 合法调用和有效返回环境由调用者保证。检查器要求返回值与 Core 在模 2⁶⁴ 下相等，函数体无数据访存。RET 对返回地址的读取依赖有效调用环境。只支持固定的前后条件，不能据此推断通用契约证明。
- 布局限于 .text 从文件第 64 字节开始、16 字节对齐的单符号 ELF64 ET_REL。预算 1 至 644 字节。超出预算拒绝，不自动删改步骤。
- 每条 step 按计划顺序明确值名、形式、目标寄存器和操作数顺序。literal 的目标写为减号。return 给出返回值当前所在寄存器。原始操作、类型和效果由源文件决定，指令是否合法由后端检查。
- 每条 at 指定正文相对偏移、长度、机器指令角色与原始 Core 操作索引。copy、return_copy 和 ret 都要列出。内联常量的附加来源在返回的 additional_sources 中。指令、位置或边界改变均要求重新核验。
- 文件使用 ASCII、单空格、LF 和末尾换行。无默认选项、通配指令、原始字节和自动执行。语法错误报告行号与预期值。涉及寄存器存活性的拒绝来自后端，不会根据局部候选擅自改写。

## 复验

按[只读服务说明](../agent-machine)准备固定在 9628db1 的独立源树。客户端必须在该树外启动。example 从服务查询显式方案并冻结约束。verify 再次启动服务，以文本计划和原始源为输入。输出中的文件和源码范围均为半开区间。

```sh
python3 -I -B plan.py --checkout "$CHECKOUT" example --budget 14 | cmp - weighted.hiaplan
python3 -I -B plan.py --checkout "$CHECKOUT" verify ../agent-contract/weighted.hepta weighted.hiaplan | cmp - weighted.json
python3 -I -B controls.py | cmp - controls.json
python3 -I -B plan.py --checkout "$CHECKOUT" replay | cmp - observed.json
python3 -I -B replay_text.py freeze --checkout "$CHECKOUT" | cmp - layouts.json
python3 -I -B replay_text.py verify --checkout "$CHECKOUT" | cmp - readback.json
```

在 96 项冻结记录中，首次回放对照原 MCP 收据，第二次从独立协议会话冻结文本，第三次从文本重新获得每条寄存器指令和布局并向新服务发送请求。最终 83 个不同 Core、85 份不同对象、1,345 条指令全部一致。39 项本地负控包括参数、布局、效果与回执绑定错误。验证使用限定的算术检查，未执行或部署产物。全局布局搜索、任意 ABI、溢出到栈和跨函数优化仍未加入。
