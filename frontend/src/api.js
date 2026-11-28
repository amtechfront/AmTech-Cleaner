let sessionToken = null;
let csrfToken = null;

/** Obtem o token de sessao do servidor (chamado uma vez ao iniciar). */
export async function obterSessionToken() {
  const r = await fetch("/api/session/token", {
    headers: { "X-Requested-By": "varredor" },
  });
  if (!r.ok) throw new Error("Não foi possível obter token de sessão.");
  const dados = await r.json();
  sessionToken = dados.session_token;
  return sessionToken;
}

/** Obtem um novo token CSRF do servidor. */
export async function obterCsrfToken() {
  const r = await fetch("/api/csrf", {
    method: "POST",
    headers: {
      "X-Requested-By": "varredor",
      "Content-Type": "application/json",
      ...(sessionToken ? { "X-Session-Token": sessionToken } : {}),
    },
  });
  if (!r.ok) throw new Error("Não foi possível obter token CSRF.");
  const dados = await r.json();
  csrfToken = dados.csrf_token;
  return csrfToken;
}

/** Obtem um token de confirmacao para limpeza (duas etapas). */
export async function obterConfirmToken() {
  const r = await fetch("/api/limpeza/confirmar", {
    method: "POST",
    headers: {
      "X-Requested-By": "varredor",
      "Content-Type": "application/json",
      "X-Session-Token": sessionToken || "",
    },
  });
  if (!r.ok) throw new Error("Não foi possível obter token de confirmação.");
  const dados = await r.json();
  return dados.confirm_token;
}

/** Retorna headers base para requisicoes mutantes (POST/PUT/DELETE). */
function headersMutantes() {
  const h = {
    "X-Requested-By": "varredor",
    "Content-Type": "application/json",
  };
  if (sessionToken) h["X-Session-Token"] = sessionToken;
  if (csrfToken) h["X-CSRFToken"] = csrfToken;
  return h;
}

/** Chamada base da API com suporte a auth, CSRF e retry em 401/403. */
export async function api(url, opts = {}) {
  const method = (opts.method || "GET").toUpperCase();
  const ehMutante = method !== "GET" && method !== "HEAD" && method !== "OPTIONS";

  const headers = {
    "X-Requested-By": "varredor",
    ...(opts.headers || {}),
  };

  if (ehMutante) {
    Object.assign(headers, headersMutantes());
    // garante csrf_token no body para POST com JSON
    if (opts.body && typeof opts.body === "string") {
      try {
        const corpo = JSON.parse(opts.body);
        if (!corpo.csrf_token && csrfToken) {
          corpo.csrf_token = csrfToken;
          opts.body = JSON.stringify(corpo);
        }
      } catch { /* corpo nao e JSON valido */ }
    }
  }

  let r = await fetch(url, { ...opts, headers });
  let corpo = null;
  try {
    corpo = await r.json();
  } catch { /* sem corpo */ }

  // 401: token expirado ou invalido - tenta renovar sessao e CSRF
  if (r.status === 401 && ehMutante) {
    try {
      await obterSessionToken();
      await obterCsrfToken();
      return api(url, opts); // retry uma vez
    } catch {
      throw new Error("Sessao expirada. Faça login novamente.");
    }
  }

  // 403: CSRF invalido - renova CSRF e retry
  if (r.status === 403 && ehMutante) {
    try {
      await obterCsrfToken();
      return api(url, opts); // retry uma vez
    } catch {
      throw new Error("CSRF invalido. Tente novamente.");
    }
  }

  // 429: rate limiting
  if (r.status === 429) {
    throw new Error("Muitas requisicoes. Tente novamente em alguns instantes.");
  }

  if (!r.ok) throw new Error((corpo && corpo.msg) || `Erro ${r.status}`);
  return corpo;
}

export const post = (url, corpo) => api(url, { method: "POST", body: JSON.stringify(corpo ?? {}) });
export const get = (url) => api(url, { method: "GET" });

/** Novos endpoints implementados no servidor */
export const listarAcoes = (limite = 50) => api(`/api/acoes?limite=${limite}`);
export const testarVirusTotal = () => post("/api/vt/testar");
export const testarNotificacao = () => post("/api/notificar/testar");
export const exportarConfig = () => api("/api/backup");
export const importarConfig = (parcial) => post("/api/restaurar", parcial);
export const statusSistema = () => api("/api/sistema/status");
export const renovarToken = () => post("/api/token/renovar");
