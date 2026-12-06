// Praxe · consulta gratuita por CNPJ
// POST {acao:"resultado", ...}  grava o lead e devolve a estimativa (a base nunca vai ao navegador)
// POST {acao:"sequencia", token} envia os e-mails vencidos da sequência (chamado pelo pg_cron)
// POST {acao:"carga", token, linhas}            robô do Garimpeiro sobe a base federal (praxe_base)
// POST {acao:"carga_uf", token, uf, lote, linhas} sobe a base de um estado (praxe_base_uf), em lotes de até 1000
// POST {acao:"carga_uf_fim", token, uf, lote}   fecha a carga do estado: apaga o que não veio neste lote e libera leads da fila
// GET  ?sair=<token>             descadastra
// CNPJs de teste (raiz 99.999.001, ver TESTE): resposta fictícia, sem gravar lead, sem e-mail e sem aviso
// Lista de espera (praxe_leads.espera): quem consultou sem crédito fica guardado; a cada carga (federal ou estado) a função
// confere de novo e, se o valor passar de R$ 2 mil, o lead volta a "novo" e recebe o e-mail "encontramos valores".
// A estimativa é a soma do federal (praxe_base) com cada estado (praxe_base_uf); o lead guarda as partes (valor_federal, valores_uf).
// Reajuste (praxe_reajuste, por raiz do CNPJ): base separada; a partir de CORTE_REAJUSTE vai para a consultoria, abaixo para o kit.
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const FN_URL = Deno.env.get("SUPABASE_URL") + "/functions/v1/praxe-consulta";
const FROM = Deno.env.get("EMAIL_FROM") ?? "Miguel · Praxe Consultoria <contato@praxeconsultoria.com.br>";
const REPLY = Deno.env.get("EMAIL_REPLY_TO") ?? "contato@praxeconsultoria.com.br";
const SITE = "https://praxeconsultoria.com.br";
const AGENDA = Deno.env.get("AGENDA_URL") ?? "mailto:contato@praxeconsultoria.com.br?subject=Agendar%20conversa";

const ORIGENS = [/^https:\/\/(www\.)?praxeconsultoria\.com\.br$/, /^https:\/\/vitorggs\.github\.io$/i, /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/];
const cors = (o: string | null) => ({
  "Access-Control-Allow-Origin": o && ORIGENS.some((r) => r.test(o)) ? o : SITE,
  "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
  "Access-Control-Allow-Headers": "content-type, authorization, apikey, x-client-info",
  "Vary": "Origin",
});
const json = (o: string | null, body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors(o), "Content-Type": "application/json" } });

const dig = (s: unknown) => String(s ?? "").replace(/\D/g, "");
const cnpjOk = (d: string) => {
  if (d.length !== 14 || /^(\d)\1+$/.test(d)) return false;
  const calc = (n: number) => { let s = 0, p = n - 7; for (let i = 0; i < n; i++) { s += +d[i] * p--; if (p < 2) p = 9; } const r = s % 11; return r < 2 ? 0 : 11 - r; };
  return calc(12) === +d[12] && calc(13) === +d[13];
};
const fmtCnpj = (d: string) => d.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, "$1.$2.$3/$4-$5");
const titulo = (s: string) => s.toLowerCase().replace(/(^|\s|-)(\S)/g, (_m, a, b) => a + b.toUpperCase())
  .replace(/\b(Ltda|S\/a|Eireli|Epp)\b\.?/gi, (m) => m.toUpperCase()).replace(/\b(De|Da|Do|Das|Dos|E)\b/g, (m) => m.toLowerCase())
  .replace(/\b\w*\d\w*\b/g, (m) => m.toUpperCase());
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));
const mil = (v: number) => v >= 1000 ? Math.round(v / 1000).toLocaleString("pt-BR") + " mil" : Math.round(v).toLocaleString("pt-BR");
const sha = async (s: string) => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))).map((b) => b.toString(16).padStart(2, "0")).join("");
const MIN = 2000; // abaixo disso não mostramos valor
const CORTE_REAJUSTE = 20000; // reajuste estimado a partir disso vai para a consultoria; abaixo, kit (decisão do vitor, 05/12/2026)
const CONSENT = "Autorizo a Praxe a usar estes dados para enviar o resultado e conteúdos sobre contratos públicos, conforme a Política de Privacidade. Posso cancelar quando quiser.";

