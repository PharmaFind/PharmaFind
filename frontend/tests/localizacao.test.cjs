const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'script.js'), 'utf8');
const pages = ['index.html', 'sobre.html', 'como-funciona.html', 'consulta.html'];

function page(name, storage = new Map()) {
  const elements = new Map();
  for (const [, id] of fs.readFileSync(path.join(root, name), 'utf8').matchAll(/\bid="([^"]+)"/g)) {
    const listeners = new Map();
    elements.set(id, {
      value: '', textContent: '', hidden: ['locPopup', 'cepBox', 'removeLocation'].includes(id),
      addEventListener(type, fn) { listeners.set(type, fn); },
      click() { listeners.get('click')?.({ target: this }); },
      focus() {}, setAttribute() {}, querySelectorAll() { return []; }
    });
  }
  const events = new Map();
  const gps = [];
  const window = {
    location: { href: name },
    sessionStorage: { getItem: key => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, value), removeItem: key => storage.delete(key) },
    addEventListener(type, fn) { events.set(type, fn); },
    dispatchEvent(event) { events.get(event.type)?.(event); },
    setTimeout() {}, clearTimeout() {}
  };
  const document = {
    getElementById: id => elements.get(id) ?? null,
    addEventListener() {},
    createElement: () => ({ setAttribute() {} }),
    body: { appendChild(element) { elements.set(element.id, element); } }
  };
  vm.runInNewContext(source, {
    document, window, navigator: { geolocation: { getCurrentPosition(ok, fail) { gps.push({ ok, fail }); } } },
    CustomEvent: class { constructor(type, options) { this.type = type; this.detail = options.detail; } }
  });
  return { window, gps, events, storage, get: id => elements.get(id),
    save(cep) { elements.get('cepInput').value = cep; elements.get('saveCep').click(); } };
}

for (const name of pages) {
  test(`${name}: botão GPS navega ou abre diálogo sem solicitar posição`, () => {
    const p = page(name);
    if (name === 'index.html') p.get('heroMedicineSearch').value = '  Dipirona 500 mg  ';
    p.get('locOpen').click();
    assert.equal(p.gps.length, 0);
    if (name === 'consulta.html') {
      assert.equal(p.window.location.href, name);
      assert.equal(p.get('locPopup').hidden, false);
    } else {
      assert.equal(p.window.location.href, name === 'index.html'
        ? 'consulta.html?termo=Dipirona%20500%20mg' : 'consulta.html');
    }
  });

  test(`${name}: CEP aplicado e remoção têm os mesmos controles`, () => {
    const p = page(name);
    assert.ok(p.get('locationStatus'));
    assert.ok(p.get('removeLocation'));
    p.save('72429005');
    assert.equal(p.storage.get('pharmafindCep'), '72429005');
    assert.match(p.get('locationStatus').textContent, /72429-005 aplicado/);
    assert.equal(p.get('removeLocation').hidden, false);
    p.get('removeLocation').click();
    assert.equal(p.window.pharmafindLocalizacao, null);
    assert.equal(p.storage.has('pharmafindCep'), false);
    assert.equal(p.get('removeLocation').hidden, true);
    assert.equal(p.get('cepInput').value, '');
    assert.equal(p.gps.length, 0);
  });

  test(`${name}: restauração do histórico relê a sessão após remoção ou novo CEP`, () => {
    const storage = new Map([['pharmafindCep', '72429005']]);
    const p = page(name, storage);
    storage.delete('pharmafindCep');
    p.events.get('pageshow')({ persisted: true });
    assert.equal(p.window.pharmafindLocalizacao, null);
    assert.equal(p.get('removeLocation').hidden, true);
    storage.set('pharmafindCep', '72620100');
    p.events.get('pageshow')({ persisted: true });
    assert.equal(p.window.pharmafindLocalizacao.cep, '72620-100');
    assert.equal(p.get('cepInput').value, '72620-100');
    assert.equal(p.gps.length, 0);
  });
}

test('GPS pendente não sobrevive à saída da página e volta pelo histórico', () => {
  const p = page('consulta.html');
  p.get('locOpen').click(); p.get('allow').click();
  assert.equal(p.gps.length, 1);
  p.events.get('pagehide')();
  p.events.get('pageshow')({ persisted: true });
  p.gps[0].ok({ coords: { latitude: -15.9, longitude: -48 } });
  assert.equal(p.window.pharmafindLocalizacao, null);
  assert.equal(p.get('locPopup').hidden, true);
});

test('CEP mais recente e remoção invalidam callbacks GPS anteriores', () => {
  const p = page('consulta.html');
  p.get('allow').click(); p.save('72444240');
  p.gps[0].ok({ coords: { latitude: 0, longitude: 0 } });
  assert.equal(p.window.pharmafindLocalizacao.cep, '72444-240');
  p.get('allow').click(); p.get('removeLocation').click();
  p.gps[1].ok({ coords: { latitude: 0, longitude: 0 } });
  assert.equal(p.window.pharmafindLocalizacao, null);
});
