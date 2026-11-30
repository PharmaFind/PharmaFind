const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const ambiente = { window: { addEventListener() {} } };
vm.runInNewContext(fs.readFileSync('frontend/historico.js', 'utf8'), ambiente);
const segmento = ambiente.window.pharmafindHistorico.corSegmento;
function render(meses) {
  const paradas = [];
  const gradiente = { addColorStop(t, cor) { paradas.push([t, cor]); } };
  const cor = segmento({p0DataIndex:0,p1DataIndex:1,p0:{x:10},p1:{x:100},chart:{ctx:{createLinearGradient(){return gradiente;}}}}, meses);
  return {cor,paradas,gradiente};
}
test('cruzamento muda cor no meio exato sem criar observações', () => {
  const meses=[{preco:17,media:16},{preco:15,media:16}];
  const r=render(meses);
  assert.equal(r.cor,r.gradiente);
  assert.deepEqual(r.paradas,[[0,'#b33232'],[.5,'#b33232'],[.5,'#187044'],[1,'#187044']]);
  assert.equal(meses.length,2);
});
test('cruzamento assimétrico é interpolado linearmente', () => {
  const r=render([{preco:12,media:16},{preco:18,media:16}]);
  assert.equal(r.paradas[1][0],2/3);
});
test('estabilidade, igualdade no extremo e média ausente', () => {
  assert.equal(render([{preco:16,media:16},{preco:16,media:16}]).cor,'#64748b');
  assert.equal(render([{preco:16,media:16},{preco:15,media:16}]).cor,'#187044');
  assert.equal(render([{preco:16,media:null},{preco:15,media:16}]).cor,'#64748b');
});
