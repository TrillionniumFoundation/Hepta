# 可重建的 Linux x86-64 HIA 工具包

三个静态 ELF 和对应 HIA 源文件一起打包。使用可信的 Linux x86-64 私有可执行目录，实测页大小 4 KiB。工作目录须尚不存在，放在源码树外。冷启动需要仓库的构建和测试依赖，含 /usr/bin/python3.12、系统链接器和 GNU 工具。若已有上一版 [hia-self](../hia_inprocess_build) 的完整目录，也能在无 Python 的情况下升级。工具自身通过标准输入输出工作。

~~~sh
set -euo pipefail
umask 077
H=$(pwd -P)
D="$H/experiments/hia_self_release"
W=$(mktemp -d)
bash "$D/build.sh" "$H" "$W/fresh"
bash "$D/build.sh" "$H" "$W/upgrade" "$W/fresh/cold"
cmp "$W"/{fresh,upgrade}/hia-linux-x86_64.tar.xz
tar xf "$W/fresh/hia-linux-x86_64.tar.xz" -C "$W"
cd "$W/hia-linux-x86_64"
sha256sum --strict --quiet -c SHA256SUMS
./frame.sh src | cmp - rebuild.bundle
./hia-self <rebuild.bundle | cmp - hia-self
./hia-self <assemble.hepta | cmp - hia-reg
./hia-self <check.hepta | cmp - hia-reg-check
./hia-self <example.hepta | cmp - example.o
{ printf 'HIAREG01 2 flow_saturate\n'; ./hia-reg <saturate.reg; } |
    ./hia-reg-check | cmp - receipt
~~~

## 作用与边界

- [cold.sh](cold.sh) 先复核冷启动记录和种子，再为统一发码、完整名义类型及进程内构建依次生成工具。该过程仍需初始宿主工具和可信检出。两条路线共享种子，逐字节重现仍不构成异源编译互证。
- [build.sh](build.sh) 先核对旧二进制及 13 份源文件，再替换 [空白处理模块](../hia_whitespace)，重新封装。新版必须同时重建自身与旧版。只带走解压目录也可以日常汇编和再次自建。frame.sh 是可选的源码装帧工具，rebuild.bundle 可直接喂给 hia-self。修改源码后需重新判断产物的正确性及可信度。
- [hia-reg](../hia_register_x64) 由 hia-self 生成，输入显式寄存器计划，输出可重定位 ELF。[hia-reg-check](../hia_checked_register) 独立读取预期的参数个数、符号名与 ELF 字节。仅当退出成功且整个调用管道无异常时使用记录后面的对象副本。接口信息由调用方指定。检查覆盖窄子集的封装、指令与可读状态。通过检查的函数仍可能计算出错误的答案。
- 此包不启动任何服务，不执行输出的示例对象。没有打包运行时、移动端工具、Agent 或外部证明器。只构建经过审阅的源文件。执行产物需独立的信任与隔离策略。

## 复现记录

同机分别从冷启动和已有的旧版目录生成，再换目录解包复核。实测 GNU tar 1.35、xz 5.8.3。压缩器版本变动时可分别复核单文件和目录清单。

| 对象 | SHA-256 |
| --- | --- |
| hia-linux-x86_64.tar.xz，577,912 字节 | 83e4d390099fbc6f62b7e82e9eeeb3f919a036e8b1e2e6ee35654b39573fe7c1 |
| SHA256SUMS | 65d9680fccc092bc143eb2818fcc6807bc2a3d20bec31a6e99de168de2368791 |
| hia-self | e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9 |
| hia-reg | 35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040 |
| hia-reg-check | 5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955 |

## 全树发码复核

以本目录加入时的检出为准，仓库内共有 558 份 .hepta。先按上文冷启动，然后执行下列可选测试。需要 Python 和 libseccomp.so.2，测试不纳入离线包。

~~~sh
bash "$D/replay.sh" "$H" "$W/fresh" "$W/test"
~~~

[固定清单](batch.json)的 502 份原文加 441 份短写法共计 943 次请求。[其余 56 份](additional.json)连同 29 份短写法，在三个版本上共计 255 次发码。22 份缓冲区源文件通过显式 HBE1 接口请求导出，逐文件记录了附加请求头。测试比较宿主 Core 在同一程序不同拼写间的一致性，并核对三版工具的输出字节。各版共享部分发码逻辑。这些结果不能代替应用执行、任意输入安全性或所有源码的形式化证明。

[重放脚本](replay.sh)仅在私有工作目录里改用新工具的摘要，仓库中的旧版测试保持原样。若后续加入新源码，完整清单严格比较会报告不同。此时先检查新原文是否需要明确的接口参数，再复核增量结果。
