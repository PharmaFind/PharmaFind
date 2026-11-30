const API_BASE_URL = "http://localhost:8080/api/v1";

function configurarImagem(imagem, medicamento) {
  const referencia = medicamento.imagemUrl;
  const segura = typeof referencia === "string" && /^assets\/medicamentos\/[a-z0-9-]+\.(svg|webp|png)$/.test(referencia);
  imagem.width = 480;
  imagem.height = 320;
  imagem.alt = `Ilustração de ${medicamento.nome} ${medicamento.dosagem}, ${medicamento.apresentacao}`;
  imagem.onerror = () => { imagem.onerror = null; imagem.src = "medicamento-placeholder.svg"; };
  imagem.src = segura ? referencia : "medicamento-placeholder.svg";
}

const searchForm = document.getElementById("searchForm");
const searchInput = document.getElementById("searchInput");
const searchStep = document.getElementById("searchStep");
const productsGrid = document.getElementById("productsGrid");
const resultsCount = document.getElementById("resultsCount");
const emptyState = document.getElementById("emptyState");
const initialState = document.getElementById("initialState");
const loadingState = document.getElementById("loadingState");
const errorState = document.getElementById("errorState");
const resultsTitle = document.getElementById("resultsTitle");
const comparisonPanel = document.getElementById("comparisonPanel");
const avisoAcademico = document.getElementById("academicNotice");
const avisoAcademicoSlot = document.getElementById("academicNoticeSlot");

let buscaEmAndamento = null;
let buscaAgendada = null;
let comparacaoEmAndamento = null;
let medicamentoSelecionado = null;
let ordenacaoSelecionada = "preco";
let comparisonContent = null;

class ErroApi extends Error {
  constructor(status) {
    super("A API não conseguiu concluir a solicitação.");
    this.status = status;
  }
}

class ErroResposta extends Error {}
class ErroConexao extends Error {}

async function consultarApi(url, opcoes = {}) {
  let resposta;
  try {
    resposta = await fetch(url, {
      ...opcoes,
      signal: AbortSignal.any([opcoes.signal, AbortSignal.timeout(15000)].filter(Boolean))
    });
  } catch (erro) {
    if (erro.name === "AbortError") throw erro;
    throw new ErroConexao(erro.name === "TimeoutError" ? "tempo" : "rede");
  }
  if (!resposta.ok) throw new ErroApi(resposta.status);

  try {
    return await resposta.json();
  } catch (erro) {
    if (erro.name === "AbortError") throw erro;
    if (erro.name === "TimeoutError") throw new ErroConexao("tempo");
    throw new ErroResposta("A API retornou um JSON inválido. Tente novamente.");
  }
}

function mensagemDeErro(erro, acao) {
  if (erro.status === 400) return "A consulta contém dados inválidos. Revise e tente novamente.";
  if (erro.status === 404) return "O medicamento selecionado não foi encontrado. Faça uma nova pesquisa.";
  if (erro.status === 503) return "Os dados estão temporariamente indisponíveis. Tente novamente.";
  if (erro instanceof ErroConexao) {
    if (erro.message === "tempo") return "A consulta demorou mais que o esperado. Tente novamente.";
    return "Não foi possível conectar à API. Verifique se o backend está em execução.";
  }
  if (erro instanceof ErroResposta) return erro.message;
  if (erro instanceof ErroApi) return "A API não conseguiu concluir a solicitação. Tente novamente.";
  return `Não foi possível ${acao}. Tente novamente.`;
}

function objetoValido(valor) {
  return valor !== null && typeof valor === "object" && !Array.isArray(valor);
}

function medicamentoValido(medicamento) {
  return objetoValido(medicamento) && Number.isInteger(medicamento.id) && medicamento.id > 0
    && ["nome", "dosagem", "apresentacao"].every((chave) =>
      typeof medicamento[chave] === "string" && medicamento[chave].trim().length > 0);
}

