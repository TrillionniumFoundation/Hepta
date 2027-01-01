# Core616 / Runtime a787：原始消费者复核与源码修复

产品组合固定为 Core `616daa53ec42f0e155ece0bd0d0af9f102ffdbbc` 和 Runtime `a787e29f70a38a722ed809cbedf1e46af55a7b19`。此检查点只增加审计文件，产品源码由各自冻结分支确定。后续门仍在执行。

## 已完成

显式完整流水线 ZIP 为108,978,932字节、7606成员。根复核读取原件，检查2914个导出源码文件、原180+3秒冷启动记录、5157个嵌套检查、MCP原始及重启会话、六个原始Worker的接受请求/终态/完整双流、分页读取和复用原件。

编译器输入包含同一canonical Core和显式模块接口。原对象逐字进入原HIA链接输入。复核独立构造ELF头、程序头、入口启动段、原.text与页尾，并比较完整4096字节。三个有限实例的Core独立计算结果37、47、65与原实际退出码相同。复核没有启动产品或执行原生图像。

ARM保留修复R4的两文件12+3最终跨度及R2→R3→R4审阅链均逐步正逆核对；原104个测试AST不变，新加尾项拒绝测试。原105项/210事件在67.322950057秒通过原180秒预算，进程组和ECHILD收口完整。角色绑定检查对应原始MCP工具/请求、完整import/emit输入输出、唯一Core admission收据和精确两个目标锚点。

Core616原CI run53170399527三个job现全部SUCCESS：source78步骤、native146步骤、compiler_object_service13步骤。

## 尚在执行

九源码叶联合门的422项自然测试均通过，但R3最终FAIL：原安装加载器为CLI创建额外缓存图像，原两对象观察器未登记。原失败、双流和完整maps/smaps保留。新增观察器通过原ContextVar回调登记真实selected对象，并检查弱引用生命周期、源/manifest/图像/回执/精确VMA。首轮metadata接线失败保留；修正后的原37＋19项实际控制已报告SUCCESS，完整原件根审尚待完成，未由此宣称产品资格。

固定组合私有release run53180834208已通过Rust发布验证和六组原formal；记录时CLI/MCP/原生消费者/重启资格仍运行。Mac已取回四个缺失Git commit原字节，普通源码与当前组合执行继续推进。Android正在对当前ARM subjects做新源码、工具及设备输入admission。旧b931/db57成功不继承。

## v8/v9

当前616daa53的hia_optimization.py已包含独立scalar-cfg.v8-v9与scalar-resource-relations.v8-v9模型。标量CFG、显式溢出、受约束call DAG，以及保持资源/返回借用结构的标量改写分别声明范围；旧e3ff路径只接受v1–v7的落差已在当前源码中改变。

本检查点未把有限实例或受限模型扩大为全语言soundness或任意程序的Core到机器码精化定理。旧producer缺失原件没有补造，Core admission的process/stdin不宣称齐备；下一发布组合仍须实际资格。
