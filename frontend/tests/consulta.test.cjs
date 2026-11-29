// Regressões do contrato recebido; os cálculos oficiais continuam no Java.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = process.env.CONSULTA_SOURCE || path.join(__dirname, '../consulta.js');
const elements = new Map();
const context = vm.createContext({
  document: { getElementById(id) {
    if (!elements.has(id)) elements.set(id, { value: '', replaceChildren() {}, setAttribute() {}, addEventListener() {} });
    return elements.get(id);
  } },
  window: { location: { search: '' }, addEventListener() {} }, URLSearchParams, AbortController, AbortSignal,
  fetch() { throw new Error('Rede não esperada nestes testes de contrato'); }
});
vm.runInContext(fs.readFileSync(source, 'utf8'), context);
const run = (expression) => vm.runInContext(expression, context);
function fixture() {
  const offer = (id, price, available) => ({ ofertaId: id, farmaciaId: id, preco: price,
    disponivel: available, menorPreco: available && price === 8.99, distanciaKm: null,
    dataAtualizacao: '2026-11-12T12:00:00Z',
    farmacia: { nome: 'Fixture', endereco: 'Fictício', horarioAbertura: '08:00', horarioFechamento: '20:00' } });
  return { medicamento: { id: 1001, nome: 'Dipirona', dosagem: '500 mg', apresentacao: '20 comprimidos' },
    resumo: { totalOfertas: 3, totalDisponiveis: 2, menorPreco: 8.99, mediaPreco: 9.99, economiaPotencial: 2 },
    ofertasDisponiveis: [offer(1, 8.99, true), offer(2, 10.99, true)],
    ofertasIndisponiveis: [offer(3, 7.5, false)], avisos: [],
    localizacao: { origem: null, status: 'nao_informada' }, ordenacaoSolicitada: 'preco', ordenacaoAplicada: 'preco' };
}
function validate(data) {
  context.payload = data;
  return run('validarRespostaComparacao(payload, 1001)');
}
test('comparação válida preserva os indicadores recebidos', () => assert.equal(validate(fixture()).resumo.mediaPreco, 9.99));
const invalid = {
  'preço disponível nulo': d => { d.ofertasDisponiveis[0].preco = null; },
  'preço indisponível nulo': d => { d.ofertasIndisponiveis[0].preco = null; },
  'preço disponível negativo': d => { d.ofertasDisponiveis[0].preco = -1; },
  'preço indisponível negativo': d => { d.ofertasIndisponiveis[0].preco = -1; },
  'preço zero': d => { d.ofertasDisponiveis[0].preco = 0; },
  'preço texto': d => { d.ofertasDisponiveis[0].preco = '8.99'; },
  'preço fora de DECIMAL(10,2)': d => { d.ofertasDisponiveis[0].preco = 100000000; },
  'total fracionário': d => { d.resumo.totalOfertas = 3.5; },
  'total negativo': d => { d.resumo.totalOfertas = -1; },
  'total incoerente': d => { d.resumo.totalOfertas = 4; },
  'disponíveis incoerentes': d => { d.resumo.totalDisponiveis = 1; },
  'ofertaId duplicado entre listas': d => { d.ofertasIndisponiveis[0].ofertaId = 1; },
  'farmácia duplicada para o mesmo medicamento': d => { d.ofertasIndisponiveis[0].farmaciaId = 1; },
  'lista disponível objeto': d => { d.ofertasDisponiveis = {}; },
  'lista indisponível texto': d => { d.ofertasIndisponiveis = 'inválida'; },
  'elemento nulo': d => { d.ofertasDisponiveis[0] = null; },
  'farmácia ausente': d => { delete d.ofertasDisponiveis[0].farmacia; },
  'resumo nulo': d => { d.resumo = null; },
  'disponibilidade trocada': d => { d.ofertasDisponiveis[0].disponivel = false; },
  'indisponível com destaque': d => { d.ofertasIndisponiveis[0].menorPreco = true; },
  'disponível com destaque incorreto': d => { d.ofertasDisponiveis[1].menorPreco = true; },
  'destaque ausente no menor preço informado': d => { d.ofertasDisponiveis[0].menorPreco = false; },
  'indicador nulo com elegíveis': d => { d.resumo.mediaPreco = null; },
  'economia negativa': d => { d.resumo.economiaPotencial = -1; },
  'menor preço zero': d => { d.resumo.menorPreco = 0; },
  'hora 99:99': d => { d.ofertasDisponiveis[0].farmacia.horarioAbertura = '99:99'; },
  'hora 24:00': d => { d.ofertasDisponiveis[0].farmacia.horarioFechamento = '24:00'; },
  'minuto 60': d => { d.ofertasDisponiveis[0].farmacia.horarioAbertura = '10:60'; },
  'data impossível normalizada pelo Date': d => { d.ofertasDisponiveis[0].dataAtualizacao = '2026-02-30T12:00:00Z'; },
  'data sem offset': d => { d.ofertasDisponiveis[0].dataAtualizacao = '2026-11-12T12:00:00'; },
  'data inválida': d => { d.ofertasDisponiveis[0].dataAtualizacao = 'inválida'; },
  'medicamento de outra apresentação': d => { d.medicamento.id = 1002; },
  'avisos malformados': d => { d.avisos = [null]; },
  'status de localização desconhecido': d => { d.localizacao.status = 'gps_negado'; },
  'origem incoerente com estado não informado': d => { d.localizacao.origem = 'gps'; },
  'origem incoerente com CEP não mapeado': d => { d.localizacao = { origem: 'gps', status: 'nao_mapeado' }; },
  'distância sem localização calculável': d => { d.ofertasDisponiveis[0].distanciaKm = 1; },
  'ordenação por distância sem distância disponível': d => { d.ordenacaoSolicitada = 'distancia'; d.ordenacaoAplicada = 'distancia'; },
  'distância aplicada sem origem calculável': d => { d.ordenacaoSolicitada = 'distancia'; d.ordenacaoAplicada = 'preco'; d.localizacao = { origem: 'cep', status: 'nao_mapeado' }; d.ofertasDisponiveis[0].distanciaKm = 1; },
  'ordenação por distância aplicada com distâncias fora de ordem': d => {
    d.localizacao = { origem: 'cep', status: 'calculavel' };
    d.ordenacaoSolicitada = 'distancia'; d.ordenacaoAplicada = 'distancia';
    d.ofertasDisponiveis[0].distanciaKm = 2; d.ofertasDisponiveis[1].distanciaKm = 1;
  },
  'ordenacao por distância influencia somente oferta indisponível': d => {
    d.localizacao = { origem: 'cep', status: 'calculavel' };
    d.ordenacaoSolicitada = 'distancia'; d.ordenacaoAplicada = 'distancia';
    d.ofertasIndisponiveis[0].distanciaKm = 1;
  }
};
for (const [name, mutate] of Object.entries(invalid)) test(name, () => {
  const data = fixture(); mutate(data);
  assert.throws(() => validate(data), error => error.name !== 'TypeError');
});
for (const count of [0, 1]) test(`sem elegíveis (${count} indisponíveis): métricas nulas obrigatórias`, () => {
  const data = fixture(); data.ofertasDisponiveis = []; data.ofertasIndisponiveis.length = count;
  data.resumo = { totalOfertas: count, totalDisponiveis: 0, menorPreco: null, mediaPreco: null, economiaPotencial: null };
  assert.doesNotThrow(() => validate(data));
  for (const key of ['menorPreco', 'mediaPreco', 'economiaPotencial']) {
    data.resumo[key] = 0; assert.throws(() => validate(data)); data.resumo[key] = null;
  }
});
test('oferta única aceita economia zero, horários e data nulos', () => {
  const data = fixture(); data.ofertasDisponiveis.length = 1; data.ofertasIndisponiveis = [];
  data.resumo = { totalOfertas: 1, totalDisponiveis: 1, menorPreco: 8.99, mediaPreco: 8.99, economiaPotencial: 0 };
  Object.assign(data.ofertasDisponiveis[0].farmacia, { horarioAbertura: null, horarioFechamento: null });
  data.ofertasDisponiveis[0].dataAtualizacao = null;
  assert.doesNotThrow(() => validate(data));
});
test('formatos de horário completo, parcial e ausente', () => {
  assert.equal(run("formatarHorarioFarmacia('08:00', '20:00')"), 'Horário: 08:00 às 20:00');
  assert.equal(run("formatarHorarioFarmacia('08:00', null)"), 'Horário: abre às 08:00');
  assert.equal(run("formatarHorarioFarmacia(null, '20:00')"), 'Horário: fecha às 20:00');
  assert.equal(run('formatarHorarioFarmacia(null, null)'), 'Horário não informado');
});
test('distância nula é omitida e distância conhecida usa linha reta', () => {
  assert.equal(run('formatarDistancia(null)'), null);
  assert.equal(run('formatarDistancia(1.5)'), '1,50 km em linha reta');
  assert.throws(() => run('formatarDistancia(-1)'));
});
test('estado calculável aceita distâncias coerentes e ordenação disponível', () => {
  const data = fixture();
  data.localizacao = { origem: 'cep', status: 'calculavel' };
  data.ordenacaoSolicitada = 'distancia';
  data.ordenacaoAplicada = 'distancia';
  data.ofertasDisponiveis[0].distanciaKm = 1.24;
  data.ofertasDisponiveis[1].distanciaKm = 2.4;
  data.ofertasIndisponiveis[0].distanciaKm = 0.1;
  assert.doesNotThrow(() => validate(data));
});
test('farmácia mais próxima é independente do preço e desempata por farmácia e oferta', () => {
  const ofertas = [
    { ofertaId: 5, farmaciaId: 20, distanciaKm: 1.24 },
    { ofertaId: 4, farmaciaId: 10, distanciaKm: 1.24 },
    { ofertaId: 3, farmaciaId: 1, distanciaKm: null }
  ];
  context.maisProximas = ofertas;
  assert.equal(run('ofertaMaisProxima(maisProximas).ofertaId'), 4);
  assert.equal(run('ofertaMaisProxima([{ distanciaKm: null }])'), null);
});
test('instante convertido para São Paulo e data ausente', () => {
  assert.match(run("formatarDataAtualizacao('2026-11-12T01:00:00Z')"), /11\/11\/2026.*22:00/);
  assert.match(run('formatarDataAtualizacao(null)'), /não disponível/);
  assert.equal(run("dataAtualizacaoValida('2024-02-29T12:00:00-03:00')"), true);
});
test('busca rejeita objetos, itens nulos e IDs duplicados sem TypeError', () => {
  for (const medicamentos of [[null], {}, [fixture().medicamento, fixture().medicamento]]) {
    context.payload = { quantidade: medicamentos.length || 0, medicamentos };
    assert.throws(() => run('validarRespostaBusca(payload)'), e => e.name !== 'TypeError');
  }
});
test('erros de processamento não são falha de rede nem vazam detalhes', () => {
  assert.match(run("mensagemDeErro(new TypeError('jdbc:senha'), 'consultar')"), /^Não foi possível consultar/);
  assert.match(run("mensagemDeErro(new ErroConexao('rede'), 'consultar')"), /conectar/);
  assert.match(run("mensagemDeErro(new ErroApi(503), 'consultar')"), /temporariamente/);
});