function validarRespostaBusca(dados) {
  if (!objetoValido(dados) || !Array.isArray(dados.medicamentos)
      || !Number.isInteger(dados.quantidade)
      || dados.quantidade < 0
      || dados.quantidade !== dados.medicamentos.length
      || !dados.medicamentos.every(medicamentoValido)
      || new Set(dados.medicamentos.map((medicamento) => medicamento.id)).size !== dados.quantidade) {
    throw new ErroResposta("A API retornou uma lista de medicamentos incompatível. Tente novamente.");
  }
  return dados.medicamentos;
}

function validarRespostaComparacao(dados, medicamentoId) {
  const resumo = dados && dados.resumo;
  const monetarioValido = (valor) => typeof valor === "number" && Number.isFinite(valor)
    && valor > 0 && valor <= 99999999.99;
  const metricasValidas = objetoValido(resumo)
    && Number.isInteger(resumo.totalOfertas)
    && resumo.totalOfertas >= 0
    && Number.isInteger(resumo.totalDisponiveis)
    && resumo.totalDisponiveis >= 0
    && resumo.totalDisponiveis <= resumo.totalOfertas
    && (resumo.totalDisponiveis === 0
      ? ["menorPreco", "mediaPreco", "economiaPotencial"].every((chave) => resumo[chave] === null)
      : monetarioValido(resumo.menorPreco) && monetarioValido(resumo.mediaPreco)
        && resumo.mediaPreco >= resumo.menorPreco
        && typeof resumo.economiaPotencial === "number" && Number.isFinite(resumo.economiaPotencial)
        && resumo.economiaPotencial >= 0 && resumo.economiaPotencial <= 99999999.99);
  const ofertasValidas = (ofertas) => Array.isArray(ofertas) && ofertas.every((oferta) =>
    objetoValido(oferta)
      && Number.isInteger(oferta.ofertaId) && oferta.ofertaId > 0
      && Number.isInteger(oferta.farmaciaId) && oferta.farmaciaId > 0
      && typeof oferta.disponivel === "boolean"
      && monetarioValido(oferta.preco)
      && objetoValido(oferta.farmacia)
      && typeof oferta.farmacia.nome === "string"
      && typeof oferta.farmacia.endereco === "string"
      && dataAtualizacaoValida(oferta.dataAtualizacao)
      && (oferta.distanciaKm === null
        || (typeof oferta.distanciaKm === "number" && Number.isFinite(oferta.distanciaKm) && oferta.distanciaKm >= 0))
      && typeof oferta.menorPreco === "boolean"
      && horarioValido(oferta.farmacia.horarioAbertura)
      && horarioValido(oferta.farmacia.horarioFechamento));

  const ofertasDisponiveis = dados?.ofertasDisponiveis;
  const ofertasIndisponiveis = dados?.ofertasIndisponiveis;
  const listasConsistentes = ofertasValidas(ofertasDisponiveis)
    && ofertasValidas(ofertasIndisponiveis)
    && ofertasDisponiveis.every((oferta) => oferta.disponivel)
    && ofertasIndisponiveis.every((oferta) => !oferta.disponivel)
    && resumo?.totalOfertas === ofertasDisponiveis.length + ofertasIndisponiveis.length
    && resumo?.totalDisponiveis === ofertasDisponiveis.length
    && ofertasIndisponiveis.every((oferta) => !oferta.menorPreco)
    // Conferir os destaques contra o indicador recebido, sem recalcular o motor de preços.
    && ofertasDisponiveis.every((oferta) => oferta.preco >= resumo.menorPreco
      && oferta.menorPreco === (oferta.preco === resumo.menorPreco))
    && (ofertasDisponiveis.length === 0 || ofertasDisponiveis.some((oferta) => oferta.menorPreco));

  const localizacao = dados?.localizacao;
  const statusLocalizacaoValido = objetoValido(localizacao)
    && ["nao_informada", "nao_mapeado", "calculavel"].includes(localizacao.status)
    && ((localizacao.status === "nao_informada" && localizacao.origem === null)
      || (localizacao.status === "nao_mapeado" && localizacao.origem === "cep")
      || (localizacao.status === "calculavel" && ["cep", "gps"].includes(localizacao.origem)));
  const todasOfertas = listasConsistentes
    ? [...ofertasDisponiveis, ...ofertasIndisponiveis] : [];
  const algumaDistancia = todasOfertas.some((oferta) => oferta.distanciaKm !== null);
  const algumaDistanciaDisponivel = listasConsistentes
    && ofertasDisponiveis.some((oferta) => oferta.distanciaKm !== null);
  const distanciasCoerentes = listasConsistentes
    && (localizacao?.status === "calculavel" || !algumaDistancia);
  const ordenacaoEsperada = dados?.ordenacaoSolicitada === "distancia"
    && localizacao?.status === "calculavel" && algumaDistanciaDisponivel
    ? "distancia" : "preco";
  const ordenacaoCoerente = dados?.ordenacaoAplicada === ordenacaoEsperada
    && (dados?.ordenacaoAplicada !== "distancia"
      || ofertasDisponiveis.every((oferta, indice) => indice === 0
        || compararDistancias(ofertasDisponiveis[indice - 1], oferta) <= 0));

  if (!objetoValido(dados) || !medicamentoValido(dados.medicamento) || dados.medicamento.id !== medicamentoId
      || !metricasValidas
      || !listasConsistentes
      || !Array.isArray(dados.avisos)
      || !dados.avisos.every((aviso) => typeof aviso === "string")
      || !["preco", "distancia"].includes(dados.ordenacaoSolicitada)
      || !["preco", "distancia"].includes(dados.ordenacaoAplicada)
      || !statusLocalizacaoValido
      || !distanciasCoerentes
      || !ordenacaoCoerente) {
    throw new ErroResposta("A API retornou uma comparação incompatível. Tente novamente.");
  }
  const ofertas = todasOfertas;
  if (["ofertaId", "farmaciaId"].some((chave) =>
    new Set(ofertas.map((oferta) => oferta[chave])).size !== ofertas.length)) {
    throw new ErroResposta("A API retornou ofertas duplicadas. Tente novamente.");
  }
  return dados;
}

