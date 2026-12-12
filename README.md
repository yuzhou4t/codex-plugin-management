# Codex Skill 与插件管理

这个仓库用于在多台电脑之间同步自维护的 Codex Skill，以及经过固定版本整理的第三方 Skill / 插件快照。当前支持 macOS 和 Windows。

当前纳入同步 27 个 Skill：21 个可跨平台自动安装，6 个依赖本机项目路径或 macOS 能力；另列出 2 个明确排除项。完整清单见 [`SKILL_INVENTORY.md`](SKILL_INVENTORY.md)。

## 仓库内容

- `skills/`：21 个跨平台 Skill。macOS 与 Windows 安装脚本都会安装；其中 `codex-subagent-team` 还携带 4 个模型专用 Subagent 配置。
- `skills-macos/`：6 个依赖 macOS 或这台 Mac 项目路径的 Skill。只由 macOS 安装脚本安装。
- `marketplace/`：名为 `plugin-management` 的本地 marketplace，当前包含 Build Web Apps、Test Android Apps、Zotero、HyperFrames 和 Token Usage Inspector。
- `profiles/`：经过脱敏的全局 Agent 工作规则和 Codex 偏好模板；不会覆盖机器上的完整配置。
- `skills/personal-frontend-builder/` 与 `skills/code-promo-video/`：跨平台前端构建与代码宣传片制作 Skill，Codex 和 AntiGravity 等多 Agent 共用同一份源文件。
- `skills/gsap/`：与本机合并版一致的 GSAP Skill，原 8 个专题保留为按需读取的参考资料。
- `manifests/`：插件、外部 Skill 来源和经同步 Skill 的可审计清单。
- `THIRD_PARTY_NOTICES.md`：第三方 Skill / 插件的来源、版本和许可证说明。

飞书提醒、Hook、后台 relay、账号配置和机器私有文件不属于这个仓库。

## macOS 安装

要求：已安装 ChatGPT/Codex，且 `codex` 命令可用，或使用 ChatGPT.app 自带的 Codex CLI。

```bash
git clone https://github.com/yuzhou4t/codex-plugin-management.git
cd codex-plugin-management
./scripts/install-macos.sh
```

如果 Codex CLI 位于其他位置：

```bash
PLUGIN_MANAGER_CODEX_BIN="/path/to/codex" ./scripts/install-macos.sh
```

## Windows 安装

要求：已安装 ChatGPT/Codex，并能在 PowerShell 中运行 `codex`。如果 CLI 不在 `PATH` 中，可以通过 `PLUGIN_MANAGER_CODEX_BIN` 指定 `codex.exe`。

```powershell
git clone https://github.com/yuzhou4t/codex-plugin-management.git
cd codex-plugin-management
powershell -ExecutionPolicy Bypass -File .\scripts\install-windows.ps1
```

