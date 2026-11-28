/**
 * Geometria do painel em orbita. Tudo e calculado, nada e desenhado "no olho":
 *  - a area tem proporcao aurea (largura = PHI x altura)
 *  - tres orbitas elipticas com raios na razao de Fibonacci 3 : 5 : 8
 *  - 2, 3 e 5 modulos (Fibonacci) formando poligonos regulares: dupla, triangulo e pentagono
 *    (o pentagono e o poligono da razao aurea)
 *  - simetria espelhada: a metade esquerda e o reflexo exato da direita, e os circuitos tambem
 *  - uma espiral aurea de fundo (r cresce PHI a cada quarto de volta)
 */
export const PHI = (1 + Math.sqrt(5)) / 2;

// raio da orbita (em u), quantos modulos e os angulos (graus; 0 = direita, sentido horario)
export const ANEIS = [
  { f: 3, n: 2, angs: [0, 180] },                      // dupla: um de cada lado
  { f: 5, n: 3, angs: [270, 30, 150] },                // triangulo, ponta para cima
  { f: 8, n: 5, angs: [90, 162, 234, 306, 18] },       // pentagono, ponta para baixo
];
export const TOTAL_MODULOS = ANEIS.reduce((s, a) => s + a.n, 0); // 10

const RAIO_NO = 0.95;     // raio do circulo do modulo, em u
const AVATAR = 4.2;       // diametro do avatar, em u (o "sol")
const ROTULO_ALT = 34;    // altura maxima do rotulo (px)
const ROTULO_LARG = 3.3;  // largura do rotulo, em u

/** Escolhe o tamanho da area respeitando a proporcao aurea e o espaco disponivel. */
export function tamanhoArea(larguraDisp, alturaDisp) {
  const h = Math.min(larguraDisp / PHI, alturaDisp);
  return { w: h * PHI, h };
}

export function calcular(w, h) {
  const uV = (h / 2 - 6 - ROTULO_ALT) / (8 + RAIO_NO);
  const uH = (w / 2 - 4 - 60) / (PHI * 8);
  const u = Math.max(18, Math.min(uV, uH));
  const cx = w / 2;
  const cy = h / 2;

  const nos = [];
  ANEIS.forEach((a, anel) => {
    a.angs.forEach((ang) => {
      const t = (ang * Math.PI) / 180;
      nos.push({ anel, ang, x: cx + PHI * a.f * u * Math.cos(t), y: cy + a.f * u * Math.sin(t) });
    });
  });

  return {
    u, cx, cy, w, h,
    rotAlt: Math.max(24, Math.min(ROTULO_ALT, 0.95 * u)),   // altura do rotulo acompanha a escala
    avatar: AVATAR * u,
    raioNo: RAIO_NO * u,
    aneis: ANEIS.map((a) => ({ rx: PHI * a.f * u, ry: a.f * u })),
    nos,
    espiral: espiral(cx, cy, u),
  };
}

/** O rotulo fica do lado de fora: acima dos modulos de cima, abaixo dos demais. */
export const acima = (L, n) => n.y < L.cy - 1.5 * L.u;

export function rotulo(L, n) {
  const larg = L.u * ROTULO_LARG;
  const alt = L.rotAlt ?? ROTULO_ALT;
  const topo = acima(L, n) ? n.y - L.raioNo - 2 - alt : n.y + L.raioNo + 2;
  return { x0: n.x - larg / 2, x1: n.x + larg / 2, y0: topo, y1: topo + alt };
}

/** Espiral aurea: comeca em 0,5u e para exatamente na orbita externa (8u). */
function espiral(cx, cy, u) {
  const pts = [];
  const quartos = Math.log(8 / 0.5) / Math.log(PHI);
  const tMax = (quartos * Math.PI) / 2;
  for (let i = 0; i <= 240; i++) {
    const t = (i / 240) * tMax;
    const r = 0.5 * u * Math.pow(PHI, (2 * t) / Math.PI);
    pts.push([cx + PHI * r * Math.cos(t - 0.9), cy + r * Math.sin(t - 0.9)]);
  }
  return "M" + pts.map((p) => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" L");
}

