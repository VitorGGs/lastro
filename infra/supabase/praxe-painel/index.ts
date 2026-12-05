// Praxe · painel interno de leads da consulta gratuita (praxeconsultoria.com.br/painel/)
// POST {codigo, acao:"listar"}                      devolve leads, fila do robô e situação dos robôs
// POST {token, acao:"robo", robo, resultado, url}   sinal de vida dos robôs do GitHub Actions
// POST {token, acao:"sem_contato"|"contatos"}      robô de contatos (cadastro público de fornecedores)
// POST {codigo, acao:"prospeccao"|"sugestoes"|"prospecto"|"importar"|"toque"|"toque_apagar"} controle da prospecção ativa
// POST {codigo, acao:"atualizar", id, status?, nota?} muda a situação ou a anotação de um lead
// O código de acesso é pessoal; só o hash fica em praxe_config (chave painel_acessos). Nada de chave de serviço no navegador.
// Federal x estados: praxe_base é o federal, praxe_base_uf tem uma linha por estado e CNPJ. Leads e universo levam "partes"
// ([{esfera:"federal"|UF, valor}]) para o painel mostrar de onde vem cada valor.
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const SITE = "https://praxeconsultoria.com.br";
const ORIGENS = [/^https:\/\/(www\.)?praxeconsultoria\.com\.br$/, /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/];
const cors = (o: string | null) => ({
  "Access-Control-Allow-Origin": o && ORIGENS.some((r) => r.test(o)) ? o : SITE,
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "content-type, authorization, apikey, x-client-info",
  "Vary": "Origin",
});
const json = (o: string | null, body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors(o), "Content-Type": "application/json", "Cache-Control": "no-store" } });
const sha = async (s: string) => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))).map((b) => b.toString(16).padStart(2, "0")).join("");
const cfg = async (chave: string) => (await db.from("praxe_config").select("valor").eq("chave", chave).maybeSingle()).data?.valor as string | undefined;

const STATUS = ["novo", "analise_pendente", "analise_manual", "agendado", "cliente", "descartado"];
const ROBOS = ["sob_demanda", "garimpeiro"];
const PSTATUS = ["a_abordar", "abordado", "respondeu", "reuniao_marcada", "reuniao_feita", "cliente", "sem_interesse", "nao_contatar"];
const CANAIS: Record<string, string[]> = { email: ["enviado", "respondeu", "voltou"], ligacao: ["atendeu", "nao_atendeu", "caixa_postal", "pediu_retorno", "numero_errado"], whatsapp: ["enviado", "respondeu"] };
const TESTE = /@(example\.(com|org)|exemplo\.invalid)$/;

type Parte = { esfera: string; valor: number };
// partes (federal e cada estado) de uma lista de CNPJs, lidas na hora das duas bases
async function partesDe(cnpjs: string[]) {
  const m = new Map<string, Parte[]>();
  const add = (c: string, p: Parte) => { if (!m.has(c)) m.set(c, []); m.get(c)!.push(p); };
  for (let i = 0; i < cnpjs.length; i += 300) {
    const pedaco = cnpjs.slice(i, i + 300);
    const [{ data: f }, { data: u }] = await Promise.all([
      db.from("praxe_base").select("cnpj,valor").in("cnpj", pedaco),
      db.from("praxe_base_uf").select("cnpj,uf,valor").in("cnpj", pedaco),
    ]);
    for (const r of f ?? []) add(r.cnpj, { esfera: "federal", valor: r.valor });
    for (const r of u ?? []) add(r.cnpj, { esfera: r.uf, valor: r.valor });
  }
  for (const v of m.values()) v.sort((a, z) => z.valor - a.valor);
  return m;
}

// os robôs (GitHub Actions) batem aqui ao fim de cada rodada; o painel só lê o último sinal de cada um
async function robos() {
  const { data } = await db.from("praxe_config").select("chave,valor").in("chave", ROBOS.map((r) => "robo_" + r));
  const out: Record<string, unknown> = {};
  for (const r of ROBOS) { try { out[r] = JSON.parse(data?.find((d) => d.chave === "robo_" + r)?.valor ?? "null"); } catch (_e) { out[r] = null; } }
  return out;
}

