# .claude/hooks/block-destructive.ps1
# PreToolUse hook on Bash. Defense-in-depth ON TOP OF permissions.deny in
# settings.json -- not a substitute for it. Catches destructive patterns
# that a literal deny-list glob might miss (e.g. chained commands,
# alternate flag ordering).

$callInput = [Console]::In.ReadToEnd() | ConvertFrom-Json
$command = $callInput.tool_input.command

$destructivePatterns = @(
    'rm\s+-rf',
    'Remove-Item.*-Recurse',
    'git\s+push\s+.*--force',
    'git\s+push\s+.*-f\b',
    'git\s+reset\s+--hard',
    'git\s+clean\s+-fd',
    'DROP\s+TABLE',
    'TRUNCATE',
    'pip\s+uninstall'
)

foreach ($pattern in $destructivePatterns) {
    if ($command -match $pattern) {
        @{
            hookSpecificOutput = @{
                hookEventName = "PreToolUse"
                permissionDecision = "deny"
                permissionDecisionReason = "Destructive command pattern blocked by hook: '$pattern'. If this is intentional, run it manually outside the agent session."
            }
        } | ConvertTo-Json -Compress
        exit 0
    }
}

exit 0