// ---------------------------------------------------------------- trilhas de circuito
const DIRS = Array.from({ length: 8 }, (_, k) => {
  const a = (k * Math.PI) / 4;
  return { x: Math.cos(a), y: Math.sin(a) };
}).map((d) => ({ x: Math.abs(d.x) < 1e-9 ? 0 : d.x, y: Math.abs(d.y) < 1e-9 ? 0 : d.y }));
const unit = (d) => {
  const n = Math.hypot(d.x, d.y) || 1;
  return { x: d.x / n, y: d.y / n };
};
const octante = (vx, vy) => ((Math.round(Math.atan2(vy, vx) / (Math.PI / 4)) % 8) + 8) % 8;
const difOct = (a, b) => {
  const d = Math.abs(a - b) % 8;
  return Math.min(d, 8 - d);
};
const difAng = (a, b) => {
  const d = Math.abs(a - b) % (2 * Math.PI);
  return d > Math.PI ? 2 * Math.PI - d : d;
};

function distSegmento(p, a, b) {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const l2 = dx * dx + dy * dy;
  const t = l2 ? Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / l2)) : 0;
  return Math.hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy));
}

/** Rota octilinear (so 0°, 45° e 90°) de P1 ate E. A: diagonal primeiro; B: reta primeiro. */
function rotear(p1, e, variante) {
  const dx = e.x - p1.x;
  const dy = e.y - p1.y;
  const ax = Math.abs(dx);
  const ay = Math.abs(dy);
  const sx = Math.sign(dx) || 1;
  const sy = Math.sign(dy) || 1;
  const m = Math.min(ax, ay);
  let p2;
  if (variante === "A") p2 = { x: p1.x + sx * m, y: p1.y + sy * m };
  else if (ax > ay) p2 = { x: p1.x + sx * (ax - ay), y: p1.y };
  else p2 = { x: p1.x, y: p1.y + sy * (ay - ax) };
  return [p1, p2, e];
}

function tocaRetangulo(pts, r, folga) {
  for (let k = 0; k < pts.length - 1; k++) {
    const a = pts[k];
    const b = pts[k + 1];
    const passos = Math.max(2, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / 3));
    for (let s = 0; s <= passos; s++) {
      const x = a.x + ((b.x - a.x) * s) / passos;
      const y = a.y + ((b.y - a.y) * s) / passos;
      if (x > r.x0 - folga && x < r.x1 + folga && y > r.y0 - folga && y < r.y1 + folga) return true;
    }
  }
  return false;
}

/** Quantos obstaculos (circulos de outros modulos e rotulos de todos) a trilha atravessa. */
function colisoes(pts, L, ignorar) {
  let c = 0;
  L.nos.forEach((n, i) => {
    if (i !== ignorar) {
      for (let k = 0; k < pts.length - 1; k++) {
        if (distSegmento(n, pts[k], pts[k + 1]) < L.raioNo + 0.2 * L.u) {
          c++;
          break;
        }
      }
    }
    if (tocaRetangulo(pts, rotulo(L, n), 0.12 * L.u)) c++;
  });
  return c;
}

/** Caminho SVG: polilinha reta (r = 0) ou com cantos arredondados (r > 0). */
export function caminho(pts, r = 0) {
  const limpos = pts.filter((p, i) => i === 0 || Math.hypot(p.x - pts[i - 1].x, p.y - pts[i - 1].y) > 0.5);
  const f = (n) => n.toFixed(1);
  if (r <= 0 || limpos.length < 3) return "M" + limpos.map((p) => `${f(p.x)} ${f(p.y)}`).join(" L");
  let d = `M${f(limpos[0].x)} ${f(limpos[0].y)}`;
  for (let i = 1; i < limpos.length - 1; i++) {
    const a = limpos[i - 1];
    const p = limpos[i];
    const b = limpos[i + 1];
    const la = Math.hypot(p.x - a.x, p.y - a.y);
    const lb = Math.hypot(b.x - p.x, b.y - p.y);
    const c = Math.min(r, la / 2, lb / 2);
    d += ` L${f(p.x - ((p.x - a.x) / la) * c)} ${f(p.y - ((p.y - a.y) / la) * c)}`;
    d += ` Q${f(p.x)} ${f(p.y)} ${f(p.x + ((b.x - p.x) / lb) * c)} ${f(p.y + ((b.y - p.y) / lb) * c)}`;
  }
  const u = limpos[limpos.length - 1];
  return d + ` L${f(u.x)} ${f(u.y)}`;
}

