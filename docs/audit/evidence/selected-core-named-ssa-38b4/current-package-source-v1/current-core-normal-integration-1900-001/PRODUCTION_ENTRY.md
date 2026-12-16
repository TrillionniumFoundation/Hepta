# 复用已有正常组件 builder 的窄接线

在读取既有 tools/build_hia_json_preflight.py（47e 的 Git5596ce5c77fd6ece9846beb6f0e67a4ebca63c88）后，已经实现比新建 emitter workflow 更小的组件生产入口：只向 CANDIDATES 增加 current-budgeted-core-frontend/object/linker 三条；再加一个 1,453 B CLI，调用原 build_batch。七个原函数全文不改，232 个旧登记不改。现成 image_manifest_schema 产生的三种 schema 与新 Core loader 全文静态核同。

这个入口用一份真实、完整、同源 cold 资格的 full compiler 正常编译三 HIA，因此可以有相同的真实 compiler pin；这不伪造此前 bulk-word/div seed 的身份，也不复用旧三产品资格。admit_cold_build 和完整 source hash 准入仍在创建输出之前执行。当前仅有 B3 而完整 cold 未通过时依旧拒绝，不能把旧失败 cold 报告变成该入口的许可。

命令形状为 python -m tools.build_hia_current_budgeted_core_components --compiler <同源实际compiler> --cold-report <完整成功cold> --output <新目录>。这只是源码中的入口说明，没有实际执行。它产生普通 flat images/manifest；不调用产生的三个组件、不链接最终compiler、不激活provider。

因此源码集成的新增路径将由56变为57，另外多一个已存在工具的三字典项变更。前一份56登记证据保留原义；最终待最新normal生成源后，机械加入第57路径，并按实际source authority确认三HIA已受该cold报告覆盖。native-only authority若仍未包含三源，此原入口会在 source_identity 匹配处拒绝，不能只增加registry绕过。

这使三个组件的正规生产入口可复用，但两对象 compiler 的普通 build CLI/provider 仍需接现有7阶段/5调用记录。原build阶段和当前成功编译证据不能由该registry修改自动升级。原native冷构造图发布3 raw-flat产品是另一个需要正常writer生成的交付路径；本补丁没有修改正在运行的7阶段构造图或新NDU来源。
