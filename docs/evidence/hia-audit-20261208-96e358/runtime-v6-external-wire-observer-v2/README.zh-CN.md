# 外部 MCP 原始字节观察器 v2：路径绑定修复

本目录保存纯本地观察组件和 32 条实际字节控制。它尚未运行外部 stdio / HTTP MCP 产品，也不等于原 43 组或 v6 新增 12 组协议资格。

## 具体修复

Root 对初版 27 控制对应源码复现：已打开的 capture FD 仍能完整读取原始记录，但目录被 rename 或由新目录替换后，旧 seal 仍可能成功，原声明路径却已不指向证据。这是本地审计观察器路径声明缺口，没有证据支持把它称为数据丢失或远端 Runtime 漏洞。

v2 只接受绝对且不含父级引用的捕获路径，以 O_DIRECTORY / O_NOFOLLOW 从文件系统根逐级打开、保留所有父目录 FD；创建 capture 使用已绑定父 FD。每次操作前、记录写入并 fsync 后，以及 seal 最后一次完整文件与目录清单读取之后，逐级比较 retained FD 与相应原路径的 device / inode / uid / gid / mode。捕获目录本身须为当前用户拥有的 0700。观察不通过时关闭后续提交并保留既有文件。检查是实际观察边界，不声称未来 pathname 不可更名，也不替代外层 owner 对父目录权限与产品进程的治理。

新四条控制覆盖 capture 改名、capture 替换、祖先改名及替换，以及完成最后文件读取后才在最后目录清单观察时改变路径。初版 27 方法和中间 28 版的方法正文逐字节相同；源差分及所有不变函数的完整 SHA 见 STATIC-REVIEW.json。旧 27 / 28 源码与各自实际回执分别保留在 v1 目录。

## 协议范围

固定客户端沿用原 2025-03-26 协议和单个 outstanding request，尚未增加请求批处理或服务端请求处理。原 43 组仍使用 strict_dual，structuredContent 与可解析 JSON text 必须精确相等，uint64 保持整数；显式兼容模式单独命名，存在 structured 冲突时任何模式都不得回退到 text。

MCP 2025-03-26 tools 规范描述 content，并未规定 structured 输出；2025-06-18 引入 structuredContent，其匹配 JSON text 是 SHOULD，而非所有服务器均须双表示的 MUST。若声明 outputSchema，structured 输出符合该 schema 是 MUST。这里 strict_dual 是原 HIA 协议门限，不冒称通用 MCP 强制要求；此模块的 envelope 检查也不取代 22 份完整 JSON Schema。

主规范：https://modelcontextprotocol.io/specification/2025-03-26/server/tools
结构化输出：https://modelcontextprotocol.io/specification/2025-06-18/server/tools
传输规范：https://modelcontextprotocol.io/specification/2025-03-26/basic/transports

## 未授予的资格

模块只接收调用方已经给出的 bytes，不自行打开网络、不启动进程、不执行 HIA、不赋予 Worker 权限。journal seal 的 transport_process_terminal_verified 与 remote_operation_completion_inferred 保持 false。外层还必须实现真实 stdio 与 HTTP 读写、绝对预算、完整关闭/排空、服务端会话语义、运行产物与所用 source/native tuple 的逐项绑定。普通 Linux subreaper 的原 owner 全文只是已保存的参考，尚未因复制而形成新产品执行证据。HTTP auth token 不能放进原始公开 capture。
