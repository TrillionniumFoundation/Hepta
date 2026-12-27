# 单行 HIA 机器计划审阅

该命令面向已选定位置的 agent。输入是 HIA v2 或规范 v1 源文件与绑定它的 hia-machine.v1 侧车。可以审阅一个全计划的指令选择字段，也可以审阅一个函数内单个 SSA 值的放置位置。目标固定为 Linux x86-64 SysV ELF64 ET_REL，底层使用既有 v5 后端。不会改源文件、写回计划、返回可执行字节、链接、运行目标或替调用者选优。

## 用法

在仓库根目录，使用可信的干净 Python 环境。关闭 HEPTA_ 和 HIA_ 环境选择器后运行。以下示例的 S 和 P 指向已有源与计划。可用已有的模板命令单独创建新计划。

~~~bash
( set -C; python3 -I -B -S tools/hia_plan_text.py template "$S" > "$P" )
~~~

审阅器只有下列只读命令。可选的 --expect-sidecar 和 --expect-core 是上一轮已知的 SHA-256。若调用者看到的是旧输入，审阅器会拒绝整次请求。

~~~bash
R=experiments/hia_plan_review/hia_plan_review.py
python3 -I -B -S "$R" profile
python3 -I -B -S "$R" instruction "$S" "$P" move_immediate
python3 -I -B -S "$R" place "$S" "$P" choose flag
python3 -I -B -S "$R" place "$S" "$P" choose flag --expect-sidecar "$PLAN_SHA" --expect-core "$CORE_SHA"
~~~

下面的自足示例只在临时目录生成测试输入。函数 inc 有三个标量定义。将 x 放在 r8 或 r9 时省去一个值槽，局部帧从 96 缩至 80 字节。在 80 字节上限下，原 stack 选择可通过寄存器验证，但应在完整构建中被帧预算拒绝。两个叶寄存器选择应当都可以提交给调用者审阅。

~~~bash
set -euo pipefail
D=$(mktemp -d)
trap 'rm -rf -- "$D"' EXIT
cat > "$D/inc.hepta" <<'HIA'
hia-asm.v2 hepta.hia.program.v9 frame_probe
exports(inc)
fn inc(x:u64) -> (u64) effects() entry(start)
block start(*)
  k:u64 = const 1
  y:u64 = int.add.wrap(x,k)
  ret(y)
end
HIA
python3 -I -B -S tools/hia_plan_text.py template "$D/inc.hepta" |
  sed 's/^limit frame .*/limit frame 80/' > "$D/inc.hiamachine"
python3 -I -B -S tools/hia_plan_text.py choices "$D/inc.hepta" "$D/inc.hiamachine" inc x
python3 -I -B -S experiments/hia_plan_review/hia_plan_review.py place "$D/inc.hepta" "$D/inc.hiamachine" inc x
python3 -I -B -S experiments/hia_plan_review/test_hia_plan_review.py -v
~~~

## 结果如何读取

- baseline 单列当前选择，包含它自身的失败原因。candidates 只含修改一行后成功的不同选择。rejected 保留其余修改及失败阶段。候选顺序固定，没有按照大小、速度或收益排序。完整审阅没有可行修改时仍返回成功的空列表。
- line 是从 1 开始的侧车行号。before 与 after 不包含行尾 LF。提交给上层时先核对 input_sidecar_sha256 和原行，保留其余字节，仅替换这一行，再核对该候选的 sidecar_sha256。指令字段包括 move_immediate、alu_immediate、scalar_select。每项都控制所有匹配操作，不能单独改某个 PC 的编码。
- admissible 表示独立的 validate_plan 结果。通过后仍要将候选原文传给 [hia_plan_text.build](../../tools/hia_plan_text.py)，重新验证源、规范 Core、借用入口、帧、正文和两次发射的一致性。只有 feasible 为真时才给出核对过的对象、正文、计划与实现摘要。预算失败的 error.line 指向预算行，minimum 和 excess 对应该次报告的最低需要量及超出量。先触发帧限制时不会继续测正文。
- text_bytes 是 ELF 正文长度，object_bytes 是整个对象长度。max_local_frame_bytes 是单个函数中最大的局部帧，不含调用链累计空间。delta 等于候选减当前选择。若当前选择不可行，delta 为 null。相同对象仍可对应不同计划，same_object 标出这种情况。指标没有说明运行速度。
- API 为 review(source, data, instruction=...) 或 review(source, data, function=..., value=...)。输入只接受源码文本或字节与不可变侧车字节。profile 提供大小及预算上限。一次请求最多 8 个方案，包含基线。结构无效、源码或预期身份不匹配、对象回验漂移时整次失败。CLI 将错误 JSON 写到标准错误并以 2 退出，不输出部分候选。

## 与既有接口的关系

原 [placements](../../tools/hia_plan_text.py) 保留为快速的寄存器准入查询。其 object_checked、budgets_checked 均为 false。本审阅器复用同一解析器、允许集合和完整构建接口，并从实际 ELF 再读正文与计划身份。一个不符合预算但可解析的原方案仍可获得合规的单行修复。源或计划结构错误必须先修复，不能用候选查询绕过身份绑定。

此处为独立开发入口。tools 下的 Python 文件会被 [启动源清单](../../hepta/hia_current_module_sources.py) 递归收录，故新增脚本保留在 experiments 下，未改动已冻结的启动清单。没有将这项开发实验纳入自举交付、部署许可、性能验收或全域安全证明。借用入口依然要求调用方保证外部缓冲区有效。

## 独立回归

在 Linux x86-64、CPython 3.14.4 上用隔离模式运行 8 项测试，全部通过。另以独立进程请求 profile，退出码 0。测试在干净的 0785eef 克隆中仅放入两个已回读脚本，[observed.json](observed.json) 记录两个脚本的内容摘要和原始测试输出。单元测试包括按帧和正文预算拒绝、参数冲突修复、借用入口、身份过期及映射不一致，未运行生成的目标代码。

~~~bash
python3 -I -S -B experiments/hia_plan_review/test_hia_plan_review.py -v
~~~
