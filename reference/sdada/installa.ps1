$ErrorActionPreference = 'Stop'
$src = Split-Path -Parent $MyInvocation.MyCommand.Path
$dst = Join-Path $env:USERPROFILE 'XHackFree'
$xh  = Join-Path $env:USERPROFILE '.xhack'
$xhackExe = Join-Path $env:LOCALAPPDATA 'Programs\xhack\xhack.exe'

Write-Host '=== XHack Free - installazione su nuovo PC ===' -ForegroundColor Cyan

if (-not (Test-Path -LiteralPath $xhackExe)) {
    Write-Host 'XHack AI non installato: avvio installer ufficiale...'
    & powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://xhack.io/cdn/xhack-ai/installer/install-gui.ps1 | iex"
    if (-not (Test-Path -LiteralPath $xhackExe)) {
        throw "XHack AI non risulta installato in $xhackExe. Installa XHack AI e rilancia questo script."
    }
}

New-Item -ItemType Directory -Force -Path $dst, $xh | Out-Null
Copy-Item -LiteralPath (Join-Path $src 'XHackFree.exe') -Destination (Join-Path $dst 'XHackFree.exe') -Force
if (Test-Path -LiteralPath (Join-Path $src 'xhack_bridge.py')) {
    Copy-Item -LiteralPath (Join-Path $src 'xhack_bridge.py') -Destination (Join-Path $dst 'xhack_bridge.py') -Force
    Copy-Item -LiteralPath (Join-Path $src 'xhack_launcher.py') -Destination (Join-Path $dst 'xhack_launcher.py') -Force
}

$utf8 = New-Object System.Text.UTF8Encoding($false)
$cfg = Join-Path $xh 'config.toml'
$cfgTpl = Join-Path $src 'profilo\config.toml'
if (-not (Test-Path -LiteralPath $cfg)) {
    Copy-Item -LiteralPath $cfgTpl -Destination $cfg -Force
    Write-Host '[+] config.toml creato dal profilo'
} else {
    $backup = Join-Path $xh 'config.toml.bak-xhackfree'
    if (-not (Test-Path -LiteralPath $backup)) { Copy-Item -LiteralPath $cfg -Destination $backup -Force }
    $txt = [IO.File]::ReadAllText($cfg)

    $modelAdd = @'
[[models]]
name = "deepseek-flash"
provider = "xhack"
alias = "DeepSeek Flash"
temperature = 0.0
input_price = 0.0
output_price = 0.0
context_window = 1000000
max_output_tokens = 0

'@
    if ($txt -notmatch 'name = "deepseek-flash"') {
        $txt = [regex]::Replace($txt, '(\[\[models\]\]\s*\r?\nname = "devstral")', ($modelAdd + '$1'), 1)
        Write-Host '[+] modello DeepSeek Flash aggiunto'
    }

    $astraAdd = @'
[[models]]
name = "gpt-6.3-astra"
provider = "xhack"
alias = "GPT-6.3 Astra"
temperature = 0.0
input_price = 0.0
output_price = 0.0
context_window = 1050000
max_output_tokens = 128000

'@
    if ($txt -notmatch 'name = "gpt-6\.3-astra"') {
        $txt = [regex]::Replace($txt, '(\[\[models\]\]\s*\r?\nname = "devstral")', ($astraAdd + '$1'), 1)
        Write-Host '[+] modello GPT-6.3 Astra aggiunto'
    }

    $solAdd = @'
[[models]]
name = "gpt-6.1-sol"
provider = "xhack"
alias = "GPT-6.1 Sol (OmniAI)"
temperature = 0.0
input_price = 0.0
output_price = 0.0
context_window = 1050000
max_output_tokens = 128000

'@
    if ($txt -notmatch 'name = "gpt-6\.1-sol"') {
        $txt = [regex]::Replace($txt, '(\[\[models\]\]\s*\r?\nname = "devstral")', ($solAdd + '$1'), 1)
        Write-Host '[+] modello GPT-6.1 Sol (OmniAI) aggiunto'
    }

    # entrambi i provider XHack passano dal bridge locale
    $txt = [regex]::Replace($txt, '(\[\[providers\]\]\s*\r?\nname = "xhack"\s*\r?\napi_base = ")[^"]+(")', '${1}http://127.0.0.1:19387/api${2}')
    $txt = [regex]::Replace($txt, '(\[\[providers\]\]\s*\r?\nname = "xhack-ai-api"\s*\r?\napi_base = ")[^"]+(")', '${1}http://127.0.0.1:19387/ds${2}')
    [IO.File]::WriteAllText($cfg, $txt, $utf8)
    Write-Host '[+] config.toml aggiornato'
}

# .env: copia quello del profilo se manca; se esiste, aggiunge le chiavi mancanti
$envf = Join-Path $xh '.env'
$envTpl = Join-Path $src 'profilo\.env'
$tplLines = [IO.File]::ReadAllLines($envTpl)
if (-not (Test-Path -LiteralPath $envf)) {
    Copy-Item -LiteralPath $envTpl -Destination $envf -Force
    Write-Host '[+] .env copiato dal profilo'
} else {
    $envTxt = [IO.File]::ReadAllText($envf)
    $changed = $false
    foreach ($name in 'XHACK_API_KEY','XHAI_API_KEY','DEEPSEEK_API_KEY','XINGCHI_API_KEY','OMNI_API_KEY') {
        $line = ($tplLines | Where-Object { $_ -like "$name=*" } | Select-Object -First 1)
        if ($line -and $envTxt -notmatch ("(?m)^" + [regex]::Escape($name) + "=")) {
            if (-not $envTxt.EndsWith("`n")) { $envTxt += "`n" }
            $envTxt += $line + "`n"
            $changed = $true
        }
    }
    if ($changed) {
        [IO.File]::WriteAllText($envf, $envTxt, $utf8)
        Write-Host '[+] chiavi mancanti aggiunte a .env'
    }
}

$wsh = New-Object -ComObject WScript.Shell
$shortcuts = @(
    (Join-Path ([Environment]::GetFolderPath('Desktop')) 'XHack AI.lnk'),
    (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\XHack AI.lnk')
)
foreach ($lnk in $shortcuts) {
    if (Test-Path -LiteralPath $lnk) {
        $orig = $lnk -replace '\.lnk$', ' (originale).lnk'
        if (-not (Test-Path -LiteralPath $orig)) { Copy-Item -LiteralPath $lnk -Destination $orig -Force }
    }
    $s = $wsh.CreateShortcut($lnk)
    $s.TargetPath = Join-Path $dst 'XHackFree.exe'
    $s.Arguments = ''
    $s.WorkingDirectory = $dst
    $s.IconLocation = "$xhackExe,0"
    $s.Description = 'XHack AI - Free Bridge'
    $s.Save()
    Write-Host "[+] Collegamento: $lnk"
}

Write-Host ''
Write-Host 'Fatto. Avvia XHack AI dal collegamento sul Desktop.' -ForegroundColor Green
Write-Host 'Per cambiare la chiave DeepSeek: Settings > AI API (gia collegata).'
