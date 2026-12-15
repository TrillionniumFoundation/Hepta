# HIA 新源码配对工作流审查说明

完整待发布文件：`hia-runtime-exact-pair.yml`。发布目的路径：Hepta 仓库的 `.github/workflows/hia-runtime-exact-pair.yml`。

## 固定身份

| 对象 | 精确身份 |
|---|---|
| 被测 Hepta | `f9d700967b7e2fdfe20e27c9a84b4d13892f623d` |
| 被测 hepta-runtime | `70ff5927b1605cef632ea5c15c2bd6847a2d4886` |
| 编排 commit | 运行时的 `github.sha`，独立记录，不作 runtime 身份 |
| 工作流文件 commit/ref | 额外记录 `GITHUB_WORKFLOW_SHA`、`GITHUB_WORKFLOW_REF` |
| 原模板 | runtime70ff 的 `.github/workflows/hia-audited-candidate-integration.yml` |
| 模板文件 SHA-256 | `ed74e867ef491fa234c81db161eb7516c31db058d061273ce92f4b3f18cc35e1` |
| 新 YAML SHA-256 | `fbbb232be488a1c5934fce52fc4ec464075fc66a8d6cd83963903457a253b736` |

原模板：[GitHub 固定提交文件](https://github.com/TrillionniumFoundation/hepta-runtime/blob/70ff5927b1605cef632ea5c15c2bd6847a2d4886/.github/workflows/hia-audited-candidate-integration.yml)。完整逐行差异见 `hia-runtime-exact-pair.diff`。

## 有意改动

1. 新工作流仅以 `audit/hia-runtime-pair-*` 分支上新 YAML 路径的 push 触发，并保留无输入的手工 dispatch；不定义周期任务。首次发布可使用 `audit/hia-runtime-pair-f9d700-70ff592` 分支。
2. 第一份 checkout 显式选择 runtime 仓库与固定70ff；第二份仍选择 Hepta 仓库，固定为 f9d700，并放在 `hia-source`。所有步骤中旧的 runtime `github.sha` 覆盖均已移除，统一继承固定 `RUNTIME_SOURCE_SHA`。
3. 在原 runtime/Hepta commit、tree 文本记录外，增加编排 commit、工作流文件 commit/ref 的独立文本记录。`stage-outcomes.json` 另记编排仓库、commit、workflow commit/ref、run id 与 attempt。
4. Artifact 名称包含完整 Hepta SHA、runtime SHA、编排 SHA、run id 与 attempt，和历史 artifact 区分。

## 原门禁保留情况

保留全部17个原步骤、顺序、阶段条件、action commit pins、`contents: read`、两次 checkout 的 `persist-credentials: false`、Ubuntu24.04 runner、外层60分钟、cold180秒及cleanup3秒。原 Python/Rust/Clang/依赖版本、catalog checker 的02c390历史源码、实际 OpenSSH、原 source controls、locked runtime build、language、Typed installed、Typed Agent、原 manifest snapshot 与7项 Typed传参、全部scalar/ARM/native owner场景都保留。

原5项普通stage与3项Typed stage全部success才生成PASS；失败后继续诊断的原分支和HOLD语义保留。Artifact上传范围、隐藏文件保留、14天retention和`if-no-files-found: error`不变。生产启用与whole-worker-native声明仍为false。

## 已完成的静态验证

- YAML按避免将`on`误解析成布尔值的安全loader解析，并拒绝重复mapping keys。
- 对原模板逐step比较：12个step完全相同，5个step仅包含上列身份/证据改动；所有原阶段条件、action pins、认证配置、timeout和门禁命令一致。
- 13个shell block通过`bash -n`；2个Python heredoc通过AST语法检查。
- 检查仅有一个`github.sha`引用，专用于编排身份；无step重新覆盖固定runtime SHA。
- `/root/verification_audit` 已独立只读复核完整diff，未发现确定逻辑问题。

详细静态结果见`hia-runtime-exact-pair.validation.json`。这份结果只确认编排文件的静态检查通过，尚未发布或运行GitHub Actions，不代表新配对qualification已通过。

旧run49418260662保留原`runtime70ff + Hepta dafd797`的失败/HOLD身份。新运行需要新的精确来源证据。此次只在`audit-evidence/`准备文件，没有修改两仓源文件、历史工作流或远端引用。
