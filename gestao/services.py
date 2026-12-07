from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Crianca, CriancaResponsavel, Mensalidade, Pagamento

@transaction.atomic
def vincular(crianca_id,responsavel,principal=False):
    c=Crianca.objects.select_for_update().get(pk=crianca_id)
    if not responsavel.ativo: raise ValidationError('Selecione um responsável ativo.')
    if c.vinculos.filter(responsavel=responsavel).exists(): raise ValidationError('Este responsável já está vinculado.')
    principal=principal or not c.vinculos.filter(principal=True).exists()
    if principal: c.vinculos.filter(principal=True).update(principal=False)
    return CriancaResponsavel.objects.create(crianca=c,responsavel=responsavel,principal=principal)

@transaction.atomic
def registrar_pagamento(mensalidade_id,valor_pago,data_pagamento,forma_pagamento):
    m=Mensalidade.objects.select_for_update().get(pk=mensalidade_id)
    if m.status not in ('pendente','parcial'): raise ValidationError('Esta mensalidade não aceita novos pagamentos.')
    if not isinstance(valor_pago,Decimal) or not valor_pago.is_finite() or valor_pago<=0: raise ValidationError('Informe um valor positivo.')
    if valor_pago>m.saldo: raise ValidationError('O valor informado ultrapassa o saldo pendente. Informe um valor menor ou igual ao saldo.')
    p=Pagamento(mensalidade=m,valor_pago=valor_pago,data_pagamento=data_pagamento,forma_pagamento=forma_pagamento)
    p.full_clean(); p.save()
    m.status='paga' if m.saldo==0 else 'parcial'; m.save(update_fields=['status'])
    return p
