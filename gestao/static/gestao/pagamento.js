'use strict';
const escolha=document.getElementById('id_mensalidade');
const crianca=document.getElementById('id_crianca');
const itens=Array.from(document.querySelectorAll('#saldos span'));
function atualizar(filtrar=false){
  if(filtrar){let primeira=''; for(const opt of escolha.options){const item=itens.find(x=>x.dataset.id===opt.value);opt.hidden=!!item&&item.dataset.crianca!==crianca.value;opt.disabled=opt.hidden;if(item&&!opt.disabled&&!primeira)primeira=opt.value;} if(!itens.some(x=>x.dataset.id===escolha.value&&x.dataset.crianca===crianca.value))escolha.value=primeira;}
  const item=itens.find(x=>x.dataset.id===escolha.value);
  document.getElementById('saldo').textContent=item?Number(item.dataset.saldo.replace(',','.')).toLocaleString('pt-BR',{style:'currency',currency:'BRL'}):'Selecione uma mensalidade';
  document.getElementById('crianca').textContent=item?item.dataset.nome:'';
}
if(escolha&&crianca){crianca.addEventListener('change',()=>atualizar(true));escolha.addEventListener('change',()=>atualizar());atualizar(true);}
