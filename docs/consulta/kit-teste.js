// Kit (pré-venda) só para os CNPJs de teste da consulta: oferta, pagamento simulado e entrega com documentos fictícios.
// Nada é cobrado, gravado ou enviado. A página da consulta chama KitTeste.oferta() e KitTeste.ligar() quando a resposta vem com teste:true.
// Preço provisório: 15% do valor, mínimo de R$ 39 (regra do mock-up de 05/12/2026; o do kit de reajuste ainda não foi decidido).
(() => {
  const CSS = `.kit{border:1.5px solid var(--haze);border-radius:8px;padding:18px 18px 16px;background:linear-gradient(180deg,#f6f9fd,#fff 60%);margin-bottom:4px}
.kh{display:flex;justify-content:space-between;align-items:center;gap:12px}
.kh .tag{background:var(--mist);padding:6px 10px;border-radius:30px;font-size:12px}
.pr{display:flex;align-items:baseline;gap:4px;font:600 28px/1 var(--head);color:var(--ink);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.pr small{font:500 13px/1 var(--sans);color:var(--ink2)}
.pr b{font-weight:600}
.kit h3{font:600 19px/1.25 var(--head);margin:14px 0 12px}
.ki{list-style:none;margin:0 0 4px;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 14px}
.ki li{display:flex;gap:10px;align-items:flex-start}
.ki svg{width:22px;height:26px;flex:none;margin-top:1px}
.ki span{font-size:12.5px;color:var(--ink2);line-height:1.35}
.ki b{display:block;font:600 14px/1.25 var(--head);color:var(--ink)}
@media(max-width:520px){.ki{grid-template-columns:minmax(0,1fr)}}
.kit .go{margin-top:16px}
.kf{display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px 14px;align-items:center;margin-top:12px;font-size:13px;color:var(--ink2)}
.lnk{background:none;border:0;padding:0;cursor:pointer;font:600 13.5px/1.2 var(--sans);color:var(--blue)}
.lnk:hover{text-decoration:underline}

/* pagamento */
.back{align-self:flex-start;margin:-6px 0 14px;color:var(--ink2);font-weight:500}
.sum{display:flex;justify-content:space-between;gap:14px;align-items:center;background:var(--ice);border-radius:6px;padding:14px 16px;margin:10px 0 18px}
.sum b{display:block;font:600 15.5px/1.2 var(--head)}
.sum span{font-size:12.5px;color:var(--ink2)}
.sum strong{font:600 22px/1 var(--head);white-space:nowrap;font-variant-numeric:tabular-nums}
.sum strong span{font-size:inherit;color:inherit}
.seg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));background:var(--ice);border-radius:6px;padding:4px;margin-bottom:18px}
.seg button{border:0;background:transparent;font:600 14px/1 var(--sans);color:var(--ink2);padding:11px;border-radius:4px;cursor:pointer}
.seg button.on{background:#fff;color:var(--ink);box-shadow:0 1px 4px rgba(30,47,72,.12)}
.pane{display:none}.pane.on{display:block}
.pix{display:grid;grid-template-columns:148px minmax(0,1fr);gap:18px;align-items:center}
@media(max-width:520px){.pix{grid-template-columns:minmax(0,1fr);justify-items:start}}
.qr{width:148px;height:148px;border:1px solid var(--rule);border-radius:6px;padding:9px;background:#fff}
.qr svg{width:100%;height:100%}
.cp{display:flex;gap:8px}
.cp .inp{font-size:12.5px;color:var(--ink2);text-overflow:ellipsis}
.cp button{flex:none;border:1.5px solid var(--haze);background:#fff;border-radius:5px;font:600 13.5px/1 var(--sans);color:var(--blue);padding:0 14px;cursor:pointer}
.wt{display:flex;align-items:center;gap:10px;font-size:13.5px;color:var(--ink2);margin-top:14px}
.wt .dot{width:14px;height:14px;border-radius:50%;border:2px solid var(--blue);border-top-color:transparent;animation:spin .8s linear infinite}
#s5 .l-card{display:none}
#s5.card .l-card{display:inline}#s5.card .l-pix{display:none}
#s5:not(.card) #paid{background:#fff;color:var(--blue);border:1.5px dashed var(--steel)}

/* entrega */
.okh{display:flex;gap:14px;align-items:center;margin-bottom:10px}
.okh svg{width:40px;height:40px;flex:none}
.okh h2{margin:3px 0 0}
.files{display:flex;flex-direction:column;border:1px solid var(--rule);border-radius:6px;overflow:hidden;margin-bottom:16px}
.files button{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:13px;align-items:center;text-align:left;background:#fff;border:0;border-top:1px solid var(--rule);padding:12px 14px;cursor:pointer;font-family:var(--sans);color:var(--ink)}
.files button:first-child{border-top:0}
.files button:hover{background:var(--ice)}
.files i{font:600 10px/1 var(--sans);font-style:normal;letter-spacing:.04em;color:#fff;background:#b8543f;border-radius:3px;padding:6px 0;width:38px;text-align:center}
.files i.x{background:#3d8463}.files i.w{background:var(--blue)}
.files span{font-size:12.5px;color:var(--ink2)}
.files b{display:block;font:600 14.5px/1.25 var(--head);color:var(--ink)}
.files em{font:600 13px/1 var(--sans);font-style:normal;color:var(--blue)}
.pot.up{margin-top:auto}
.pot.up span{flex:1 1 220px;font-size:14px}

/* visualizador */
.vw{position:fixed;inset:0;z-index:50;background:rgba(30,47,72,.55);display:flex;align-items:stretch;justify-content:center;padding:clamp(0px,3vw,32px)}
.vw[hidden]{display:none}
.vwb{background:var(--mist);border-radius:8px;width:min(920px,100%);display:flex;flex-direction:column;overflow:hidden;box-shadow:0 40px 80px -30px rgba(15,25,45,.6)}
.vwh{display:flex;align-items:center;gap:10px;background:#fff;border-bottom:1px solid var(--rule);padding:8px 8px 8px 14px}
.tabs{display:flex;gap:4px;overflow-x:auto;flex:1}
.tabs button{flex:none;border:0;background:transparent;font:600 13.5px/1 var(--sans);color:var(--ink2);padding:11px 12px;border-radius:5px;cursor:pointer}
.tabs button.on{background:var(--ice);color:var(--ink)}
.vx{flex:none;width:38px;height:38px;border:0;background:transparent;font:400 26px/1 var(--sans);color:var(--ink2);cursor:pointer;border-radius:5px}
.vx:hover{background:var(--ice)}
.vwn{background:#fff7e3;color:#6a5320;font-size:13px;padding:8px 16px;border-bottom:1px solid #eadfbe}
.vwn:empty{display:none}
.vws{overflow:auto;padding:clamp(12px,3vw,28px);flex:1}
.sheet{background:#fff;max-width:760px;margin:0 auto;padding:clamp(22px,5vw,56px);box-shadow:0 2px 14px rgba(30,47,72,.14);font-size:14px;line-height:1.6;color:var(--ink);position:relative;min-height:860px}
.sheet .lh{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2px solid var(--ink);padding-bottom:12px;margin-bottom:26px}
.sheet .lh b{font:700 19px/1 var(--head)}.sheet .lh b span{font-weight:400;color:var(--ink2);font-size:14px;margin-left:8px}
.sheet .lh em{font-style:normal;font-size:12px;color:var(--ink2)}
.sheet h4{font:600 24px/1.2 var(--head);letter-spacing:-.02em;margin:0 0 4px}
.sheet h5{font:600 12px/1.2 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);margin:28px 0 10px}
.sheet p{margin:0 0 12px}
.sheet .sub2{color:var(--ink2);margin-bottom:22px}
.tot{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:1px solid var(--rule);border-radius:6px}
.tot div{padding:14px 16px}.tot div+div{border-left:1px solid var(--rule)}
.tot b{display:block;font:600 22px/1.1 var(--head);font-variant-numeric:tabular-nums}
.tot div:first-child b{color:var(--blue)}
.tot span{font-size:12px;color:var(--ink2)}
.tw{overflow-x:auto}
.sheet table{width:100%;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
.sheet th{text-align:left;font:600 11px/1.2 var(--sans);letter-spacing:.05em;text-transform:uppercase;color:var(--ink2);padding:8px 10px;border-bottom:1.5px solid var(--ink);white-space:nowrap}
.sheet td{padding:9px 10px;border-bottom:1px solid var(--rule);white-space:nowrap}
.sheet td.w{white-space:normal}
.sheet .r{text-align:right}
.sheet tfoot td{font-weight:600;border-bottom:0;border-top:1.5px solid var(--ink)}
.sheet.xl{padding:0;min-height:0}
.sheet.xl table{font-size:12px}
.sheet.xl th{background:#eef6f1;border-bottom:1px solid #b9d5c5;color:#2f6b4f}
.sheet.xl td,.sheet.xl th{border-right:1px solid var(--rule)}
.sheet.xl .rn{background:#f4f6f9;color:var(--ink2);text-align:center;width:34px;font-size:11px}
.letter{font-family:Georgia,"Times New Roman",serif;font-size:14.5px;line-height:1.65}
.letter p{margin:0 0 13px;text-align:justify}
.letter .hd2{font-family:var(--sans);font-size:13.5px;line-height:1.5;margin-bottom:22px}
.letter .sg{margin-top:34px}
.letter b{font-weight:700}
.stp{list-style:none;margin:0;padding:0;counter-reset:s}
.stp li{position:relative;padding:0 0 18px 46px;counter-increment:s}
.stp li::before{content:counter(s);position:absolute;left:0;top:0;width:30px;height:30px;border-radius:50%;background:var(--ice);color:var(--blue);font:600 14px/30px var(--head);text-align:center}
.stp b{display:block;font:600 16px/1.3 var(--head);margin-bottom:2px}
.stp span{color:var(--ink2)}
.cl{columns:2;column-gap:28px;margin:0;padding-left:18px;color:var(--ink2)}
@media(max-width:560px){.cl{columns:1}.tot{grid-template-columns:minmax(0,1fr)}.tot div+div{border-left:0;border-top:1px solid var(--rule)}}
.wm{position:absolute;right:18px;top:14px;font:600 10.5px/1 var(--sans);letter-spacing:.1em;color:var(--steel);text-transform:uppercase}
/* exemplo antes da compra: detalhe coberto */
.peek .fg{filter:blur(5px);user-select:none;pointer-events:none}
.gate{display:none}
.peek .gate{display:flex;position:sticky;bottom:0;margin:18px -8px -8px;background:#fff;border:1px solid var(--rule);border-radius:8px;box-shadow:0 -10px 30px rgba(30,47,72,.12);padding:14px 16px;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:14px}
.gate .go{width:auto;margin:0;padding:13px 18px;font-size:14.5px}
.sheet.xl{max-width:none}
.sheet.xl td,.sheet.xl th{padding:8px 7px;font-size:11.5px}
.sheet.xl th{font-size:10px;letter-spacing:.03em}

.kh .tag{font:600 12px/1 var(--sans);color:var(--ink);letter-spacing:.02em}
.more{font:600 14px/1.2 var(--sans);color:var(--blue);text-decoration:none;white-space:nowrap}
.kteste{background:#fff7e3;color:#6a5320;border:1px solid #eadfbe;border-radius:6px;font-size:12.5px;padding:8px 12px;margin:0 0 14px}
.kit+.kit{margin-top:14px}
`;
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  const br = (v, d = 2) => v.toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });
  const preco = v => Math.max(39, Math.round(v * .15));
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const show = id => { $$('.box .st').forEach(s => s.classList.toggle('on', s.id === id)); $('.box').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); };
  let S = { tipo: 'atraso', V: 0, empresa: 'Empresa Teste LTDA', cnpj: '', email: '' }, paid = false;
  const doc = '<svg viewBox="0 0 22 26" aria-hidden="true"><path d="M2.5 1.5h11l6 6v17h-17z" fill="#fff" stroke="#7d9bc2" stroke-width="1.4"/><path d="M13.5 1.5v6h6" fill="none" stroke="#7d9bc2" stroke-width="1.4"/><path d="M6 13h10M6 17h10M6 21h6" stroke="#3e68c6" stroke-width="1.4"/></svg>';
  const TIPO = {
    atraso: { nome: 'Kit de recuperação', h3: 'Tudo pronto para a sua empresa fazer o pedido.',
      itens: [['Relatório do crédito', 'contrato por contrato'], ['Planilha de cálculo', 'pagamento por pagamento'], ['Requerimento preenchido', 'um para cada órgão'], ['Roteiro de protocolo', 'e lista de documentos']] },
    reajuste: { nome: 'Kit do reajuste', h3: 'Tudo pronto para a sua empresa pedir o reajuste.',
      itens: [['Relatório do reajuste', 'contrato por contrato'], ['Planilha de cálculo', 'mês a mês'], ['Requerimento de reajuste', 'um para cada órgão'], ['Roteiro de protocolo', 'e lista de documentos']] },
  };

  // cartão de oferta que a página da consulta coloca no resultado
  function oferta(tipo, v, n) {
    const t = TIPO[tipo], p = preco(v);
    return `<div class="kit"><div class="kh"><span class="tag">${t.nome}</span><span class="pr"><small>R$</small><b>${p.toLocaleString('pt-BR')}</b></span></div>
      <h3>${t.h3}</h3><ul class="ki">${t.itens.map(i => `<li>${doc}<span><b>${i[0]}</b>${i[1]}</span></li>`).join('')}</ul>
      <button class="go" type="button" data-kit-buy="${tipo}" data-kit-v="${v}" data-kit-n="${n || 2}">Comprar o kit por R$ ${p.toLocaleString('pt-BR')}</button>
      <div class="kf"><button class="lnk" type="button" data-kit-peek="${tipo}" data-kit-v="${v}" data-kit-n="${n || 2}">Ver um exemplo</button><span>Pix ou cartão · entrega imediata</span></div></div>`;
  }

  // dados fictícios, ajustados ao valor do cenário
  const BASE = [
    ['Ministério da Saúde', 'Coordenação-Geral de Material e Patrimônio', '00041/2023', 'NF 1187', '05/03/2025', '27/03/2025', 22, .21],
    ['Ministério da Saúde', 'Coordenação-Geral de Material e Patrimônio', '00041/2023', 'NF 1243', '04/06/2025', '20/06/2025', 16, .13],
    ['Ministério da Saúde', 'Coordenação-Geral de Material e Patrimônio', '00041/2023', 'NF 1302', '03/09/2025', '01/10/2025', 28, .19],
    ['Universidade de Brasília', 'Prefeitura do Campus', '00112/2022', 'NF 1166', '12/02/2025', '11/03/2025', 27, .16],
    ['Universidade de Brasília', 'Prefeitura do Campus', '00112/2022', 'NF 1271', '14/07/2025', '25/07/2025', 11, .07],
    ['Instituto Nacional do Seguro Social', 'Superintendência Regional Norte/Centro-Oeste', '00009/2024', 'NF 1220', '08/05/2025', '10/06/2025', 33, .15],
    ['Instituto Nacional do Seguro Social', 'Superintendência Regional Norte/Centro-Oeste', '00009/2024', 'NF 1339', '07/11/2025', '26/11/2025', 19, .09]];
  const rows = () => {
    const f = (vp, d) => Math.round(vp * .06 / 365 * d * 100) / 100, V = S.V;
    const r = BASE.map(b => { const vp = Math.round(V * b[7] / (.06 / 365 * b[6]) / 10) * 10; return { org: b[0], un: b[1], ctr: b[2], nf: b[3], venc: b[4], pag: b[5], dias: b[6], vp, enc: f(vp, b[6]) }; });
    const x = r[0], dif = V - r.reduce((s, y) => s + y.enc, 0); x.vp = Math.round((x.vp + dif / (.06 / 365 * x.dias)) * 100) / 100; x.enc = f(x.vp, x.dias); return r;
  };
  const total = r => r.reduce((s, x) => s + x.enc, 0);
  const byOrg = r => { const m = new Map(); r.forEach(x => { if (!m.has(x.org)) m.set(x.org, { org: x.org, un: x.un, ctr: x.ctr, n: 0, vp: 0, enc: 0 }); const o = m.get(x.org); o.n++; o.vp += x.vp; o.enc += x.enc; }); return [...m.values()]; };
  // reajuste: contratos sem reajuste desde a data-base; diferença mensal x meses
  const RJ = [
    ['Universidade Federal de Teste', 'Pró-Reitoria de Administração', '00018/2022', 'Limpeza e conservação', '01/03/2022', 'IPCA', .159, 30, .62],
    ['Instituto Federal de Teste', 'Diretoria de Administração', '00007/2023', 'Manutenção predial', '15/05/2023', 'IPCA', .118, 22, .38]];
  const rjRows = () => { const L = RJ.slice(0, Math.max(1, Math.min(RJ.length, S.n || 2))), soma = L.reduce((s, b) => s + b[8], 0); return L.map(b => { const dif = S.V * b[8] / soma, mensal = Math.round(dif / (b[6] * b[7]) * 100) / 100;
    return { org: b[0], un: b[1], ctr: b[2], obj: b[3], base: b[4], ind: b[5], pct: b[6], meses: b[7], mensal, novo: Math.round(mensal * (1 + b[6]) * 100) / 100, dm: Math.round(mensal * b[6] * 100) / 100, dif: Math.round(mensal * b[6] * 100) / 100 * b[7] }; }); };

  const LH = t => `<div class="lh"><b>Praxe<span>Consultoria</span></b><em>${t}</em></div><span class="wm">Teste · dados fictícios</span>`;
  const E = () => esc(S.empresa), C = () => esc(S.cnpj), M = () => esc(S.email || 'contato@empresa.com.br');
  const ROT = (tempo, docs) => `<div class="sheet">${LH('Roteiro de protocolo')}
    <h4>Do kit ao protocolo, em cinco passos</h4><p class="sub2">Tempo estimado: ${tempo} por órgão.</p>
    <ol class="stp fg"><li><b>Conferir</b><span>Compare os números da planilha com os documentos da empresa.</span></li>
    <li><b>Reunir os documentos</b><span>Use a lista abaixo. Tudo em PDF, um arquivo por item.</span></li>
    <li><b>Assinar</b><span>O representante legal assina cada requerimento com a assinatura eletrônica do gov.br.</span></li>
    <li><b>Protocolar</b><span>Envie pelo protocolo eletrônico do órgão indicado em cada requerimento.</span></li>
    <li><b>Acompanhar</b><span>Guarde o número do processo. Sem resposta em 30 dias, envie o pedido de andamento que acompanha o kit.</span></li></ol>
    <h5>Lista de documentos</h5><ul class="cl fg">${docs.map(d => `<li>${d}</li>`).join('')}</ul></div>`;
  const AND = (org, ctr, assunto, T) => `<div class="sheet letter" style="min-height:560px"><span class="wm">Teste · dados fictícios</span>
    <p class="hd2"><b>${org.toUpperCase()}</b><br>Processo nº [número]</p>
    <div class="fg"><p>${E().toUpperCase()}, CNPJ ${C()}, por seu representante legal, requereu em [data] ${assunto} do Contrato nº ${ctr}, no valor de R$ ${br(T)}.</p>
    <p>Passados [nº] dias sem decisão nem pedido de complementação, requer informação sobre o andamento do processo e a unidade em que se encontra, e reitera o pedido, lembrando o dever de decidir do art. 48 da Lei nº 9.784, de 1999.</p></div>
    <p class="sg">Brasília, ___ de __________ de 2026.<br><br>______________________________<br>[Representante legal], CPF [nº]</p></div>`;
  const DOCS = {
    atraso: {
      rel: ['Relatório', () => { const r = rows(), o = byOrg(r), T = total(r); return `<div class="sheet">${LH('Relatório do crédito · dezembro de 2026')}
        <h4>${E()}</h4><p class="sub2">CNPJ ${C()} · contratos com a Administração Pública federal</p>
        <div class="tot"><div><b>R$ ${br(T)}</b><span>valor a requerer</span></div><div><b>${o.length}</b><span>órgãos devedores</span></div><div><b>${r.length}</b><span>registros analisados</span></div></div>
        <h5>Por órgão e contrato</h5><div class="tw"><table><thead><tr><th>Órgão</th><th>Contrato</th><th class="r fg">Pagamentos</th><th class="r fg">Valor pago</th><th class="r fg">A requerer</th></tr></thead>
        <tbody>${o.map(x => `<tr><td class="w"><b>${x.org}</b><br><span style="color:var(--ink2)">${x.un}</span></td><td>nº ${x.ctr}</td><td class="r fg">${x.n}</td><td class="r fg">${br(x.vp)}</td><td class="r fg">${br(x.enc)}</td></tr>`).join('')}</tbody>
        <tfoot><tr><td colspan="2">Total</td><td class="r fg">${r.length}</td><td class="r fg">${br(r.reduce((s, x) => s + x.vp, 0))}</td><td class="r">${br(T)}</td></tr></tfoot></table></div>
        <h5>Limites</h5><p>Documento elaborado com dados públicos. Não constitui parecer jurídico nem garantia de recebimento.</p></div>`; }],
      pla: ['Planilha', () => { const r = rows(), T = total(r); return `<div class="sheet xl"><div class="tw"><table><thead><tr><th class="rn"></th><th>Órgão</th><th>Contrato</th><th class="fg">Nota</th><th class="r fg">Valor pago (R$)</th><th class="fg">Vencimento</th><th class="fg">Pagamento</th><th class="r fg">Dias</th><th class="r fg">A requerer (R$)</th></tr></thead>
        <tbody>${r.map((x, i) => `<tr><td class="rn">${i + 2}</td><td>${x.org}</td><td>${x.ctr}</td><td class="fg">${x.nf}</td><td class="r fg">${br(x.vp)}</td><td class="fg">${x.venc}</td><td class="fg">${x.pag}</td><td class="r fg">${x.dias}</td><td class="r fg">${br(x.enc)}</td></tr>`).join('')}
        <tr><td class="rn">${r.length + 2}</td><td colspan="7"><b>Total</b></td><td class="r"><b>${br(T)}</b></td></tr></tbody></table></div></div>`; }],
      req: ['Requerimento', () => { const r = rows().filter(x => x.org === 'Ministério da Saúde'), T = total(r); return `<div class="sheet letter"><span class="wm">Teste · dados fictícios</span>
        <p class="hd2"><b>MINISTÉRIO DA SAÚDE</b><br>Coordenação-Geral de Material e Patrimônio<br>A/C do(a) Gestor(a) do Contrato nº 00041/2023 e do(a) Ordenador(a) de Despesa</p>
        <p class="fg"><b>Assunto:</b> pagamento de encargos referentes a notas fiscais do Contrato nº 00041/2023.</p>
        <p>${E().toUpperCase()}, CNPJ ${C()}, contratada dessa unidade pelo Contrato nº 00041/2023, por seu representante legal, com endereço eletrônico ${M()} para comunicações, vem requerer o que segue.</p>
        <div class="fg"><p><b>1. Fatos.</b> A requerente emitiu e entregou as notas fiscais relacionadas no Anexo 1, todas atestadas e pagas. Em ${r.length} delas o pagamento ocorreu depois do prazo previsto, por motivo que não lhe é imputável.</p>
        <p><b>2. Fundamento.</b> Aplica-se o item 5 do Anexo XI da Instrução Normativa SEGES/MP nº 5, de 2017, que determina o acréscimo de encargos ao valor devido quando o atraso é provocado exclusivamente pela Administração.</p>
        <p><b>3. Valor.</b> Aplicada a regra a cada nota, o total devido é de R$ ${br(T)}, conforme a memória de cálculo do Anexo 1.</p></div>
        <p><b>4. Pedido.</b> Requer o reconhecimento e o pagamento de R$ ${br(T)}, na conta bancária já cadastrada para o Contrato, e a comunicação dos atos do processo pelo endereço eletrônico indicado.</p>
        <p class="sg">Brasília, ___ de __________ de 2026.<br><br>______________________________<br>[Representante legal], CPF [nº]<br>${E()}</p></div>`; }],
      rot: ['Roteiro', () => ROT('40 minutos', ['Contrato social ou última alteração', 'Documento do representante legal', 'Cartão do CNPJ', 'Contrato e aditivos', 'Notas fiscais relacionadas', 'Comprovantes de entrega das notas', 'Comprovantes de pagamento', 'Planilha de cálculo do kit'])],
      and: ['Pedido de andamento', () => AND('Ministério da Saúde', '00041/2023', 'o pagamento de encargos referentes a notas fiscais', total(rows().filter(x => x.org === 'Ministério da Saúde')))],
    },
    reajuste: {
      rel: ['Relatório', () => { const r = rjRows(), T = r.reduce((s, x) => s + x.dif, 0); return `<div class="sheet">${LH('Relatório do reajuste · dezembro de 2026')}
        <h4>${E()}</h4><p class="sub2">CNPJ ${C()} · contratos de serviço com a Administração Pública federal</p>
        <div class="tot"><div><b>R$ ${br(T)}</b><span>diferença estimada</span></div><div><b>${r.length}</b><span>contratos sem reajuste</span></div><div><b>${new Set(r.map(x => x.org)).size}</b><span>órgãos</span></div></div>
        <h5>Por contrato</h5><div class="tw"><table><thead><tr><th>Órgão e contrato</th><th class="fg">Data-base</th><th class="fg">Índice</th><th class="r fg">Variação</th><th class="r fg">Meses</th><th class="r fg">Diferença</th></tr></thead>
        <tbody>${r.map(x => `<tr><td class="w"><b>${x.org}</b><br><span style="color:var(--ink2)">nº ${x.ctr} · ${x.obj}</span></td><td class="fg">${x.base}</td><td class="fg">${x.ind}</td><td class="r fg">${br(x.pct * 100, 1)}%</td><td class="r fg">${x.meses}</td><td class="r fg">${br(x.dif)}</td></tr>`).join('')}</tbody>
        <tfoot><tr><td colspan="5">Total</td><td class="r">${br(T)}</td></tr></tfoot></table></div>
        <h5>Limites</h5><p>Estimativa com dados públicos. O índice e a data-base devem ser conferidos no edital e no contrato. Não constitui parecer jurídico nem garantia de recebimento.</p></div>`; }],
      pla: ['Planilha', () => { const r = rjRows(), T = r.reduce((s, x) => s + x.dif, 0); return `<div class="sheet xl"><div class="tw"><table><thead><tr><th class="rn"></th><th>Órgão</th><th>Contrato</th><th class="fg">Data-base</th><th class="r fg">Mensal original (R$)</th><th class="r fg">Variação</th><th class="r fg">Diferença/mês (R$)</th><th class="r fg">Meses</th><th class="r fg">Total (R$)</th></tr></thead>
        <tbody>${r.map((x, i) => `<tr><td class="rn">${i + 2}</td><td>${x.org}</td><td>${x.ctr}</td><td class="fg">${x.base}</td><td class="r fg">${br(x.mensal)}</td><td class="r fg">${br(x.pct * 100, 1)}%</td><td class="r fg">${br(x.dm)}</td><td class="r fg">${x.meses}</td><td class="r fg">${br(x.dif)}</td></tr>`).join('')}
        <tr><td class="rn">${r.length + 2}</td><td colspan="7"><b>Total</b></td><td class="r"><b>${br(T)}</b></td></tr></tbody></table></div></div>`; }],
      req: ['Requerimento', () => { const x = rjRows()[0]; return `<div class="sheet letter"><span class="wm">Teste · dados fictícios</span>
        <p class="hd2"><b>${x.org.toUpperCase()}</b><br>${x.un}<br>A/C do(a) Gestor(a) do Contrato nº ${x.ctr}</p>
        <p class="fg"><b>Assunto:</b> reajuste de preços do Contrato nº ${x.ctr} e pagamento das diferenças.</p>
        <p>${E().toUpperCase()}, CNPJ ${C()}, contratada dessa unidade pelo Contrato nº ${x.ctr} (${x.obj.toLowerCase()}), por seu representante legal, com endereço eletrônico ${M()} para comunicações, vem requerer o que segue.</p>
        <div class="fg"><p><b>1. Fatos.</b> O Contrato tem como data-base ${x.base} e prevê o reajuste anual dos preços pelo ${x.ind}. Desde então, nenhum reajuste foi aplicado.</p>
        <p><b>2. Fundamento.</b> A cláusula de reajuste do Contrato, prevista em edital (art. 40, XI, e art. 55, III, da Lei nº 8.666, de 1993; art. 25, § 7º, e art. 92, V, da Lei nº 14.133, de 2021), assegura a atualização dos preços a cada doze meses contados da data-base.</p>
        <p><b>3. Valor.</b> A variação do índice no período é de ${br(x.pct * 100, 1)}%. O valor mensal passa de R$ ${br(x.mensal)} para R$ ${br(x.novo)}, e a diferença acumulada em ${x.meses} meses é de R$ ${br(x.dif)}, conforme a memória de cálculo do Anexo 1.</p></div>
        <p><b>4. Pedido.</b> Requer a aplicação do reajuste, por apostilamento, e o pagamento das diferenças de R$ ${br(x.dif)}.</p>
        <p class="sg">Brasília, ___ de __________ de 2026.<br><br>______________________________<br>[Representante legal], CPF [nº]<br>${E()}</p></div>`; }],
      rot: ['Roteiro', () => ROT('30 minutos', ['Contrato social ou última alteração', 'Documento do representante legal', 'Cartão do CNPJ', 'Edital e contrato (cláusula de reajuste)', 'Termos aditivos e apostilamentos', 'Proposta comercial com a data', 'Notas fiscais do período', 'Planilha de cálculo do kit'])],
      and: ['Pedido de andamento', () => { const x = rjRows()[0]; return AND(x.org, x.ctr, 'o reajuste de preços', x.dif); }],
    },
  };

  let cur = 'rel';
  function abrir(k) {
    cur = k; const vw = $('#kvw'), D = DOCS[S.tipo]; vw.hidden = false; vw.classList.toggle('peek', !paid);
    $('#ktabs').innerHTML = Object.entries(D).map(([id, d]) => `<button class="${id === k ? 'on' : ''}" data-t="${id}">${d[0]}</button>`).join('');
    $$('#ktabs button').forEach(b => b.onclick = () => abrir(b.dataset.t));
    $('#kvwn').textContent = paid ? 'Teste: peças fictícias. O kit real sai do gerador com os dados da empresa e depende da revisão do advogado.' : '';
    const w = $('#kvws'); w.innerHTML = D[k][1]() + `<div class="gate"><span>Este é um exemplo. O conteúdo completo é liberado após a compra.</span><button class="go" id="kg2">Comprar o kit por R$ ${preco(S.V).toLocaleString('pt-BR')}</button></div>`;
    w.scrollTop = 0; const g = $('#kg2'); if (g) g.onclick = () => { fechar(); show('s5'); }; document.body.style.overflow = 'hidden';
  }
  function fechar() { $('#kvw').hidden = true; document.body.style.overflow = ''; }

  // passos de pagamento e entrega, colocados na caixa da consulta uma vez
  function montar() {
    if ($('#s5')) return;
    const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
    const lock = '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="3" y="7" width="10" height="7.5" rx="1.5" fill="none" stroke="#5a6a80" stroke-width="1.4"/><path d="M5.3 7V5a2.7 2.7 0 0 1 5.4 0v2" fill="none" stroke="#5a6a80" stroke-width="1.4"/></svg>';
    $('.box').insertAdjacentHTML('beforeend', `<div class="st" id="s5"><div class="steps"><i class="on"></i><i class="on"></i><i class="on"></i></div>
      <button class="lnk back" id="kback" type="button">‹ Voltar ao resultado</button><p class="kteste"><b>Modo de teste.</b> Nada é cobrado. Use "Simular pagamento confirmado".</p><h2>Pagamento</h2>
      <div class="sum"><div><b id="knome"></b><span id="kemp"></span></div><strong>R$ <span data-kp></span></strong></div>
      <div class="seg" role="tablist"><button class="on" data-pay="pix" role="tab" type="button">Pix</button><button data-pay="card" role="tab" type="button">Cartão de crédito</button></div>
      <div class="pane on" id="p-pix"><div class="pix"><div class="qr" id="kqr" aria-label="QR Code ilustrativo"></div><div class="px">
        <label class="f" for="kcc">Pix copia e cola</label><div class="cp"><input class="inp sm" id="kcc" readonly value="00020126580014br.gov.bcb.pix0136praxe-kit-TESTE5204000053039865802BR"><button id="kcopy" type="button">Copiar</button></div>
        <div class="wt"><span class="dot"></span>Aguardando o pagamento</div></div></div></div>
      <div class="pane" id="p-card"><div class="fld"><label class="f" for="kcn">Número do cartão</label><input class="inp sm" id="kcn" inputmode="numeric" placeholder="0000 0000 0000 0000"></div>
        <div class="row2"><div class="fld"><label class="f" for="kcv">Validade</label><input class="inp sm" id="kcv" placeholder="MM/AA"></div><div class="fld"><label class="f" for="kcs">CVV</label><input class="inp sm" id="kcs" inputmode="numeric" placeholder="000"></div></div>
        <div class="fld"><label class="f" for="kch">Nome no cartão</label><input class="inp sm" id="kch"></div></div>
      <button class="go" id="paid" type="button"><span class="l-pix">Simular pagamento confirmado</span><span class="l-card">Simular pagamento de R$ <span data-kp></span></span></button>
      <div class="foot">${lock}Teste: nenhum dado de cartão é enviado.</div></div>
      <div class="st" id="s6"><div class="steps"><i class="on"></i><i class="on"></i><i class="on"></i></div>
      <div class="okh"><svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="#3e68c6"/><path d="M11.5 20.6l5.6 5.5 11.4-11.8" fill="none" stroke="#fff" stroke-width="3"/></svg><div><span class="co">Pagamento confirmado (teste)</span><h2>O kit está liberado</h2></div></div>
      <p class="lead" id="klead"></p><div class="files" id="kfiles"></div>
      <div class="pot up"><span>Prefere que a Praxe conduza o pedido? O valor pago vira crédito.</span><button class="lnk" id="kvolta" type="button">Voltar ao resultado ›</button></div></div>`);
    document.body.insertAdjacentHTML('beforeend', `<div class="vw" id="kvw" hidden><div class="vwb" role="dialog" aria-modal="true" aria-label="Documentos do kit"><div class="vwh"><div class="tabs" id="ktabs"></div><button class="vx" id="kvx" aria-label="Fechar" type="button">×</button></div><div class="vwn" id="kvwn"></div><div class="vws" id="kvws"></div></div></div>`);
    { const n = 25; let s = 7, r = () => (s = (s * 16807) % 2147483647) / 2147483647, o = '';
      const eye = (x, y) => `<rect x="${x}" y="${y}" width="7" height="7"/><rect x="${x + 1}" y="${y + 1}" width="5" height="5" fill="#fff"/><rect x="${x + 2}" y="${y + 2}" width="3" height="3"/>`;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const e = (x < 8 && y < 8) || (x > n - 9 && y < 8) || (x < 8 && y > n - 9); if (!e && r() > .52) o += `<rect x="${x}" y="${y}" width="1" height="1"/>`; }
      $('#kqr').innerHTML = `<svg viewBox="0 0 ${n} ${n}" fill="#1e2f48" shape-rendering="crispEdges">${o}${eye(0, 0)}${eye(n - 7, 0)}${eye(0, n - 7)}</svg>`; }
    $('#kback').onclick = () => show('s4'); $('#kvolta').onclick = () => show('s4');
    $$('#s5 .seg button').forEach(b => b.onclick = () => { $$('#s5 .seg button').forEach(x => x.classList.toggle('on', x === b)); const k = b.dataset.pay; $('#p-pix').classList.toggle('on', k === 'pix'); $('#p-card').classList.toggle('on', k === 'card'); $('#s5').classList.toggle('card', k === 'card'); });
    $('#kcopy').onclick = e => { e.target.textContent = 'Copiado'; setTimeout(() => e.target.textContent = 'Copiar', 1500); };
    $('#paid').onclick = () => { paid = true; entrega(); show('s6'); };
    $('#kvx').onclick = fechar; $('#kvw').addEventListener('click', e => { if (e.target.id === 'kvw') fechar(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#kvw').hidden) fechar(); });
  }
  function entrega() {
    const D = DOCS[S.tipo], at = S.tipo === 'atraso';
    const info = at ? { rel: '4 páginas', pla: rows().length + ' pagamentos', req: '3 órgãos', rot: 'com lista de documentos', and: 'para usar após 30 dias' }
      : { rel: rjRows().length + (rjRows().length > 1 ? ' contratos' : ' contrato'), pla: 'mês a mês', req: rjRows().length + (rjRows().length > 1 ? ' órgãos' : ' órgão'), rot: 'com lista de documentos', and: 'para usar após 30 dias' };
    const tp = { rel: ['PDF', ''], pla: ['XLSX', 'x'], req: ['DOCX', 'w'], rot: ['PDF', ''], and: ['DOCX', 'w'] };
    $('#klead').textContent = `Em produção, o link também segue para ${S.email || 'o e-mail informado'} e fica disponível por 12 meses.`;
    $('#kfiles').innerHTML = Object.entries(D).map(([k, d]) => `<button type="button" data-doc="${k}"><i class="${tp[k][1]}">${tp[k][0]}</i><span><b>${k === 'req' && !at ? 'Requerimentos de reajuste' : k === 'req' ? 'Requerimentos' : d[0] === 'Relatório' ? (at ? 'Relatório do crédito' : 'Relatório do reajuste') : d[0] === 'Planilha' ? 'Planilha de cálculo' : d[0] === 'Roteiro' ? 'Roteiro de protocolo' : d[0]}</b>${info[k]}</span><em>Abrir</em></button>`).join('');
    $$('#kfiles button').forEach(b => b.onclick = () => abrir(b.dataset.doc));
  }
  function escolher(tipo, v, n) {
    S.tipo = tipo; S.V = +v; S.n = +n || 2; paid = false;
    $('#knome').textContent = TIPO[tipo].nome; $('#kemp').textContent = S.empresa + (S.cnpj ? ' · ' + S.cnpj : '');
    $$('[data-kp]').forEach(e => e.textContent = preco(S.V).toLocaleString('pt-BR'));
  }
  // liga os botões do resultado (chamado depois de a página montar o resultado)
  function ligar(o) {
    S = { ...S, ...o }; montar();
    $$('[data-kit-buy]').forEach(b => b.onclick = () => { escolher(b.dataset.kitBuy, b.dataset.kitV, b.dataset.kitN); show('s5'); });
    $$('[data-kit-peek]').forEach(b => b.onclick = () => { escolher(b.dataset.kitPeek, b.dataset.kitV, b.dataset.kitN); abrir('rel'); });
  }
  window.KitTeste = { oferta, ligar, preco };
})();
