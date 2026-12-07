from datetime import date, timedelta
from unittest.mock import patch
from django.core.management import call_command
from django.db import DatabaseError
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from gestao.models import Crianca, Responsavel, Mensalidade, Pagamento
from gestao.services import vincular, registrar_pagamento

class FluxoTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user=get_user_model().objects.create_user(username='teste_admin',password='Senha-Ficticia-de-Teste-2026!',is_staff=True)
        cls.c=Crianca.objects.create(nome='Criança Fictícia',data_nascimento=date(2023,1,1))
        cls.r=Responsavel.objects.create(nome='Responsável Fictício',telefone='0000000000')
        vincular(cls.c.pk,cls.r)
        cls.m=Mensalidade.objects.create(crianca=cls.c,competencia=date(2026,12,1),vencimento=date(2026,12,10),valor=Decimal('500.00'))
    def login(self): self.client.force_login(self.user,backend='django.contrib.auth.backends.ModelBackend')
    def pagamento(self,valor): return registrar_pagamento(self.m.pk,Decimal(valor),date(2026,12,7),'pix')
    def test_acesso_anonimo(self): self.assertEqual(self.client.get(reverse('painel')).status_code,302)
    def test_sem_permissao(self):
        u=get_user_model().objects.create_user(username='sem_permissao');self.client.force_login(u,backend='django.contrib.auth.backends.ModelBackend');self.assertEqual(self.client.get(reverse('painel')).status_code,403)
    def test_hash(self):
        self.assertTrue(self.user.password.startswith('pbkdf2_sha256$'));self.assertTrue(self.user.check_password('Senha-Ficticia-de-Teste-2026!'))
    def test_pagamento_parcial_integral(self):
        self.pagamento('200.00');self.m.refresh_from_db();self.assertEqual((self.m.status,self.m.saldo),('parcial',Decimal('300.00')))
        self.pagamento('300.00');self.m.refresh_from_db();self.assertEqual((self.m.status,self.m.saldo),('paga',Decimal('0.00')))
    def test_excesso_e_zero(self):
        for valor in ('501.00','0','-1'):
            with self.assertRaises(ValidationError): self.pagamento(valor)
        self.assertEqual(Pagamento.objects.count(),0)
    def test_vinculo_duplicado(self):
        with self.assertRaises(ValidationError): vincular(self.c.pk,self.r)
    def test_fluxo_web(self):
        self.login();self.assertContains(self.client.get(reverse('painel')),'Registrar pagamento')
        resp=self.client.post(reverse('pagamento_novo'),{'crianca':self.c.pk,'mensalidade':self.m.pk,'valor_pago':'200.00','data_pagamento':'2026-12-07','forma_pagamento':'pix'},follow=True)
        self.assertContains(resp,'Pagamento registrado com sucesso');self.assertContains(resp,'300,00');self.assertContains(resp,'Pagamento parcial')
    def test_pagamento_invalido_form(self):
        self.login();resp=self.client.post(reverse('pagamento_novo'),{'crianca':self.c.pk,'mensalidade':self.m.pk,'valor_pago':'600.00','data_pagamento':'2026-12-07','forma_pagamento':'pix'});self.assertContains(resp,'ultrapassa o saldo pendente');self.assertEqual(Pagamento.objects.count(),0)
    def test_logout(self):
        self.login();self.client.post(reverse('logout'));self.assertEqual(self.client.get(reverse('painel')).status_code,302)
    def test_csp(self):
        self.login();self.assertIn('Content-Security-Policy',self.client.get(reverse('painel')).headers)
    def test_html_rejeitado(self):
        self.login();resp=self.client.post(reverse('crianca_nova'),{'nome':'<b>Teste</b>','data_nascimento':'2023-01-01','status':'ativo'});self.assertContains(resp,'sem marcação HTML');self.assertFalse(Crianca.objects.filter(nome='<b>Teste</b>').exists())
    def test_login_valido_invalido(self):
        ruim=self.client.post(reverse('login'),{'username':'teste_admin','password':'errada'})
        self.assertEqual(ruim.status_code,200)
        self.assertNotIn('_auth_user_id',self.client.session)
        bom=self.client.post(reverse('login'),{'username':'teste_admin','password':'Senha-Ficticia-de-Teste-2026!'})
        self.assertEqual(bom.status_code,302)
        self.assertIn('_auth_user_id',self.client.session)

    def test_financeiro_identifica_atraso_e_filtra(self):
        self.login()
        hoje = timezone.localdate()
        Mensalidade.objects.filter(pk=self.m.pk).update(vencimento=hoje-timedelta(days=1))
        pagas = Mensalidade.objects.create(crianca=self.c, competencia=date(2025, 1, 1), vencimento=hoje-timedelta(days=1), valor=Decimal('500.00'), status='paga')
        futura = Mensalidade.objects.create(crianca=self.c, competencia=date(2025, 2, 1), vencimento=hoje+timedelta(days=1), valor=Decimal('500.00'))
        hoje_m = Mensalidade.objects.create(crianca=self.c, competencia=date(2025, 3, 1), vencimento=hoje, valor=Decimal('500.00'))
        cancelada = Mensalidade.objects.create(crianca=self.c, competencia=date(2025, 4, 1), vencimento=hoje-timedelta(days=1), valor=Decimal('500.00'), status='cancelada')
        parcial = Mensalidade.objects.create(crianca=self.c, competencia=date(2025, 5, 1), vencimento=hoje-timedelta(days=1), valor=Decimal('500.00'), status='parcial')
        resp = self.client.get(reverse('financeiro'))
        self.assertContains(resp, 'Em atraso', count=2)
        flags = {m.pk: m.em_atraso for m in resp.context['registros']}
        self.assertTrue(flags[self.m.pk])
        self.assertTrue(flags[parcial.pk])
        for m in (pagas, futura, hoje_m, cancelada):
            self.assertFalse(flags[m.pk])
        resp = self.client.get(reverse('financeiro'), {'atrasadas': '1', 'crianca': self.c.pk})
        self.assertEqual({m.pk for m in resp.context['registros']}, {self.m.pk, parcial.pk})
        self.assertContains(resp, 'Em atraso', count=2)

    def test_healthz_up(self):
        resp = self.client.get(reverse('healthz'), secure=True)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {'status': 'up'})
        self.assertIn('no-store', resp.headers['Cache-Control'])

    def test_healthz_down(self):
        with patch('config.urls.connection.cursor', side_effect=DatabaseError('indisponivel')):
            resp = self.client.get(reverse('healthz'), secure=True)
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.json(), {'status': 'down'})

    def test_dados_demo_deploy_idempotente(self):
        with patch.dict('os.environ', {'DEMO_MODE': '1', 'DJANGO_SUPERUSER_USERNAME': 'demo_ci', 'DJANGO_SUPERUSER_PASSWORD': 'Senha-Exclusiva-Demo-2026!'}):
            call_command('dados_demo', criar_admin=True)
            call_command('dados_demo', criar_admin=True)
        self.assertEqual(Crianca.objects.filter(nome__startswith='Criança Fictícia ').count(), 24)
        self.assertTrue(get_user_model().objects.get(username='demo_ci').is_superuser)
