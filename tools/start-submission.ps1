param([int]$Port = 8188)
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$addresses = Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' }
Write-Host 'Keep this window open while demonstrating Ghost.'
foreach ($address in $addresses) {
    Write-Host ('Phone connection: http://{0}:{1}' -f $address.IPAddress, $Port)
}
python processor/lesson_server.py --port $Port
