// Praxe · painel interno de leads da consulta gratuita (praxeconsultoria.com.br/painel/)
// POST {codigo, acao:"listar"}                      devolve leads, fila do robô e situação dos robôs
// POST {token, acao:"robo", robo, resultado, url}   sinal de vida dos robôs do GitHub Actions
// POST {codigo, acao:"atualizar", id, status?, nota?} muda a situação ou a anotação de um lead
// O código de acesso é pessoal; só o hash fica em praxe_config (chave painel_acessos). Nada de chave de serviço no navegador.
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

  if (b.acao !== "listar") return json(o, { erro: "Ação desconhecida." }, 400);
  const { data: leads, error } = await db.from("praxe_leads")
    .select("id,criado_em,cnpj,empresa,nome,email,cargo,telefone,encontrado,valor,potencial,status,etapa_email,proximo_email_em,descadastrado_em,analisado_em,analise_obs,origem,nota,nota_por,nota_em")
    .order("criado_em", { ascending: false }).limit(2000);
  if (error) return json(o, { erro: "Não foi possível ler os leads." }, 500);
  const { data: envios } = await db.from("praxe_envios").select("lead_id,etapa,ok,enviado_em").eq("ok", true).order("enviado_em", { ascending: false }).limit(5000);
  const ult = new Map<string, { etapa: number; em: string }>();
  for (const e of envios ?? []) if (e.lead_id && !ult.has(e.lead_id)) ult.set(e.lead_id, { etapa: e.etapa, em: e.enviado_em });
  const { count: nBase } = await db.from("praxe_base").select("cnpj", { count: "exact", head: true });
  const { data: recente } = await db.from("praxe_base").select("atualizado").order("atualizado", { ascending: false }).limit(1);
  return json(o, {
    quem, agora: new Date().toISOString(),
    leads: (leads ?? []).map((l) => ({ ...l, teste: !!(l.origem as any)?.teste || /@(example\.(com|org)|exemplo\.invalid)$/.test(l.email), email_enviado: ult.get(l.id) ?? null })),
    base: { empresas: nBase ?? 0, atualizada: recente?.[0]?.atualizado ?? null },
    email_ligado: !!Deno.env.get("RESEND_API_KEY"),
    aviso_ligado: !!(await cfg("ntfy_topico")),
    robos: await robos(),
  });
});