// nome do governo de cada estado, como aparece no resultado
const UFS: Record<string, string> = {
  AC: "Governo do Acre", AL: "Governo de Alagoas", AM: "Governo do Amazonas", AP: "Governo do Amapá", BA: "Governo da Bahia",
  CE: "Governo do Ceará", DF: "Governo do Distrito Federal", ES: "Governo do Espírito Santo", GO: "Governo de Goiás", MA: "Governo do Maranhão",
  MG: "Governo de Minas Gerais", MS: "Governo de Mato Grosso do Sul", MT: "Governo de Mato Grosso", PA: "Governo do Pará", PB: "Governo da Paraíba",
  PE: "Governo de Pernambuco", PI: "Governo do Piauí", PR: "Governo do Paraná", RJ: "Governo do Rio de Janeiro", RN: "Governo do Rio Grande do Norte",
  RO: "Governo de Rondônia", RR: "Governo de Roraima", RS: "Governo do Rio Grande do Sul", SC: "Governo de Santa Catarina", SE: "Governo de Sergipe",
  SP: "Governo de São Paulo", TO: "Governo do Tocantins",
};

type Uf = { uf: string; nome: string | null; valor: number; orgaos: number; contratos: number; contratos_lista: any };
// estimativa de um CNPJ somando federal e estados
// chave praxe_config.consulta_estados = "sim" liga os estados no resultado público (o painel interno vê sempre)
async function estimativa(cnpj: string) {
  const t = TESTE[cnpj];
  if (t) return calcular(t.fed, t.ufs, true, t.rj ?? null); // CNPJ de teste: dados fictícios, nada lido do banco
  const [{ data: fed }, { data: ufs }, { data: liga }, { data: rj }] = await Promise.all([
    db.from("praxe_base").select("*").eq("cnpj", cnpj).maybeSingle(),
    db.from("praxe_base_uf").select("uf,nome,valor,orgaos,contratos,contratos_lista").eq("cnpj", cnpj).order("valor", { ascending: false }),
    db.from("praxe_config").select("valor").eq("chave", "consulta_estados").maybeSingle(),
    // reajuste de preço não aplicado (base separada, por raiz do CNPJ; ver praxe-garimpeiro scripts/reajuste.py)
    db.from("praxe_reajuste").select("valor,contratos,encerrados,orgaos").eq("raiz", cnpj.slice(0, 8)).maybeSingle(),
  ]);
  return calcular(fed, (ufs ?? []) as Uf[], liga?.valor === "sim", rj as Rj | null);
}
type Rj = { valor: number; contratos: number; encerrados: number; orgaos: number };
function calcular(fed: any, ufs: Uf[], ligaEstados: boolean, rj: Rj | null) {
  const reajuste = rj && rj.valor >= MIN ? { valor: rj.valor, contratos: rj.contratos, encerrados: rj.encerrados, faixa: rj.valor >= CORTE_REAJUSTE ? "consultoria" : "kit" } : null;
  const est = ligaEstados ? ufs : [];
  const somaUf = est.reduce((s, u) => s + u.valor, 0);
  const valores_uf = est.length ? Object.fromEntries(est.map((u) => [u.uf, u.valor])) : null;
  // estado sozinho só conta como "na base" quando já passa do mínimo; abaixo disso o robô ainda procura o federal
  const encontrado = !!fed || somaUf >= MIN;
  const valor = encontrado ? (fed?.valor ?? 0) + somaUf : null;
  return {
    fed, est, encontrado, valor, valores_uf, valor_federal: fed ? fed.valor : null,
    potencial: encontrado ? Math.max(valor!, (fed?.valor12 ?? 0) * 5 + somaUf) : null,
    nome: fed?.nome ?? est[0]?.nome ?? null,
    orgaos: (fed?.orgaos ?? 0) + est.reduce((s, u) => s + u.orgaos, 0),
    contratos: (fed?.contratos ?? 0) + est.reduce((s, u) => s + u.contratos, 0),
    reajuste,
  };
}

