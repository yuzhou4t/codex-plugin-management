# 插件管理仓库

- 维护跨设备共享的 Skill、固定版本插件和安装模板。全局模板在 `profiles/global-AGENTS.md`，本机实际规则在 `~/.codex/AGENTS.md`。修改模板不会更新本机，明确要求应用时再处理安装位置。
- 盘点时分别核对仓库源、本机安装、跨 Agent 链接、插件清单和当前会话可见入口。区分已禁用、仅显式调用、失效链接和同名不同内容。缓存文件的存在本身不能证明已启用。
- 清理前列出具体对象、依赖与影响，等我同意删除范围。先查自动化、其他 Agent 和安装脚本的引用。删除链接只处理链接本身。重复入口优先定点禁用，保留仍有调用方的源文件。
- 改动共享 Skill 前比较安装副本和仓库差异，保留本机有效定制。跨平台内容放在 `skills/`，仅限本机或 macOS 的按现有约定处理。第三方来源、许可证和版本按 `THIRD_PARTY_NOTICES.md` 与 `manifests/` 管理，不提交凭据、机器状态或私有审查快照。
- 修改安装范围时同步核对清单、README、两端安装脚本与相关测试。使用 `python3 scripts/doctor.py --skip-plugins` 检查本机差异，插件变更另核对实际版本和入口。安装测试优先用隔离目录，避免覆盖日常环境。
- Matt 官方技能从 `mattpocock/skills` 安装。保留自维护的 `ask-matt` 和 AO 情境表 `skills/ask-matt/AO-SITUATION-TABLE.md`。明确进入 AO 编排时遵循 `skills/architect-led-agent-build/SKILL.md`，只用 `ao spawn` 派活，不并行使用 `implement` 或 `implement-spec`。
