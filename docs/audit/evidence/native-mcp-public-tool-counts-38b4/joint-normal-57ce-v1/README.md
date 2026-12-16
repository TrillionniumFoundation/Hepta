# 57ce 正常两作者与完整 34 方法原件

唯一 GitHub Actions run **49751622283** / job **153264179224** / attempt **1** 实际成功。输入为 `57ce1592af7da83a89a25a061f777b1f69846645`，完整 11,419 文件 / 725,679,522 字节，输入树 `e46821ad88f33040c68e2ba4b1b37f2474d0246e`。正常作者与测试使用同一固定源，不重跑原 session 65815。

## 实际范围

- `tools.generate_hia_job_control_v1_release --source ...`：rc 0，17,113,920,128 ns。
- `tools.generate_hia_worker_install_recipes --native-source-authority ...`：rc 0，1,267,278,567 ns。
- `tools/run_hia_unittest_gate.py tests.test_hia_job_control_v1_release`：34 方法通过，0 skip，23,071,220,681 ns。
- 外层实际 53,425,898,509 ns。每次调用保留原 180 秒期限及 3 + 3 秒清理；原请求、标准输出、标准错误、结果和物理快照均在 ZIP。
- 34 方法包含 5 个显式完整历史夹具作用域，保留旧回归语义；生产协议仍仅接受当前 03。其余当前域断言没有由历史结果替代。

## 正常生成与来源冻结

两个作者实际覆盖 18 个输出。release 输出发生一次字节变化；17 个 Worker 输出均按正常作者写入，其中只有 entry 字节变化，其余 16 个仅发生正常物理重写。5 份完整源地图实际检查这一区别；测试后的地图与作者完成后的完整物理地图相同。

生成后树为 `719df6efdeb73fd6dd02a4be64761d558767a6b3`，正常来源冻结提交为 `c205001356ae76b606e30a60d5d103dc2bd58e79`，单父为上述输入提交。11,417 文件完全不变，两个差量见 `SOURCE_FREEZE.json`。冻结提交本身没有重新执行测试，不能把这一结果移给后来合成来源。

## 原件完整保管

原 artifact **16977676034** 为 10,771,498 字节，SHA-256 `166510752c4f68f0bfbe1001e9a9065ebcb114efede5fe28daa8371f403b48e0`。纯数据 reader 完整读取 73 个 ZIP 成员、30,872,229 展开字节，核验 CRC、SHA-256、Git blob、5 份完整源地图、33 对原始/gzip 同字节、所有调用和 18 个输出。实际纯数据读取耗时 1,130,191,733 ns；无项目导入或产品执行。

`ARCHIVE_PARTS.json` 指定原 ZIP 四段原始字节顺序；按顺序拼接即可恢复原 ZIP，未改包。完整原地图与全部输出在 ZIP 内，便于审阅的小原件也单独保存。公共逐字回读与完整树验证另见 `PUBLIC_READBACK.json`。

## 必须保留的边界

最初本地仅物化完整源，terminal 0；随后执行器替换，本地产品调用为零。唯一产品工作在上述正常云 run 中完成。首次创建新分支误用 update_ref 得 422（零启动），随后正常 create_branch 只触发一个 run。

旧 session 65815 的 8 方法通过事实保留，但原物理地图永久未恢复；本次 34 方法及其新地图不补造旧原件。原 observer 的 `historical_descendant_inventory_complete=false` 保留，不宣称完整子孙 ECHILD 清单。这里证明正常作者和源码方法的有限范围；没有执行新的 installed fixture、native 产品门或部署，没有授予 whole Worker、完整冷链或任何后继源码资格。
