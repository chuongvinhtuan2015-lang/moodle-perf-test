<#
.SYNOPSIS
    Tai hai ban sao CSDL sach tu GitHub Releases ve thu muc backups\ va kiem tra SHA256.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\fetch_backups.ps1 -Repo chu-so-huu/ten-repo

.NOTES
    Neu bo trong -Repo, script lay tu "git remote get-url origin".
    Them -Force de tai lai ke ca khi tep da co va dung checksum.
#>
param(
    [string]$Repo = "",
    [string]$Tag = "v1.0-db-backups",
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # Invoke-WebRequest tren PS 5.1 rat cham khi hien thanh tien do
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# SHA256 cua dung hai tep da dung de do trong bao cao
$files = [ordered]@{
    "baseline_clean.sql" = "0829e2ba6668b5a80f13b24bfc4d2b9383a81890a5eca193a4669fd63358aba6"
    "tuned_clean.sql"    = "3aae5aaa29e64996d55fa2e50597800760575357eec5269ed1eb972f8a976a7e"
}

if (-not $Repo) {
    $origin = ""
    try { $origin = (git remote get-url origin) 2>$null } catch { $origin = "" }
    if ($origin -match "github\.com[:/](?<repo>[^/]+/[^/]+?)(\.git)?$") {
        $Repo = $Matches["repo"]
    } else {
        throw "Khong xac dinh duoc repo. Hay truyen -Repo <chu-so-huu>/<ten-repo>."
    }
}

$root = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $root "backups"
New-Item -ItemType Directory -Force -Path $dest | Out-Null

foreach ($name in $files.Keys) {
    $path = Join-Path $dest $name
    $expected = $files[$name]

    if ((Test-Path $path) -and -not $Force) {
        $actual = (Get-FileHash -Path $path -Algorithm SHA256).Hash
        if ($actual -eq $expected) {
            Write-Host "[OK] $name da co san, dung checksum."
            continue
        }
        Write-Host "[!] $name sai checksum, tai lai..." -ForegroundColor Yellow
    }

    $url = "https://github.com/$Repo/releases/download/$Tag/$name"
    $tmp = "$path.part"
    Write-Host "Dang tai $url"
    Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing

    $actual = (Get-FileHash -Path $tmp -Algorithm SHA256).Hash
    if ($actual -ne $expected) {
        Remove-Item $tmp -Force
        throw "Sai SHA256 cho $name. Mong doi $expected, nhan $actual."
    }
    Move-Item -Force $tmp $path
    Write-Host "[OK] $name" -ForegroundColor Green
}

Write-Host "Hoan tat. Hai ban sao CSDL nam trong $dest"
