param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("0", "1", "2", "3", "4")]
    [string]$Moc
)

Write-Host "=== CHUYEN DOI HE THONG SANG MOC $Moc ===" -ForegroundColor Cyan

# 1. Dieu chinh gioi han ket noi PostgreSQL (Moc 0,1,2 = 100 mac dinh; Moc 3,4 = 250)
$pgMaxConn = if ($Moc -in @("3", "4")) { "250" } else { "100" }
Write-Host "[1/5] Cau hinh PostgreSQL max_connections = $pgMaxConn..."
docker exec moodle_pg_primary psql -U moodleuser -d moodle -c "ALTER SYSTEM SET max_connections = $pgMaxConn;" | Out-Null
docker restart moodle_pg_primary | Out-Null
Start-Sleep -Seconds 3
if ($Moc -in @("3", "4")) { docker restart moodle_pgbouncer | Out-Null }

# 2. Khoi phuc Database sach (Moc 0 dung buffer 50; Moc 1-4 dung buffer 500)
$dbBackup = if ($Moc -eq "0") { ".\backups\baseline_clean.sql" } else { ".\backups\tuned_clean.sql" }
Write-Host "[2/5] Khoi phuc Database sach tu: $dbBackup"
docker exec -i moodle_pg_primary psql -U moodleuser -d moodle -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;" | Out-Null
Get-Content $dbBackup | docker exec -i moodle_pg_primary psql -U moodleuser -d moodle | Out-Null
if ($Moc -eq "4") {
    Write-Host "      Dang cho PostgreSQL Replica dong bo du lieu..."
    Start-Sleep -Seconds 3
}
docker exec moodle_web rm -rf /bitnami/moodledata/cache/* /bitnami/moodledata/localcache/*
# 3. Cau hinh PHP OPcache & MUC Cache (Thay the chinh tay tren Web)
Write-Host "[3/5] Cau hinh OPcache va MUC Cache..."
if ($Moc -eq "0") {
    docker exec moodle_web rm -f /usr/local/etc/php/conf.d/zzz-opcache-opt.ini
    docker exec moodle_web rm -f /bitnami/moodledata/muc/config.php
} elseif ($Moc -eq "1") {
    docker cp .\configs\opcache-opt.ini moodle_web:/usr/local/etc/php/conf.d/zzz-opcache-opt.ini
    docker exec moodle_web rm -f /bitnami/moodledata/muc/config.php
} else {
    docker cp .\configs\opcache-opt.ini moodle_web:/usr/local/etc/php/conf.d/zzz-opcache-opt.ini
    docker cp .\configs\muc\muc_redis.php moodle_web:/bitnami/moodledata/muc/config.php
    docker exec moodle_web chown -R daemon:daemon /bitnami/moodledata/muc
    docker exec moodle_redis redis-cli FLUSHALL | Out-Null
}

# 4. Nap file override PHP cho Moodle
$overrideMap = @{
    "0" = ".\configs\moodle\override.0-1.php"
    "1" = ".\configs\moodle\override.0-1.php"
    "2" = ".\configs\moodle\override.2-redis.php"
    "3" = ".\configs\moodle\override.3-pgbouncer.php"
    "4" = ".\configs\moodle\override.4-replica.php"
}
$selectedOverride = $overrideMap[$Moc]
Write-Host "[4/5] Nap cau hinh Moodle: $selectedOverride"
docker exec moodle_web mkdir -p /etc/moodle/config.d
docker cp $selectedOverride moodle_web:/etc/moodle/config.d/99-perf.php
docker restart moodle_web | Out-Null
Start-Sleep -Seconds 5

# 5. Chay k6 va xuat ket qua
$outFile = ".\results\moc_${Moc}_$(Get-Date -Format 'HHmmss').json"
Write-Host "[5/5] Dang chay k6 cho Moc $Moc -> Luu ket qua tai: $outFile" -ForegroundColor Green
k6 run --summary-export=$outFile .\k6\quiz_load_test.js