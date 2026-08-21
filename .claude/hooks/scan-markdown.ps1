# .claude/hooks/scan-markdown.ps1
# PostToolUse hook. Fires after Edit|Write on .md files.
# Scans the GIT DIFF (not the whole file) for byte-level mojibake patterns.
#
# NOTE on stderr handling: this script does NOT set $ErrorActionPreference = "Stop"
# and does NOT redirect native command stderr into the pipeline with 2>&1.
# On Windows repos with core.autocrlf enabled, `git diff` routinely writes a
# benign "LF will be replaced by CRLF" warning to stderr. If that stderr is
# captured via 2>&1 while $ErrorActionPreference is "Stop", PowerShell escalates
# the warning into a terminating error and the script crashes before running
# any real logic. Real failures are detected via $LASTEXITCODE instead.
#
# This script source is intentionally 100% ASCII. Mojibake patterns are built
# from character codes, not literal non-ASCII text, so this file cannot itself
# become a victim of the encoding bug it is built to detect.
#
# Exit 0 = clean. Exit 2 = suspected corruption, blocks and reports.

$callInput = [Console]::In.ReadToEnd() | ConvertFrom-Json
$filePath = $callInput.tool_input.file_path

if (-not $filePath -or $filePath -notmatch '\.md$') {
    exit 0
}

# Discard git's stderr (autocrlf warnings, etc.) -- we only need stdout content.
# $LASTEXITCODE still reflects a real git failure if one occurs.
$diff = & git diff -- $filePath 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Output "Could not compute git diff for $filePath (exit code $LASTEXITCODE). Skipping mojibake scan."
    exit 0
}

if (-not $diff) {
    Write-Output "No diff content for $filePath. Skipping mojibake scan."
    exit 0
}

$addedLines = $diff -split "`n" | Where-Object { $_ -match '^\+[^+]' }

$mojibakePatterns = @(
    [string]::new(@([char]0xC3, [char]0xA2)),
    [string]::new(@([char]0xC3, [char]0xA9)),
    [string]::new(@([char]0xC3, [char]0xA1)),
    [string]::new(@([char]0xC3, [char]0xAD)),
    [string]::new(@([char]0xC3, [char]0xB3)),
    [string]::new(@([char]0xC3, [char]0xBA)),
    [string]::new(@([char]0xC3, [char]0xB1)),
    [string]::new(@([char]0xE2, [char]0x80, [char]0x99)),
    [string]::new(@([char]0xE2, [char]0x80, [char]0x9C)),
    [string]::new(@([char]0xE2, [char]0x80, [char]0x93)),
    [string]::new(@([char]0xE2, [char]0x80, [char]0x94))
)

foreach ($line in $addedLines) {
    foreach ($pattern in $mojibakePatterns) {
        if ($line.Contains($pattern)) {
            $hexBytes = ([System.Text.Encoding]::UTF8.GetBytes($pattern) | ForEach-Object { $_.ToString("X2") }) -join " "
            Write-Error "SUSPECTED UTF-8 CORRUPTION in $filePath`nAdded line: $line`nPattern bytes (hex): $hexBytes`nFix the encoding before continuing."
            exit 2
        }
    }
}

Write-Output "Markdown encoding check passed for $filePath"
exit 0
