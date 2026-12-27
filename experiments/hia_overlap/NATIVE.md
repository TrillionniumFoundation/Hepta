# 对照 HIA 原生 Core 与宿主

使用两份 v97 M3 Core 安装。六个输入、验证器身份、原生调用观察和返回码在两台 Linux x86-64 主机相同。完整镜像与源码身份见 [native.json](native.json)。

| 输入 | 宿主 | 正式选择原生 | 原生直调 |
| --- | --- | --- | --- |
| 两个重叠页 | 均通过 | 各观察一次，均通过 | 均通过 |
| 少传一个参数 | E_HIA_CALL | E_HIA_CALL | E_HIA_CALL |
| 漏报写效果 | E_HIA_EFFECT | E_HIA_EFFECT | E_HIA_EFFECT |
| 递归独占借用重叠 | E_HIA_LOAN | E_HIA_LOAN | E_HIA_LOAN |
| 完整的 368,250 节点输入 | E_HIA_LIMIT | 进入原生前拒绝 | E_HIA_LIMIT |

每个输入先取宿主参考结果。随后走正式选择路径，禁止 Python 原语结构与函数体验证回退。最后直接调用已固定的 HIA 验证器。每次进入和离开时核对字节与安装身份。每台观察到正式路径 5 次和直接路径 6 次。

在已独立确认相同清单的隔离实验机执行。H 为干净的 0785eef，M 为该机经审阅的 core-admission.manifest.json 绝对路径。禁止由待审程序提供执行镜像。

```sh
python3 -I -S -B native.py --hepta "$H" --manifest "$M"
```

宿主仍负责加载、投影、调用及结果比对。未签发整程序 VerifiedProgram，也没有执行所审程序。
