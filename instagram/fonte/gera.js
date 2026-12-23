// Gera os carrosséis do Instagram (1080x1350). Uso: node gera.js [pasta de saída]
// Cada carrossel é uma faixa contínua de 6 telas, recortada tela a tela.
const fs=require('fs'),path=require('path');const {chromium}=require('playwright');
const OUT=process.argv[2]||path.join(__dirname,'..');
const W=1080,H=1350,N=6;
const font=fs.readFileSync(path.join(__dirname,'sg.woff2')).toString('base64');
const C={gelo:'#eef3f9',claro:'#c9d8ec',azul:'#3e68c6',texto:'#1e2f48',medio:'#8fa9d6',cinza:'#5a6a80',branco:'#fff'};
// azulejo: quarto de círculo girado
const az=(x,y,s,bg,ink,r=0,extra='')=>`<g transform="translate(${x},${y}) ${extra}"><rect width="${s}" height="${s}" fill="${bg}"/><path d="M0,0H${s}A${s},${s} 0 0 1 0,${s}Z" fill="${ink}" transform="rotate(${r*90} ${s/2} ${s/2})"/></g>`;
const tx=(x,y,s,t,o={})=>`<text x="${x}" y="${y}" font-size="${s}" font-weight="${o.w||600}" fill="${o.f||C.texto}" text-anchor="${o.a||'start'}">${t}</text>`;
const logo=(x,y,box,ink,cor)=>`<g transform="translate(${x},${y})"><svg width="60" height="60" viewBox="0 0 30 30"><rect width="30" height="30" rx="3" fill="${box}"/><path d="M9 23V8h7.2a4.6 4.6 0 0 1 0 9.2H9" fill="none" stroke="${ink}" stroke-width="2.4"/></svg>${tx(80,43,38,'Praxe',{w:700,f:cor})}</g>`;
const bloco=(i,top,h)=>`<div class="b" style="left:${i*W+84}px;top:${top}px">${h}</div>`;

// ---------- 1. a fila ----------
function fila(){
  let s='';const P=180,S=150,Y=1060,tons=[['#fff',C.claro],[C.claro,'#fff'],['#fff',C.medio],[C.medio,'#fff']];
  const t=(k,x,y,sz=S,e='')=>az(x,y,sz,...tons[(k*7+3)%4],(k*5+1)%4,e);
  const fora=new Set([4,9,21]);
  for(let k=-1;k<33;k++){const x=k*P-P/2+15; if(x>2*W-60&&x<3*W-60)continue; if(!fora.has(k))s+=t(k,x,Y);}
  // capa: um azulejo fura a fila
  s+=t(1,4*P-60,Y-190,S,`rotate(14 75 75)`);
  // tela 2: nota emitida, fora da fila, com a vaga aberta
  s+=`<rect x="${9*P-75}" y="${Y-215}" width="${S}" height="${S}" fill="none" stroke="#fff" stroke-width="5" stroke-dasharray="14 12"/>`+tx(9*P+100,Y-125,38,'nota emitida',{f:'#fff'});
  // tela 3: quatro filas
  ['Bens','Locações','Serviços','Obras'].forEach((n,r)=>{const y=760+r*118;s+=tx(2*W+84,y+62,42,n,{f:'#fff',w:700});for(let c=0;c<6;c++)s+=t(c+r*3,2*W+330+c*114,y,96);});
  // tela 4: outro tenta passar
  s+=t(1,21*P+60,Y-190,S,`rotate(-12 75 75)`);
  // tela 6: o guichê
  const gx=5*W+640;s+=`<rect x="${gx}" y="${Y-240}" width="440" height="${H}" fill="${C.claro}"/><path d="M${gx+90},${Y+150}V${Y-10}a130,130 0 0 1 260,0V${Y+150}Z" fill="${C.azul}"/>`;
  s+=`<rect x="0" y="${Y+150}" width="${N*W}" height="${H}" fill="#fff"/>`;
  const h=[
   bloco(0,96,`<h1>O governo tem uma fila para pagar fornecedor.</h1><h1 class="p2">Furar essa fila é crime.</h1>`),
   bloco(1,96,`<h2>Emitir a nota não coloca você na fila.</h2><p>No governo federal, a empresa entra na liquidação: quando o órgão confere o serviço e confirma que deve.</p>`),
   bloco(2,96,`<h2>E não é uma fila só.</h2><p>Cada unidade separa os pagamentos pela fonte do dinheiro e pelo tipo de contrato.</p>`),
   bloco(3,96,`<h2>Passar na frente, só em cinco casos da lei.</h2><p>Com justificativa antes e aviso aos órgãos de controle depois. Pagar fora da ordem dá de 4 a 8 anos de prisão, mais multa.</p>`),
   bloco(4,96,`<h2>Você pode conferir a fila.</h2><p>Todo mês o órgão é obrigado a publicar no site a ordem dos pagamentos e a justificativa de quem passou na frente.</p>`),
   bloco(5,96,`<h2>Salve para a próxima nota fiscal.</h2><p>O texto completo está em<br><b>praxeconsultoria.com.br/blog</b></p><p class="lei">Lei 14.133/2021, art. 141. Código Penal, art. 337-H. IN SEGES/ME 77/2022, arts. 4º, 5º, 9º e 10.</p>`)];
  s+=logo(84,Y+194,C.azul,'#fff',C.texto)+logo(5*W+84,Y+194,C.azul,'#fff',C.texto);
  return {nome:'1-fila',bg:C.azul,cor:'#fff',svg:s,h};
}

