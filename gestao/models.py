from decimal import Decimal
from django.db import models
from django.db.models import Q, Sum, UniqueConstraint, CheckConstraint
from django.core.validators import MinValueValidator, MaxValueValidator

class Crianca(models.Model):
    id_crianca = models.BigAutoField(primary_key=True)
    nome = models.CharField(max_length=120)
    data_nascimento = models.DateField()
    status = models.CharField(max_length=10, choices=[('ativo','Ativa'),('inativo','Inativa')], default='ativo')
    responsaveis = models.ManyToManyField('Responsavel', through='CriancaResponsavel', related_name='criancas')
    class Meta:
        ordering = ['nome','pk']
        constraints = [CheckConstraint(condition=Q(status__in=['ativo','inativo']),name='crianca_status_valido')]
    def __str__(self): return self.nome

class Responsavel(models.Model):
    id_responsavel = models.BigAutoField(primary_key=True)
    nome = models.CharField(max_length=120)
    telefone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    ativo = models.BooleanField(default=True)
    class Meta: ordering = ['nome','pk']
    def __str__(self): return self.nome

class CriancaResponsavel(models.Model):
    pk = models.CompositePrimaryKey('crianca_id','responsavel_id')
    crianca = models.ForeignKey(Crianca,on_delete=models.PROTECT,related_name='vinculos',db_column='id_crianca')
    responsavel = models.ForeignKey(Responsavel,on_delete=models.PROTECT,related_name='vinculos',db_column='id_responsavel')
    principal = models.BooleanField(default=False)
    class Meta:
        constraints = [UniqueConstraint(fields=['crianca'],condition=Q(principal=True),name='um_principal_por_crianca')]

class Mensalidade(models.Model):
    id_mensalidade = models.BigAutoField(primary_key=True)
    crianca = models.ForeignKey(Crianca,on_delete=models.PROTECT,related_name='mensalidades',db_column='id_crianca')
    competencia = models.DateField()
    vencimento = models.DateField()
    valor = models.DecimalField(max_digits=10,decimal_places=2,validators=[MinValueValidator(Decimal('0.01'))])
    status = models.CharField(max_length=12,choices=[('pendente','Pendente'),('parcial','Pagamento parcial'),('paga','Paga'),('cancelada','Cancelada')],default='pendente')
    class Meta:
        ordering = ['-competencia','crianca__nome']
        constraints = [UniqueConstraint(fields=['crianca','competencia'],name='mensalidade_unica_competencia'),CheckConstraint(condition=Q(valor__gt=0),name='mensalidade_valor_positivo'),CheckConstraint(condition=Q(competencia__day=1),name='competencia_primeiro_dia'),CheckConstraint(condition=Q(status__in=['pendente','parcial','paga','cancelada']),name='mensalidade_status_valido')]
        indexes = [models.Index(fields=['status','vencimento'],name='mensal_status_venc_idx')]
    @property
    def total_recebido(self): return self.pagamentos.aggregate(total=Sum('valor_pago'))['total'] or Decimal('0.00')
    @property
    def saldo(self): return self.valor-self.total_recebido
    def __str__(self): return f'{self.crianca} — {self.competencia:%m/%Y}'

class Pagamento(models.Model):
    id_pagamento = models.BigAutoField(primary_key=True)
    mensalidade = models.ForeignKey(Mensalidade,on_delete=models.PROTECT,related_name='pagamentos',db_column='id_mensalidade')
    valor_pago = models.DecimalField(max_digits=10,decimal_places=2,validators=[MinValueValidator(Decimal('0.01'))])
    data_pagamento = models.DateField()
    forma_pagamento = models.CharField(max_length=20,choices=[('dinheiro','Dinheiro'),('pix','PIX'),('transferencia','Transferência'),('outro','Outro')])
    class Meta:
        ordering = ['-data_pagamento','-pk']
        constraints = [CheckConstraint(condition=Q(valor_pago__gt=0),name='pagamento_valor_positivo'),CheckConstraint(condition=Q(forma_pagamento__in=['dinheiro','pix','transferencia','outro']),name='pagamento_forma_valida')]

class Atividade(models.Model):
    id_atividade = models.BigAutoField(primary_key=True)
    titulo = models.CharField(max_length=120)
    dia_semana = models.SmallIntegerField(choices=list(enumerate(['Segunda','Terça','Quarta','Quinta','Sexta','Sábado','Domingo'],1)),validators=[MinValueValidator(1),MaxValueValidator(7)])
    horario_inicio = models.TimeField()
    horario_fim = models.TimeField()
    descricao = models.TextField(blank=True,max_length=500)
    ativo = models.BooleanField(default=True)
    class Meta:
        ordering = ['dia_semana','horario_inicio']
        constraints = [CheckConstraint(condition=Q(dia_semana__range=(1,7)),name='atividade_dia_valido'),CheckConstraint(condition=Q(horario_fim__gt=models.F('horario_inicio')),name='atividade_horarios_validos')]
