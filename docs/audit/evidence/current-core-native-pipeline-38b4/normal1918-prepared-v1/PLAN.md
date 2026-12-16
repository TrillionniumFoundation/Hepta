# 显式 1918 Core pipeline 正常准备

## 固定共同来源

- Source: `b8540852a833cd58e93c5fd4db3c728eccc49931`
- Tree: `b66e053de108cc092bd339b97bf634b6aacbad13`
- 11,445 files / 726,962,949 B。
- 双亲为 Platform 正常 1917 输出 f36db62a 与 pipeline 正常目录输出 bbe46b26；共同前驱 4a53，双方各 16 个路径无交集，完整 mode/size/Git/Merkle 已独立核验。
- 保持 127 函数 Core 与已有三 raw-flat、七阶段和全部原 publication。没有混入独立 128 函数后继。

## 本次准入和执行

沿旧 a49805f0 两文件 runner，只把生产入口显式选择为 tools.hia_current_core_pipeline_native_prepare，并增加 --core-pipeline-profile current-core-native-pipeline-v1。其余五 profile、完整原 11 调用与 120 秒模块 / 30 秒 contract / 600+3+3 外层 owner 不变。原 1347 B owner 和 5276 B finally 全字节保留。

旧 1900 原 61 次 preseed 不再执行。原 13,274,599 B ZIP 由公有五段完整重构，343 members、6 products、7 roots、61 全流逐字节校验和实际新物理身份重新捕获保持原逻辑。21 项实际源输入已从新共同树逐字节核 SHA/Git 与原 report 相同；这不传递旧 cold/安装资格，也不把历史物理身份用于新运行。

原 d8b1097 的全树 SOURCE_BEFORE/AFTER 是内容/mode/Git 图；跨阶段 physical 原本只在 captured/restore 输入集检查。新 capture 复用既有 ordinary 读取结果，为全 11445 源另存 SOURCE_BEFORE_PHYSICAL.json.gz / SOURCE_AFTER_PHYSICAL.json.gz，保留 dev/ino/size/mtime/ctime/mode/nlink。原 allowed 正常输出域外要求完整物理身份不变；域内变化逐项报告，保留原字节/模式/未知文件/前后 Git/index 检查。没有额外产品调用或额外源文件读取。

## 必须由实际结果产生

本共同源现有 support 等仍是 1917 的正常产物。1918 的实际 support、manifest、recipes 等只能由本次 11 调用重新生成；输出数量、变化路径、prepared tree 和资格状态均不得预填。always 上传全部原 stdout/stderr、owner、前后内容与新物理图、实际 generated 文件、runner 和 retained 原件。失败同样保留。

## 当前状态

只进行了完整正逆差分与 7 项有限 stdlib source-capture 数据控制；未导入项目、未执行 normal11/native/安装/Worker。静态检查第一次只因 5276 B finally 边界未包括前导 LF 而失败，原件记录保留，修正检查切片后 observer 字节未改。

Runner 仍未建触发 ref；等待 Root 对固定差分的 peer。正常准备成功也不构成 whole cold、三组件 native pipeline 或安装/Worker 资格。后续以真实输出冻结 source，再走同源既有正常链。
