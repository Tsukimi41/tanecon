# Run from Windows PowerShell after extracting the complete repository.
# Requires Git and GitHub CLI. Does not overwrite an existing remote repository.
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$targetLogin = 'Tsukimi41'
$targetRepo = 'Tsukimi41/tanecon'
Set-Location $repoRoot

foreach ($program in @('git', 'gh')) {
    if (-not (Get-Command $program -ErrorAction SilentlyContinue)) {
        throw "Install $program and run this script again."
    }
}

& gh auth status
if ($LASTEXITCODE -ne 0) {
    & gh auth login --hostname github.com --git-protocol https --web
    if ($LASTEXITCODE -ne 0) { throw 'GitHub authentication did not complete.' }
}

$accountJson = & gh api user
if ($LASTEXITCODE -ne 0) { throw 'Could not verify the GitHub account.' }
$account = $accountJson | ConvertFrom-Json
if ($account.login -ne $targetLogin) {
    throw "Active account is $($account.login), expected $targetLogin. Switch the active gh account before publishing."
}

& gh repo view $targetRepo --json nameWithOwner 2>$null
if ($LASTEXITCODE -eq 0) {
    throw "$targetRepo already exists. Stopped without modifying it."
}

if (-not (Test-Path (Join-Path $repoRoot '.git'))) {
    & git init --initial-branch=main
    if ($LASTEXITCODE -ne 0) { throw 'git init failed.' }
}

# The verified account ID gives GitHub's standard privacy-preserving email.
& git config user.name $targetLogin
& git config user.email "$($account.id)+$targetLogin@users.noreply.github.com"
& git add --all
if ($LASTEXITCODE -ne 0) { throw 'git add failed.' }
& git diff --cached --quiet
if ($LASTEXITCODE -eq 1) {
    & git commit -m 'Organize BBM schematics, firmware, documents and test records'
    if ($LASTEXITCODE -ne 0) { throw 'git commit failed.' }
}

& gh auth setup-git
if ($LASTEXITCODE -ne 0) { throw 'Git credential setup failed.' }
& gh repo create $targetRepo --private --source . --remote origin --push
if ($LASTEXITCODE -ne 0) { throw 'Repository creation or push failed. Inspect GitHub before retrying.' }
& gh repo view $targetRepo --json nameWithOwner,url,isPrivate
if ($LASTEXITCODE -ne 0) { throw 'Push returned, but remote verification failed.' }
