# Native05 组件夹具的独立审查

**有限诊断结果可接受；原 18 阶段原生门禁仍未通过。** 本次只读源码与已存在的完整结果，没有再次执行产品或测试。

## 两个实际边界

原生产 dispatcher 对二进制所在目录要求 0500 或 0700，并核验所有者。原测试的 `isolated.mkdir()` 在 umask 022 下得到 0755，正确触发拒绝。完整原测试文件只有这一处改为 `mode=0o700`，其余字节与全部原断言 AST 一致。

原 Core builder 已从同次构建的 `supplied-proof/hia-safe-core-prove` 捕获证明器完整字节，并将其嵌入实现及外层载体。它的固定产品集合没有独立证明器；原 CI 组件 staging 只拷贝顶层产品，遗漏了原测试用于独立长度参照的证明器文件。最小后继应把该同次构建文件加入 CI 原有 package/install/reinstall 链，而不扩大 Core builder 的固定 PROGRAMS 或给双文件运行夹具增加第三个文件。

## 实际已有结果

ROG 原 job `1a257230166-e37d-1dc99` 已权威 succeeded/exit 0，完整输出 durable，无 timeout 或自动重试。完整诊断耗时 20.080266 秒；4 次原调用保留各 20 秒与空 PATH，退出码依次为 0、0、0、4。前两次 add.wrap 的产物与证明相同；第三次 checked multiply 的独立校验、最终机器码绑定及原 ctypes 结果 42 均经过原函数；最后的损坏证明器必须拒绝，双流为空且不产生 unproved.so。

同次证明器为 4,962,130 字节，SHA256 `6ad31b65146e24ec46acffbecde25c7ccc946089195a23be71ee0d610a9572b3`，与完整 98,419 字节 build.json 的 supplied_proof_sha256、hia-build-object.attached_prover_sha256 及三份原正例收据一致。旧 100 文件安装目录与全部 9,324 文件 F2 源码前后不变；只在私有 101 文件夹具里增加参考证明器。三次 owner 封口均 ECHILD，无 live child kill。

这没有关闭完整发行门禁、Source8 时间上限或全语言绝对安全问题。原 F2 失败仍保留；最终后继需重新跑原完整协议。本次收据本身也明确 whole_language_soundness_proved=false。
