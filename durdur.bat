@echo off
chcp 65001 >nul
title Veeam ONE Neural AI Command Center - Durdur
echo ======================================================================
echo      VEEAM ONE NEURAL AI COMMAND CENTER DURDURULUYOR (PORT 8099)
echo ======================================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command "$myPid = $PID; $pids = @(); $c = Get-NetTCPConnection -LocalPort 8099 -State Listen -ErrorAction SilentlyContinue; if ($c) { $pids += ($c | Select-Object -ExpandProperty OwningProcess -Unique) }; $pr = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessId -ne $myPid -and ($_.Name -match 'python|uvicorn') -and $_.CommandLine -match '8099' }; if ($pr) { $pids += ($pr | Select-Object -ExpandProperty ProcessId) }; $pids = $pids | Where-Object { $_ -and $_ -gt 0 -and $_ -ne $myPid } | Sort-Object -Unique; if ($pids.Count -gt 0) { foreach ($p in $pids) { Write-Host ('[BILGI] Sunucu durduruluyor (PID: ' + $p + ')...') -ForegroundColor Yellow; Stop-Process -Id $p -Force -ErrorAction SilentlyContinue; taskkill /PID $p /F /T 2>$null | Out-Null }; Write-Host '[TAMAM] Veeam ONE AI Dashboard sunucusu basariyla durduruldu.' -ForegroundColor Green } else { Write-Host '[BILGI] Port 8099 uzerinde calisan bir sunucu bulunamadi (zaten kapali).' -ForegroundColor Cyan }"

taskkill /FI "WINDOWTITLE eq Veeam ONE Neural AI Command Center (Port 8099)*" /F >nul 2>&1

echo.
pause
