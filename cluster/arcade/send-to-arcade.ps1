# Sends the games in this folder to the Retro Arcade on the mini PC, sorted by file ending.
# Each file is checked after copying, then moved to the "Sent" folder. Unknown files stay put.
$ErrorActionPreference = 'Stop'
$target = 'grayson@100.65.25.77'
$systems = @{ '.gb'='gb'; '.gbc'='gbc'; '.gba'='gba'; '.nes'='nes'; '.sfc'='snes'; '.smc'='snes'
              '.md'='genesis'; '.gen'='genesis'; '.z64'='n64'; '.n64'='n64'; '.v64'='n64'; '.nds'='nds'; '.chd'='psx'; '.pbp'='psx' }
$ssh = @('-o','BatchMode=yes','-o','ConnectTimeout=10')
$sent = Join-Path $PSScriptRoot 'Sent'
New-Item -ItemType Directory -Force $sent | Out-Null
$skip = 'Send to Arcade.cmd','send-to-arcade.ps1','READ ME.txt'
$files = @(Get-ChildItem -LiteralPath $PSScriptRoot -File | Where-Object { $skip -notcontains $_.Name })
if (-not $files) { Write-Host 'Nothing to send. Put your game files in this folder first.'; exit 0 }
$bad = 0
foreach ($f in $files) {
  $sys = $systems[$f.Extension.ToLower()]
  if (-not $sys) { Write-Host "SKIPPED  $($f.Name)  (can't tell the system: use Upload on the arcade page)" -ForegroundColor Yellow; continue }
  if ($f.Name -match "[^A-Za-z0-9 ._,&!()\[\]+-]") { Write-Host "SKIPPED  $($f.Name)  (rename it: plain letters and numbers only)" -ForegroundColor Yellow; continue }
  $path = "/mnt/ssd2/games/roms/$sys/$($f.Name)"
  # Windows' ssh prints notices on stderr; only the exit code decides.
  $ErrorActionPreference = 'Continue'
  $null = & ssh @ssh $target "test ! -e '$path'"
  $code = $LASTEXITCODE
  if ($code -eq 1) { Write-Host "SKIPPED  $($f.Name)  (already in the arcade)" -ForegroundColor Yellow; $ErrorActionPreference = 'Stop'; continue }
  if ($code -ne 0) { Write-Host "Can't reach the mini PC. Is Tailscale on?" -ForegroundColor Red; exit 1 }
  & scp @ssh -q $f.FullName "${target}:/mnt/ssd2/games/.incoming"
  $sum = if ($LASTEXITCODE -eq 0) { (& ssh @ssh $target "sha256sum /mnt/ssd2/games/.incoming") -split ' ' | Select-Object -First 1 }
  if ($sum -eq (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLower()) {
    & ssh @ssh $target "mv -n /mnt/ssd2/games/.incoming '$path'"
    if ($LASTEXITCODE -eq 0) { Move-Item -LiteralPath $f.FullName -Destination $sent -Force; Write-Host "SENT     $($f.Name)  ->  $sys" -ForegroundColor Green } else { $bad++ }
  } else { Write-Host "FAILED   $($f.Name)  (still in this folder, try again)" -ForegroundColor Red; $bad++ }
  $ErrorActionPreference = 'Stop'
}
Write-Host ''
Write-Host 'New games show up in the arcade in about 3 minutes.'
exit $bad