// ---------- CNPJs de teste ----------
// Raiz 99.999.001 (não existe na Receita; conferido na BrasilAPI em 05/12/2026). Cada filial é um cenário.
// Com eles a consulta responde com dados fictícios e não grava lead: sem e-mail, sem aviso de lead novo (ntfy),
// fora do painel. A página mostra a faixa "Modo de teste".
const ct = (numero: string, unidade: string, orgao: string) => ({ numero, unidade, orgao, objeto: "" });
const TESTE: Record<string, { fed: any; ufs: Uf[]; rj?: Rj }> = {
  // 1. só federal, acima de R$ 2 mil
  "99999001000159": { fed: { nome: "EMPRESA TESTE 1 SO FEDERAL LTDA", valor: 48300, valor12: 26000, orgaos: 4, contratos: 9,
    contratos_lista: [ct("12/2024", "Superintendência Regional de Teste", "Ministério de Teste"), ct("3/2025", "Coordenação de Logística de Teste", "Ministério de Teste")] }, ufs: [],
    rj: { valor: 34800, contratos: 2, encerrados: 1, orgaos: 2 } }, // + reajuste acima do corte (consultoria)
  // 2. só um estado (Minas Gerais), acima de R$ 2 mil
  "99999001000230": { fed: null, ufs: [{ uf: "MG", nome: "EMPRESA TESTE 2 SO ESTADO LTDA", valor: 27600, orgaos: 2, contratos: 5,
    contratos_lista: [ct("9001/2024", "Secretaria de Estado de Teste", "")] }] },
  // 3. federal + dois estados (Goiás e Minas Gerais)
  "99999001000310": { fed: { nome: "EMPRESA TESTE 3 FEDERAL E ESTADOS LTDA", valor: 61200, valor12: 33000, orgaos: 5, contratos: 12,
    contratos_lista: [ct("21/2024", "Diretoria de Administração de Teste", "Fundação de Teste")] },
    ufs: [{ uf: "GO", nome: null, valor: 18400, orgaos: 2, contratos: 3, contratos_lista: [ct("44/2025", "Secretaria de Estado de Teste", "")] },
      { uf: "MG", nome: null, valor: 9100, orgaos: 1, contratos: 2, contratos_lista: null }] },
  // 4. federal abaixo de R$ 2 mil (tela de valor baixo)
  "99999001000400": { fed: { nome: "EMPRESA TESTE 4 PEQUENA FEDERAL LTDA", valor: 1350, valor12: 700, orgaos: 1, contratos: 2,
    contratos_lista: [ct("7/2025", "Gerência Executiva de Teste", "Instituto de Teste")] }, ufs: [],
    rj: { valor: 8600, contratos: 1, encerrados: 1, orgaos: 1 } }, // + reajuste abaixo do corte (kit)
  // 5. federal + estado que somados ficam abaixo de R$ 2 mil
  "99999001000582": { fed: { nome: "EMPRESA TESTE 5 PEQUENA FEDERAL E ESTADO LTDA", valor: 600, valor12: 300, orgaos: 1, contratos: 1, contratos_lista: null },
    ufs: [{ uf: "ES", nome: null, valor: 900, orgaos: 1, contratos: 1, contratos_lista: null }] },
  // 6. fora da base (análise encaminhada)
  "99999001000663": { fed: null, ufs: [] },
  // 7. só estado abaixo de R$ 2 mil: como no real, conta como fora da base (o robô ainda procuraria o federal)
  "99999001000744": { fed: null, ufs: [{ uf: "RS", nome: "EMPRESA TESTE 7 PEQUENA ESTADUAL LTDA", valor: 800, orgaos: 1, contratos: 1, contratos_lista: null }] },
  // 8. só reajuste, acima do corte (consultoria); sem valor de atraso
  "99999001000825": { fed: null, ufs: [], rj: { valor: 152000, contratos: 3, encerrados: 2, orgaos: 2 } },
  // 9. só reajuste, abaixo do corte (kit)
  "99999001000906": { fed: null, ufs: [], rj: { valor: 6400, contratos: 1, encerrados: 0, orgaos: 1 } },
};

async function razaoSocial(d: string): Promise<string | null> {
  try {
    const r = await fetch("https://brasilapi.com.br/api/cnpj/v1/" + d, { signal: AbortSignal.timeout(3000) });
    if (r.ok) { const j = await r.json(); return j.razao_social ?? null; }
  } catch (_e) { /* sem nome */ }
  return null;
}

// ---------- e-mails ----------
type Lead = { id: string; nome: string; email: string; empresa: string | null; cnpj: string; encontrado: boolean; valor: number | null; potencial: number | null; etapa_email: number; token_sair: string; criado_em: string; achado_depois_em: string | null; valor_federal: number | null; valores_uf: Record<string, number> | null };
const DIAS = [0, 0, 2, 5, 9, 14]; // dia de cada etapa (1..5) contado da consulta

// "nos contratos federais", "nos contratos com o Governo de Minas Gerais", "nos contratos federais e estaduais"
function ondeTexto(l: Pick<Lead, "valor_federal" | "valores_uf">) {
  const ufs = Object.entries(l.valores_uf ?? {}).filter(([, v]) => v > 0).map(([u]) => u);
  const fed = (l.valor_federal ?? 0) > 0;
  if (!ufs.length) return "nos contratos federais";
  if (!fed && ufs.length === 1) return "nos contratos com o " + (UFS[ufs[0]] ?? "governo estadual");
  if (!fed) return "nos contratos estaduais";
  return "nos contratos federais e estaduais";
}

