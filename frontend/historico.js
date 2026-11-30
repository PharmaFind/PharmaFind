/* U09: apresentação e interpolação visual. Todos os indicadores vêm da API. */
(() => {
  const cores = { abaixo: "#187044", acima: "#b33232", igual: "#64748b", indisponivel: "#64748b" };
  const dinheiro = valor => valor === null ? "Indisponível" : new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(valor);
  const numero = valor => new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2, minimumFractionDigits: 2 }).format(valor);
  const mes = valor => new Date(`${valor}-15T12:00:00`).toLocaleDateString("pt-BR", { month: "short", year: "numeric" });
  const textoClasse = { abaixo: "abaixo da média", acima: "acima da média", igual: "igual", indisponivel: "comparação indisponível", queda: "queda", alta: "alta" };
  const cache = new Map();
  const paineis = new Set();
  let sequencia = 0;
  function el(tag, classe, texto) {
    const node = document.createElement(tag);
    node.className = classe || "";
    if (texto !== undefined) node.textContent = texto;
    return node;
  }
  function validar(d, medicamentoId, farmaciaId) {
    const monetario = x => x === null || (typeof x === "number" && Number.isFinite(x));
    if (!d || d.medicamento?.id !== medicamentoId || d.farmaciaId !== farmaciaId
        || !["vazio", "insuficiente", "disponivel"].includes(d.status)
        || !Array.isArray(d.meses) || d.meses.length !== 6 || !d.indicadores
        || !d.meses.every((m, i) => /^\d{4}-\d{2}$/.test(m.mes)
          && (i === 0 || m.mes > d.meses[i - 1].mes)
          && [m.preco, m.media, m.diferencaMonetaria, m.diferencaPercentual].every(monetario)
          && (m.preco === null || m.preco > 0) && (m.media === null || m.media > 0)
          && Number.isInteger(m.quantidadeFarmacias) && m.quantidadeFarmacias >= 0
          && Object.hasOwn(cores, m.classificacao))) throw new Error("Histórico incompatível. Tente novamente.");
    return d;
  }
  // Gradiente com duas paradas coincidentes no cruzamento linear real das séries.
  // Nenhum ponto auxiliar é criado; tooltips e amostras continuam exclusivamente mensais.
  function corSegmento(contexto, meses) {
    const a = meses[contexto.p0DataIndex], b = meses[contexto.p1DataIndex];
    if (!a || !b || a.preco === null || b.preco === null || a.media === null || b.media === null) return cores.indisponivel;
    const d0 = a.preco - a.media, d1 = b.preco - b.media;
    const cor = d => d < 0 ? cores.abaixo : d > 0 ? cores.acima : cores.igual;
    if (d0 * d1 >= 0) return cor(d0 || d1);
    const t = Math.abs(d0) / (Math.abs(d0) + Math.abs(d1));
    const gradiente = contexto.chart.ctx.createLinearGradient(contexto.p0.x, 0, contexto.p1.x, 0);
    gradiente.addColorStop(0, cor(d0)); gradiente.addColorStop(t, cor(d0));
    gradiente.addColorStop(t, cor(d1)); gradiente.addColorStop(1, cor(d1));
    return gradiente;
  }
  function detalhesMes(m) {
    return [`Farmácia: ${dinheiro(m.preco)}`, `Média: ${dinheiro(m.media)}`,
      `Diferença: ${dinheiro(m.diferencaMonetaria)} · ${m.diferencaPercentual === null ? "indisponível" : numero(m.diferencaPercentual) + "%"}`,
      `${textoClasse[m.classificacao]} · ${m.quantidadeFarmacias} farmácia(s) na amostra${m.quantidadeFarmacias === 1 ? " (amostra única)" : ""}`];
  }
  function indicador(titulo, v) {
    const box = el("div", "history-indicator"); box.append(el("h4", "", titulo));
    if (!v || v.diferencaPercentual === null) { box.append(el("p", "", "Comparação indisponível")); return box; }
    const sinal = ["queda", "abaixo"].includes(v.classificacao) ? "↓" : ["alta", "acima"].includes(v.classificacao) ? "↑" : "↔";
    box.classList.add(`history-${v.classificacao}`);
    box.append(el("strong", "", `${sinal} ${numero(v.diferencaPercentual)}% · ${textoClasse[v.classificacao]}`));
    box.append(el("p", "", `Diferença: ${dinheiro(v.diferencaMonetaria)}`));
    if (v.mesInicial) box.append(el("p", "", `${mes(v.mesInicial)}: ${dinheiro(v.precoInicial)} → ${mes(v.mesFinal)}: ${dinheiro(v.precoFinal)}`));
    return box;
  }
  function renderizar(painel, d, estado) {
    painel.replaceChildren(el("h3", "", "Histórico de preços"),
      el("p", "", `${d.medicamento.nome} ${d.medicamento.dosagem} · ${d.medicamento.apresentacao}`),
      el("p", "history-caption", `${mes(d.meses[0].mes)} a ${mes(d.meses[5].mes)}${d.meses[5].parcial ? " · mês atual parcial" : ""}. Preços e farmácias fictícios; média apenas desta base demonstrativa.`));
    if (d.status !== "disponivel") painel.append(el("p", "history-notice", d.status === "vazio"
      ? "Esta farmácia não possui histórico no período. A média pode ter dados de outras farmácias."
      : "Histórico insuficiente para a variação no período: apenas um mês registrado."));
    const indicadores = el("div", "history-indicators");
    const minimo = el("div", "history-indicator"); minimo.append(el("h4", "", "Menor preço registrado"));
    const menor = d.indicadores.menorPreco;
    minimo.append(el("strong", "", menor ? dinheiro(menor.preco) : "Indisponível"));
    if (menor) minimo.append(el("p", "", `${new Date(menor.data + "T12:00:00").toLocaleDateString("pt-BR")} · inclui registros intramensais`));
    indicadores.append(indicador("Variação no último mês", d.indicadores.ultimoMes), indicador("Variação no período", d.indicadores.periodo), minimo,
      indicador("Diferença para a média atual", d.indicadores.diferencaMedia));
    painel.append(indicadores);
    const temPontos = d.meses.some(m => m.preco !== null || m.media !== null);
    if (temPontos && typeof Chart !== "undefined") {
      const area = el("div", "history-chart"); const canvas = el("canvas");
      canvas.setAttribute("role", "img"); canvas.setAttribute("aria-label", "Evolução mensal de preços da farmácia e média. Valores disponíveis na tabela abaixo.");
      area.append(canvas); painel.append(area);
      estado.chart = new Chart(canvas, {
        type: "line", data: { labels: d.meses.map(m => mes(m.mes)), datasets: [
          { label: "Preço da farmácia", data: d.meses.map(m => m.preco), borderColor: cores.igual,
            pointBackgroundColor: d.meses.map(m => cores[m.classificacao]), pointRadius: 4, borderWidth: 2.5,
            segment: { borderColor: ctx => corSegmento(ctx, d.meses) }, tension: 0, spanGaps: false },
          { label: "Média das farmácias", data: d.meses.map(m => m.media), borderColor: "#657f99", backgroundColor: "#657f99",
            borderDash: [6, 4], borderWidth: 2, pointRadius: 3, tension: 0, spanGaps: false }
        ] }, options: { responsive: true, maintainAspectRatio: false, animation: false,
          interaction: { mode: "index", intersect: false },
          scales: { y: { title: { display: true, text: "Preço (R$)" }, ticks: { callback: x => dinheiro(x) } } },
          plugins: { legend: { position: "bottom" }, tooltip: { callbacks: {
            title: itens => mes(d.meses[itens[0].dataIndex].mes), label: () => null,
            beforeBody: itens => detalhesMes(d.meses[itens[0].dataIndex])
          } } }
        }
      });
      painel.append(el("p", "history-caption", "Linha da farmácia: verde = abaixo da média; vermelho = acima; cinza = igual ou comparação indisponível. Linha azul tracejada = média. Lacunas não são conectadas."));
    } else if (temPontos) painel.append(el("p", "history-notice", "Gráfico indisponível. Consulte os dados na tabela."));
    const detalhes = el("details", "history-table"); detalhes.append(el("summary", "", "Consultar valores mensais em tabela"));
    const tabela = el("table"); tabela.append(el("caption", "", "Último preço válido de cada farmácia no mês; média com pesos iguais."));
    const head = el("thead"), linha = el("tr");
    ["Mês", "Farmácia", "Média / amostra", "Diferença / posição"].forEach(t => { const th = el("th", "", t); th.scope = "col"; linha.append(th); });
    head.append(linha); tabela.append(head);
    const body = el("tbody");
    d.meses.forEach(m => { const tr = el("tr"); [mes(m.mes) + (m.parcial ? " (parcial)" : ""), dinheiro(m.preco), `${dinheiro(m.media)} / ${m.quantidadeFarmacias}`,
      `${dinheiro(m.diferencaMonetaria)} / ${m.diferencaPercentual === null ? "indisponível" : numero(m.diferencaPercentual) + "%"} · ${textoClasse[m.classificacao]}`].forEach(t => tr.append(el("td", "", t))); body.append(tr); });
    tabela.append(body); detalhes.append(tabela); painel.append(detalhes);
  }
  function criar(oferta, medicamento, consultar) {
    const container = el("div", "offer-history"), botao = el("button", "history-toggle", "▥ Exibir histórico de preços");
    botao.type = "button";
    const painel = el("section", "history-panel"); painel.id = `historico-${++sequencia}`; painel.hidden = true;
    botao.setAttribute("aria-controls", painel.id); botao.setAttribute("aria-expanded", "false");
    painel.setAttribute("aria-label", `Histórico de ${oferta.farmacia.nome}`);
    const estado = { chart: null, ativo: true }; paineis.add(estado);
    const chave = `${medicamento.id}:${oferta.farmaciaId}`;
    async function carregar() {
      if (painel.hidden || !estado.ativo) return;
      painel.replaceChildren(el("p", "", "Carregando histórico...")); painel.setAttribute("aria-busy", "true");
      let entrada;
      try {
        if (!cache.has(chave)) {
          const controller = new AbortController();
          const promise = consultar(medicamento.id, oferta.farmaciaId, controller.signal)
            .then(d => validar(d, medicamento.id, oferta.farmaciaId));
          cache.set(chave, { promise, controller });
        }
        entrada = cache.get(chave);
        const dados = await entrada.promise;
        if (estado.ativo && !painel.hidden) { estado.chart?.destroy(); renderizar(painel, dados, estado); }
      } catch (erro) {
        if (cache.get(chave) === entrada) cache.delete(chave);
        if (estado.ativo && !painel.hidden) {
          const mensagem = el("p", "", "Não foi possível carregar o histórico. Tente novamente."); mensagem.setAttribute("role", "alert");
          const retry = el("button", "secondary-button", "Tentar novamente"); retry.type = "button"; retry.addEventListener("click", carregar);
          painel.replaceChildren(mensagem, retry);
        }
      } finally { if (estado.ativo) painel.setAttribute("aria-busy", "false"); }
    }
    botao.addEventListener("click", () => {
      painel.hidden = !painel.hidden; botao.setAttribute("aria-expanded", String(!painel.hidden));
      botao.textContent = painel.hidden ? "▥ Exibir histórico de preços" : "▥ Ocultar histórico de preços";
      if (painel.hidden) { estado.chart?.destroy(); estado.chart = null; } else void carregar();
    });
    container.append(botao, painel); return container;
  }
  function limpar() {
    paineis.forEach(e => { e.ativo = false; e.chart?.destroy(); }); paineis.clear();
    cache.forEach(e => e.controller.abort()); cache.clear();
  }
  window.addEventListener("pagehide", limpar);
  window.pharmafindHistorico = { criar, limpar, corSegmento };
})();
