# Gestão Infantil — Sistema de Gerenciamento para Escolinhas Infantis

Projeto acadêmico da disciplina Projeto de Software, curso de Análise e Desenvolvimento de Sistemas, Cruzeiro do Sul. O MVP centraliza cadastros, mensalidades, pagamentos e cronogramas de uma pequena instituição infantil. ODS 4, meta 4.2: contribuição indireta pela redução de tarefas administrativas.

## Stack
Python 3.14, Django 6.0 (MVT monolítico), PostgreSQL 18, Psycopg 3, Bootstrap 5.3.9 (CSS local), django-axes, WhiteNoise, Gunicorn (produção Linux). O CSS próprio retoma o protótipo da Experiência Prática 2.

## Windows — instalação local
1. Instale Python 3.14, Git e PostgreSQL. Crie um banco local `gestao_infantil` e um usuário local com acesso a ele. Para os testes Django, o usuário local deve ter permissão de criar bancos temporários (CREATEDB). Não use essa permissão na produção.
2. Em PowerShell na raiz do repositório, defina `$env:DEBUG="1"` e `$env:DATABASE_URL` (exemplo fictício: `postgresql://gestao:SENHA_LOCAL@127.0.0.1:5432/gestao_infantil`). Se a senha contiver caracteres reservados, use codificação URL. Nunca publique a URL real.
3. Execute `powershell -ExecutionPolicy Bypass -File .\preparar.ps1` ou, na sessão corrente, `& .\preparar.ps1` se permitido. O script instala pacotes, baixa o Bootstrap, gera as migrações e configura o banco.
4. Execute `.\.venv\Scripts\python.exe manage.py createsuperuser`. Use uma senha exclusiva de pelo menos 15 caracteres.
5. Execute `.\.venv\Scripts\python.exe manage.py dados_demo` para criar somente dados fictícios.
6. Execute `.\.venv\Scripts\python.exe manage.py test` e confira os resultados.
7. Execute `.\.venv\Scripts\python.exe manage.py runserver`. Acesse http://127.0.0.1:8000 e autentique-se. A variável DEBUG deve continuar definida na sessão que executa os comandos.

## Fluxo central
Painel → Registrar pagamento → escolha Criança Exemplo e dezembro/2026 → informe R$ 200,00, data fictícia 07/12/2026 e PIX → confirme. Resultado esperado: R$ 300,00 em aberto e estado Pagamento parcial. Outro pagamento de R$ 300,00 quita a mensalidade. Valores maiores que o saldo são rejeitados. Os dados persistem no PostgreSQL.

## Requisitos e modelagem
- RF01–RF03: cadastro de crianças, responsáveis e vínculos. Um cadastro sem responsável é um rascunho e não permite gerar mensalidades; o primeiro vínculo se torna principal.
- RF04–RF06: mensalidades únicas por competência, pagamentos parciais ou integrais, consulta e histórico. A transação bloqueia a mensalidade durante a atualização para evitar concorrência inconsistente.
- RF07–RF08: cadastro e consulta de atividades semanais.
- RNF01–RNF02: conta administrativa, PBKDF2, sessões de servidor, CSRF, ORM parametrizado, escape de templates, CSP, bloqueio temporário de tentativas, segredos externos e HTTPS em produção.
- RNF03–RNF04: implantação documentada, layout responsivo, rótulos, foco, áreas de toque e estado financeiro textual. O desempenho e a conformidade de acessibilidade precisam ser medidos na implantação.

Entidades: Crianca, Responsavel, CriancaResponsavel, Mensalidade, Pagamento, Atividade. Django mantém suas próprias tabelas de usuários e sessões. Não há exclusão física de registros financeiros, integração bancária, WhatsApp automatizado ou aplicativo nativo.

## Hospedagem de demonstração no Render
O arquivo `render.yaml` provisiona um Web Service Python/Gunicorn e PostgreSQL 18 na mesma região, com planos gratuitos. No painel Render, crie um Blueprint a partir deste repositório e escolha a branch que contém esta configuração. Informe `DJANGO_SUPERUSER_USERNAME` e uma senha exclusiva e forte de pelo menos 15 caracteres em `DJANGO_SUPERUSER_PASSWORD`. Não publique credenciais nem as inclua em capturas. A conexão interna e SECRET_KEY são provisionadas pelo Render. O build instala dependências, coleta arquivos estáticos, aplica migrações e cria a conta administrativa e dados fictícios sem reiniciar registros existentes. DEBUG=0 e a aplicação usa HTTPS.

A rota pública `/healthz/` verifica PostgreSQL com SELECT 1 e retorna HTTP 200/status up ou 503/status down, sem dados pessoais e sem cache. O Render usa essa rota nas verificações de saúde. Consulte Events, Logs e Metrics no painel para acompanhar disponibilidade e falhas. A publicação efetiva deve ser confirmada pelo endereço onrender.com atribuído pelo serviço.

O plano gratuito serve apenas à demonstração acadêmica: o serviço pode hibernar e o banco gratuito expira após 30 dias. Não utilize dados reais. Uma implantação institucional exige plano adequado, backups, política de privacidade, revisão de segurança e acessibilidade. Antes de usar com dados reais, desative DEMO_MODE, remova a inicialização de dados fictícios do build e revise as credenciais e permissões.

## Verificação
Os testes automatizados em `gestao/tests` verificam o fluxo e controles selecionados. Execute em PostgreSQL local com dados de teste, nunca em produção. O teste de usabilidade externo, medição RNF03 (LCP mediano ≤ 3 s em cinco medições) e revisão completa de acessibilidade e segurança ainda devem ser realizados. Não inclua dados pessoais, backups, credenciais ou capturas com informações reais neste repositório público.
