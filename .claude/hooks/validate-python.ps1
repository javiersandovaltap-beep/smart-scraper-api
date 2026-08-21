# .claude/hooks/validate-python.ps1
# PostToolUse hook. Fires after Edit|Write on .py files.
# Runs Layer 1 (syntax) + Layer 2 (import) automatically.
#
# NOTE: this script does not set $ErrorActionPreference = "Stop" globally.
# Native command stderr captured via 2>&1 is treated as an ErrorRecord by
# PowerShell; combined with "Stop", a benign warning from a native tool can
# crash the script before real pass/fail logic runs (see scan-markdown.ps1
# for the concrete incident that surfaced this). Real failures are detected
# via $LASTEXITCODE, which is unaffected by this setting.
#
# Exit 0 = pass, silent. Exit 2 = fail, stderr is fed back to the agent
# as a blocking error it must resolve before continuing.

$callInput = [Console]::In.ReadToEnd() | ConvertFrom-Json
$filePath = $callInput.tool_input.file_path

if (-not $filePath -or $filePath -notmatch '\.py$') {
    exit 0
}

if (-not (Test-Path $filePath)) {
    exit 0
}

$compileResult = & python -m py_compile $filePath 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Error "LAYER 1 FAILED (py_compile) on $filePath`n$compileResult"
    exit 2
}

if ((Split-Path $filePath -Leaf) -eq "main.py") {
    $importResult = & python -c "import main" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Error "LAYER 2 FAILED (import main) after editing $filePath`n$importResult"
        exit 2
    }
}

Write-Output "Validation passed (syntax + import) for $filePath"
exit 0