function horarioValido(valor) {
  return valor === null || (typeof valor === "string" && /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(valor));
}

function dataAtualizacaoValida(valor) {
  if (valor === null) return true;
  if (typeof valor !== "string"
      || !/^\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d{1,9})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$/.test(valor)) return false;
  const dia = new Date(`${valor.slice(0, 10)}T00:00:00Z`);
  return !Number.isNaN(dia.getTime()) && dia.toISOString().slice(0, 10) === valor.slice(0, 10)
    && !Number.isNaN(new Date(valor).getTime());
}

function compararDistancias(a, b) {
  if (a.distanciaKm !== b.distanciaKm) {
    if (a.distanciaKm === null) return 1;
    if (b.distanciaKm === null) return -1;
    return a.distanciaKm - b.distanciaKm;
  }
  return a.farmaciaId - b.farmaciaId || a.ofertaId - b.ofertaId;
}

function ofertaMaisProxima(ofertas) {
  return ofertas.filter((oferta) => oferta.distanciaKm !== null)
    .sort(compararDistancias)[0] || null;
}

function formatarPreco(valor) {
  if (valor === null) return "Não calculável";
  if (typeof valor !== "number" || !Number.isFinite(valor)) {
    throw new Error("A API retornou um preço inválido.");
  }
  return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function formatarDistancia(valor) {
  if (valor === null) return null;
  if (typeof valor !== "number" || !Number.isFinite(valor) || valor < 0) {
    throw new Error("A API retornou uma distância inválida.");
  }
  return `${valor.toFixed(2).replace(".", ",")} km em linha reta`;
}

function formatarDataAtualizacao(valor) {
  if (valor === null) return "Data de atualização não disponível";
  const data = new Date(valor);
  if (!dataAtualizacaoValida(valor)) {
    throw new ErroResposta("A API retornou uma data de atualização inválida.");
  }
  return `Atualizado em ${data.toLocaleString("pt-BR", {
    timeZone: "America/Sao_Paulo",
    dateStyle: "short",
    timeStyle: "short"
  })}`;
}

function formatarHorarioFarmacia(abertura, fechamento) {
  if (!horarioValido(abertura) || !horarioValido(fechamento)) {
    throw new ErroResposta("A API retornou um horário inválido.");
  }
  if (abertura && fechamento) return `Horário: ${abertura} às ${fechamento}`;
  if (abertura) return `Horário: abre às ${abertura}`;
  if (fechamento) return `Horário: fecha às ${fechamento}`;
  return "Horário não informado";
}

function criarElemento(tag, classe, texto) {
  const elemento = document.createElement(tag);
  if (classe) elemento.className = classe;
  if (texto !== undefined) elemento.textContent = texto;
  return elemento;
}

function cancelarBusca() {
  if (buscaEmAndamento) {
    buscaEmAndamento.abort();
    buscaEmAndamento = null;
  }
}

function cancelarComparacao() {
  if (comparacaoEmAndamento) {
    comparacaoEmAndamento.abort();
    comparacaoEmAndamento = null;
  }
}

function limparSelecao() {
  if (avisoAcademico && avisoAcademicoSlot) avisoAcademicoSlot.append(avisoAcademico);
  window.pharmafindHistorico?.limpar();
  cancelarComparacao();
  medicamentoSelecionado = null;
  ordenacaoSelecionada = "preco";
  comparisonPanel.hidden = true;
  comparisonPanel.setAttribute("aria-busy", "false");
  comparisonPanel.replaceChildren();
  comparisonContent = null;
  searchStep.hidden = false;
}

async function atualizarProdutos() {
  cancelarBusca();
  const termo = searchInput.value.trim().slice(0, 100);
  productsGrid.replaceChildren();
  initialState.hidden = Boolean(termo);
  emptyState.hidden = true;
  loadingState.hidden = true;
  errorState.hidden = true;
  searchStep.setAttribute("aria-busy", "false");
  resultsTitle.textContent = termo ? "Apresentações encontradas" : "Pesquisa de medicamentos";
  resultsCount.textContent = "";
  if (!termo) return;

  const controller = new AbortController();
  buscaEmAndamento = controller;
  loadingState.hidden = false;
  searchStep.setAttribute("aria-busy", "true");

  try {
    const dados = await consultarApi(
      `${API_BASE_URL}/medicamentos?termo=${encodeURIComponent(termo)}`,
      { signal: controller.signal }
    );
    if (buscaEmAndamento !== controller) return;

    const resultados = validarRespostaBusca(dados);
    resultados.forEach((medicamento) => {
      const card = document.createElement("article");
      card.className = "product-card";

      const imagem = document.createElement("img");
      configurarImagem(imagem, medicamento);
      imagem.loading = "lazy";

      const conteudo = document.createElement("div");
      conteudo.className = "product-content";
      conteudo.append(
        criarElemento("h3", "", medicamento.nome),
        criarElemento("p", "product-description", medicamento.dosagem),
        criarElemento("p", "product-description", medicamento.apresentacao)
      );

      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "offer-button";
      botao.textContent = "Ver ofertas";
      botao.setAttribute("aria-label", `Ver ofertas de ${medicamento.nome} ${medicamento.dosagem}, ${medicamento.apresentacao}`);
      botao.addEventListener("click", () => selecionarMedicamento(medicamento));
      conteudo.appendChild(botao);

      card.append(imagem, conteudo);
      productsGrid.appendChild(card);
    });

    resultsCount.textContent = `${resultados.length} ${resultados.length === 1 ? "apresentação" : "apresentações"}`;
    emptyState.hidden = resultados.length !== 0;
    emptyState.textContent = "Nenhum medicamento encontrado. Confira o nome ou tente outro termo.";
  } catch (erro) {
    if (erro.name === "AbortError" || buscaEmAndamento !== controller) return;
    errorState.textContent = mensagemDeErro(erro, "consultar os medicamentos");
    errorState.hidden = false;
  } finally {
    if (buscaEmAndamento === controller) {
      buscaEmAndamento = null;
      loadingState.hidden = true;
      searchStep.setAttribute("aria-busy", "false");
    }
  }
}

function pesquisarNovamente(event) {
  event.preventDefault();
  window.clearTimeout(buscaAgendada);
  limparSelecao();
  void atualizarProdutos();
}

function criarCabecalhoComparacao(medicamento) {
  const cabecalho = document.createElement("div");
  cabecalho.className = "comparison-header";

  const identificacao = document.createElement("div");
  const imagem = document.createElement("img");
  imagem.className = "comparison-medicine-image";
  configurarImagem(imagem, medicamento);
  identificacao.append(imagem);
  const titulo = criarElemento("h2", "", `Ofertas — ${medicamento.nome} ${medicamento.dosagem}`);
  titulo.id = "comparisonTitle";
  identificacao.append(titulo, criarElemento("p", "", medicamento.apresentacao));

  const voltar = document.createElement("button");
  voltar.type = "button";
  voltar.className = "secondary-button";
  voltar.textContent = "Voltar à pesquisa";
  voltar.addEventListener("click", () => {
    limparSelecao();
    searchInput.focus();
  });
  cabecalho.append(identificacao, voltar);
  return cabecalho;
}

function criarControlesComparacao(medicamento) {
  const controles = document.createElement("div");
  controles.className = "comparison-toolbar";

  const rotulo = document.createElement("label");
  rotulo.htmlFor = "ordenacaoOfertas";
  rotulo.textContent = "Ordenar ofertas";

  const seletor = document.createElement("select");
  seletor.id = "ordenacaoOfertas";
  seletor.setAttribute("aria-describedby", "avisoOrdenacao");
  [
    ["preco", "Menor preço"],
    ["distancia", "Distância em linha reta"]
  ].forEach(([valor, texto]) => {
    const opcao = document.createElement("option");
    opcao.value = valor;
    opcao.textContent = texto;
    seletor.appendChild(opcao);
  });
  seletor.value = ordenacaoSelecionada;
  seletor.addEventListener("change", () => {
    ordenacaoSelecionada = seletor.value;
    void consultarComparacao(medicamento);
  });

  rotulo.appendChild(seletor);
  controles.appendChild(rotulo);
  controles.appendChild(criarElemento("p", "sort-help", "A API informa a ordenação realmente aplicada."));
  controles.lastChild.id = "avisoOrdenacao";
  return controles;
}

function prepararPainelComparacao(medicamento) {
  comparisonContent = criarElemento("div", "comparison-content");
  comparisonPanel.replaceChildren(
    criarCabecalhoComparacao(medicamento),
    criarControlesComparacao(medicamento),
    comparisonContent
  );
}

function adicionarResumo(resumo) {
  const titulo = criarElemento("h3", "summary-title", "Resumo de preços");
  const grade = document.createElement("div");
  grade.className = "summary-grid";

  [
    ["Ofertas cadastradas", String(resumo.totalOfertas), false, "count"],
    ["Ofertas disponíveis", String(resumo.totalDisponiveis), false, "count"],
    ["Menor preço", formatarPreco(resumo.menorPreco), true, resumo.menorPreco === null ? "neutral" : "best"],
    ["Média", formatarPreco(resumo.mediaPreco), true, "average"],
    ["Economia potencial", formatarPreco(resumo.economiaPotencial), true,
      resumo.economiaPotencial === null || resumo.economiaPotencial === 0 ? "neutral" : "savings"]
  ].forEach(([rotulo, valor, monetario, estilo]) => {
    const cartao = document.createElement("article");
    cartao.className = `offer-card summary-card summary-${estilo}`;
    cartao.append(
      criarElemento("h3", "", rotulo),
      criarElemento("p", monetario ? "product-price" : "", valor)
    );
    grade.appendChild(cartao);
  });
  comparisonContent.append(titulo, grade);
  if (avisoAcademico) comparisonContent.append(avisoAcademico);
}

function criarCartaoOferta(oferta, maisProxima) {
  const card = document.createElement("article");
  card.className = `offer-card${oferta.disponivel ? "" : " unavailable"}`;
  if (oferta.menorPreco && oferta.disponivel) card.classList.add("best-offer");

  const dados = document.createElement("div");
  dados.append(
    criarElemento("h3", "", oferta.farmacia.nome),
    criarElemento("p", "product-description", oferta.farmacia.endereco),
    criarElemento("p", "availability", oferta.disponivel ? "Disponível" : "Indisponível"),
    criarElemento("p", "product-description",
      formatarHorarioFarmacia(oferta.farmacia.horarioAbertura, oferta.farmacia.horarioFechamento)),
    criarElemento("p", "product-description", formatarDataAtualizacao(oferta.dataAtualizacao))
  );
  const distancia = formatarDistancia(oferta.distanciaKm);
  if (distancia) {
    dados.appendChild(criarElemento("p", "product-description", distancia));
  }
  if (oferta.menorPreco && oferta.disponivel) {
    dados.appendChild(criarElemento("p", "best-price-badge", "Menor preço"));
  }
  if (maisProxima) {
    dados.appendChild(criarElemento("p", "nearest-badge", "Farmácia mais próxima"));
  }

  card.append(dados, criarElemento("strong", "product-price", formatarPreco(oferta.preco)));
  if (window.pharmafindHistorico && medicamentoSelecionado) {
    card.append(window.pharmafindHistorico.criar(oferta, medicamentoSelecionado, (id, farmaciaId, signal) =>
      consultarApi(`${API_BASE_URL}/medicamentos/${id}/historico?farmaciaId=${farmaciaId}`, { signal })));
  }
  return card;
}

function adicionarListaOfertas(titulo, ofertas, classe, ofertaMaisProximaId = null) {
  if (!ofertas.length) return;
  const secao = document.createElement("section");
  secao.className = "comparison-offers";
  secao.appendChild(criarElemento("h3", "offers-section-title", titulo));

  const lista = document.createElement("div");
  lista.className = `offers-list ${classe}`;
  ofertas.forEach((oferta) => lista.appendChild(criarCartaoOferta(
    oferta,
    oferta.ofertaId === ofertaMaisProximaId
  )));
  secao.appendChild(lista);
  comparisonContent.appendChild(secao);
}

function renderizarComparacao(dados, medicamento) {
  comparisonContent.replaceChildren();
  adicionarResumo(dados.resumo);

  const avisosComplementares = dados.avisos.filter(aviso => !avisoAcademico
    || aviso !== "Ofertas demonstrativas: farmácias e preços fictícios.");
  if (avisosComplementares.length) {
    const avisos = document.createElement("ul");
    avisos.className = "api-notices";
    avisosComplementares.forEach((aviso) => avisos.appendChild(criarElemento("li", "", aviso)));
    comparisonContent.appendChild(avisos);
  }

  if (dados.ordenacaoSolicitada !== dados.ordenacaoAplicada) {
    const aplicada = dados.ordenacaoAplicada === "preco" ? "menor preço" : "distância";
    comparisonContent.appendChild(
      criarElemento("p", "sort-applied", `Ordenação aplicada: ${aplicada}.`)
    );
  }

  if (dados.ofertasDisponiveis.length === 0 && dados.ofertasIndisponiveis.length === 0) {
    comparisonContent.appendChild(criarElemento("p", "empty-message", "Nenhuma oferta cadastrada."));
    return;
  }
  if (dados.ofertasDisponiveis.length === 0) {
    comparisonContent.appendChild(criarElemento("p", "empty-message", "Nenhuma oferta disponível."));
  }

  const maisProxima = ofertaMaisProxima(dados.ofertasDisponiveis);
  adicionarListaOfertas("Ofertas disponíveis", dados.ofertasDisponiveis, "available-offers",
    maisProxima?.ofertaId ?? null);
  adicionarListaOfertas("Ofertas indisponíveis", dados.ofertasIndisponiveis, "unavailable-offers");
}

async function consultarComparacao(medicamento) {
  if (avisoAcademico && avisoAcademicoSlot) avisoAcademicoSlot.append(avisoAcademico);
  window.pharmafindHistorico?.limpar();
  cancelarComparacao();
  const controller = new AbortController();
  comparacaoEmAndamento = controller;
  medicamentoSelecionado = medicamento;
  comparisonPanel.hidden = false;
  comparisonPanel.setAttribute("aria-busy", "true");
  comparisonContent.replaceChildren(criarElemento("p", "empty-message comparison-loading", "Consultando ofertas..."));

  try {
    const dados = await consultarApi(
      `${API_BASE_URL}/medicamentos/${encodeURIComponent(medicamento.id)}/comparacao`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ordenacao: ordenacaoSelecionada,
          localizacao: window.pharmafindLocalizacao || null
        }),
        signal: controller.signal
      }
    );
    if (comparacaoEmAndamento !== controller
        || String(medicamentoSelecionado?.id) !== String(medicamento.id)) return;

    renderizarComparacao(validarRespostaComparacao(dados, medicamento.id), medicamento);
  } catch (erro) {
    if (erro.name === "AbortError" || comparacaoEmAndamento !== controller) return;
    comparisonContent.replaceChildren(
      criarElemento("p", "empty-message query-error", mensagemDeErro(erro, "consultar as ofertas"))
    );
  } finally {
    if (comparacaoEmAndamento === controller) {
      comparacaoEmAndamento = null;
      comparisonPanel.setAttribute("aria-busy", "false");
    }
  }
}