// ---------- 2. os 100 quadrados ----------
function parcela(){
  let s='';const G=(x0,y0,c,g,fn)=>{let o='';for(let i=0;i<100;i++)o+=fn(i,x0+(i%10)*(c+g),y0+Math.floor(i/10)*(c+g),c);return o;};
  const q=(x,y,c,f)=>`<rect x="${x}" y="${y}" width="${c}" height="${c}" fill="${f}"/>`;
  const tr=new Set([97,98,99]);
  // capa: tudo parado, três em discussão
  for(let i=0;i<100;i++)s+=`<rect x="${84+(i%10)*92.2}" y="${650+Math.floor(i/10)*63}" width="82" height="53" fill="${tr.has(i)?'#fff':C.medio}"/>`;
  // tela 2: três azulejos gigantes
  s+=[0,1,2].map(k=>az(W+k*360,990,360,k%2?C.gelo:'#fff',C.azul,[2,0,1][k])).join('');
  // tela 3: separados
  s+=G(2*W+84,440,58,8,(i,x,y,c)=>tr.has(i)?'':q(x,y,c,C.azul));
  s+=[0,1,2].map(k=>q(2*W+84+k*66,1180,58,'#fff')).join('');
  s+=tx(2*W+772,540,50,'R$ 97 mil',{w:800})+tx(2*W+772,592,34,'seguem para')+tx(2*W+772,634,34,'pagamento');
  s+=tx(2*W+310,1207,44,'R$ 3 mil',{w:800})+tx(2*W+310,1244,34,'ficam em apuração');
  // tela 6
  s+=[0,1,2,3,4,5].map(k=>az(5*W+k*180,1170,180,k%2?'#fff':C.gelo,[C.azul,C.medio][k%2],(k*3+1)%4)).join('');
  const h=[
   bloco(0,84,`<h1>O órgão questionou R$&nbsp;3&nbsp;mil da nota.</h1><h1 class="az">E travou os R$&nbsp;100&nbsp;mil.</h1>`),
   bloco(1,96,`<h1 class="g">Não pode.</h1><p>Se a dúvida é sobre uma parte do que foi entregue, o resto tem de ser pago no prazo normal do contrato.</p><p>É o que manda o artigo 143 da Lei de Licitações.</p>`),
   bloco(2,96,`<h2>Na nota de R$ 100 mil, a conta fica assim:</h2>`),
   bloco(3,96,`<h2>Vale para dúvida sobre o que foi entregue.</h2><p>Tamanho, qualidade ou quantidade.</p><div class="fio"></div><h3>Não impede o órgão de:</h3><ul><li>reter imposto na fonte</li><li>depositar em conta vinculada</li><li>cobrar prova de salários em dia, na terceirização com equipe exclusiva</li></ul>`),
   bloco(4,96,`<h2>O que escrever para o órgão</h2><div class="carta">Solicitamos que seja indicado o valor não questionado da nota fiscal nº ____ e que esse valor seja liberado no prazo do contrato, conforme o art. 143 da Lei 14.133/2021.</div>`),
   bloco(5,96,`<h2>Salve. Uma hora essa nota aparece.</h2><p>O texto completo está em<br><b>praxeconsultoria.com.br/blog</b></p><p class="lei">Lei 14.133/2021, arts. 121, § 3º, 140 e 143.<br>Valores do exemplo são ilustrativos.</p>`)];
  s+=logo(5*W+84,1040,C.azul,'#fff',C.texto);
  return {nome:'2-parcela',bg:C.claro,cor:C.texto,svg:s,h};
}

