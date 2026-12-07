from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Sum, Value, DecimalField, BooleanField, Case, When
from django.utils import timezone
from django.db.models.functions import Coalesce
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.views.decorators.cache import never_cache
from .models import Crianca, Responsavel, Mensalidade, Atividade
from .forms import CriancaForm, ResponsavelForm, VinculoForm, MensalidadeForm, PagamentoForm, AtividadeForm
from .services import vincular, registrar_pagamento

def administrativo(fn):
    @never_cache
    @login_required
    @wraps(fn)
    def wrapped(request,*args,**kwargs):
        if not request.user.is_staff: raise PermissionDenied
        return fn(request,*args,**kwargs)
    return wrapped

def salvar(request,form,titulo,destino,**contexto):
    if request.method=='POST' and form.is_valid():
        try:
            with transaction.atomic(): form.save()
        except IntegrityError:
            form.add_error(None,'O registro já existe ou viola uma regra de cadastro.')
        else:
            messages.success(request,'Registro salvo com sucesso.'); return redirect(destino)
    return render(request,'gestao/form.html',{'form':form,'titulo':titulo,'destino':destino,**contexto})

@administrativo
def painel(request):
    return render(request,'gestao/painel.html',{'criancas':Crianca.objects.filter(status='ativo').count(),'pendentes':Mensalidade.objects.filter(status__in=['pendente','parcial']).count()})

@administrativo
def criancas(request):
    return render(request,'gestao/criancas.html',{'registros':Paginator(Crianca.objects.prefetch_related('vinculos__responsavel'),20).get_page(request.GET.get('page'))})

@administrativo
def crianca_form(request,pk=None):
    obj=get_object_or_404(Crianca,pk=pk) if pk else None
    return salvar(request,CriancaForm(request.POST if request.method=='POST' else None,instance=obj),'Editar criança' if obj else 'Cadastrar criança','criancas')

@administrativo
def responsaveis(request):
    return render(request,'gestao/responsaveis.html',{'registros':Paginator(Responsavel.objects.all(),20).get_page(request.GET.get('page'))})

@administrativo
def responsavel_form(request,pk=None):
    obj=get_object_or_404(Responsavel,pk=pk) if pk else None
    return salvar(request,ResponsavelForm(request.POST if request.method=='POST' else None,instance=obj),'Editar responsável' if obj else 'Cadastrar responsável','responsaveis')

@administrativo
def associar(request,pk):
    c=get_object_or_404(Crianca,pk=pk); form=VinculoForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        try: vincular(c.pk,**form.cleaned_data)
        except (ValidationError,IntegrityError) as e: form.add_error(None,str(e) if isinstance(e,ValidationError) else 'Vínculo duplicado.')
        else: messages.success(request,'Responsável vinculado.'); return redirect('criancas')
    return render(request,'gestao/form.html',{'form':form,'titulo':f'Vincular responsável — {c.nome}','destino':'criancas'})

@administrativo
def financeiro(request):
    hoje = timezone.localdate()
    qs = Mensalidade.objects.select_related('crianca').annotate(
        recebido=Coalesce(Sum('pagamentos__valor_pago'), Value(0, output_field=DecimalField(max_digits=10, decimal_places=2))),
        em_atraso=Case(
            When(vencimento__lt=hoje, status__in=['pendente', 'parcial'], then=Value(True)),
            default=Value(False),
            output_field=BooleanField(),
        ),
    )
    filtro = request.GET.get('crianca', '')
    if filtro.isascii() and filtro.isdigit() and len(filtro) < 19:
        qs = qs.filter(crianca_id=int(filtro))
    atrasadas = request.GET.get('atrasadas') == '1'
    if atrasadas:
        qs = qs.filter(em_atraso=True)
    return render(request, 'gestao/financeiro.html', {
        'registros': Paginator(qs, 20).get_page(request.GET.get('page')),
        'criancas': Crianca.objects.all(),
        'filtro': filtro,
        'atrasadas': atrasadas,
    })

@administrativo
def mensalidade_form(request):
    return salvar(request,MensalidadeForm(request.POST if request.method=='POST' else None),'Cadastrar mensalidade','financeiro')

@administrativo
def pagamento_form(request):
    inicial=request.GET.get('mensalidade','')
    # Calcula os totais de todas as mensalidades em uma única consulta.
    disponiveis = (
        Mensalidade.objects.filter(status__in=['pendente', 'parcial'])
        .select_related('crianca')
        .annotate(total_pago=Coalesce(
            Sum('pagamentos__valor_pago'),
            Value(0, output_field=DecimalField(max_digits=10, decimal_places=2)),
        ))
    )
    if not disponiveis.exists():
        messages.info(request,'Não há mensalidades com saldo pendente. Cadastre uma mensalidade primeiro.'); return redirect('financeiro')
    m=disponiveis.filter(pk=int(inicial)).first() if inicial.isdigit() and len(inicial)<19 else None
    if not m: m=disponiveis.first()
    form=PagamentoForm(request.POST if request.method=='POST' else None,initial={'mensalidade':m.pk,'crianca':m.crianca_id})
    if request.method=='POST' and form.is_valid():
        dados=form.cleaned_data.copy(); m=dados.pop('mensalidade'); dados.pop('crianca')
        try: registrar_pagamento(m.pk,**dados)
        except ValidationError as e: form.add_error('valor_pago',e)
        else: messages.success(request,'Pagamento registrado com sucesso!'); return redirect('resultado',pk=m.pk)
    # data attributes are emitted by autoescaped Django templates; JS only reads text/values.
    opcoes = [
        {
            'id': x.pk,
            'crianca': x.crianca.nome,
            'crianca_id': x.crianca_id,
            'saldo': format(x.valor - x.total_pago, '.2f'),
        }
        for x in disponiveis
    ]
    return render(request,'gestao/pagamento.html',{'form':form,'mensalidade':m,'opcoes':opcoes})

@administrativo
def resultado(request,pk):
    m=get_object_or_404(Mensalidade.objects.select_related('crianca').prefetch_related('pagamentos'),pk=pk)
    recebido=sum((p.valor_pago for p in m.pagamentos.all()),start=0); saldo=m.valor-recebido
    return render(request,'gestao/resultado.html',{'m':m,'recebido':recebido,'saldo':saldo,'percentual':int(recebido*100/m.valor)})

@administrativo
def atividades(request):
    return render(request,'gestao/atividades.html',{'registros':Paginator(Atividade.objects.filter(ativo=True),20).get_page(request.GET.get('page'))})

@administrativo
def atividade_form(request,pk=None):
    obj=get_object_or_404(Atividade,pk=pk) if pk else None
    return salvar(request,AtividadeForm(request.POST if request.method=='POST' else None,instance=obj),'Editar atividade' if obj else 'Cadastrar atividade','atividades')
