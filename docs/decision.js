'use strict';
const $=id=>document.getElementById(id);
const data=JSON.parse($('decision-data')?.textContent||'{}');
const fmt=(x,d=2)=>x.toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
const pct=x=>x==null?'—':fmt(x)+'%';
const bp=x=>x==null?'—':pct(x/100);
const date=t=>new Date(t*1000).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})+' BRT';
const text=(id,value)=>{$(id).textContent=value};
const el=(tag,value)=>{const n=document.createElement(tag);n.textContent=value;return n};
function cards(id,items){
  $(id).replaceChildren(...items.map(([k,v])=>{const a=el('article','');a.append(el('small',k),el('strong',v));return a}));
}
function table(id,heads,rows){
  const t=el('table',''),head=t.createTHead().insertRow(),body=t.createTBody();
  heads.forEach(v=>head.append(el('th',v)));
  rows.forEach(cols=>{const row=body.insertRow();cols.forEach(v=>row.insertCell().textContent=v)});
  $(id).replaceChildren(t);
}
let market,linked=false;
const verdicts={
 DADOS_INSUFICIENTES:['Dados insuficientes','Aguarde mais dados nos períodos indicados abaixo.'],
 AUDITORIA_PENDENTE:['Auditoria pendente','A cobertura já permite testar. Falta uma auditoria recente.'],
 AUDITORIA_INCONCLUSIVA:['Auditoria inconclusiva','A última análise ainda não permitiu comparar as três etapas.'],
 INVESTIGAR_EVIDENCIA:['Há um resultado para investigar','Repita o teste em outro período antes de atribuir valor ao padrão. Uma diferença estatística pode desaparecer.'],
 SEM_VANTAGEM_DEMONSTRADA:['Sem vantagem demonstrada','Nenhum padrão se repetiu nos três períodos com a evidência exigida. Os dados não sustentam uma entrada.']
};
const models={'INCONCLUSIVO - cobertura/amostra':'Dados insuficientes para comparar modelos.','SEM GANHO CONTEXTUAL REPLICADO':'Os modelos de contexto não mostraram melhora consistente.','GANHO DESCRITIVO - investigar':'Houve melhora descritiva no modelo. Falta confirmação em dados novos.','GANHO INSTAVEL/AMOSTRA DE BLOCOS INSUFICIENTE':'A melhora foi instável ou havia poucos blocos.'};
const periodOk=p=>p.ticks>=1000&&p.coverage_bp>=9500;
function checkAge(){
 if(!market)return;
 const age=Date.now()/1000-data.window_end;
 const stale=age>5400||age<0;
 const oldAudit=data.audit_end&&Date.now()/1000-data.audit_end>93600;
 const key=oldAudit&&market.state!=='DADOS_INSUFICIENTES'?'AUDITORIA_PENDENTE':market.state;
 const [verdict,why]=verdicts[key];
 text('age',stale?'A janela está desatualizada ou o relógio do aparelho diverge. Veja as execuções em Fontes.':'');
 text('verdict',stale?'Atualização necessária':verdict);
 const missing=market.periods.filter(p=>!periodOk(p)).map(p=>p.label.toLowerCase());
 text('why',stale?'A conclusão anterior fica suspensa até a próxima atualização.':(missing.length?'Falta cobertura em '+missing.join(', ')+'. A amostra ainda não sustenta uma conclusão.':why));
}
function ranking(){
 const rows=market?.audit?.ranked||[];
 const filter=$('filter').value;
 const visible=rows.filter(r=>filter==='all'||r.state.startsWith(filter));
 if(!visible.length){text('rank',rows.length?'Nenhuma hipótese neste filtro.':'Aguardando a primeira auditoria.');return}
 table('rank',['Hipótese','Maior p ajustado','Conclusão'],visible.map(r=>[r.test.replace('Digito','Dígito').replace('Independencia','Independência').replace('lag ','· intervalo '),r.p==null?'—':r.p<0.0001?'< 0,0001':fmt(r.p,4),r.state.startsWith('ANOMALIA')?'Investigar':r.state.startsWith('SEM')?'Sem replicação':'Inconclusiva']));
}
function historyView(){
 const rows=market.history.filter(r=>r.kind===$('kind').value).sort((a,b)=>a.day-b.day);
 const sum=k=>rows.reduce((a,r)=>a+r[k],0);
 const n=sum('n'),hits=sum('hits'),c=sum('cost');
 cards('historyMetrics',[['Comparações',n],['Acertos / erros',n?hits+' / '+(n-hits):'—'],['Frequência observada',n>=30?pct(100*hits/n):'—'],['Saldo fictício',n?fmt(sum('net')/1e6)+' un.':'—']]);
 text('histRes',n>0&&n<30?'Amostra pequena. Mostramos as contagens até reunir 30 comparações. Esse limite de exibição não garante confiabilidade.':n?'Resultado didático de '+pct(100*sum('net')/c)+' sobre o custo simulado. A amostra não comprova rentabilidade.':'Ainda não há propostas com dados posteriores suficientes para esta regra.');
 if(!n){$('historyRows').replaceChildren();return}
 table('historyRows',['Dia (BRT)','Amostras','Acertos','Saldo fictício'],rows.map(r=>[new Date(r.day*86400000).toLocaleDateString('pt-BR',{timeZone:'UTC'}),r.n,r.hits,fmt(r.net/1e6)+' un.']));
}
function scenario(){
 const p=$('hyp-prob').valueAsNumber,g=$('hyp-return').valueAsNumber,n=$('tries').valueAsNumber;
 if(!(p>=0&&p<=100&&g>=0&&g<=1000&&Number.isInteger(n)&&n>=1&&n<=100000)){
   $('results').replaceChildren();text('simRes','Use acertos de 0 a 100%, ganho de 0 a 1.000% e de 1 a 100.000 tentativas inteiras.');return
 }
 const be=100/(1+g/100),ev=p*(1+g/100)-100;
 text('assumption',linked?'Ganho médio aproximado das propostas de '+market.symbol+' nas últimas 24h. A taxa de acertos é hipotética.':'Exemplo com valores fictícios. O mercado selecionado não altera estas premissas.');
 cards('results',[['Acertos para empatar',pct(be)],['Resultado teórico',pct(ev)],['Saldo esperado',fmt(n*ev/100)+' un.']]);
 text('simRes',(Math.abs(ev)<1e-8?'Equilíbrio teórico.':ev<0?'Perda esperada nessas condições.':'Ganho apenas sob a hipótese escolhida.')+' A taxa digitada não é uma previsão.');
}
function selectMarket(){
 stopLive();linked=false;$('hyp-return').value='80';
 market=data.markets?.find(m=>m.symbol===$('market-select').value);
 if(!market){scenario();return}
 $('research').hidden=false;
 text('last','Publicado em '+date(data.generated)+' · Atualização periódica');
 text('marketTitle',$('market-select').selectedOptions[0].text+' · '+market.symbol);
 checkAge();
 const a=market.audit,q=market.quotes;
 const ticks=market.periods.reduce((n,p)=>n+p.ticks,0);
 cards('summary',[['Cobertura em 24h',pct(ticks/864)],['Propostas em 24h',q.quotes],['Acertos para empatar',bp(q.break_even_bp)],['Resultado se acertar 50%',bp(q.neutral_bp)]]);
 text('interpret',q.quotes?'Com o pagamento médio, acertar '+bp(q.break_even_bp)+' seria suficiente apenas para empatar em teoria. A taxa de acerto futura é desconhecida. '+q.matched+(q.matched===1?' proposta foi pareada em ':' propostas foram pareadas em ')+q.targets+(q.targets===1?' instante distinto.':' instantes distintos.'):'Sem preços recentes para calcular o equilíbrio.');
 text('end','Janela encerrada em '+date(data.window_end));
 $('periods').replaceChildren();
 for(const p of market.periods){
   const l=el('div','');l.className='barlabel';l.append(el('b',p.label),el('span',fmt(p.ticks,0)+' / '+fmt(p.expected,0)+' · '+bp(p.coverage_bp)));
   const track=el('div','');track.className='track';const fill=el('div','');fill.className='fill';fill.style.width=(p.coverage_bp/100)+'%';track.append(fill);$('periods').append(l,track);
 }
 $('audit').replaceChildren();
 if(a){
  const link=el('a','Janela de '+date(data.audit_end));link.href='https://github.com/alefvia/Synthetic-Intelligence-Lab/actions/runs/'+data.audit_run;
  const scores=el('div','');scores.className='grid';scores.id='scores';
  $('audit').append(link,scores,el('p',models[a.model]));
  cards('scores',[['Testes calculados',a.computed+'/120'],['Inconclusivas',a.inconclusive+'/40'],['Sem replicação',a.no_evidence+'/40'],['Replicadas',a.anomalies+'/40']]);
  const p=a.periods[2];
  if(a.periods.every(periodOk))$('audit').append(el('p','No teste final, '+pct(100*a.even[2]/p.ticks)+' dos últimos dígitos foram pares em '+fmt(p.ticks,0)+' ticks. Essa frequência não prevê o próximo dígito.'));
 }else text('audit','Aguardando auditoria.');
 $('use').disabled=!q.quotes;
 ranking();historyView();scenario();
}
$('filter').onchange=ranking;$('kind').onchange=historyView;
$('use').onclick=()=>{if(!market?.quotes.quotes)return;linked=true;$('hyp-return').value=(100+market.quotes.neutral_bp/50).toFixed(2);scenario()};
$('reset').onclick=()=>{linked=false;$('hyp-prob').value=50;$('hyp-return').value=80;$('tries').value=100;scenario()};
for(const id of ['hyp-prob','hyp-return','tries'])$(id).oninput=()=>{if(id==='hyp-return')linked=false;scenario()};
let socket=null,watchdog=null;
function stopLive(message){
 clearTimeout(watchdog);
 const ws=socket;socket=null;if(ws)ws.close();
 text('connect','Acompanhar preço');text('price','');$('liveChart').hidden=true;
 text('liveState',message||'Consulta opcional à API pública da Deriv pelo navegador. O gráfico mostra até 60 atualizações e não altera a auditoria.');
}
function startLive(){
 if(socket){stopLive('Monitoramento encerrado.');return}
 const sym=$('market-select').value,points=[];
 const fail=()=>stopLive('Sem dados ao vivo. A última auditoria publicada continua disponível.');
 try{
 const ws=new WebSocket('wss://api.derivws.com/trading/v1/options/ws/public');socket=ws;
 const resetTimer=()=>{clearTimeout(watchdog);watchdog=setTimeout(()=>{if(socket===ws)fail()},15000)};
 resetTimer();text('connect','Parar');text('liveState','Conectando a '+sym+'…');
 ws.onopen=()=>{if(socket===ws)ws.send(JSON.stringify({ticks:sym,subscribe:1,req_id:1}))};
 ws.onerror=ws.onclose=()=>{if(socket===ws)fail()};
 ws.onmessage=e=>{
  if(socket!==ws)return;
  try{
    const msg=JSON.parse(e.data),t=msg.tick;
    if(msg.error||msg.msg_type!=='tick'||!t||(t.symbol&&t.symbol!==sym)||!Number.isFinite(t.quote)||!Number.isInteger(t.epoch)||!Number.isInteger(t.pip_size)||t.pip_size<0||t.pip_size>12||Math.abs(t.epoch-Date.now()/1000)>30)throw Error();
    if(points.length&&t.epoch<=points.at(-1).epoch)return;
    points.push(t);if(points.length>60)points.shift();resetTimer();
    text('price',fmt(t.quote,t.pip_size));text('liveState',sym+' · '+new Date(t.epoch*1000).toLocaleTimeString('pt-BR',{timeZone:'America/Sao_Paulo'})+' BRT · '+points.length+' atualizações');
    const canvas=$('liveChart'),ctx=canvas.getContext('2d');canvas.hidden=false;
    const vals=points.map(x=>x.quote),min=Math.min(...vals),span=Math.max(...vals)-min;
    ctx.clearRect(0,0,900,160);ctx.beginPath();ctx.strokeStyle='#7ee4cd';ctx.lineWidth=3;
    vals.forEach((value,i)=>ctx.lineTo(5+890*i/Math.max(1,vals.length-1),span?150-140*(value-min)/span:80));ctx.stroke();
  }catch{fail()}
 };
 }catch{fail()}
}
$('connect').onclick=startLive;window.addEventListener('pagehide',()=>stopLive());
$('market-select').onchange=selectMarket;$('reload').onclick=()=>location.reload();
selectMarket();setInterval(checkAge,60000);