// ---------- 3. a certidão ----------
function certidao(){
  let s='';
  const doc=(x,y,k,rot)=>`<g transform="translate(${x},${y}) rotate(${rot}) scale(${k})"><rect x="14" y="16" width="640" height="820" fill="${C.claro}"/><rect width="640" height="820" fill="#fff"/><rect width="640" height="22" fill="${C.azul}"/>${tx(56,112,46,'Certidão de',{w:700})}${tx(56,164,46,'regularidade fiscal',{w:700})}${[230,268,306,344].map((v,i)=>`<rect x="56" y="${v}" width="${[528,500,528,310][i]}" height="12" fill="${C.claro}"/>`).join('')}${tx(56,450,34,'Válida até',{f:C.cinza})}${tx(56,528,78,'12/12/2026',{w:800,f:C.azul})}<rect x="50" y="499" width="440" height="9" fill="${C.texto}"/>${az(56,600,60,C.gelo,C.azul,2)}${az(116,600,60,C.claro,C.medio,3)}${az(56,660,60,C.claro,C.medio,1)}${az(116,660,60,C.gelo,C.azul,0)}</g>`;
  s+=doc(330,600,1.04,-6);
  // o documento continua saindo na tela 2
  s+=[0,1,2,3].map(k=>az(W+270*k,1080,270,k%2?C.claro:'#fff',C.azul,[3,1,0,2][k])).join('');
  s+=[0,1,2,3,4,5].map(k=>az(5*W+k*180,1170,180,k%2?C.claro:'#fff',[C.azul,C.medio][k%2],(k*3+2)%4)).join('');
  // tela 4: serviço e pagamento, dois meios círculos que se completam
  s+=`<path d="M${3*W+530},760a270,270 0 0 0 0,540Z" fill="${C.azul}"/><path d="M${3*W+550},760a270,270 0 0 1 0,540Z" fill="${C.medio}"/>`+tx(3*W+508,1042,36,'serviço feito',{f:'#fff',a:'end',w:700})+tx(3*W+572,1042,36,'pagamento',{w:700});
  const h=[
   bloco(0,84,`<h1>Sua certidão venceu. O órgão pode segurar o pagamento?</h1>`),
   bloco(1,96,`<h1 class="g">Só por isso, não.</h1><p>A regra federal diz que perder a regularidade, por si, não autoriza reter o pagamento.</p>`),
   bloco(2,96,`<h2>O que o órgão deve fazer</h2><div class="p"><b>Conferir</b> a situação da empresa antes de pagar.</div><div class="p"><b>Notificar</b> a empresa para que se regularize.</div><div class="p"><b>Rescindir</b>, se a pendência continuar sem justificativa aceita. Antes disso, a empresa tem direito de defesa.</div>`),
   bloco(3,96,`<h2>O pagamento é pelo serviço que já foi feito.</h2><p>Segurar o dinheiro seria uma punição que a lei não prevê. TCU e STJ já decidiram nessa linha.</p>`),
   bloco(4,96,`<h2>Quando pode descontar</h2><div class="p"><b>Salário ou FGTS em atraso</b> na terceirização com equipe exclusiva. O desconto vai só até o valor que falta.</div><div class="p"><b>Multa ou prejuízo</b> causado ao órgão, até o valor correspondente.</div><p class="lei">Estados e municípios podem ter regra própria.</p>`),
   bloco(5,96,`<h2>Mande para quem cuida das certidões aí na empresa.</h2><p>O texto completo está em<br><b>praxeconsultoria.com.br/blog</b></p><p class="lei">IN SEGES/ME 77/2022, arts. 5º e 8º. TCU, Acórdão 964/2012-Plenário. STJ, REsp 633.432.</p>`)];
  s+=logo(5*W+84,1040,C.azul,'#fff',C.texto);
  return {nome:'3-certidao',bg:C.gelo,cor:C.texto,svg:s,h};
}
const pagina=c=>`<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:SG;src:url(data:font/woff2;base64,${font});font-weight:400 900}
*{box-sizing:border-box;margin:0;padding:0}body{width:${W*N}px;height:${H}px;background:${c.bg};color:${c.cor};font-family:SG;position:relative;overflow:hidden}
svg{font-family:SG}body>svg{position:absolute;inset:0}.b{position:absolute;width:912px}
h1{font-size:104px;line-height:1;font-weight:800;letter-spacing:-.03em;text-wrap:balance}h1.p2{margin-top:34px;color:${C.claro}}h1.az{color:${C.azul};margin-top:16px}h1.g{font-size:168px;line-height:.95}
h2{font-size:88px;line-height:1.03;font-weight:800;letter-spacing:-.025em;text-wrap:balance}h3{font-size:50px;font-weight:700;letter-spacing:-.01em}
p{font-size:46px;line-height:1.32;font-weight:500;margin-top:38px;text-wrap:pretty}.p{text-wrap:pretty}p b{font-weight:700}.lei{font-size:32px;opacity:.8}
ul{list-style:none;margin-top:14px}li{font-size:50px;line-height:1.28;font-weight:500;padding:20px 0;border-bottom:3px solid ${C.medio}}li:last-child{border:0}
.fio{height:6px;background:${C.azul};margin:52px 0 44px}.carta{background:#fff;margin-top:56px;padding:60px 56px;font-size:60px;line-height:1.36;font-weight:500}
.p{border-top:6px solid ${C.azul};margin-top:56px;padding-top:32px;font-size:54px;line-height:1.3;font-weight:500}.p b{font-weight:800}</style>
<svg width="${W*N}" height="${H}">${c.svg}</svg>${c.h.join('')}`;
(async()=>{const b=await chromium.launch();await Promise.all([fila(),parcela(),certidao()].map(async c=>{
  const p=await b.newPage({viewport:{width:W*N,height:H}});await p.setContent(pagina(c));await p.evaluate(()=>document.fonts.ready);
  const d=path.join(OUT,c.nome);fs.mkdirSync(d,{recursive:true});
  for(let i=0;i<N;i++)await p.screenshot({path:path.join(d,`${i+1}.jpg`),type:'jpeg',quality:93,clip:{x:i*W,y:0,width:W,height:H}});
  await p.screenshot({path:path.join('/tmp/ig',c.nome+'.jpg'),type:'jpeg',quality:85});}));await b.close();})();
