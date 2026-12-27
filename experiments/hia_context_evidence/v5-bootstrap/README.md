# 带显式文本计划的种子能否重建自身

[通用 v5 计划](https://github.com/TrillionniumFoundation/Hepta/blob/1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636/tools/hia_plan_text.py) 应用于固定的 selfhost.hepta。B0 使用明确的 f0 借用入口、1 MiB 限额、1,519 个 rbx 放置和可精确缩短的立即数。种子有 666,093 字节正文，719,408 字节 ELF 对象。编译器有 126 个函数、1,520 个块，8,057 个原语均有映射。宿主从校验过的对象构建共享库，后续三代只在官方受限子进程里自编译。该计划改变了种子实现。后续平坦编译器没有读取文本计划。

| 观察 | 结果 |
| --- | --- |
| B1、B2、B3 | 三次均为 628,108 字节，逐字节摘要相同。B3 使用另一种工作区初值。 |
| 修改后 M1、M2、M3 | 修改源码中生成包装器的栈帧常数。M1 保留 64 字节入口，M2 变为 80 字节，M3 与 M2 相同。六代摘要均匹配[两台独立主机](../integrated-pair)。 |
| 18 项拒绝 | 在 B0、B3、M3 上分别提交六个不合法样本，均收到预期拒绝且输出不变。 |
| 实际运行 bytesum | B0 和 B3 产出一致。M3 的样本仅第 7 字节发生变化，按零起始偏移。每个固定样本各实测 17 次，全部返回值、单字节输出和原始输入状态匹配。 |

首次运行误把 1,170,912 字节的规范 Core 摘要用作修改后的机器码预期值，在 M2 停止。[首次记录](first-hold.json) 保留不变。修正后从种子完整重跑，原有五次观测与复跑完全相同。核验程序同时对照原有机器码及 Core 的不同摘要。

## 另一项独立对照

主机 B 从 [7e09c66](https://github.com/TrillionniumFoundation/Hepta/tree/7e09c66e6487a3f5052c2eaf01d6f25d282584a2) 的冷启动安装构建原生 Core 生成组件 33/33 和原生机器计划组件。将子提交 [1f4cca1](https://github.com/TrillionniumFoundation/Hepta/tree/1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636) 的 CLI 及测试文件分别验证 SHA 后导入。两版本的其他唯一区别是文档。初次远端调用的导入路径处理有误，修正命名空间装载后重测。

四个程序各双发射一次，累计观察 508 次原生 Core 组件调用。显式禁止回退到原有函数实现、计划校验和寄存器寿命检查。每例最终对象、计划、帧、位置及重定位记录均与参考实现一致。另一个冲突用例拒绝原计划并给出 5 种合法单项选择。完整的 405 文件和 B0 重建使用普通参考配置，不能把 508 次原生调用外推到它们。两种实验仍依赖宿主进行对象装配、校验调度和引导。

## 复验

```sh
python3 -I -B check.py
python3 -I -B bootstrap.py "$HEPTA" "$FRESH"
python3 -I -S -B sample.py "$HEPTA" "$FRESH" | cmp - sample.json
python3 -I -S -B native_probe.py "$HEPTA" "$CORE_MANIFEST" "$PLAN_MANIFEST"
```

第一条只读摘要。完整重建需可信 Linux x86-64、GNU ld、CPython 和独立的 1f4cca1 检出。第二条在树外新建目录，经项目的原生子进程执行固定编译器。第三条只接受指定摘要的三份小样本。最后一条依赖同源冷构建的两份清单，分别由 tools/build_hia_core_lowering.py、tools/build_hia_machine_plan.py 生成。安装清单含运行标识，跨机比较应核对调用、对象和节点，不能要求安装身份相同。