function selecionarMedicamento(medicamento) {
  window.clearTimeout(buscaAgendada);
  cancelarBusca();
  searchStep.hidden = true;
  comparisonPanel.hidden = false;
  ordenacaoSelecionada = "preco";
  prepararPainelComparacao(medicamento);
  comparisonPanel.focus();
  void consultarComparacao(medicamento);
}

function pesquisarAoDigitar() {
  window.clearTimeout(buscaAgendada);
  cancelarBusca();
  limparSelecao();

  const termo = searchInput.value.trim();
  productsGrid.replaceChildren();
  resultsCount.textContent = "";
  errorState.hidden = true;
  emptyState.hidden = true;
  initialState.hidden = Boolean(termo);

  if (!termo) {
    void atualizarProdutos();
    return;
  }

  loadingState.hidden = false;
  searchStep.setAttribute("aria-busy", "true");
  buscaAgendada = window.setTimeout(() => {
    void atualizarProdutos();
  }, 250);
}

if (searchForm) searchForm.addEventListener("submit", pesquisarNovamente);
if (searchInput) searchInput.addEventListener("input", pesquisarAoDigitar);

window.addEventListener("pharmafind-location-change", () => {
  if (medicamentoSelecionado) {
    void consultarComparacao(medicamentoSelecionado);
  }
});

const termoInicial = new URLSearchParams(window.location.search).get("termo");
if (termoInicial && searchInput) searchInput.value = termoInicial.trim().slice(0, 100);
void atualizarProdutos();
