import os
from datetime import date, time
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.db import transaction
from gestao.models import Crianca,Responsavel,Mensalidade,Atividade
from gestao.services import vincular

class Command(BaseCommand):
    help='Cria dados fictícios apenas em ambiente de demonstração.'

    def add_arguments(self, parser):
        parser.add_argument('--criar-admin', action='store_true')
    @transaction.atomic
    def handle(self,*args,**options):
        if not settings.DEBUG and os.getenv('DEMO_MODE') != '1':
            raise CommandError('Disponível somente em ambiente de demonstração.')
        if options['criar_admin']:
            User = get_user_model()
            nome = os.getenv('DJANGO_SUPERUSER_USERNAME', '').strip()
            if not nome:
                raise CommandError('Defina DJANGO_SUPERUSER_USERNAME.')
            usuario = User.objects.filter(username=nome).first()
            if usuario is None:
                senha = os.getenv('DJANGO_SUPERUSER_PASSWORD', '')
                try:
                    validate_password(senha, User(username=nome))
                except ValidationError:
                    raise CommandError('Defina uma senha forte de pelo menos 15 caracteres.')
                User.objects.create_superuser(username=nome, password=senha)
            elif not usuario.is_superuser or not usuario.is_staff:
                raise CommandError('A conta informada não possui permissão administrativa.')

        for i in range(1,26):
            nome='Criança Exemplo' if i==1 else f'Criança Fictícia {i:02d}'
            c,_=Crianca.objects.get_or_create(nome=nome,data_nascimento=date(2023,1,1),defaults={'status':'ativo'})
            r,_=Responsavel.objects.get_or_create(nome=f'Responsável Fictício {i:02d}',defaults={'telefone':f'00000000{i:02d}'})
            if not c.vinculos.filter(responsavel=r).exists(): vincular(c.pk,r)
            if i<=4: Mensalidade.objects.get_or_create(crianca=c,competencia=date(2026,12,1),defaults={'vencimento':date(2026,12,10),'valor':Decimal('500.00')})
        Atividade.objects.get_or_create(titulo='Atividade lúdica',dia_semana=1,horario_inicio=time(9),defaults={'horario_fim':time(10),'descricao':'Demonstração fictícia'})
        self.stdout.write(self.style.SUCCESS('Dados fictícios disponíveis. Nenhum cadastro financeiro existente foi reiniciado.'))
