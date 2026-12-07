from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
import re
from .models import Crianca, Responsavel, Mensalidade, Pagamento, Atividade

class BaseForm(forms.ModelForm):
    def clean(self):
        data=super().clean()
        for name,value in list(data.items()):
            if isinstance(value,str) and ('<' in value or '>' in value):
                self.add_error(name,'Informe texto simples, sem marcação HTML.')
        return data

class CriancaForm(BaseForm):
    class Meta:
        model=Crianca; fields=['nome','data_nascimento','status']; widgets={'data_nascimento':forms.DateInput(format='%Y-%m-%d',attrs={'type':'date'})}
    def clean_data_nascimento(self):
        d=self.cleaned_data['data_nascimento']
        if d>timezone.localdate(): raise ValidationError('A data de nascimento não pode estar no futuro.')
        return d

class ResponsavelForm(BaseForm):
    class Meta:
        model=Responsavel; fields=['nome','telefone','email','ativo']
    def clean_telefone(self):
        t=self.cleaned_data['telefone']
        if not re.fullmatch(r'[+\d()\s-]+',t) or not 8<=len(re.sub(r'\D','',t))<=15: raise ValidationError('Informe um telefone válido, com 8 a 15 dígitos.')
        return t

class VinculoForm(forms.Form):
    responsavel=forms.ModelChoiceField(queryset=Responsavel.objects.none(),label='Responsável')
    principal=forms.BooleanField(required=False,label='Responsável principal')
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.fields['responsavel'].queryset=Responsavel.objects.filter(ativo=True)

class MensalidadeForm(BaseForm):
    competencia=forms.DateField(label='Competência (primeiro dia do mês)',widget=forms.DateInput(attrs={'type':'date'}),help_text='Ex.: 01/12/2026')
    class Meta:
        model=Mensalidade; fields=['crianca','competencia','vencimento','valor']; widgets={'vencimento':forms.DateInput(attrs={'type':'date'})}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.fields['crianca'].queryset=Crianca.objects.filter(status='ativo',vinculos__principal=True).distinct()
    def clean_competencia(self):
        d=self.cleaned_data['competencia']
        if d.day!=1: raise ValidationError('Escolha o primeiro dia do mês.')
        return d

class PagamentoForm(BaseForm):
    crianca=forms.ModelChoiceField(queryset=Crianca.objects.none(),label='Criança')
    class Meta:
        model=Pagamento; fields=['mensalidade','valor_pago','data_pagamento','forma_pagamento']; labels={'valor_pago':'Valor recebido (R$)'}; widgets={'data_pagamento':forms.DateInput(attrs={'type':'date'})}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['mensalidade'].queryset=Mensalidade.objects.filter(status__in=['pendente','parcial']).select_related('crianca')
        self.fields['crianca'].queryset=Crianca.objects.filter(mensalidades__status__in=['pendente','parcial']).distinct()
        self.fields['data_pagamento'].initial=timezone.localdate()
    def clean(self):
        data=super().clean(); c=data.get('crianca'); m=data.get('mensalidade')
        if c and m and m.crianca_id!=c.pk: self.add_error('mensalidade','Selecione uma mensalidade da criança informada.')
        return data
    def clean_data_pagamento(self):
        d=self.cleaned_data['data_pagamento']
        if d>timezone.localdate(): raise ValidationError('Informe uma data de pagamento válida, não futura.')
        return d

class AtividadeForm(BaseForm):
    class Meta:
        model=Atividade; fields=['titulo','dia_semana','horario_inicio','horario_fim','descricao','ativo']; widgets={'horario_inicio':forms.TimeInput(format='%H:%M',attrs={'type':'time'}),'horario_fim':forms.TimeInput(format='%H:%M',attrs={'type':'time'}),'descricao':forms.Textarea(attrs={'rows':3})}
    def clean(self):
        data=super().clean(); a=data.get('horario_inicio'); b=data.get('horario_fim')
        if a and b and b<=a: self.add_error('horario_fim','O término deve ser posterior ao início.')
        return data