Windows 默认安装 `skills/` 中的 21 个跨平台 Skill 和 `codex-subagent-team` 携带的 4 个 Subagent，不安装 `skills-macos/`。Skill、Subagent 和角色注册默认写入当前用户的 `%USERPROFILE%\.codex\`；设置 `CODEX_HOME` 时三者统一改用该目录。macOS 专属 Skill 仍保存在仓库中，迁移对应项目并修改其中的绝对路径后可以手动安装。

自定义 Codex CLI 路径：

```powershell
$env:PLUGIN_MANAGER_CODEX_BIN = "C:\path\to\codex.exe"
.\scripts\install-windows.ps1
```

## Matt Pocock Skills 官方版本

Matt Pocock Skills 直接从作者的 GitHub marketplace 安装，使用原版内容，不维护本地定制副本：

```bash
codex plugin marketplace add mattpocock/skills
codex plugin add mattpocock-skills@mattpocock
```

2026-12-12 核对官方插件版本为 `1.3.2`。升级后在 macOS 运行 `python3 scripts/repair_matt_links.py` 检查共享目录和 Cursor 指向旧缓存的链接。确认清单后加 `--apply` 只修复已有断链，保留本仓自维护的 `ask-matt`。官方说明见 [mattpocock/skills](https://github.com/mattpocock/skills)。

## AntiGravity 与跨 Agent Skill 互通

本机 AntiGravity 通过 `~/.gemini/config/skills/` 中的链接直接读取仓库源文件：自维护的 `personal-frontend-builder`、`code-promo-video`，以及 Build Web Apps 插件的 `frontend-app-builder`。前两者也同步链接供 Codex 等 Agent 共用；后者在 Codex 中由插件提供。修改仓库源文件后，各端无需再维护另一份副本。GSAP 动效专题仅在项目使用 GSAP 时启用。

在另一台 Mac 克隆仓库并安装 Codex Skill 后，于仓库根目录执行以下命令建立 AntiGravity 链接（目标位置已有文件时命令会停止，不会覆盖）：

```bash
mkdir -p "$HOME/.gemini/config/skills"
ln -s "$PWD/skills/personal-frontend-builder" "$HOME/.gemini/config/skills/personal-frontend-builder"
ln -s "$PWD/skills/code-promo-video" "$HOME/.gemini/config/skills/code-promo-video"
ln -s "$PWD/marketplace/plugins/build-web-apps/skills/frontend-app-builder" "$HOME/.gemini/config/skills/frontend-app-builder"
```

已有多个宿主使用同一份 Skill 时，让各入口链接同一仓库目录，避免独立副本随时间分叉。Antigravity 的 Git、项目定向、文档同步、GSAP 和 IMA 可复用同一来源。不要复制 Figma、Canva、Vercel 等依赖其插件工具的 Skill 当作通用指令。Mac 安装脚本会把新安装的 `personal-frontend-builder` 与 `code-promo-video` 链接到仓库，重跑时保留链接；Windows 安装脚本仍复制 Skill 文件。

## 更新

在任意电脑上拉取仓库后重新运行对应安装脚本：

```bash
git pull --ff-only
```

脚本只会安装或更新本仓库管理的 Skill、4 个模型专用 Subagent 和插件，不会删除其他 marketplace、Agent、插件或 Skill。它不会同步 API Key、账号配置或项目数据；这些应在每台设备上单独配置。

## 模型 Subagent 团队

`codex-subagent-team` 提供 `sol_executor`、`terra_executor`、`terra_reviewer` 和 `luna_patcher`。安装需要 Python 3.11 或更新版本，以便用标准 TOML 解析器验证现有配置。安装器将四个 TOML 同步到用户级 `.codex/agents/`，并只更新 `config.toml` 中带明确起止标记的受管 `[agents.<role>]` 区块；区块外的模型、思考强度和其他配置保持不变。若配置文件是符号链接、原文件不是有效 TOML，或同名角色已在受管区块外声明，安装器会拒绝修改。

计划确认后可以直接说：`调用 sol_executor 完整实施`；普通实现改用 `terra_executor`，独立验收使用 `terra_reviewer`，只有原因和修法已经确定的小问题才交 `luna_patcher`，修后仍需复验。写入型 Subagent 受主对话权限上限约束；实施前应确保主对话拥有 workspace-write 权限。

## 可移植配置检查

`profiles/global-AGENTS.md` 保存跨 Agent 通用的工作规则，`profiles/codex-portable.toml` 只保存无密钥、无路径的 Codex 偏好。它们是供人工审阅和合并的模板，不会覆盖现有的 `~/.codex/AGENTS.md` 或 `config.toml`。

拉取仓库后可以运行只读检查：

```bash
python3 scripts/doctor.py
```

检查器只比较 Skill、4 个受管 Subagent、插件和模板状态，不输出配置值，也不会修改本机。使用 `--strict` 可以让缺项返回非零状态；使用 `--skip-plugins` 可以避免调用 Codex CLI。

## Skill 自动同步到 GitHub

此仓库公开可见。个人配置、审查报告、运行记录和第三方未授权源码留在本机。同步范围以可复用的通用 Skill 为主。本机专用、个人教学或绑定私有项目与数据的 Skill 默认仅保留在本机，不要求上传，也不以本机安装目录与仓库完全一致为目标。已有 `skills-macos/` 条目按现有清单保留；后续新增或更新仍需单独判断是否适合上传。

`sync-skill-to-github` 用于在新建或修改自维护 Skill 后完成敏感信息扫描、复制、校验、定点提交和推送。飞书、Agently 等第三方 Skill 不复制到本仓库，只把官方 well-known 或 GitHub 下载链接登记到 `manifests/external-skills.json`，让新 Agent 直接从上游安装。凭据、运行状态及未确认的本机路径会阻止上传。

## Token 使用量查询

marketplace 中的 `token-usage-inspector` 插件读取 Codex 本机现存及归档的 `rollout-*.jsonl`：新版日志使用原生 `token_usage_record`，旧版日志从累计 `token_count` 快照计算增量并排除子任务继承回放。它既能查看单个任务的轮次和调用，也能按项目、全部历史任务、日期、模型、任务和来源汇总，支持 CSV/JSON 导出与实时刷新；默认不显示提示词，也不会上传会话日志。

Windows 上使用 `--timezone Asia/Shanghai` 等显式 IANA 时区前，需为运行脚本的同一 Python 环境安装时区数据；在仓库根目录执行：

```powershell
python -m pip install -r marketplace/plugins/token-usage-inspector/skills/token-usage-inspector/scripts/requirements.txt
```

## 安全边界

- 不提交 API Key、访问令牌、飞书目标 ID、账号配置或本机缓存。
- 飞书提醒、Hook、后台 relay 及其测试文件通过 `.gitignore` 保持为本机私有内容。
- `marketplace/` 中的第三方内容是固定快照；更新前应核对上游版本、许可证和变更。
- `skills-macos/` 中可能含这台 Mac 的绝对项目路径，不应在 Windows 上直接自动安装。