/**
 * O avatar vira um "chip" octogonal: 8 lados voltados para as 8 direcoes da bussola,
 * com 3 pinos por lado (24 no total), simetricos e equidistantes.
 */
export function chip(L) {
  const a = L.avatar / 2 + 0.45 * L.u;               // apotema (centro ate o meio de cada lado)
  const R = a / Math.cos(Math.PI / 8);                // raio ate os vertices
  const o = 0.3 * L.u;                                // distancia entre pinos vizinhos de um lado
  const vertices = Array.from({ length: 8 }, (_, k) => {
    const t = ((k * 45 + 22.5) * Math.PI) / 180;
    return { x: L.cx + R * Math.cos(t), y: L.cy + R * Math.sin(t) };
  });
  const pinos = [];
  for (let k = 0; k < 8; k++) {
    const dir = unit(DIRS[k]);
    const lat = { x: -dir.y, y: dir.x };
    for (const faixa of [-1, 0, 1]) {
      const x = L.cx + dir.x * a + lat.x * faixa * o;
      const y = L.cy + dir.y * a + lat.y * faixa * o;
      pinos.push({ x, y, k, faixa, dir, ang: Math.atan2(y - L.cy, x - L.cx) });
    }
  }
  return { a, R, o, vertices, pinos };
}

const dedup = (pts) => pts.filter((q, k) => k === 0 || Math.hypot(q.x - pts[k - 1].x, q.y - pts[k - 1].y) > 0.5);
const octs = (pts) => pts.slice(1).map((q, k) => octante(q.x - pts[k].x, q.y - pts[k].y));
const comprimento = (pts) => pts.slice(1).reduce((t, q, k) => t + Math.hypot(q.x - pts[k].x, q.y - pts[k].y), 0);

/**
 * Uma trilha por modulo, com simetria espelhada:
 *  - os modulos do eixo vertical saem retos do pino central de cima ou de baixo
 *  - os da direita escolhem a melhor rota; os da esquerda sao o espelho exato
 *  - saida perpendicular ao lado do chip, so 0°/45°/90°, toda curva de no maximo 45°
 *  - vence a rota que nao atravessa modulo nem rotulo, termina em linha reta e e curta
 */
