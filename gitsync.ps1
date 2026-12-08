# SIAD GitHub synchronization script (Windows PowerShell 5.1+)
# Run from this repository: .\gitsync.ps1
# No forced push, remote removal, or history reset.

$ErrorActionPreference = 'Stop'
$RepoUrl = 'https://github.com/elodgogh/SIAD.git'

function Invoke-Git {
    & git @args
    if ($LASTEXITCODE -ne 0) {
        throw "Git command failed: git $($args -join ' ')"
    }
}

Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath '.git')) {
        Invoke-Git init -b main
    }

    $branch = (Invoke-Git branch --show-current)
    if ($branch -ne 'main') { throw 'Expected branch: main.' }

    $remotes = @(Invoke-Git remote)
    if ($remotes -notcontains 'origin') {
        Invoke-Git remote add origin $RepoUrl
    }
    $fetchUrl = (Invoke-Git remote get-url origin)
    $pushUrls = @(Invoke-Git remote get-url --push --all origin)
    if ($fetchUrl -cne $RepoUrl -or $pushUrls.Count -ne 1 -or $pushUrls[0] -cne $RepoUrl) {
        throw 'Unexpected origin URL. Check git remote -v before continuing.'
    }

    Invoke-Git fetch origin --prune
    & git show-ref --verify --quiet refs/remotes/origin/main
    $refStatus = $LASTEXITCODE
    if ($refStatus -eq 0) {
        & git merge-base --is-ancestor refs/remotes/origin/main HEAD
        if ($LASTEXITCODE -ne 0) {
            throw 'Remote main contains commits not in local HEAD. Integrate them manually first.'
        }
    } elseif ($refStatus -ne 1) {
        throw 'Unable to verify remote main.'
    }

    Invoke-Git add -A
    Invoke-Git status --short
    Invoke-Git diff --cached --stat
    & git diff --cached --quiet
    $diffStatus = $LASTEXITCODE
    if ($diffStatus -eq 1) {
        $answer = Read-Host 'Commit and push the staged files to elodgogh/SIAD? [y/N]'
        if ($answer -ne 'y') { return }
        $message = Read-Host 'Commit message'
        if ([string]::IsNullOrWhiteSpace($message)) { throw 'Commit message must not be empty.' }
        Invoke-Git commit -m $message
    } elseif ($diffStatus -eq 0) {
        $answer = Read-Host 'No staged changes. Push existing commits to elodgogh/SIAD? [y/N]'
        if ($answer -ne 'y') { return }
    } else {
        throw 'Unable to check staged changes.'
    }

    Invoke-Git push -u origin main
    Write-Host 'SIAD synchronization completed.'
} finally {
    Pop-Location
}