Deno.serve(async (req) => {
  const o = req.headers.get("origin");
  if (req.method === "OPTIONS") return new Response(null, { headers: cors(o) });
  if (req.method !== "POST") return json(o, { erro: "método" }, 405);
  let b: Record<string, unknown>;
  try { b = await req.json(); } catch (_e) { return json(o, { erro: "Pedido inválido." }, 400); }

  // sinal de vida dos robôs: usa o mesmo token da carga (segredo PRAXE_TOKEN do repositório dos robôs)
  if (b.acao === "robo") {
    const tk = await cfg("carga_token");
    if (!tk || b.token !== tk) return json(o, { erro: "não autorizado" }, 401);
    const robo = String(b.robo ?? "");
    if (!ROBOS.includes(robo)) return json(o, { erro: "robô desconhecido" }, 400);
    const sinal = { em: new Date().toISOString(), resultado: String(b.resultado ?? "").slice(0, 20), url: /^https:\/\/github\.com\//.test(String(b.url ?? "")) ? String(b.url).slice(0, 200) : null, obs: String(b.obs ?? "").slice(0, 200) || null };
    await db.from("praxe_config").upsert({ chave: "robo_" + robo, valor: JSON.stringify(sinal) });
    return json(o, { ok: true });
  }

  // robô de contatos: pede quem ainda não tem contato e devolve o que achou no cadastro público de fornecedores
  if (b.acao === "sem_contato" || b.acao === "contatos") {
    const tk = await cfg("carga_token");
    if (!tk || b.token !== tk) return json(o, { erro: "não autorizado" }, 401);
    if (b.acao === "sem_contato") {
      const velho = new Date(Date.now() - 90 * 864e5).toISOString().slice(0, 10);
      const { data } = await db.from("praxe_base").select("cnpj").or(`contato_em.is.null,contato_em.lt.${velho}`).order("valor", { ascending: false }).limit(Math.min(5000, Number(b.limite) || 1000));
      return json(o, { cnpjs: (data ?? []).map((r) => r.cnpj) });
    }
    const t = (v: unknown, n: number) => String(v ?? "").trim().slice(0, n) || null;
    let n = 0;
    for (const x of (Array.isArray(b.linhas) ? b.linhas : []).slice(0, 500) as Record<string, unknown>[]) {
      const cnpj = String(x.cnpj ?? "").replace(/\D/g, "");
      if (cnpj.length !== 14) continue;
      const email = t(x.email, 160)?.toLowerCase() ?? null;
      const { error } = await db.from("praxe_base").update({ email: email && /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email) ? email : null, telefone: String(x.telefone ?? "").replace(/\D/g, "").slice(0, 13) || null,
        fantasia: t(x.fantasia, 120), uf: t(x.uf, 2), municipio: t(x.municipio, 80), socios: t(x.socios, 400), contato_obs: t(x.obs, 120), contato_em: new Date().toISOString().slice(0, 10) }).eq("cnpj", cnpj);
      if (!error) n++;
    }
    return json(o, { gravados: n });
  }

  // acesso
  const codigo = String(b.codigo ?? "").trim();
  let quem: string | null = null;
  if (codigo.length >= 16 && codigo.length <= 80) {
    const h = await sha("praxe-painel:" + codigo);
    try { quem = (JSON.parse((await cfg("painel_acessos")) ?? "[]") as { nome: string; hash: string }[]).find((a) => a.hash === h)?.nome ?? null; } catch (_e) { /* sem acesso */ }
  }
  if (!quem) { await new Promise((r) => setTimeout(r, 900)); return json(o, { erro: "Código não reconhecido." }, 401); }

  if (b.acao === "atualizar") {
    const id = String(b.id ?? "");
    if (!/^[0-9a-f-]{36}$/i.test(id)) return json(o, { erro: "Lead inválido." }, 400);
    const muda: Record<string, unknown> = {};
    if (typeof b.status === "string") {
      if (!STATUS.includes(b.status)) return json(o, { erro: "Situação inválida." }, 400);
      muda.status = b.status;
    }
    if (typeof b.nota === "string") { muda.nota = b.nota.trim().slice(0, 1000) || null; muda.nota_por = quem; muda.nota_em = new Date().toISOString(); }
    if (!Object.keys(muda).length) return json(o, { erro: "Nada para mudar." }, 400);
    const { error } = await db.from("praxe_leads").update(muda).eq("id", id);
    if (error) return json(o, { erro: "Não gravou. Tente de novo." }, 500);
    return json(o, { ok: true });
  }

  // ---------- prospecção ativa (cold email, cold call, WhatsApp) ----------
  const txt = (v: unknown, n: number) => String(v ?? "").trim().slice(0, n) || null;
  const dig = (v: unknown) => String(v ?? "").replace(/\D/g, "");
  const campos = (x: Record<string, unknown>) => {
    const c: Record<string, unknown> = {};
    if ("empresa" in x) c.empresa = txt(x.empresa, 160);
    if ("cnpj" in x) c.cnpj = dig(x.cnpj).length === 14 ? dig(x.cnpj) : null;
    if ("contato" in x) c.contato = txt(x.contato, 120);
    if ("cargo" in x) c.cargo = txt(x.cargo, 60);
    if ("email" in x) c.email = txt(x.email, 160)?.toLowerCase() ?? null;
    if ("telefone" in x) c.telefone = dig(x.telefone).slice(0, 13) || null;
    if ("orgao" in x) c.orgao = txt(x.orgao, 120);
    if ("setor" in x) c.setor = txt(x.setor, 80);
    if ("responsavel" in x) c.responsavel = txt(x.responsavel, 40);
    if ("proximo_passo" in x) c.proximo_passo = txt(x.proximo_passo, 200);
    if ("proximo_em" in x) c.proximo_em = /^\d{4}-\d{2}-\d{2}$/.test(String(x.proximo_em)) ? x.proximo_em : null;
    if ("nota" in x) c.nota = txt(x.nota, 1000);
    if (typeof x.status === "string" && PSTATUS.includes(x.status)) c.status = x.status;
    return c;
  };

  if (b.acao === "prospeccao") {
    const { data: ps, error } = await db.from("praxe_prospectos").select("*").order("criado_em", { ascending: false }).limit(3000);
    if (error) return json(o, { erro: "Não foi possível ler a lista." }, 500);
    const { data: ts } = await db.from("praxe_toques").select("id,prospecto_id,em,canal,resultado,obs,por").order("em", { ascending: false }).limit(20000);
    const porP = new Map<string, unknown[]>();
    for (const t of ts ?? []) { if (!porP.has(t.prospecto_id)) porP.set(t.prospecto_id, []); porP.get(t.prospecto_id)!.push(t); }
    // quem da lista já fez a consulta gratuita no site (sinal de que a abordagem funcionou)
    const cn = (ps ?? []).map((p) => p.cnpj).filter(Boolean);
    const { data: ls } = cn.length ? await db.from("praxe_leads").select("cnpj,criado_em,email,origem").in("cnpj", cn).order("criado_em", { ascending: true }) : { data: [] };
    const consultou = new Map<string, string>();
    for (const l of ls ?? []) if (!(l.origem as any)?.teste && !TESTE.test(l.email) && !consultou.has(l.cnpj)) consultou.set(l.cnpj, l.criado_em);
    // universo: toda empresa que o Garimpeiro já calculou no federal, mais as dos estados com R$ 2 mil ou mais, em páginas de 1000
    const porCnpj = new Map<string, any>();
    for (let de = 0; de < 20000; de += 1000) {
      const { data: bs } = await db.from("praxe_base").select("cnpj,nome,valor,valor12,orgaos,contratos,objeto,faixa,email,telefone,fantasia,uf,municipio,socios,contato_em").order("valor", { ascending: false }).order("cnpj").range(de, de + 999);
      for (const r of bs ?? []) porCnpj.set(r.cnpj, { cnpj: r.cnpj, empresa: r.nome, valor: r.valor, potencial: Math.max(r.valor, r.valor12 * 5), orgaos: r.orgaos, contratos: r.contratos, setor: r.objeto, porte: r.faixa, email: r.email, telefone: r.telefone, fantasia: r.fantasia, uf: r.uf, municipio: r.municipio, socios: r.socios, contato_em: r.contato_em, partes: [{ esfera: "federal", valor: r.valor }] });
      if ((bs?.length ?? 0) < 1000) break;
    }
    for (let de = 0; de < 40000; de += 1000) {
      const { data: us } = await db.from("praxe_base_uf").select("cnpj,uf,nome,valor,orgaos,contratos").gte("valor", 2000).order("valor", { ascending: false }).order("cnpj").order("uf").range(de, de + 999);
      for (const r of us ?? []) {
        const u = porCnpj.get(r.cnpj);
        if (u) { u.valor += r.valor; u.potencial += r.valor; u.orgaos += r.orgaos; u.contratos += r.contratos; u.partes.push({ esfera: r.uf, valor: r.valor }); }
        else porCnpj.set(r.cnpj, { cnpj: r.cnpj, empresa: r.nome, valor: r.valor, potencial: r.valor, orgaos: r.orgaos, contratos: r.contratos, partes: [{ esfera: r.uf, valor: r.valor }] });
      }
      if ((us?.length ?? 0) < 1000) break;
    }
    const universo = [...porCnpj.values()];
    for (const u of universo) u.partes.sort((a: Parte, z: Parte) => z.valor - a.valor);
    return json(o, { quem, agora: new Date().toISOString(), universo, prospectos: (ps ?? []).map((p) => ({ ...p, toques: porP.get(p.id) ?? [], consultou_em: p.cnpj ? consultou.get(p.cnpj) ?? null : null })) });
  }

  if (b.acao === "sugestoes") { // empresas calculadas pelo Garimpeiro que ainda não estão na lista
    const piso = Math.max(0, Math.round(Number(b.piso) || 0));
    const { data: ja } = await db.from("praxe_prospectos").select("cnpj").not("cnpj", "is", null);
    const tem = new Set((ja ?? []).map((r) => r.cnpj));
    const { data: bs, error } = await db.from("praxe_base").select("cnpj,nome,valor,valor12,orgaos,contratos,objeto,atualizado").gte("valor", piso).order("valor", { ascending: false }).limit(1000);
    if (error) return json(o, { erro: "Não foi possível ler a base." }, 500);
    const fora = (bs ?? []).filter((r) => !tem.has(r.cnpj));
    return json(o, { total: fora.length, sugestoes: fora.slice(0, 200).map((r) => ({ cnpj: r.cnpj, empresa: r.nome, valor: r.valor, potencial: Math.max(r.valor, r.valor12 * 5), orgaos: r.orgaos, contratos: r.contratos, setor: r.objeto, atualizado: r.atualizado })) });
  }

  if (b.acao === "prospecto") {
    const c = campos((b.dados ?? {}) as Record<string, unknown>);
    if (typeof b.id === "string" && /^[0-9a-f-]{36}$/i.test(b.id)) {
      if (!Object.keys(c).length) return json(o, { erro: "Nada para mudar." }, 400);
      if ("empresa" in c && !c.empresa) return json(o, { erro: "Informe o nome da empresa." }, 400);
      const { error } = await db.from("praxe_prospectos").update(c).eq("id", b.id);
      return error ? json(o, { erro: error.code === "23505" ? "Já existe uma empresa com este CNPJ na lista." : "Não gravou. Tente de novo." }, 400) : json(o, { ok: true });
    }
    if (!c.empresa) return json(o, { erro: "Informe o nome da empresa." }, 400);
    const { data, error } = await db.from("praxe_prospectos").insert({ ...c, criado_por: quem }).select("id").single();
    return error ? json(o, { erro: error.code === "23505" ? "Esta empresa já está na lista." : "Não gravou. Tente de novo." }, 400) : json(o, { ok: true, id: data.id });
  }

  if (b.acao === "importar") {
    const linhas = (Array.isArray(b.linhas) ? b.linhas : []).slice(0, 1000).map((x) => campos(x as Record<string, unknown>)).filter((c) => c.empresa);
    if (!linhas.length) return json(o, { erro: "Nenhuma linha com nome de empresa." }, 400);
    const { data: ja } = await db.from("praxe_prospectos").select("cnpj").not("cnpj", "is", null);
    const tem = new Set((ja ?? []).map((r) => r.cnpj));
    const novas = linhas.filter((c) => { if (!c.cnpj) return true; if (tem.has(c.cnpj)) return false; tem.add(c.cnpj as string); return true; });
    if (novas.length) { const { error } = await db.from("praxe_prospectos").insert(novas.map((c) => ({ ...c, status: "a_abordar", criado_por: quem }))); if (error) return json(o, { erro: "Não gravou a lista." }, 500); }
    return json(o, { ok: true, entraram: novas.length, repetidas: linhas.length - novas.length });
  }

  if (b.acao === "toque") {
    const pid = String(b.prospecto_id ?? ""), canal = String(b.canal ?? ""), resultado = String(b.resultado ?? "");
    if (!/^[0-9a-f-]{36}$/i.test(pid) || !CANAIS[canal]?.includes(resultado)) return json(o, { erro: "Contato inválido." }, 400);
    const em = /^\d{4}-\d{2}-\d{2}/.test(String(b.em ?? "")) && !isNaN(Date.parse(String(b.em))) ? new Date(String(b.em)).toISOString() : new Date().toISOString();
    const { error } = await db.from("praxe_toques").insert({ prospecto_id: pid, canal, resultado, obs: txt(b.obs, 500), por: quem, em });
    if (error) return json(o, { erro: "Não gravou. Tente de novo." }, 500);
    // o registro empurra a situação para a frente, nunca para trás
    const { data: p } = await db.from("praxe_prospectos").select("status").eq("id", pid).single();
    const respondeu = ["respondeu", "atendeu", "pediu_retorno"].includes(resultado);
    const prox = respondeu && ["a_abordar", "abordado"].includes(p?.status) ? "respondeu" : p?.status === "a_abordar" ? "abordado" : null;
    if (prox) await db.from("praxe_prospectos").update({ status: prox }).eq("id", pid);
    return json(o, { ok: true, status: prox ?? p?.status });
  }

  if (b.acao === "toque_apagar") { // desfaz um registro lançado por engano
    const id = Number(b.id);
    if (!Number.isInteger(id)) return json(o, { erro: "Registro inválido." }, 400);
    await db.from("praxe_toques").delete().eq("id", id);
    return json(o, { ok: true });
  }

  if (b.acao !== "listar") return json(o, { erro: "Ação desconhecida." }, 400);
  const { data: leads, error } = await db.from("praxe_leads")
    .select("id,criado_em,cnpj,empresa,nome,email,cargo,telefone,encontrado,valor,potencial,valor_federal,valores_uf,espera,achado_depois_em,status,etapa_email,proximo_email_em,descadastrado_em,analisado_em,analise_obs,origem,nota,nota_por,nota_em")
    .order("criado_em", { ascending: false }).limit(2000);
  if (error) return json(o, { erro: "Não foi possível ler os leads." }, 500);
  const { data: envios } = await db.from("praxe_envios").select("lead_id,etapa,ok,enviado_em").eq("ok", true).order("enviado_em", { ascending: false }).limit(5000);
  const ult = new Map<string, { etapa: number; em: string }>();
  for (const e of envios ?? []) if (e.lead_id && !ult.has(e.lead_id)) ult.set(e.lead_id, { etapa: e.etapa, em: e.enviado_em });
  const { data: resumo } = await db.from("praxe_base_resumo").select("*");
  const esferas = (resumo ?? []).sort((a, z) => (a.esfera === "federal" ? -1 : z.esfera === "federal" ? 1 : z.soma - a.soma));
  const reais = (leads ?? []).filter((l) => !(l.origem as any)?.teste && !TESTE.test(l.email));
  const partes = await partesDe([...new Set(reais.map((l) => l.cnpj))]);
  return json(o, {
    quem, agora: new Date().toISOString(),
    leads: reais.map((l) => ({ ...l, teste: false, email_enviado: ult.get(l.id) ?? null, partes: partes.get(l.cnpj) ?? [] })),
    base: { empresas: esferas.find((e) => e.esfera === "federal")?.empresas ?? 0, atualizada: esferas.map((e) => e.atualizado).filter(Boolean).sort().pop() ?? null, esferas },
    email_ligado: !!Deno.env.get("RESEND_API_KEY"),
    aviso_ligado: !!(await cfg("ntfy_topico")),
    robos: await robos(),
  });
});
