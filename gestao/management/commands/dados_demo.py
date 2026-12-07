from datetime import date, time
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.db import transaction
from gestao.models import Crianca,Responsavel,Mensalidade,Atividade
from gestao.services import vincular

class Command(BaseCommand):
    help='Cria dados fictícios para demonstração em ambiente local.'
    @transaction.atomic
    def handle(self,*args,**options):
        if not settings.DEBUG: raise CommandError('Disponível somente no ambiente local DEBUG=1.')
        for i in range(1,26):
            nome='Criança Exemplo' if i==1 else f'Criança Fictícia {i:02d}'
            c,_=Crianca.objects.get_or_create(nome=nome,data_nascimento=date(2023,1,1),defaults={'status':'ativo'})
            r,_=Responsavel.objects.get_or_create(nome=f'Responsável Fictício {i:02d}',defaults={'telefone':f'00000000{i:02d}'})
            if not c.vinculos.filter(responsavel=r).exists(): vincular(c.pk,r)
            if i<=4: Mensalidade.objects.get_or_create(crianca=c,competencia=date(2026,12,1),defaults={'vencimento':date(2026,12,10),'valor':Decimal('500.00')})
        Atividade.objects.get_or_create(titulo='Atividade lúdica',dia_semana=1,horario_inicio=time(9),defaults={'horario_fim':time(10),'descricao':'Demonstração fictícia'})
        self.stdout.write(self.style.SUCCESS('Dados fictícios disponíveis. Nenhum cadastro financeiro existente foi reiniciado.'))
