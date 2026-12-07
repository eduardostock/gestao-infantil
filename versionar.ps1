$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Invoke-Git([string[]]$a) { & git.exe @a; if ($LASTEXITCODE -ne 0) { throw "Git falhou: $($a -join ' ')" } }
if (-not (Test-Path .git)) { throw 'Execute na raiz do repositório clonado.' }
if (-not (Test-Path gestao\migrations\0001_initial.py)) { throw 'Execute preparar.ps1 e gere a migração antes de versionar.' }
if (-not (Test-Path gestao\static\gestao\bootstrap.min.css)) { throw 'Bootstrap ainda não está disponível. Execute preparar.ps1.' }
& git.exe diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw 'Existem alterações previamente preparadas. Revise git status antes de continuar.' }
function Etapa($mensagem,[string[]]$arquivos) {
    Invoke-Git (@('add','--') + $arquivos)
    & git.exe diff --cached --quiet
    if ($LASTEXITCODE -eq 0) { Write-Host "Sem alterações: $mensagem"; return }
    if ($LASTEXITCODE -ne 1) { throw 'Falha ao inspecionar alterações.' }
    Invoke-Git @('commit','-m',$mensagem)
}
Etapa 'feat: configurar projeto Django e ambiente PostgreSQL' @('manage.py','config','requirements.txt','.python-version','.gitignore','.env.example','gestao/__init__.py','gestao/apps.py','preparar.ps1')
Etapa 'feat: modelar entidades e regras transacionais de pagamentos' @('gestao/models.py','gestao/migrations','gestao/services.py')
Etapa 'feat: criar interface responsiva e autenticação administrativa' @('gestao/templates/gestao/base.html','gestao/templates/gestao/fields.html','gestao/templates/gestao/form.html','gestao/templates/registration','gestao/static/gestao/app.css','gestao/static/gestao/bootstrap.min.css')
Etapa 'feat: implementar cadastros, financeiro e cronogramas do MVP' @('gestao/forms.py','gestao/views.py','gestao/urls.py','gestao/templates/gestao/painel.html','gestao/templates/gestao/criancas.html','gestao/templates/gestao/responsaveis.html','gestao/templates/gestao/financeiro.html','gestao/templates/gestao/pagamento.html','gestao/templates/gestao/resultado.html','gestao/templates/gestao/atividades.html','gestao/templates/gestao/pagination.html','gestao/static/gestao/pagamento.js')
Etapa 'test: adicionar testes do fluxo financeiro e controles de acesso' @('gestao/tests')
Etapa 'docs: documentar execução, implantação e dados fictícios' @('README.md','render.yaml','gestao/management','versionar.ps1')
Invoke-Git @('log','-6','--oneline')
Write-Host 'Revise git status e git log antes de executar git push origin main.'
