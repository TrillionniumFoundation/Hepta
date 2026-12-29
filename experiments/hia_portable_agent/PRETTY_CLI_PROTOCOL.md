# 已验证 Core 的 CLI 输出预登记

检验纯 HIA 排版能否在全量验证仍然执行的前提下，缩短 `normalize` 与 `import-assembly` 生成标准输出的耗时。固定 [资格程序](pretty_cli.py) 的 blob 为 `713d4cd2e2d348a50abff66ea16d303593f81842`，时序程序为 `f64f8ccb284fe9d613a8c3c3cb6dd811a0844dc9`。资格记录 SHA-256 为 `692f5ef0ebc8edc66cb2281f1d20b1bfb6bc16e1791220f6c892d9edcf21fac6`。冻结时只查过正确性和大小，未据本轮计时调整门槛。

## 使用边界

只处理由同一次真实准入产生、已排序的紧凑 UTF-8 JSON。每次调用重新执行原版 `read_bounded`，再执行 `_admit_program_input` 或 `assemble_program`。输出缓存仅用于格式化阶段，必须逐字节比较新验证所得的规范内容。调用者提供的对象、声称已验证的字节或旧摘要均不能替代当前验证。

[pretty_core.hepta](pretty_core.hepta) 只在字符串外处理结构标点，保留转义字节和键顺序，按深度插入换行、两个空格的缩进和末尾 LF。解析和准入仍由原始前端执行。输入上限 256 KiB，深度上限 64，输出不超过 1 MiB，写入前保守预留 132 字节。当受限路径拒绝时使用已验证数据的 Python 格式化。其他执行异常令实验退出。实验不处理写文件发布、替换命令行程序或部署服务。

## 对照与语料

| 方法 | 每次完整读取和准入后的处理 |
| --- | --- |
| original | `program.as_dict()` 和原始排序及缩进选项 |
| no_sort | 对刚产生的规范 bytes 用标准库 `json.loads`，利用确定的键顺序省去重复排序 |
| python_last | 与 no_sort 相同，额外保留上一份规范内容和展示结果 |
| hia | 每次新开固定 HIA 子进程，计入读写管道和等待退出 |
| context | 上一份规范内容相等时直接复用。变化时小于 16 KiB 用 Python 免重排，其他合格输入使用 HIA |

每个动作都有三个独立会话。same 重复同一 source_fusion 程序 10 次。rotating 顺序轮换 bitmap_gate、probe_header、source_fusion、pretty_core，重复 5 次，共 20 次。changes 给 source_fusion 换用 10 个不同的合法模块名，作为最小编辑快照。normalize 读对应紧凑 Core JSON，import-assembly 读对应汇编。共 14 份不同快照。计时前用未改动的 `_reference_hia_main` 检查两个动作的完整 UTF-8 输出，每个计时结果再次逐字节核对。

## 计时与判据

Linux Ryzen AI MAX+ 395，固定 CPU 1、CLOCK_MONOTONIC_RAW，种子依次为 721301 和 721302。每轮 400 次独立读取和完整验证。按动作和会话打乱区组，每 10 行用五路 Williams 交叉顺序及逆序平衡位置与相邻方法。记录每次动态选择、动作本体和排版阶段时间。后者是前者的子区间。

- 动作本体从建立会话状态或读文件开始，到取得带最终换行的 UTF-8 字节并释放该次验证对象为止。会话末次计入释放缓存。已载入 Python 前端，不计进程启动、参数解析、终端输出、磁盘发布或模型成本。预检和夹具时间计入实验总墙钟。
- 冷账本对每个启用 HIA 的独立会话全额扣除一次实测资格收据核验、固定 X 编译、映像绑定和最终关闭。热账本假定同进程已有该固定映像。每次 HIA 调用仍从头执行独立子进程。缓存命中不启动子进程。另报六个会话共享一次构建的差值。
- `display_pass` 要求 changes 与 rotating 的两个动作共四个会话，context 相对 original 的排版阶段差值逐项付清全部冷费用后仍为正。`action_pass` 使用同一组会话的完整动作本体，要求四项冷净额均为正。`strong_pass` 要求相对 no_sort 和 python_last 的八项完整动作冷净额均为正。每项判据均要求两个种子各自达成。same、首请求、单纯 hia 路径和共享方案单列，不能替代这些判据。

输入、输出、固定映像、选择或交错顺序错误即退出。观测到 CPU 变化使该轮判据失败。记录损失，不按成绩重测。回放重新生成夹具、官方输出、交错顺序、选择和所有账本，不能重演历史时钟。

```bash
taskset -c 1 "$P" -IB pretty_cli.py --source-root "$M" --compiler "$X" > pretty-qualified.json
"$P" -IB pretty_cli.py --source-root "$M" --replay pretty-qualified.json | cmp - pretty-qualified.json
for seed in 721301 721302
do
  taskset -c 1 "$P" -IB time_pretty_cli.py --source-root "$M" --compiler "$X" --seed "$seed" > "pretty-$seed.json" || exit 1
  "$P" -IB time_pretty_cli.py --source-root "$M" --replay "pretty-$seed.json" > "pretty-$seed.score.json" || exit 1
done
```