export function trilhas(L) {
  const { cx, cy, u, nos, raioNo } = L;
  const C = chip(L);
  const lado = (n) => (Math.abs(n.x - cx) < 1 ? 0 : n.x > cx ? 1 : -1);

  function melhorRota(n, i, p) {
    const s = { x: p.x, y: p.y };
    const p1 = { x: s.x + p.dir.x * 0.6 * u, y: s.y + p.dir.y * 0.6 * u };
    const alvo = { x: n.x, y: n.y };
    const opcoes = [];
    // a rota sai reta, segue 'ext' na mesma direcao e depois vai ate o modulo. Pode terminar direto
    // (diagonal+reta ou reta+diagonal) ou chegar a um ponto de entrada alinhado e entrar reto de lado/de cima.
    const entradas = [null, { eixo: "x", g: 1.3 }, { eixo: "x", g: 2.2 }, { eixo: "y", g: 1.3 }, { eixo: "y", g: 2.2 }];
    for (let ext = 0; ext <= 9; ext += 0.6) {
      const pe = { x: p1.x + p.dir.x * ext * u, y: p1.y + p.dir.y * ext * u };
      if ((alvo.x - pe.x) * p.dir.x + (alvo.y - pe.y) * p.dir.y < raioNo * 1.5) break; // ja passou do alvo
      for (const ent of entradas) {
        const q = !ent ? alvo
          : ent.eixo === "x" ? { x: alvo.x - (Math.sign(alvo.x - pe.x) || 1) * ent.g * u, y: alvo.y }
          : { x: alvo.x, y: alvo.y - (Math.sign(alvo.y - pe.y) || 1) * ent.g * u };
        for (const v of ["A", "B"]) {
          const pts = dedup([s, p1, ...rotear(pe, q, v), ...(ent ? [alvo] : [])]);
          const o = octs(pts);
          const curvasOk = o.every((k, m) => difOct(k, m === 0 ? p.k : o[m - 1]) <= 1);
          const ult = pts[pts.length - 1];
          const pen = pts[pts.length - 2];
          const retaNoFim = Math.abs(ult.x - pen.x) < 0.6 || Math.abs(ult.y - pen.y) < 0.6;
          const curvas = o.filter((k, m) => m > 0 && k !== o[m - 1]).length;
          const col = colisoes(pts, L, i);
          const nota = col * 1000 + (retaNoFim ? 0 : 5) + curvas * 1.5 + comprimento(pts) / (u * 120) + (curvasOk ? 0 : 5000);
          opcoes.push({ pts, col, nota });
        }
      }
    }
    if (!opcoes.length) {
      const pts = dedup([s, p1, ...rotear(p1, alvo, "A")]);
      opcoes.push({ pts, col: colisoes(pts, L, i), nota: 4000 });
    }
    opcoes.sort((x, y) => x.nota - y.nota);
    return opcoes[0];
  }

  const resultado = new Array(nos.length);
  const guardar = (i, j, r) => {
    resultado[i] = { pontos: r.pts, pino: { x: C.pinos[j].x, y: C.pinos[j].y }, pinoIdx: j, k: C.pinos[j].k, colisoes: r.col };
  };

  // 1) eixo: pino central do lado de cima (N) ou de baixo (S)
  nos.forEach((n, i) => {
    if (lado(n) !== 0) return;
    const k = n.y < cy ? 6 : 2;
    const j = C.pinos.findIndex((p) => p.k === k && p.faixa === 0);
    guardar(i, j, melhorRota(n, i, C.pinos[j]));
  });

  // 2) direita: cada modulo avalia os pinos mais proximos; ganha quem faz a melhor rota
  const direita = nos.map((n, i) => i).filter((i) => lado(nos[i]) === 1);
  const livres = C.pinos.map((p, j) => j).filter((j) => C.pinos[j].x > cx + 0.5);
  const todos = [];
  direita.forEach((i) => {
    const al = Math.atan2(nos[i].y - cy, nos[i].x - cx);
    livres
      .map((j) => ({ j, dev: difAng(al, C.pinos[j].ang) }))
      .sort((x, y) => x.dev - y.dev)
      .slice(0, 6)
      .forEach(({ j, dev }) => {
        const r = melhorRota(nos[i], i, C.pinos[j]);
        todos.push({ i, j, r, custo: r.nota + dev * 6 });
      });
  });
  todos.sort((x, y) => x.custo - y.custo);
  const feitos = new Set();
  const usados = new Set();
  for (const t of todos) {
    if (!feitos.has(t.i) && !usados.has(t.j)) {
      feitos.add(t.i);
      usados.add(t.j);
      guardar(t.i, t.j, t.r);
    }
  }
  direita.forEach((i) => {
    if (feitos.has(i)) return; // nunca deve acontecer: sobraria modulo sem pino
    const j = livres.find((q) => !usados.has(q));
    usados.add(j);
    guardar(i, j, melhorRota(nos[i], i, C.pinos[j]));
  });

  // 3) esquerda: espelho exato do modulo correspondente da direita
  const esp = (p) => ({ x: 2 * cx - p.x, y: p.y });
  nos.forEach((n, i) => {
    if (lado(n) !== -1) return;
    const par = direita.find((q) => Math.abs(nos[q].y - n.y) < 1 && Math.abs(nos[q].x - (2 * cx - n.x)) < 1);
    const r = resultado[par];
    const pino = esp(r.pino);
    const j = C.pinos.findIndex((p) => Math.hypot(p.x - pino.x, p.y - pino.y) < 0.5);
    resultado[i] = { pontos: r.pontos.map(esp), pino, pinoIdx: j, k: (4 - r.k + 8) % 8, colisoes: r.colisoes };
  });

  return resultado.map((r) => ({ ...r, d: caminho(r.pontos, 0), via: r.pontos[1] }));
}
