# Root 检查点 25

本检查点更新整仓架构审计与原件核查。产品 main 没有晋级，九项整体出口仍为 OPEN。
附加父提交保留公开原件的 Git 可达性，不表示产品源码完成合并或取得冷启动资格。

## 已独立核对的实际原件

Native 原件提交 095b5ecf45fa5b5d34f668a77fd58b4e29e82565：
两组各七阶段、五次原生组件调用。全部491个ZIP成员、54670895展开字节，
逐件核对CRC、全文SHA-256、Git blob与归档模式。236份actual文件与此前Root
公开的完整清单、两份READBACK逐字相同。最终ELF没有在本检查点执行。

Formal 原件提交 30ec66be1f3ca85610f0fc240b923ba59a0e514f：
1028个路径、240份唯一内容、252273294逻辑展开字节。gzip TAR的所有内容、
四个完整公开传输片、17模块的原源码、实际.olean、owner、stdout及223条打印
依赖逐项核对。35次原始数学尝试及其中16次失败全部保留。没有重新运行Lean。

READBACK_V2.json记录上述纯数据核对，耗时1.455303670秒。工作环境重连后旧临时
目录已清空，恢复文件具有新身份；历史物理记录作为原件数据保留，不倒写成当前
inode／时间戳，也不因此重跑旧产品调用。

COLD_OWNER_ROOT_READBACK.json独立核对352d原冷启动的848字节owner、完整chain
记录和28345字节固定公开作者。真实结论是180.010151312秒期限耗尽、rc124，
清理0.023784557秒并观察到ECHILD；外层200.826424589秒未触及360秒。
Root本项只读完整所选原件，没有冒称独立读完239584296字节Actions归档。
原native_descendants_only=false继续保留，不能从早于该检查发生的失败推出其通过。

这里的passed表示数据一致性检查通过，不会将原cold FAIL变成成功。

## 读取器自身的修正

read_originals.py保留第一次数据读取器；它在formal stdout格式假设处失败。
Lean可以将公理列表打印为多行，并保留20条原unused-variable警告。
ATTEMPT001_FAILURE.json保留失败；read_originals_v2.py只修正该解析与结果文件名，
严格核对原警告位置和文字，保留完整stdout哈希与所有依赖检查。
SOURCE_V2.diff和SOURCE_V2_REVIEW.json记录改变及七个未变完整函数体。

更早一次探索性列举把formal误当ZIP产生BadZipFile；真实格式是gzip TAR。
原字节未改，失败没有触发任何产品或数学重跑。两个读取器均仅使用Python标准库，
不导入项目，不映射机器码，不启动证明器，也不读取实时进程。

PUBLIC_INPUTS_DESCRIPTOR.json保留全部固定Git位置、全文pin和输入结构。
大原件继续保存在上述父提交，未在本检查点重复存放。重建输入时应将原UTF-8
body保持为readback_raw、manifest_raw、parts_raw字符串，把完整ASCII片保持为
parts的content字段；此前Root文件和旧formal清单同样逐字恢复。
原路径与文件结构由read_originals_v2.py明确规定。

## 范围

新通用结果字节定理保留EntryReady、实际八字节读取、范围、预算、非回绕与分离
窗口前提。源定义到私有偏移的发射器对应仍在核实；真实字节绑定不能扩大成任意
x86、硬件权限／物理别名、全编译器或操作系统的证明。

统一正常入口、同源完整cold、安装自重建、实际Worker/MCP采用与退役、全Core
及跨平台产品仍须分别验收。Runtime首轮四配置因格式失败而没有运行测试；
格式后继的唯一四配置任务继续按原标准执行，未授予通过。

