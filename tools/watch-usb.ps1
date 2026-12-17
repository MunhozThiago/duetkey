# Watch USB enumeration for ~5 minutes, log any change (new top-level VID device or COM port).
$log = Join-Path $PSScriptRoot 'usb-watch.log'
function Snapshot {
    $devs = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -match 'VID_0000|USB\\VID_' -and $_.InstanceId -notmatch '&MI_' } |
        ForEach-Object { "$($_.Status)|$($_.FriendlyName)|$($_.InstanceId)" }
    $coms = [System.IO.Ports.SerialPort]::GetPortNames()
    return (($devs -join "`n") + "`nCOM: " + ($coms -join ','))
}
$prev = Snapshot
"$(Get-Date -Format o) watching..." | Out-File $log -Encoding utf8
$end = (Get-Date).AddMinutes(5)
while ((Get-Date) -lt $end) {
    Start-Sleep -Seconds 2
    $cur = Snapshot
    if ($cur -ne $prev) {
        "$(Get-Date -Format o)`n$cur`n---" | Out-File $log -Append -Encoding utf8
        $prev = $cur
    }
}
"$(Get-Date -Format o) done" | Out-File $log -Append -Encoding utf8
