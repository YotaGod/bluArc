<#
.SYNOPSIS
    bluarc v2.0 - Universal Windows Installer (PowerShell 5.1+ & Core)
    Installs persistent architectural memory skill, CLI, MCP server, and agent rules.

.EXAMPLE
    iwr -useb https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1 | iex
    irm https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1 | iex
    .\install.ps1 -Scope project -Agent universal
#>

function Install-Bluarc {
    [CmdletBinding()]
    param(
        [Parameter(Position = 0)]
        [ValidateSet("all", "global", "project", IgnoreCase = $true)]
        [string]$Scope = "all",

        [Parameter(Position = 1)]
        [ValidateSet("all", "universal", "codex", "claude", "antigravity", "cursor", "windsurf", "copilot", "cline", "gemini", IgnoreCase = $true)]
        [string]$Agent = "all",

        [string]$TargetDir = "",
        [switch]$DryRun,
        [switch]$Upgrade,
        [switch]$Uninstall,
        [switch]$Help
    )

    if ($Help) {
        Write-Host ""
        Write-Host "bluarc v2.0 Installer - AI Codebase Memory System" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "USAGE:"
        Write-Host "    iwr -useb https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1 | iex"
        Write-Host "    .\install.ps1 [OPTIONS]"
        Write-Host ""
        Write-Host "OPTIONS:"
        Write-Host "    -Scope <all|global|project>  Installation scope (default: all)"
        Write-Host "    -Agent <all|universal|codex|claude|antigravity|cursor|windsurf|copilot|cline|gemini>"
        Write-Host "    -Upgrade                     Overwrite existing files"
        Write-Host "    -Uninstall                   Remove installed bluarc skill & instructions"
        Write-Host "    -DryRun                      Preview without modifying disk"
        Write-Host "    -Help                        Display this help"
        Write-Host ""
        return
    }

    $Scope = $Scope.ToLowerInvariant()
    $Agent = $Agent.ToLowerInvariant()

    # Enable TLS 1.2
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch {}

    function Write-Ok($msg)   { Write-Host " [OK]   " -ForegroundColor Green -NoNewline; Write-Host $msg }
    function Write-Info($msg) { Write-Host " [INFO] " -ForegroundColor Blue -NoNewline; Write-Host $msg }
    function Write-Warn($msg) { Write-Host " [WARN] " -ForegroundColor Yellow -NoNewline; Write-Host $msg }
    function Write-Err($msg)  { Write-Host " [ERR]  " -ForegroundColor Red -NoNewline; Write-Host $msg }

    Write-Host ""
    Write-Host "==========================================================" -ForegroundColor Cyan
    Write-Host "          bluarc v2.0 - AI Codebase Memory System         " -ForegroundColor Cyan
    Write-Host "==========================================================" -ForegroundColor Cyan
    Write-Host ""

    $RepoRawBase = "https://raw.githubusercontent.com/YotaGod/bluArc/main"
    $SkillRelDir = "skills/bluarc"
    $SkillFiles = @(
        "SKILL.md",
        "references/blueprint-template.md",
        "references/sub-blueprint-template.md",
        "references/mapping-rules.md",
        "references/update-rules.md",
        "references/validation-rules.md",
        "references/zero-cli-prompt.md"
    )

    $CliFiles = @(
        "scripts/bluarc.cmd",
        "scripts/bluarc.ps1",
        "scripts/bluarc.py",
        "scripts/bluarc",
        "scripts/bluarc_paths.py",
        "scripts/validate-blueprint.py",
        "scripts/scanner.py",
        "scripts/watcher.py",
        "scripts/graph_export.py",
        "scripts/visualizer.py",
        "scripts/mcp_server.py"
    )

    # Detect local repo vs remote download
    $LocalSourceDir = $null
    if ($PSScriptRoot) {
        $candidate = (Resolve-Path "$PSScriptRoot" -ErrorAction SilentlyContinue)
        if ($candidate -and (Test-Path "$candidate\$SkillRelDir\SKILL.md")) {
            $LocalSourceDir = $candidate.Path
        } else {
            $parent = (Resolve-Path "$PSScriptRoot\.." -ErrorAction SilentlyContinue)
            if ($parent -and (Test-Path "$parent\$SkillRelDir\SKILL.md")) {
                $LocalSourceDir = $parent.Path
            }
        }
    }
    if (-not $LocalSourceDir -and (Test-Path ".\$SkillRelDir\SKILL.md")) {
        $LocalSourceDir = (Get-Item ".").FullName
    }

    if ($LocalSourceDir) {
        Write-Info "Source: Local repository ($LocalSourceDir)"
    } else {
        Write-Info "Source: Remote repository ($RepoRawBase)"
    }

    function Copy-Or-FetchFile($relPath, $destinationPath) {
        $resolvedDest = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($destinationPath)
        if ($DryRun) {
            Write-Info "[DRY-RUN] Write $resolvedDest"
            return
        }
        $destFolder = [System.IO.Path]::GetDirectoryName($resolvedDest)
        if (-not (Test-Path $destFolder)) {
            New-Item -ItemType Directory -Path $destFolder -Force | Out-Null
        }

        if ($LocalSourceDir) {
            $localPath = Join-Path $LocalSourceDir $relPath
            if (Test-Path $localPath) {
                $srcFull = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($localPath)
                if ($srcFull.TrimEnd('\') -ne $resolvedDest.TrimEnd('\')) {
                    Copy-Item -Path $srcFull -Destination $resolvedDest -Force
                }
                return
            }
        }

        $url = "$RepoRawBase/$relPath"
        try {
            Invoke-WebRequest -Uri $url -OutFile $resolvedDest -UseBasicParsing
        } catch {
            Write-Err "Failed to download $url : $_"
            throw
        }
    }

    # 1. Install CLI tools to User Profile (~/.bluarc/bin) only for global/all scope
    $UserHome = $env:USERPROFILE
    $CliBinDir = Join-Path $UserHome ".bluarc\bin"

    if (-not $Uninstall -and $Scope -ne "project" -and -not $TargetDir) {
        Write-Info "Installing bluarc CLI to: $CliBinDir"
        if (-not $DryRun -and -not (Test-Path $CliBinDir)) {
            New-Item -ItemType Directory -Path $CliBinDir -Force | Out-Null
        }

        foreach ($file in $CliFiles) {
            $fileName = [System.IO.Path]::GetFileName($file)
            $destPath = Join-Path $CliBinDir $fileName
            Copy-Or-FetchFile $file $destPath
        }
        Write-Ok "CLI tools installed to $CliBinDir"

        # Add to User PATH if not present
        if (-not $DryRun) {
            try {
                $userPath = [Environment]::GetEnvironmentVariable("PATH", "User")
                $pathList = ($userPath -split ';') | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
                $alreadyInPath = $false
                foreach ($p in $pathList) {
                    if ($p.TrimEnd('\') -ieq $CliBinDir.TrimEnd('\')) {
                        $alreadyInPath = $true
                        break
                    }
                }
                if (-not $alreadyInPath) {
                    $newUserPath = if ([string]::IsNullOrWhiteSpace($userPath)) { $CliBinDir } else { "$userPath;$CliBinDir" }
                    [Environment]::SetEnvironmentVariable("PATH", $newUserPath, "User")
                    Write-Ok "Added $CliBinDir to user PATH permanently"
                } else {
                    Write-Info "$CliBinDir is already in user PATH"
                }
                if (($env:PATH -split ';') -notcontains $CliBinDir) {
                    $env:PATH = "$CliBinDir;$env:PATH"
                }
            } catch {
                Write-Warn "Could not update user PATH automatically. You can add '$CliBinDir' to PATH manually."
            }
        }
    }

    # 2. Determine target directories for Agent Skills
    $InstallDirs = @()
    if ($TargetDir) {
        $InstallDirs += $TargetDir
    } else {
        if ($Scope -eq "all" -or $Scope -eq "global") {
            if ($Agent -in @("all", "universal", "codex")) {
                $InstallDirs += Join-Path $UserHome ".agents\skills\bluarc"
            }
            if ($Agent -in @("all", "universal", "claude")) {
                $InstallDirs += Join-Path $UserHome ".claude\skills\bluarc"
            }
            if ($Agent -in @("all", "universal", "antigravity", "gemini")) {
                $InstallDirs += Join-Path $UserHome ".gemini\antigravity\skills\bluarc"
            }
            if ($Agent -eq "cursor" -or (($Agent -in @("all", "universal")) -and (Test-Path (Join-Path $UserHome ".cursor")))) {
                $InstallDirs += Join-Path $UserHome ".cursor\skills\bluarc"
            }
        }
        if ($Scope -eq "all" -or $Scope -eq "project") {
            $isProject = (Test-Path ".\.git") -or (Test-Path ".\package.json") -or (Test-Path ".\pyproject.toml") -or (Test-Path ".\Cargo.toml") -or (Test-Path ".\go.mod") -or (Test-Path ".\pubspec.yaml") -or (Test-Path ".\skills") -or ($Scope -eq "project")
            if ($isProject) {
                $InstallDirs += ".\skills\bluarc"
            }
        }
    }

    if ($Uninstall) {
        foreach ($target in ($InstallDirs | Select-Object -Unique)) {
            if (Test-Path $target) {
                if ($DryRun) {
                    Write-Info "[DRY-RUN] Would remove skill directory: $target"
                } else {
                    Remove-Item -Path $target -Recurse -Force
                    Write-Ok "Removed skill directory: $target"
                }
            }
        }
        if ($Scope -ne "project" -and -not $TargetDir -and (Test-Path $CliBinDir)) {
            if ($DryRun) {
                Write-Info "[DRY-RUN] Would remove CLI bin directory: $CliBinDir"
            } else {
                Remove-Item -Path $CliBinDir -Recurse -Force
                Write-Ok "Removed CLI bin directory: $CliBinDir"
            }
        }
        if ($Scope -eq "project" -or $Scope -eq "all") {
            $MarkerStart = "<!-- bluarc:start -->"
            $MarkerEnd   = "<!-- bluarc:end -->"
            $pattern = "(?s)\r?\n?$([regex]::Escape($MarkerStart)).*?$([regex]::Escape($MarkerEnd))\r?\n?"
            foreach ($instr in @("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursor\rules\bluarc.mdc", ".windsurfrules", ".clinerules", ".github\copilot-instructions.md")) {
                if (Test-Path $instr) {
                    $resolvedPath = (Resolve-Path $instr).Path
                    $existing = [System.IO.File]::ReadAllText($resolvedPath, [System.Text.Encoding]::UTF8)
                    if ($existing -match [regex]::Escape($MarkerStart)) {
                        if ($DryRun) {
                            Write-Info "[DRY-RUN] Would remove bluarc block from $instr"
                        } else {
                            $cleaned = [regex]::Replace($existing, $pattern, "`n").Trim()
                            if ([string]::IsNullOrWhiteSpace($cleaned)) {
                                Remove-Item -Path $resolvedPath -Force
                            } else {
                                [System.IO.File]::WriteAllText($resolvedPath, $cleaned + "`n", (New-Object System.Text.UTF8Encoding($false)))
                            }
                            Write-Ok "Removed bluarc instructions from $instr"
                        }
                    }
                }
            }
        }
        Write-Ok "bluarc uninstall completed."
        return
    }

    # Install skill files
    foreach ($target in ($InstallDirs | Select-Object -Unique)) {
        Write-Info "Installing skill to: $target"
        foreach ($file in $SkillFiles) {
            $rel = "$SkillRelDir/$file"
            $dest = Join-Path $target $file
            Copy-Or-FetchFile $rel $dest
        }
        Write-Ok "Installed skill files to $target"
    }

    # 3. Bootstrap instructions across AI coding tools
    $MarkerStart = "<!-- bluarc:start -->"
    $MarkerEnd   = "<!-- bluarc:end -->"
    $BootstrapBlock = @"
$MarkerStart
## Codebase Architecture & Memory (bluarc v2.0.0)
This project uses **bluarc** to maintain persistent architectural memory using a 4-level hierarchical blueprint system.

### Mandatory Loading Protocol
1. **ALWAYS read ``blu-result/bluarc/codebase-map.md`` first** (Level 1 - Global Architecture; fallback: ``.agents/codebase-map.md``).
2. **Identify the domain** touched by the current task from the Sub-Blueprints Index.
3. **Load ONLY ``blu-result/bluarc/sub-blueprints/<domain>.md``** (Level 2) for the relevant domain. Never load all domains.
4. **Load ``blu-result/bluarc/sub-blueprints/<domain>/<module>.md``** (Level 3) ONLY if making interface/contract-level changes.
5. **Level 4 detail** is loaded ONLY on explicit user request for implementation details.

### Operational Rules
- Respect registered layer boundaries, export contracts, and dependency flows across any language or framework.
- Record cross-service dependencies with Confidence labels: Confirmed | Inferred | Unverified.
- Flag circular dependencies as [CIRCULAR DEPENDENCY - REVIEW REQUIRED].
- Never auto-apply destructive blueprint changes from drift detection reports.

### CLI & MCP Tools Available (Optional; Zero-CLI file mode also supported)
- ``bluarc status`` - Architecture health summary and mode detection.
- ``bluarc validate --check-drift`` - Drift detection across all modules.
- ``bluarc analyze <module>`` - Hierarchical context for a specific module.
- ``bluarc dependencies [--module <name>]`` - Full dependency map.
- ``bluarc visualize [--format svg|dot|mermaid]`` - Generate architecture diagram.
- ``bluarc mcp`` - Stdio MCP server for AI IDEs.
- For complete protocols, consult ``skills/bluarc/SKILL.md``.
$MarkerEnd
"@

    $CursorMdcHeader = @"
---
description: bluarc persistent codebase architecture memory and hierarchy rules
globs:
alwaysApply: true
---

"@

    function Apply-Bootstrap($filePath, $prefix = "") {
        $resolvedPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($filePath)
        if ($DryRun) {
            Write-Info "[DRY-RUN] Bootstrap instructions in $filePath"
            return
        }
        $parentDir = [System.IO.Path]::GetDirectoryName($resolvedPath)
        if ($parentDir -and -not (Test-Path $parentDir)) {
            New-Item -ItemType Directory -Path $parentDir -Force | Out-Null
        }
        $utf8NoBom = New-Object System.Text.UTF8Encoding $false
        if (-not (Test-Path $resolvedPath)) {
            [System.IO.File]::WriteAllText($resolvedPath, ($prefix + $BootstrapBlock + "`n"), $utf8NoBom)
            Write-Ok "Created and bootstrapped $filePath"
            return
        }
        $existing = [System.IO.File]::ReadAllText($resolvedPath, [System.Text.Encoding]::UTF8)
        if ($existing -match [regex]::Escape($MarkerStart)) {
            $pattern = "(?s)" + [regex]::Escape($MarkerStart) + ".*?" + [regex]::Escape($MarkerEnd)
            $newContent = [regex]::Replace($existing, $pattern, $BootstrapBlock).TrimEnd() + "`n"
            [System.IO.File]::WriteAllText($resolvedPath, $newContent, $utf8NoBom)
            Write-Ok "Updated bluarc instructions in $filePath"
        } else {
            $appended = $existing.TrimEnd() + "`n`n" + $BootstrapBlock + "`n"
            [System.IO.File]::WriteAllText($resolvedPath, $appended, $utf8NoBom)
            Write-Ok "Added bluarc instructions to $filePath"
        }
    }

    $inProject = ($Scope -eq "project") -or (($Scope -eq "all") -and ((Test-Path ".\.git") -or (Test-Path ".\package.json") -or (Test-Path ".\pyproject.toml") -or (Test-Path ".\Cargo.toml") -or (Test-Path ".\go.mod") -or (Test-Path ".\pubspec.yaml")))
    if ($inProject) {
        if ($Agent -in @("all", "universal", "codex")) { Apply-Bootstrap "AGENTS.md" }
        if ($Agent -in @("all", "universal", "claude")) { Apply-Bootstrap "CLAUDE.md" }
        if ($Agent -in @("universal", "gemini", "antigravity") -or ($Agent -eq "all" -and (Test-Path "GEMINI.md"))) {
            Apply-Bootstrap "GEMINI.md"
        }
        if ($Agent -in @("universal", "cursor") -or ($Agent -eq "all" -and ((Test-Path ".cursor") -or (Test-Path ".cursorrules")))) {
            Apply-Bootstrap ".cursor\rules\bluarc.mdc" $CursorMdcHeader
        }
        if ($Agent -in @("universal", "windsurf") -or ($Agent -eq "all" -and ((Test-Path ".windsurfrules") -or (Test-Path ".windsurf")))) {
            Apply-Bootstrap ".windsurfrules"
        }
        if ($Agent -in @("universal", "cline") -or ($Agent -eq "all" -and ((Test-Path ".clinerules") -or (Test-Path ".roomodes")))) {
            Apply-Bootstrap ".clinerules"
        }
        if ($Agent -in @("universal", "copilot") -or ($Agent -eq "all" -and (Test-Path ".github"))) {
            Apply-Bootstrap ".github\copilot-instructions.md"
        }
    }

    # 4. Check Python 3
    Write-Host ""
    $pythonCmd = Get-Command python, python3 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($pythonCmd) {
        Write-Ok "Python detected: $($pythonCmd.Source)"
    } else {
        Write-Warn "Python 3 not detected on PATH. Skill files still work in Zero-CLI AI mode."
        Write-Warn "To enable the CLI & MCP server, install Python 3 from https://www.python.org or run:"
        Write-Host "    winget install Python.Python.3.11" -ForegroundColor Cyan
    }

    # 5. Success summary
    Write-Host ""
    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host "     [SUCCESS] bluarc installation completed!             " -ForegroundColor Green
    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Quick Start Guide:" -ForegroundColor White
    Write-Host ""
    Write-Host "1. In Terminal / Command Prompt:" -ForegroundColor Cyan
    Write-Host "   Open a new terminal window and run:"
    Write-Host "     bluarc init" -ForegroundColor Yellow
    Write-Host "     bluarc status" -ForegroundColor Yellow
    Write-Host "     bluarc visualize" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "2. In ANY AI Coding Tool (Antigravity / Claude / Codex / Cursor / Windsurf / Copilot / Cline):" -ForegroundColor Cyan
    Write-Host "   Simply send a natural prompt such as:"
    Write-Host "     `"Initialize bluarc on this codebase`"" -ForegroundColor Yellow
    Write-Host "     `"Check architecture drift with bluarc`"" -ForegroundColor Yellow
    Write-Host ""
}

# Execute installer with passed arguments (safe for Invoke-Expression / iex)
Install-Bluarc @args