function email(l: Lead, etapa: number) {
  const nome = esc(l.nome.split(" ")[0]);
  const emp = esc(l.empresa ?? "sua empresa");
  const btn = (t: string, h = AGENDA) => `<p style="margin:22px 0"><a href="${h}" style="background:#3e68c6;color:#fff;text-decoration:none;padding:12px 18px;border-radius:3px;font-weight:600;display:inline-block">${t}</a></p>`;
  let assunto = "", corpo = "";
  const temValor = l.encontrado && (l.valor ?? 0) >= MIN;
  if (etapa === 1 && temValor) {
    const depois = !!l.achado_depois_em; // estava na lista de espera e agora apareceu valor
    assunto = depois ? `Encontramos valores para a ${l.empresa ?? "empresa"}` : `Estimativa preliminar da ${l.empresa ?? "empresa"}`;
    corpo = depois
      ? `<p>Olá, ${nome}.</p><p>Quando você consultou a <b>${emp}</b> no site da Praxe, ainda não tínhamos valores identificados. A nossa base cresceu e agora encontramos:</p>`
      : `<p>Olá, ${nome}.</p><p>Segue o resultado da consulta feita no site da Praxe para a <b>${emp}</b>:</p>`;
    corpo += `
<p style="font-size:30px;font-weight:600;color:#3e68c6;margin:8px 0 4px">R$ ${mil(l.valor!)}</p>
<p style="color:#5a6a80;font-size:14px;margin-top:0">em valores a receber identificados ${ondeTexto(l)} da empresa.</p>
<p>É uma estimativa feita com dados públicos. O valor final depende da conferência de cada contrato, e isso não tem custo para a empresa.</p>${btn("Agendar 15 minutos")}<p>Se preferir, basta responder este e-mail.</p>`;
  } else if (etapa === 1 && l.encontrado) {
    assunto = `Resultado da consulta da ${l.empresa ?? "empresa"}`;
    corpo = `<p>Olá, ${nome}.</p><p>Nos registros analisados, a estimativa para a <b>${emp}</b> ficou abaixo de R$ 2 mil.</p><p>A consulta ficou guardada: a nossa base cresce toda semana e, se o valor subir, avisamos neste e-mail. Se quiser uma análise mais ampla dos contratos agora, sem custo, basta responder.</p>`;
  } else if (etapa === 1) {
    assunto = `Recebemos a consulta da ${l.empresa ?? "empresa"}`;
    corpo = `<p>Olá, ${nome}.</p><p>Recebemos a consulta da <b>${emp}</b> (CNPJ ${fmtCnpj(l.cnpj)}). Por enquanto não encontramos valores a receber nos registros federais e estaduais que já analisamos.</p><p>A consulta ficou guardada. A nossa base cresce toda semana e, assim que aparecer algum valor para esta empresa, avisamos neste e-mail. Se quiser adiantar uma análise dos contratos, basta responder.</p>`;
  } else if (etapa === 2) {
    assunto = "Por que esse valor não aparece no extrato";
    corpo = `<p>${nome}, uma dúvida comum depois da consulta: se o valor é devido, por que nunca entrou na conta da ${emp}?</p><p>Porque, na execução de contratos públicos, uma parte do que é devido só é paga quando a empresa pede formalmente, no processo do contrato, com a fundamentação e os documentos certos. Sem o pedido, o valor fica para trás.</p><p>É esse pedido que a Praxe prepara e acompanha, por via administrativa, sem ação judicial.</p>${btn("Conversar 15 minutos")}`;
  } else if (etapa === 3) {
    assunto = `O que encontramos em empresas como a ${l.empresa ?? "sua"}`;
    corpo = `<p>${nome}, nas últimas semanas a Praxe analisou dezenas de prestadoras de serviços continuados à União.</p><p>Uma empresa de facilities do Rio de Janeiro tinha <b>R$ 159 mil</b> identificados em 23 meses. Outra, do mesmo setor, <b>R$ 141 mil</b>. Em comum: contratos longos, vários órgãos e nenhum pedido feito até então.</p><p>Os nomes ficam em sigilo, como o seu ficaria.</p>${btn("Ver o quadro completo")}`;
  } else if (etapa === 4) {
    assunto = "Uma parte desse valor tem data para acabar";
    corpo = `<p>${nome}, um ponto que pesa na decisão: valores devidos pela União e pelos estados prescrevem em cinco anos (Decreto 20.910/1932).</p><p>Na prática, todo mês uma parcela antiga deixa de poder ser cobrada. Por isso a conversa de 15 minutos vale mais cedo do que tarde.</p>${btn("Agendar esta semana")}`;
  } else {
    assunto = "Encerro por aqui";
    corpo = `<p>${nome}, este é o último e-mail sobre a consulta da ${emp}.</p><p>Se não for o momento, sem problema. A estimativa continua válida e você pode retomar quando quiser respondendo esta mensagem.</p><p>Se outra pessoa cuida dos contratos aí, posso falar diretamente com ela?</p>`;
  }
  const sair = `${FN_URL}?sair=${l.token_sair}`;
  const html = `<div style="font:16px/1.55 -apple-system,Segoe UI,Inter,Arial,sans-serif;color:#1e2f48;max-width:560px">${corpo}
<p style="color:#5a6a80;font-size:14px;border-top:1px solid #d8e2ee;padding-top:14px;margin-top:26px">Miguel<br>Praxe Consultoria · Brasília, DF<br><a href="${SITE}" style="color:#3e68c6">praxeconsultoria.com.br</a></p>
<p style="color:#8a97a8;font-size:12px">Você recebeu este e-mail porque consultou um CNPJ em praxeconsultoria.com.br. <a href="${sair}" style="color:#8a97a8">Sair da lista</a>.</p></div>`;
  return { assunto, html, sair };
}

