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
  function icone(tipo, classe = "") {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none"); svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.8"); svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round"); svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false"); svg.setAttribute("class", `history-icon ${classe}`);
    const caminhos = {
      grafico: "M4 4v16h16M8 14l4-5 4 3 4-6",
      chevron: "m6 9 6 6 6-6",
      queda: "M12 4v16m-6-6 6 6 6-6",
      alta: "M12 20V4m-6 6 6-6 6 6",
      igual: "M5 9h14M5 15h14",
      minimo: "M6 5h12v5a6 6 0 0 1-12 0V5Zm6 11v4m-4 0h8M6 7H3v3a4 4 0 0 0 4 4m11-7h3v3a4 4 0 0 1-4 4"
    };
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", caminhos[tipo] || caminhos.igual); svg.append(path); return svg;
  }
  function mesCurto(valor, ano = false) {
    const data = new Date(`${valor}-15T12:00:00`);
    const nome = data.toLocaleDateString("pt-BR", { month: "short" }).replaceAll(".", "");
    return ano ? [nome, String(data.getFullYear())] : nome;
  }
  function amostra(quantidade) {
    return `${quantidade} ${quantidade === 1 ? "farmácia" : "farmácias"}`;
  }
  function posicao(classe) {
    return { abaixo: "Abaixo da média", acima: "Acima da média", igual: "Na média", indisponivel: "Sem comparação" }[classe];
  }
  function etiqueta(classe) {
    return el("span", `history-position history-position-${classe}`, posicao(classe));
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
    if (!v || v.diferencaPercentual === null) {
      box.classList.add("history-indisponivel");
      box.append(el("strong", "history-indicator-value", "—"), el("p", "history-indicator-note", "Comparação indisponível"));
      return box;
    }
    const favoravel = ["queda", "abaixo"].includes(v.classificacao);
    const desfavoravel = ["alta", "acima"].includes(v.classificacao);
    box.classList.add(`history-${v.classificacao}`);
    const valor = el("strong", "history-indicator-value");
    valor.append(icone(favoravel ? "queda" : desfavoravel ? "alta" : "igual"),
      el("span", "", `${numero(Math.abs(v.diferencaPercentual))}%`));
    const contexto = { queda: "de redução", alta: "de aumento", abaixo: "abaixo da média", acima: "acima da média", igual: "Sem alteração" }[v.classificacao];
    box.append(valor, el("span", "history-indicator-trend", contexto),
      el("p", "history-indicator-note", v.classificacao === "igual" ? "Mesmo preço de referência" :
        `${dinheiro(Math.abs(v.diferencaMonetaria))} ${favoravel ? "mais barato" : "mais caro"}`));
    if (v.mesInicial) box.append(el("p", "history-indicator-period", `${mesCurto(v.mesInicial)} → ${mesCurto(v.mesFinal)}`));
    return box;
  }
  function tooltipExterno(container, meses) {
    const tooltip = el("div", "history-tooltip"); tooltip.hidden = true;
    tooltip.setAttribute("aria-hidden", "true"); container.append(tooltip);
    return ({ chart, tooltip: modelo }) => {
      if (!modelo.opacity || !modelo.dataPoints?.length) { tooltip.hidden = true; return; }
      const m = meses[modelo.dataPoints[0].dataIndex];
      tooltip.replaceChildren(el("strong", "history-tooltip-title", mes(m.mes) + (m.parcial ? " · parcial" : "")));
      const lista = el("dl");
      [["Farmácia", dinheiro(m.preco), ""], ["Média", dinheiro(m.media), ""],
        ["Diferença", dinheiro(m.diferencaMonetaria), `history-text-${m.classificacao}`],
        ["Percentual", m.diferencaPercentual === null ? "Indisponível" : `${numero(m.diferencaPercentual)}%`, `history-text-${m.classificacao}`]
      ].forEach(([rotulo, valor, classe]) => {
        const linha = el("div"); linha.append(el("dt", "", rotulo), el("dd", classe, valor)); lista.append(linha);
      });
      tooltip.append(lista, etiqueta(m.classificacao),
        el("p", "", `${amostra(m.quantidadeFarmacias)} na amostra${m.quantidadeFarmacias === 1 ? " · amostra única" : ""}`));
      tooltip.hidden = false;
      const largura = tooltip.offsetWidth, altura = tooltip.offsetHeight;
      tooltip.style.left = `${Math.max(0, Math.min(modelo.caretX - largura / 2, chart.width - largura))}px`;
      tooltip.style.top = `${Math.max(0, Math.min(modelo.caretY - altura - 12, chart.height - altura))}px`;
    };
  }
  function legenda() {
    const lista = el("ul", "history-legend"); lista.setAttribute("aria-label", "Legenda do gráfico");
    [["abaixo", "Abaixo da média"], ["acima", "Acima da média"], ["igual", "Igual / sem comparação"], ["media", "Média das farmácias"]]
      .forEach(([classe, texto]) => {
        const item = el("li"), linha = el("span", `history-line history-line-${classe}`);
        linha.setAttribute("aria-hidden", "true"); item.append(linha, el("span", "", texto)); lista.append(item);
      });
    return lista;
  }
  function tabelaMensal(d) {
    const detalhes = el("details", "history-table");
    const sumario = el("summary");
    const rotulo = el("span"); rotulo.append(icone("grafico"), el("span", "", "Valores mensais"));
    sumario.append(rotulo, icone("chevron", "history-chevron")); detalhes.append(sumario);
    detalhes.append(el("p", "history-table-help", "Último preço de cada farmácia no mês. A média considera apenas esta demonstração."));
    const regiao = el("div", "history-table-scroll");
    regiao.tabIndex = 0; regiao.setAttribute("role", "region"); regiao.setAttribute("aria-label", "Valores mensais; role horizontalmente para consultar todas as colunas");
    const tabela = el("table"); tabela.append(el("caption", "history-sr-only", "Preços, diferenças e amostra por mês. Valores ausentes são indisponíveis."));
    const head = el("thead"), linha = el("tr");
    ["Mês", "Preço da farmácia", "Média das farmácias", "Diferença (R$)", "Diferença (%)", "Posição"].forEach(t => {
      const th = el("th", "", t); th.scope = "col"; linha.append(th);
    }); head.append(linha); tabela.append(head);
    const body = el("tbody");
    d.meses.forEach((m, i) => {
      const tr = el("tr", i === d.meses.length - 1 ? "history-current-month" : "");
      const data = el("th"); data.scope = "row";
      data.append(el("strong", "", mes(m.mes)));
      if (i === d.meses.length - 1) data.append(el("span", "history-month-badge", m.parcial ? "Mês parcial" : "Mais recente"));
      const preco = el("td", "history-money", dinheiro(m.preco));
      const media = el("td", "history-money"); media.append(el("strong", "", dinheiro(m.media)), el("span", "history-sample", amostra(m.quantidadeFarmacias)));
      const diferenca = el("td", `history-money history-text-${m.classificacao}`, dinheiro(m.diferencaMonetaria));
      const percentual = el("td", `history-money history-text-${m.classificacao}`, m.diferencaPercentual === null ? "Indisponível" : `${numero(m.diferencaPercentual)}%`);
      const classe = el("td"); classe.append(etiqueta(m.classificacao));
      tr.append(data, preco, media, diferenca, percentual, classe); body.append(tr);
    });
    tabela.append(body); regiao.append(tabela); detalhes.append(regiao, el("p", "history-mobile-hint", "Deslize a tabela para consultar todos os valores."));
    return detalhes;
  }
  function renderizar(painel, d, estado) {
    const cabecalho = el("div", "history-header"), titulo = el("div", "history-heading");
    const simbolo = el("span", "history-heading-icon"); simbolo.append(icone("grafico"));
    titulo.append(el("h3", "", "Histórico de preços"), el("p", "history-medicine", `${d.medicamento.nome} ${d.medicamento.dosagem} · ${d.medicamento.apresentacao}`));
    cabecalho.append(simbolo, titulo);
    const meta = el("div", "history-meta");
    const primeiroMes = d.meses[0].mes, ultimoMes = d.meses[5].mes;
    const periodo = primeiroMes.slice(0, 4) === ultimoMes.slice(0, 4)
      ? `${mesCurto(primeiroMes)} — ${mesCurto(ultimoMes)} de ${ultimoMes.slice(0, 4)}`
      : `${mes(primeiroMes)} — ${mes(ultimoMes)}`;
    meta.append(el("span", "history-period", `${periodo}${d.meses[5].parcial ? " · mês atual parcial" : ""}`), el("span", "history-demo-badge", "Dados demonstrativos"));
    painel.replaceChildren(cabecalho, meta);
    if (d.status !== "disponivel") painel.append(el("p", "history-notice", d.status === "vazio"
      ? "Esta farmácia não possui histórico no período. A média pode ter dados de outras farmácias."
      : "Histórico insuficiente para a variação no período: apenas um mês registrado."));
    const indicadores = el("div", "history-indicators");
    const minimo = el("div", "history-indicator history-minimum"); minimo.append(el("h4", "", "Menor preço registrado"));
    const menor = d.indicadores.menorPreco;
    const valorMinimo = el("strong", "history-indicator-value"); valorMinimo.append(icone("minimo"), el("span", "", menor ? dinheiro(menor.preco) : "—")); minimo.append(valorMinimo);
    if (menor) minimo.append(el("span", "history-indicator-trend", "no período"), el("p", "history-indicator-note", new Date(menor.data + "T12:00:00").toLocaleDateString("pt-BR")), el("p", "history-indicator-period", "Inclui registros diários"));
    else minimo.append(el("p", "history-indicator-note", "Nenhum registro no período"));
    indicadores.append(indicador("Variação no último mês", d.indicadores.ultimoMes), indicador("Variação no período", d.indicadores.periodo), minimo,
      indicador("Diferença para a média atual", d.indicadores.diferencaMedia));
    painel.append(indicadores);
    const temPontos = d.meses.some(m => m.preco !== null || m.media !== null);
    if (temPontos && typeof Chart !== "undefined") {
      const bloco = el("div", "history-chart-panel");
      const topo = el("div", "history-chart-heading"); topo.append(el("h4", "", "Evolução mensal"), el("span", "", "Preço em reais"));
      const area = el("div", "history-chart"); const canvas = el("canvas");
      canvas.setAttribute("role", "img"); canvas.setAttribute("aria-label", "Evolução mensal de preços da farmácia e média. Valores disponíveis na tabela abaixo.");
      area.append(canvas); bloco.append(topo, area, legenda()); painel.append(bloco);
      const anosDiferentes = d.meses[0].mes.slice(0, 4) !== d.meses[5].mes.slice(0, 4);
      const fonte = getComputedStyle(painel).fontFamily;
      const superficie = { id: "pharmafind-superficie", beforeDraw(chart) {
        const { ctx, chartArea } = chart;
        if (!chartArea) return;
        ctx.save(); ctx.fillStyle = "#eaf1f9";
        ctx.fillRect(chartArea.left, chartArea.top, chartArea.width, chartArea.height); ctx.restore();
      } };
      estado.chart = new Chart(canvas, {
        type: "line", plugins: [superficie], data: { labels: d.meses.map(m => mesCurto(m.mes, anosDiferentes)), datasets: [
          { label: "Preço da farmácia", data: d.meses.map(m => m.preco), borderColor: cores.igual,
            pointBackgroundColor: d.meses.map(m => cores[m.classificacao]), pointBorderColor: "#fff", pointBorderWidth: 2, pointRadius: 4, pointHoverRadius: 7, pointHoverBorderWidth: 3, borderWidth: 3,
            segment: { borderColor: ctx => corSegmento(ctx, d.meses) }, tension: 0, spanGaps: false },
          { label: "Média das farmácias", data: d.meses.map(m => m.media), borderColor: "#657f99", backgroundColor: "#657f99",
            borderDash: [6, 4], borderWidth: 1.8, pointRadius: 2.5, pointHoverRadius: 5, tension: 0, spanGaps: false }
        ] }, options: { responsive: true, maintainAspectRatio: false, animation: false,
          interaction: { mode: "index", intersect: false },
          layout: { padding: { top: 12, right: 8 } },
          scales: {
            x: { grid: { display: false }, border: { display: false }, ticks: { color: "#526477", font: { family: fonte, size: 12 }, maxRotation: 0, autoSkip: false } },
            y: { border: { display: false }, grid: { color: "#d2deec", drawTicks: false }, ticks: { padding: 10, maxTicksLimit: 5, color: "#526477", font: { family: fonte, size: 11 }, callback: x => dinheiro(x) } }
          },
          plugins: { legend: { display: false }, tooltip: { enabled: false, external: tooltipExterno(area, d.meses), callbacks: {
            title: itens => mes(d.meses[itens[0].dataIndex].mes), label: () => null,
            beforeBody: itens => detalhesMes(d.meses[itens[0].dataIndex])
          } } }
        }
      });
    } else if (temPontos) painel.append(el("p", "history-notice", "Gráfico indisponível. Consulte os dados na tabela."));
    painel.append(tabelaMensal(d), el("p", "history-footnote", "Cada ponto mostra o último preço do mês. A média dá o mesmo peso a cada farmácia. Meses sem registros ficam sem ligação."));
  }
  function criar(oferta, medicamento, consultar) {
    const container = el("div", "offer-history"), botao = el("button", "history-toggle");
    const textoBotao = el("span", "", "Exibir histórico de preços");
    botao.append(icone("grafico"), textoBotao, icone("chevron", "history-chevron"));
    botao.type = "button";
    const painel = el("section", "history-panel"); painel.id = `historico-${++sequencia}`; painel.hidden = true;
    botao.setAttribute("aria-controls", painel.id); botao.setAttribute("aria-expanded", "false");
    painel.setAttribute("aria-label", `Histórico de ${oferta.farmacia.nome}`);
    const estado = { chart: null, ativo: true }; paineis.add(estado);
    const chave = `${medicamento.id}:${oferta.farmaciaId}`;
    async function carregar() {
      if (painel.hidden || !estado.ativo) return;
      const carregando = el("div", "history-loading"); carregando.setAttribute("role", "status");
      carregando.append(el("span", "history-loading-dot"), el("span", "", "Carregando histórico..."));
      painel.replaceChildren(carregando); painel.setAttribute("aria-busy", "true");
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
          const erro = el("div", "history-error"); erro.append(mensagem, retry); painel.replaceChildren(erro);
        }
      } finally { if (estado.ativo) painel.setAttribute("aria-busy", "false"); }
    }
    botao.addEventListener("click", () => {
      painel.hidden = !painel.hidden; botao.setAttribute("aria-expanded", String(!painel.hidden));
      textoBotao.textContent = painel.hidden ? "Exibir histórico de preços" : "Ocultar histórico de preços";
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
