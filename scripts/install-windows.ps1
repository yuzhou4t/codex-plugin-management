$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$MarketplaceDir = Join-Path $RepoRoot "marketplace"
$SkillsSourceDir = Join-Path $RepoRoot "skills"
$MacSkillsSourceDir = Join-Path $RepoRoot "skills-macos"
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$CodexSkillsDir = Join-Path $CodexHome "skills"
$SubagentInstaller = Join-Path $SkillsSourceDir "codex-subagent-team\scripts\install-agents.ps1"
$Plugins = @("build-web-apps", "test-android-apps", "zotero", "hyperframes", "token-usage-inspector")

function Find-CodexCli {
    if ($env:PLUGIN_MANAGER_CODEX_BIN) {
        return $env:PLUGIN_MANAGER_CODEX_BIN
    }

    $command = Get-Command codex -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\ChatGPT\resources\codex.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\ChatGPT\Resources\codex.exe"),
        (Join-Path $env:ProgramFiles "ChatGPT\resources\codex.exe")
    )

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            return $candidate
        }
    }

    throw "Codex CLI not found. Install Codex, add codex to PATH, or set PLUGIN_MANAGER_CODEX_BIN."
}

$CodexCli = Find-CodexCli
if (-not (Test-Path -LiteralPath $CodexCli -PathType Leaf)) {
    throw "Codex CLI does not exist: $CodexCli"
}

New-Item -ItemType Directory -Path $CodexSkillsDir -Force | Out-Null
$InstalledSkillCount = 0
Get-ChildItem -LiteralPath $SkillsSourceDir -Directory | ForEach-Object {
    $skillFile = Join-Path $_.FullName "SKILL.md"
    if (Test-Path -LiteralPath $skillFile -PathType Leaf) {
        $targetDir = Join-Path $CodexSkillsDir $_.Name
        New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
        if ($_.Name -eq "ima-skill") {
            foreach ($module in @("notes", "knowledge-base")) {
                $moduleDir = Join-Path $targetDir $module
                $old = Join-Path $moduleDir "SKILL.md"
                $backup = Join-Path $moduleDir "guide.previous.md"
                if ((Test-Path -LiteralPath $old -PathType Leaf) -and
                    -not (Test-Path -LiteralPath $backup) -and
                    ((Get-Content -LiteralPath $old -TotalCount 1) -match '^# (Notes|Knowledge Base) ')) {
                    Move-Item -LiteralPath $old -Destination $backup
                }
            }
        }
        Copy-Item -Path (Join-Path $_.FullName "*") -Destination $targetDir -Recurse -Force
        Write-Host "Installed Skill: $($_.Name)"
        $InstalledSkillCount++
    }
}

$MacOnlySkillCount = 0
if (Test-Path -LiteralPath $MacSkillsSourceDir -PathType Container) {
    $MacOnlySkillCount = @(Get-ChildItem -LiteralPath $MacSkillsSourceDir -Directory | Where-Object {
        Test-Path -LiteralPath (Join-Path $_.FullName "SKILL.md") -PathType Leaf
    }).Count
}

if (-not (Test-Path -LiteralPath $SubagentInstaller -PathType Leaf)) {
    throw "Subagent installer is missing: $SubagentInstaller"
}
& $SubagentInstaller -CodexHome $CodexHome

& $CodexCli plugin marketplace add $MarketplaceDir --json
if ($LASTEXITCODE -ne 0) {
    throw "Failed to add the plugin-management marketplace."
}

foreach ($plugin in $Plugins) {
    & $CodexCli plugin add "$plugin@plugin-management" --json
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install plugin: $plugin"
    }
}

Write-Host "Installed $InstalledSkillCount cross-platform Skills, 4 managed Subagents, and $($Plugins.Count) plugins from $RepoRoot"
Write-Host "Skipped $MacOnlySkillCount macOS/project-bound Skills on Windows"
