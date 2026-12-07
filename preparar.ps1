$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.14 -m venv .venv; if ($LASTEXITCODE) { throw 'Instale Python 3.14 e tente novamente.' } }
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw 'Falha na instalação das dependências.' }
$css = Join-Path $PSScriptRoot 'gestao\static\gestao\bootstrap.min.css'
if (-not (Test-Path $css)) {
    Invoke-WebRequest -Uri 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.9/dist/css/bootstrap.min.css' -OutFile $css
    $content = [IO.File]::ReadAllText($css) -replace '/\*# sourceMappingURL=.*?\*/',''
    [IO.File]::WriteAllText($css, $content, [Text.UTF8Encoding]::new($false))
}
if (-not $env:DATABASE_URL) { throw 'Defina DATABASE_URL antes de executar este script.' }
$env:DEBUG='1'
& $python manage.py makemigrations gestao
if ($LASTEXITCODE) { throw 'Falha ao gerar migração.' }
& $python manage.py migrate
if ($LASTEXITCODE) { throw 'Falha na migração. Confira PostgreSQL e DATABASE_URL.' }
& $python manage.py check
if ($LASTEXITCODE) { throw 'Falha na verificação do Django.' }
Write-Host 'Ambiente preparado. Execute createsuperuser e dados_demo conforme README.'
& $python manage.py collectstatic --noinput
if ($LASTEXITCODE) { throw 'Falha ao coletar arquivos estáticos.' }