// aviso interno para a equipe (lead fora da base, análise manual); só sai com RESEND_API_KEY
async function avisarEquipe(assunto: string, linhas: string[]) {
  const key = Deno.env.get("RESEND_API_KEY"); if (!key) return;
  await fetch("https://api.resend.com/emails", { method: "POST", headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: FROM, to: [Deno.env.get("EMAIL_EQUIPE") ?? REPLY], subject: assunto, html: linhas.map((x) => `<p>${esc(x)}</p>`).join("") }) }).catch(() => {});
}

async function enviar(l: Lead, etapa: number): Promise<boolean> {
  const key = Deno.env.get("RESEND_API_KEY");
  const { assunto, html, sair } = email(l, etapa);
  let ok = false, detalhe = "sem RESEND_API_KEY: não enviado";
  if (key) {
    const r = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: JSON.stringify({ from: FROM, to: [l.email], reply_to: REPLY, subject: assunto, html,
        headers: { "List-Unsubscribe": `<${sair}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" } }),
    });
    ok = r.ok; detalhe = (await r.text()).slice(0, 300);
  }
  await db.from("praxe_envios").insert({ lead_id: l.id, etapa, ok, detalhe });
  if (ok) {
    // só leads com valor seguem a sequência completa
    const seque = l.encontrado && (l.valor ?? 0) >= MIN && etapa < 5;
    const prox = seque ? new Date(new Date(l.criado_em).getTime() + DIAS[etapa + 1] * 864e5).toISOString() : null;
    await db.from("praxe_leads").update({ etapa_email: etapa, proximo_email_em: prox }).eq("id", l.id);
  }
  return ok;
}

// leads que consultaram um CNPJ fora da base e agora têm resultado: recebem o e-mail com o valor no próximo ciclo
// e quem está na lista de espera (fora da base ou abaixo de R$ 2 mil) e passou a ter valor recebe o aviso
async function liberar(cnpjs: string[] | null, obs: string) {
  if (cnpjs && !cnpjs.length) return 0;
  let q = db.from("praxe_leads").select("id,cnpj,status,encontrado,valor,espera").is("descadastrado_em", null)
    .or("status.in.(analise_pendente,analise_manual),espera.is.true").not("status", "in", "(cliente,descartado)");
  if (cnpjs) q = q.in("cnpj", cnpjs);
  const { data: pend } = await q.limit(2000);
  const cache = new Map<string, Awaited<ReturnType<typeof estimativa>>>();
  let n = 0;
  for (const l of pend ?? []) {
    if (!cache.has(l.cnpj)) cache.set(l.cnpj, await estimativa(l.cnpj));
    const e = cache.get(l.cnpj)!;
    if (!e.encontrado) continue;
    const agora = new Date().toISOString();
    const pendente = ["analise_pendente", "analise_manual"].includes(l.status);
    const subiu = (e.valor ?? 0) >= MIN && (!l.encontrado || (l.valor ?? 0) < MIN);
    if (!pendente && !subiu) continue; // segue na espera
    await db.from("praxe_leads").update({ encontrado: true, valor: e.valor, potencial: e.potencial, valor_federal: e.valor_federal, valores_uf: e.valores_uf,
      status: "novo", etapa_email: 0, proximo_email_em: agora, analisado_em: agora, analise_obs: obs,
      espera: (e.valor ?? 0) < MIN, ...(l.espera && subiu ? { achado_depois_em: agora } : {}) }).eq("id", l.id);
    n++;
  }
  return n;
}

// o que a página recebe (igual na consulta real e na de teste)
function resposta(e: Awaited<ReturnType<typeof estimativa>>, empresa: string | null, enviado: boolean) {
  const { encontrado, valor } = e;
  const resp: Record<string, unknown> = { empresa, encontrado, enviado, espera: !encontrado };
  // reajuste: só valor arredondado, contagem de contratos e o caminho (consultoria ou kit); nada de método
  if (e.reajuste) resp.reajuste = { valor: e.reajuste.valor, contratos: e.reajuste.contratos, encerrados: e.reajuste.encerrados, faixa: e.reajuste.faixa };
  if (encontrado) {
    resp.orgaos = e.orgaos; resp.contratos = e.contratos;
    if (valor! >= MIN) {
      resp.valor = valor;
      // de onde vem o valor: federal e cada estado (sem período, método ou atraso)
      const partes: { esfera: string; nome: string; valor: number }[] = [];
      if ((e.fed?.valor ?? 0) > 0) partes.push({ esfera: "federal", nome: "Contratos federais", valor: e.fed.valor });
      for (const u of e.est) if (u.valor > 0) partes.push({ esfera: u.uf, nome: UFS[u.uf] ?? u.uf, valor: u.valor });
      resp.partes = partes.sort((a, z) => z.valor - a.valor);
    } else { resp.baixo = true; resp.espera = true; }
    // até 2 contratos abertos; o resto só a contagem (a página borra linhas de enfeite, sem dado real)
    const fedL = (Array.isArray(e.fed?.contratos_lista) ? e.fed.contratos_lista : []).map((c: any) => ({ numero: c.numero, unidade: titulo(c.unidade || c.orgao || ""), orgao: titulo(c.orgao || "") }));
    const ufL = e.est.flatMap((u) => (Array.isArray(u.contratos_lista) ? u.contratos_lista : []).map((c: any) => ({ numero: c.numero, unidade: titulo(c.unidade || ""), orgao: UFS[u.uf] ?? "" })));
    const abertos = [...fedL, ...ufL].filter((c) => c.unidade).slice(0, 2);
    if (abertos.length) { resp.lista = abertos; resp.lista_ocultos = Math.max(0, e.contratos - abertos.length); }
  }
  return resp;
}

// ---------- rotas ----------
Deno.serve(async (req) => {
  const o = req.headers.get("origin");
  if (req.method === "OPTIONS") return new Response(null, { headers: cors(o) });
  const url = new URL(req.url);

  if (req.method === "GET" && url.searchParams.get("sair")) {
    const t = url.searchParams.get("sair")!;
    if (/^[0-9a-f-]{36}$/i.test(t)) await db.from("praxe_leads").update({ descadastrado_em: new Date().toISOString(), proximo_email_em: null }).eq("token_sair", t).is("descadastrado_em", null);
    return new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Praxe</title><body style="font:17px/1.5 system-ui;color:#1e2f48;background:#eef3f9;display:grid;place-items:center;min-height:90vh;margin:0"><div style="background:#fff;padding:32px;border-radius:8px;max-width:420px"><b>Pronto.</b><p>Seu e-mail saiu da lista da Praxe e não receberá novas mensagens.</p><a href="${SITE}" style="color:#3e68c6">praxeconsultoria.com.br</a></div>`, { headers: { "Content-Type": "text/html; charset=utf-8" } });
  }
  if (req.method === "POST" && url.searchParams.get("sair")) { // one-click do List-Unsubscribe
    const t = url.searchParams.get("sair")!;
    if (/^[0-9a-f-]{36}$/i.test(t)) await db.from("praxe_leads").update({ descadastrado_em: new Date().toISOString(), proximo_email_em: null }).eq("token_sair", t).is("descadastrado_em", null);
    return new Response("ok");
  }
  if (req.method !== "POST") return json(o, { erro: "método" }, 405);

  let b: Record<string, unknown>;
  try { b = await req.json(); } catch (_e) { return json(o, { erro: "Pedido inválido." }, 400); }

  if (b.acao === "sequencia") {
    const { data: cfg } = await db.from("praxe_config").select("valor").eq("chave", "cron_token").single();
    if (!cfg || b.token !== cfg.valor) return json(o, { erro: "não autorizado" }, 401);
    const { data: fila } = await db.from("praxe_leads").select("*").is("descadastrado_em", null).not("proximo_email_em", "is", null)
      .lte("proximo_email_em", new Date().toISOString()).neq("status", "agendado").neq("status", "cliente").neq("status", "descartado").limit(50);
    let n = 0;
    for (const l of (fila ?? []) as Lead[]) if (await enviar(l, l.etapa_email + 1)) n++;
    return json(o, { enviados: n, na_fila: fila?.length ?? 0 });
  }

  if (b.acao === "carga") { // robô do Garimpeiro (GitHub Actions) sobe valores calculados
    const { data: cfg } = await db.from("praxe_config").select("valor").eq("chave", "carga_token").single();
    if (!cfg || b.token !== cfg.valor) return json(o, { erro: "não autorizado" }, 401);
    const linhas = (Array.isArray(b.linhas) ? b.linhas : []).slice(0, 1000).filter((l: any) => cnpjOk(dig(l.cnpj)) && Number.isFinite(+l.valor))
      .map((l: any) => ({ cnpj: dig(l.cnpj), nome: String(l.nome ?? "").slice(0, 160), valor: Math.round(+l.valor), valor12: Math.round(+l.valor12 || 0),
        orgaos: Math.max(1, +l.orgaos || 1), contratos: Math.max(0, +l.contratos || 0), faixa: l.faixa ?? null, objeto: l.objeto ?? null,
        recebido_5a: Math.round(+l.recebido_5a || 0) || null, periodo: String(l.periodo ?? "janeiro de 2025 a novembro de 2026").slice(0, 80), atualizado: new Date().toISOString().slice(0, 10),
        ...(Array.isArray(l.contratos_lista) ? { contratos_lista: l.contratos_lista.slice(0, 10).map((c: any) => ({ numero: String(c.numero ?? "").slice(0, 30),
          unidade: String(c.unidade ?? "").slice(0, 120), orgao: String(c.orgao ?? "").slice(0, 120), objeto: String(c.objeto ?? "").slice(0, 90) })) } : {}) }));
    const { error } = await db.from("praxe_base").upsert(linhas, { onConflict: "cnpj" });
    if (error) return json(o, { erro: error.message }, 500);
    const liberados = await liberar(linhas.map((l) => l.cnpj), "calculado pelo robô");
    return json(o, { gravadas: linhas.length, leads_liberados: liberados });
  }

  if (b.acao === "carga_uf" || b.acao === "carga_uf_fim") { // base de um estado (infra/estados/carga_estados.py)
    const { data: cfg } = await db.from("praxe_config").select("valor").eq("chave", "carga_token").single();
    if (!cfg || b.token !== cfg.valor) return json(o, { erro: "não autorizado" }, 401);
    const uf = String(b.uf ?? "").toUpperCase(), lote = String(b.lote ?? "");
    if (!UFS[uf] || !/^[\w-]{6,40}$/.test(lote)) return json(o, { erro: "uf ou lote inválido" }, 400);
    if (b.acao === "carga_uf") {
      const hoje = new Date().toISOString().slice(0, 10);
      const linhas = (Array.isArray(b.linhas) ? b.linhas : []).slice(0, 1000).filter((l: any) => cnpjOk(dig(l.cnpj)) && Number.isFinite(+l.valor))
        .map((l: any) => ({ uf, cnpj: dig(l.cnpj), nome: String(l.nome ?? "").slice(0, 160) || null, valor: Math.max(0, Math.round(+l.valor)),
          pago: Math.round(+l.pago || 0) || null, orgaos: Math.max(1, +l.orgaos || 1), contratos: Math.max(0, +l.contratos || 0), lote, atualizado: hoje,
          contratos_lista: Array.isArray(l.contratos_lista) ? l.contratos_lista.slice(0, 10).map((c: any) => ({ numero: String(c.numero ?? "").slice(0, 30),
            unidade: String(c.unidade ?? "").slice(0, 120), orgao: UFS[uf], objeto: String(c.objeto ?? "").slice(0, 90) })) : null }));
      const { error } = await db.from("praxe_base_uf").upsert(linhas, { onConflict: "uf,cnpj" });
      if (error) return json(o, { erro: error.message }, 500);
      return json(o, { gravadas: linhas.length });
    }
    // fim: o que não veio nesta carga sai da base do estado
    const { count } = await db.from("praxe_base_uf").select("cnpj", { count: "exact", head: true }).eq("uf", uf).eq("lote", lote);
    if (!count) return json(o, { erro: "nenhuma linha deste lote; nada apagado" }, 400);
    const { error } = await db.from("praxe_base_uf").delete().eq("uf", uf).neq("lote", lote);
    if (error) return json(o, { erro: error.message }, 500);
    const liberados = await liberar(null, "achado na base de " + uf);
    return json(o, { uf, linhas: count, leads_liberados: liberados });
  }

  if (b.acao === "pendentes" || b.acao === "analisados") { // robô sob demanda: CNPJs consultados fora da base
    const { data: cfg } = await db.from("praxe_config").select("valor").eq("chave", "carga_token").single();
    if (!cfg || b.token !== cfg.valor) return json(o, { erro: "não autorizado" }, 401);
    if (b.acao === "pendentes") {
      const { data } = await db.from("praxe_leads").select("cnpj,empresa").eq("status", "analise_pendente").is("descadastrado_em", null);
      const m = new Map((data ?? []).map((r) => [r.cnpj, r.empresa]));
      return json(o, { cnpjs: [...m].map(([cnpj, empresa]) => ({ cnpj, empresa })) });
    }
    // o robô rodou e não achou valor calculável: passa para a equipe olhar à mão
    const itens = (Array.isArray(b.itens) ? b.itens : []).slice(0, 500).filter((x: any) => cnpjOk(dig(x.cnpj)));
    const avisos: string[] = [];
    for (const x of itens as any[]) {
      const { data: ls } = await db.from("praxe_leads").update({ status: "analise_manual", analisado_em: new Date().toISOString(), analise_obs: String(x.motivo ?? "").slice(0, 200) })
        .eq("cnpj", dig(x.cnpj)).eq("status", "analise_pendente").select("empresa,nome,email");
      for (const l of ls ?? []) avisos.push(`${l.empresa ?? fmtCnpj(dig(x.cnpj))} (${fmtCnpj(dig(x.cnpj))}): ${x.motivo}. Contato: ${l.nome} <${l.email}>`);
    }
    if (avisos.length) await avisarEquipe(`Consulta: ${avisos.length} análise(s) para fazer à mão`, ["O robô não achou valor calculável para estes CNPJs consultados no site. Prazo prometido: 2 dias úteis.", ...avisos]);
    return json(o, { marcados: avisos.length });
  }

  if (b.acao !== "resultado") return json(o, { erro: "Ação desconhecida." }, 400);
  const cnpj = dig(b.cnpj), nome = String(b.nome ?? "").trim().slice(0, 120), email = String(b.email ?? "").trim().toLowerCase().slice(0, 160);
  if (!cnpjOk(cnpj)) return json(o, { erro: "CNPJ inválido." }, 400);
  if (!nome) return json(o, { erro: "Informe seu nome." }, 400);
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return json(o, { erro: "Informe um e-mail válido." }, 400);
  if (b.declara !== true) return json(o, { erro: "Confirme que você representa a empresa consultada." }, 400);
  if (b.consentimento !== true) return json(o, { erro: "Precisamos da sua autorização para enviar o resultado." }, 400);

  if (TESTE[cnpj]) { // CNPJ de teste: devolve o cenário fictício sem gravar lead nem enviar nada
    const e = await estimativa(cnpj);
    return json(o, { teste: true, ...resposta(e, titulo(e.nome ?? "") || "Empresa Teste Fora da Base Ltda", false) });
  }

  const ip = (req.headers.get("x-forwarded-for") ?? "").split(",")[0].trim();
  const ipHash = await sha("praxe:" + ip);
  const hora = new Date(Date.now() - 36e5).toISOString(), dia = new Date(Date.now() - 864e5).toISOString();
  const { count: porIp } = await db.from("praxe_leads").select("id", { count: "exact", head: true }).eq("ip_hash", ipHash).gte("criado_em", hora);
  const { data: porEmail } = await db.from("praxe_leads").select("cnpj").eq("email", email).gte("criado_em", dia);
  const cnpjsEmail = new Set((porEmail ?? []).map((r) => r.cnpj));
  if ((porIp ?? 0) >= 6 || (!cnpjsEmail.has(cnpj) && cnpjsEmail.size >= 3))
    return json(o, { erro: "Muitas consultas seguidas. Tente de novo mais tarde ou escreva para contato@praxeconsultoria.com.br." }, 429);

  const e = await estimativa(cnpj);
  const empresa = titulo(e.nome ?? (await razaoSocial(cnpj)) ?? "") || null;
  const { encontrado, valor, potencial } = e;

  const origem = typeof b.origem === "object" && b.origem ? b.origem : null;
  const { data: lead, error } = await db.from("praxe_leads").insert({
    cnpj, empresa, nome, email, cargo: String(b.cargo ?? "").slice(0, 60) || null, telefone: dig(b.telefone).slice(0, 13) || null,
    encontrado, valor, potencial, valor_federal: e.valor_federal, valores_uf: e.valores_uf, espera: !encontrado || (valor ?? 0) < MIN,
    valor_reajuste: e.reajuste?.valor ?? null, reajuste_faixa: e.reajuste?.faixa ?? null,
    consentimento_texto: CONSENT, declara_representar: true, ip_hash: ipHash,
    user_agent: (req.headers.get("user-agent") ?? "").slice(0, 300), origem,
    status: encontrado ? "novo" : "analise_pendente", proximo_email_em: new Date().toISOString(),
  }).select("*").single();
  if (error) return json(o, { erro: "Não foi possível registrar agora. Tente de novo em instantes." }, 500);

  const enviado = await enviar(lead as Lead, 1);
  if (!encontrado) await avisarEquipe(`Consulta fora da base: ${empresa ?? fmtCnpj(cnpj)}`, [`${nome} <${email}>${lead.telefone ? " · " + lead.telefone : ""} consultou ${empresa ?? ""} (${fmtCnpj(cnpj)}).`, ...(e.reajuste ? [`Tem reajuste estimado de R$ ${mil(e.reajuste.valor)} (${e.reajuste.faixa}).`] : []), "O robô tenta calcular no próximo dia útil (10h). Se não der, chega outro aviso para análise manual. Prazo prometido: 2 dias úteis."]);
  return json(o, resposta(e, empresa, enviado));
});
