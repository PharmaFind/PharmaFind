"""Complemento do harness: navegador/CDP real, sem Playwright ou dependências da aplicação.

Executar por: python -u backend/tests/homologar.py --browser
Requer websocket-client (mesmo mecanismo das evidências U10).
Somente controlled() substitui fetch, para falhas/concorrência explicitamente registradas.
"""
import base64
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import websocket


def localizar_navegador():
    configurado = os.environ.get("PHARMAFIND_BROWSER")
    candidatos = ([Path(configurado)] if configurado else []) + [
        Path("C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe"),
        Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
        Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
        Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
        Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
    ]
    for candidato in candidatos:
        if candidato.is_file():
            return candidato
    for nome in ("brave.exe", "chrome.exe", "msedge.exe"):
        encontrado = shutil.which(nome)
        if encontrado:
            return Path(encontrado)
    raise RuntimeError("Instale Brave, Chrome ou Edge, ou defina PHARMAFIND_BROWSER.")


class Handler(http.server.SimpleHTTPRequestHandler):
    consulta_override = None
    api_base_override = None

    def do_GET(self):
        if self.path == "/consulta.js":
            script = self.consulta_override
            if script is None:
                script = (Path(self.directory) / "consulta.js").read_bytes()
            if self.api_base_override is not None:
                script = script.replace(
                    b"http://localhost:8080/api/v1",
                    self.api_base_override.encode("ascii"),
                )
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.end_headers()
            self.wfile.write(script)
        else:
            super().do_GET()

    def log_message(self, *args):
        pass


class BrowserQA:
    def __init__(self, root, output, report, frontend_url=None):
        self.output = output
        self.report = report["browser"] = {"checks": [], "network": [], "comparisons": {}}
        self.api_port = report["httpPort"]
        self.seq = 0
        self.events = []
        self.ws = self.browser = self.server = None
        self.profile = None
        self.external_frontend = bool(frontend_url)
        self.frontend_path = "/"
        try:
            if frontend_url:
                parsed = urllib.parse.urlsplit(frontend_url)
                if (parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1")
                        or parsed.port != 5501 or parsed.query or parsed.fragment
                        or parsed.username or not parsed.path.endswith("/") or self.api_port != 8080):
                    raise ValueError("Frontend existente deve usar loopback:5501, caminho terminado em / e API isolada em 8080.")
                self.frontend_path = parsed.path
                verified = {}
                for name in ("script.js", "consulta.js", "style.css"):
                    with urllib.request.urlopen(urllib.parse.urljoin(frontend_url, name), timeout=10) as response:
                        served = response.read()
                    if served != (root / "frontend" / name).read_bytes():
                        raise AssertionError("Servidor existente não entrega o fonte deste clone: " + name)
                    verified[name] = hashlib.sha256(served).hexdigest()
                self.report["existingFrontend"] = {"url": frontend_url, "verifiedSourceHashes": verified,
                    "serverPreserved": True, "apiSourceOverride": False}
            else:
                Handler.api_base_override = f"http://localhost:{self.api_port}/api/v1"
                self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 5501),
                    functools.partial(Handler, directory=str(root / "frontend")))
                threading.Thread(target=self.server.serve_forever, daemon=True).start()
            self.profile = Path(tempfile.mkdtemp(prefix="pharmafind_u06_brave_"))
            self.executable = localizar_navegador()
            self.browser = subprocess.Popen([
                str(self.executable),
                "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profile}",
                "--no-first-run", "--no-default-browser-check", "--disable-extensions", "about:blank"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            portfile = self.profile / "DevToolsActivePort"
            deadline = time.monotonic() + 30
            while not portfile.exists():
                if self.browser.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(f"Navegador não iniciou: {self.executable}")
                time.sleep(.1)
            port = portfile.read_text().splitlines()[0]
            targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
            target = next(t for t in targets if t["type"] == "page")
            self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], suppress_origin=True, timeout=35)
            for domain in ("Page", "Runtime", "Network"):
                self.command(domain + ".enable")
            self.report["version"] = self.command("Browser.getVersion")
            self.report["executable"] = str(self.executable)
            self.command("Page.addScriptToEvaluateOnNewDocument", {"source": """
                (() => {
                    window.__pharmafindGpsCalls = 0;
                    window.addEventListener('pageshow', event => { window.__historyPersisted = event.persisted; });
                    const geolocation = navigator.geolocation;
                    if (!geolocation) return;
                    Object.defineProperty(navigator, 'geolocation', {
                        configurable: true,
                        value: { getCurrentPosition(...args) {
                            window.__pharmafindGpsCalls += 1;
                            return geolocation.getCurrentPosition(...args);
                        } }
                    });
                })();
            """})
            self.size(1280)
        except Exception:
            self.close()
            raise

    def command(self, method, params=None):
        self.seq += 1
        self.ws.send(json.dumps({"id": self.seq, "method": method, "params": params or {}}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == self.seq:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message.get("result", {})
            self.events.append(message)

    def js(self, expression):
        result = self.command("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"])
        return result.get("result", {}).get("value")

    def wait(self, expression, timeout=25):
        deadline = time.monotonic() + timeout
        while not self.js(expression):
            if time.monotonic() > deadline:
                raise AssertionError("Tempo excedido: " + expression)
            time.sleep(.05)

    def check(self, name, expression):
        value = self.js(expression)
        self.report["checks"].append({"name": name, "passed": bool(value)})
        print(("PASS " if value else "FAIL ") + name, flush=True)
        if not value:
            raise AssertionError(name)

    def goto(self, page="consulta.html", origin="localhost"):
        self.command("Page.navigate", {"url": f"http://{origin}:5501{self.frontend_path}{page}"})
        self.wait("document.readyState === 'complete' && typeof pesquisarMedicamentoNaConsulta === 'function'")

    def size(self, width):
        self.command("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900,
            "deviceScaleFactor": 1, "mobile": False})

    def key(self, key, shift=False):
        codes = {"Tab": 9, "Enter": 13, "Escape": 27, "ArrowDown": 40, "ArrowUp": 38}
        for kind in ("keyDown", "keyUp"):
            self.command("Input.dispatchKeyEvent", {"type": kind, "key": key, "code": key,
                "windowsVirtualKeyCode": codes[key], "modifiers": 8 if shift else 0,
                **({"text": "\r"} if key == "Enter" and kind == "keyDown" else {})})

    def shot(self, name):
        self.js("document.activeElement?.blur(); window.scrollTo(0,0)")
        result = self.command("Page.captureScreenshot", {"captureBeyondViewport": False})
        (self.output / (name + ".png")).write_bytes(base64.b64decode(result["data"]))

    def search(self, term, keyboard=True):
        self.js(f"searchInput.value = {json.dumps(term)}; searchInput.focus()")
        if keyboard:
            self.key("Enter")
        else:
            self.js("searchForm.querySelector('button').click()")
        self.wait("searchStep.getAttribute('aria-busy') === 'false'")

    def select(self, index=1, keyboard=False):
        self.js(f"document.querySelectorAll('.offer-button')[{index}].focus()")
        if keyboard:
            self.key("Enter")
        else:
            self.js("document.activeElement.click()")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'")

    def capture_api(self, med):
        self.js("true")  # Drenar eventos CDP já produzidos.
        matches = [e["params"] for e in self.events if e["method"] == "Network.responseReceived"
            and e["params"]["response"]["url"].endswith(f"/{med}/comparacao")]
        response = matches[-1]
        payload = json.loads(self.command("Network.getResponseBody", {"requestId": response["requestId"]})["body"])
        self.report["comparisons"][str(med)] = payload
        return payload

    def capture_request(self, med):
        matches = [e["params"]["request"] for e in self.events
            if e["method"] == "Network.requestWillBeSent"
            and e["params"]["request"]["url"].endswith(f"/{med}/comparacao")]
        return json.loads(matches[-1].get("postData", "{}"))

    def reproduce_baseline(self):
        # Reproduzir o defeito no arquivo original sem alterar a árvore de trabalho.
        Handler.consulta_override = subprocess.check_output(["git", "show", "42643dd:frontend/consulta.js"])
        try:
            self.goto("consulta.html?termo=Dipi")
            self.wait("document.querySelectorAll('.offer-button').length === 2")
            self.select()
            self.js("window.pending=[]; window.fetch=()=>new Promise(resolve=>pending.push(resolve)); window.oldSelect=document.getElementById('ordenacaoOfertas'); oldSelect.focus(); oldSelect.value='distancia'; oldSelect.dispatchEvent(new Event('change'))")
            lost = self.js("!oldSelect.isConnected && document.activeElement !== oldSelect")
            self.js("document.querySelector('.comparison-header button').focus()")
            fixture = json.dumps(self.capture_api(1001))
            self.js(f"pending[0](new Response(JSON.stringify({fixture})))")
            self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'")
            stolen = self.js("document.activeElement.id === 'ordenacaoOfertas'")
            self.report["baseline42643dd"] = {"selectorRemovedAndFocusLost": lost, "focusStolenAfterUserMoved": stolen}
            assert lost and stolen, "Não reproduziu o defeito de foco da revisão"
        finally:
            Handler.consulta_override = None
            self.command("Network.clearBrowserCache")

    def healthy(self):
        if not self.external_frontend:
            self.reproduce_baseline()
        else:
            self.report["baseline42643dd"] = {"executed": False,
                "reason": "Servidor existente preservado; não substituir seu JavaScript pela versão histórica."}
        self.goto()
        self.search("Dipi")
        self.check("CT01: duas apresentações distintas", "document.querySelectorAll('.product-card').length === 2 && productsGrid.textContent.includes('500 mg') && productsGrid.textContent.includes('1 g')")
        expectations = {
            1001: ("Dipi", 1, [3, 2, 8.99, 9.99, 2], [8.99, 10.99], 1),
            1002: ("Dipi", 0, [2, 2, 14, 15, 2], [14, 16], 1),
            1003: ("Paracetamol", 0, [3, 0, None, None, None], [], 0),
            1004: ("Ibuprofeno", 0, [0, 0, None, None, None], [], 0),
            1005: ("Loratadina", 0, [1, 1, 12, 12, 0], [12], 1),
            1006: ("Omeprazol", 0, [3, 3, 15.9, 16.77, 2.6], [15.9, 15.9, 18.5], 2)
        }
        for med, (term, index, summary, prices, badges) in expectations.items():
            self.search(term)
            self.select(index, keyboard=True)
            self.check(f"CT {med}: foco no painel após seleção por Enter", "document.activeElement === comparisonPanel")
            payload = self.capture_api(med)
            assert list(payload["resumo"].values()) == summary, (med, payload["resumo"])
            assert [o["preco"] for o in payload["ofertasDisponiveis"]] == prices
            if med == 1006:
                assert [o["farmaciaId"] for o in payload["ofertasDisponiveis"][:2]] == [2001, 2002]
            self.check(f"CT {med}: renderização igual à resposta Java/MySQL", f"""(() => {{
                const expected = {json.dumps(summary)};
                const actual = [...document.querySelectorAll('.summary-card > p')].map(e => e.textContent);
                return actual.length === 5 && actual.every((v,i) => v === (i < 2 ? String(expected[i]) : formatarPreco(expected[i])))
                  && document.querySelectorAll('.available-offers > article').length === {len(prices)}
                  && document.querySelectorAll('.unavailable-offers > article').length === {summary[0] - summary[1]}
                  && document.querySelectorAll('.best-price-badge').length === {badges}
                  && !document.querySelector('.unavailable-offers .best-price-badge');
            }})()""")
            if med in (1003, 1004):
                self.check(f"CT {med}: estado vazio específico", f"comparisonPanel.textContent.includes('Nenhuma oferta {'disponível' if med == 1003 else 'cadastrada'}')")
            if med == 1001:
                self.check("horário e atualização UTC na seed", "comparisonPanel.textContent.includes('Horário: 08:00 às 20:00') && comparisonPanel.textContent.includes('12/11/2026, 09:00')")
                self.key("Tab")
                self.check("CT16: Tab alcança voltar", "document.activeElement.textContent === 'Voltar à pesquisa'")
                self.key("Tab")
                self.check("CT16: Tab alcança ordenação e foco visível", "document.activeElement.id === 'ordenacaoOfertas' && document.activeElement.matches(':focus-visible') && getComputedStyle(document.activeElement).outlineStyle !== 'none'")
                self.js("window.savedSelect = document.activeElement")
                self.key("ArrowDown")
                self.wait("comparisonPanel.getAttribute('aria-busy') === 'false' && ordenacaoSelecionada === 'distancia'")
                self.check("CT08: fallback e foco preservado sem localização", "savedSelect === document.activeElement && savedSelect.isConnected && comparisonPanel.textContent.includes('Ordenação aplicada: menor preço') && comparisonPanel.textContent.includes('Localização não informada') && !comparisonPanel.textContent.includes(' km')")
                for width in (320, 390, 768, 1280):
                    self.size(width)
                    self.check(f"CT16: layout {width}px sem overflow ou métricas cortadas", "document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('.summary-card,.offer-card,.comparison-toolbar')].every(e => {const r=e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && e.scrollWidth <= e.clientWidth + 1})")
                    self.shot(f"ofertas-{width}")
                self.size(1280)
            self.js("document.querySelector('.comparison-header button').focus()")
            self.key("Enter")
            self.check(f"CT {med}: voltar devolve foco à pesquisa", "document.activeElement === searchInput && comparisonPanel.hidden && !searchStep.hidden")

        for origin in ("localhost", "127.0.0.1"):
            self.goto("index.html", origin)
            self.js("heroMedicineSearch.value='  dIpI  '; heroMedicineSearch.focus()")
            self.key("Enter")
            self.wait("location.pathname.endsWith('consulta.html') && document.querySelectorAll('.product-card').length === 2")
            self.check(f"home Enter/URL preserva termo, origem {origin}", "searchInput.value === 'dIpI' && new URLSearchParams(location.search).get('termo') === 'dIpI'")
            self.select()
            self.check(f"GET/POST reais liberados por CORS: {origin}", "document.querySelectorAll('.available-offers article').length === 2")
        self.goto("index.html")
        self.js("heroMedicineSearch.value='Dipirona'; heroSearchButton.click()")
        self.wait("location.pathname.endsWith('consulta.html') && document.querySelectorAll('.product-card').length === 2")
        self.check("home botão com nome completo", "searchInput.value === 'Dipirona'")
        for term, count in (("DIPIRONA", 2), ("  Dipi  ", 2), ("inexistente-qa", 0), ("' OR 1=1 --", 0), ("Dipi%", 0), ("x"*100, 0)):
            self.search(term, keyboard=False)
            self.check(f"busca botão/literal {term[:20]!r}", f"document.querySelectorAll('.product-card').length === {count} && comparisonPanel.hidden && errorState.hidden")
        self.check("CT20: inexistente permite nova busca", "!emptyState.hidden && emptyState.textContent.includes('Nenhum medicamento')")
        self.search("")
        self.check("termo vazio mantém orientação", "!initialState.hidden && productsGrid.children.length === 0 && loadingState.hidden")
        self.goto("consulta.html?termo=" + "x"*101)
        self.wait("searchStep.getAttribute('aria-busy') === 'false'")
        self.check("URL >100 limitada e campo maxlength", "searchInput.value.length === 100 && searchInput.maxLength === 100 && errorState.hidden")
        self.location_scenarios()
        for page in ("index.html", "consulta.html", "como-funciona.html", "sobre.html"):
            self.goto(page)
            self.check(f"navegação {page} sem login", "!!document.querySelector('a[href=\"consulta.html\"]') && ![...document.querySelectorAll('a')].some(a => /login|cadastro/i.test(a.getAttribute('href')))")
        self.navigation_location()
        self.cors()

    def navigation_location(self):
        self.report["historyReturns"] = []
        for page in ("index.html", "sobre.html", "como-funciona.html", "consulta.html"):
            self.goto(page)
            self.js("sessionStorage.clear(); removeLocation.click()")
            if page == "index.html":
                self.js("heroMedicineSearch.value='Dipi'")
            self.js("locOpen.click()")
            if page == "consulta.html":
                self.check("consulta: GPS abre somente o diálogo", "!locPopup.hidden && window.__pharmafindGpsCalls === 0")
                self.js("locClose.click()")
            else:
                self.wait("location.pathname.endsWith('consulta.html') && document.readyState === 'complete' && typeof searchInput !== 'undefined'")
                self.check(page + ": GPS redireciona sem consultar posição",
                    "window.__pharmafindGpsCalls === 0 && locPopup.hidden" + (" && searchInput.value === 'Dipi'" if page == "index.html" else ""))
            self.goto(page)
            self.js("cepOpen.click(); cepInput.value='72444-240'; saveCep.click()")
            self.check(page + ": indicador e remoção padronizados",
                "locationStatus.textContent.includes('72444-240 aplicado') && !removeLocation.hidden && window.__pharmafindGpsCalls === 0")
            for width in (320, 768, 1280):
                self.size(width)
                self.check(f"{page}: controles de localização cabem em {width}px", "(() => {"
                    "const controls = [removeLocation, locationStatus, locOpen, cepOpen];"
                    "return controls.every(element => { const r = element.getBoundingClientRect();"
                    "return r.width > 0 && r.left >= 0 && r.right <= innerWidth + 1; }); })()")
            if page in ("sobre.html", "como-funciona.html"):
                self.shot("u05-localizacao-" + page.replace(".html", ""))
            destination = "index.html" if page == "consulta.html" else "consulta.html"
            self.goto(destination)
            self.check(page + ": CEP acompanha navegação", "window.pharmafindLocalizacao?.cep === '72444-240' && !removeLocation.hidden")
            self.js("removeLocation.click(); history.back()")
            self.wait(f"location.pathname.endsWith({json.dumps(page)}) && document.readyState === 'complete' && window.pharmafindLocalizacao === null")
            self.check(page + ": voltar após remoção não restaura CEP antigo",
                "sessionStorage.getItem('pharmafindCep') === null && removeLocation.hidden && !locationStatus.textContent.includes('72444-240') && window.__pharmafindGpsCalls === 0")
            self.report["historyReturns"].append({"page": page, "bfcache": self.js("window.__historyPersisted === true")})
            self.js("history.forward()")
            self.wait(f"location.pathname.endsWith({json.dumps(destination)}) && document.readyState === 'complete' && window.pharmafindLocalizacao === null")
            self.check(page + ": avançar também mantém remoção", "removeLocation.hidden && sessionStorage.getItem('pharmafindCep') === null")
        self.goto("consulta.html")
        self.command("Browser.setPermission", {"permission": {"name": "geolocation"},
            "setting": "granted", "origin": "http://localhost:5501"})
        self.command("Emulation.setGeolocationOverride", {"latitude": -15.9932, "longitude": -48.0534, "accuracy": 10})
        self.js("locOpen.click(); allow.click()")
        self.wait("window.pharmafindLocalizacao?.origem === 'gps'")
        self.goto("sobre.html")
        self.check("GPS não acompanha navegação para outra página", "window.pharmafindLocalizacao === null && window.__pharmafindGpsCalls === 0")
        self.js("history.back()")
        self.wait("location.pathname.endsWith('consulta.html') && document.readyState === 'complete' && window.pharmafindLocalizacao === null")
        self.check("voltar não restaura GPS antigo nem o solicita novamente", "removeLocation.hidden && sessionStorage.getItem('pharmafindCep') === null && window.__pharmafindGpsCalls <= 1")

    def location_scenarios(self):
        self.report["location"] = {"syntheticCoordinatesOnly": True, "checks": []}
        self.goto("index.html")
        self.check("GPS não solicitado automaticamente na home",
            "window.__pharmafindGpsCalls === 0 && !document.getElementById('toastStatus')")
        self.js("locOpen.click()")
        self.wait("location.pathname.endsWith('consulta.html') && document.readyState === 'complete' && typeof pesquisarMedicamentoNaConsulta === 'function'")
        self.check("ação da home leva à consulta sem solicitar GPS",
            "window.__pharmafindGpsCalls === 0 && window.pharmafindLocalizacao === null")
        self.goto("index.html")
        self.js("cepOpen.click(); cepInput.value='72429-005'; saveCep.click()")
        self.check("CEP salvo somente em sessionStorage",
            "sessionStorage.getItem('pharmafindCep') === '72429005' && localStorage.getItem('pharmafindCep') === null")
        self.js("heroMedicineSearch.value='Dipi'; heroSearchButton.click()")
        self.wait("location.pathname.endsWith('consulta.html') && document.querySelectorAll('.offer-button').length === 2")
        self.select(1)
        payload = self.capture_api(1001)
        assert payload["localizacao"] == {"origem": "cep", "status": "calculavel"}
        self.check("CT09: CEP informado na home chega à comparação",
            "window.pharmafindLocalizacao?.cep === '72429-005' && sessionStorage.getItem('pharmafindCep') === '72429005' && document.querySelectorAll('.nearest-badge').length === 1")
        self.shot("u05-cep-proximidade")

        self.js("cepOpen.click(); cepClose.click()")
        self.check("fechar diálogo de CEP preserva localização aplicada",
            "window.pharmafindLocalizacao?.cep === '72429-005' && sessionStorage.getItem('pharmafindCep') === '72429005'")

        nearest = min((o for o in payload["ofertasDisponiveis"] if o["distanciaKm"] is not None),
                      key=lambda o: (o["distanciaKm"], o["farmaciaId"], o["ofertaId"]))
        cheapest = next(o for o in payload["ofertasDisponiveis"] if o["menorPreco"])
        self.js("window.u05Payload = " + json.dumps(payload))
        self.check("RF19: destaque mais próxima independente do menor preço",
            """(() => {
                const cards = [...document.querySelectorAll('.available-offers article')];
                const near = cards.filter(card => card.querySelector('.nearest-badge'));
                const cheap = cards.filter(card => card.querySelector('.best-price-badge'));
                return near.length === 1 && cheap.length === 1
                  && near[0].querySelector('h3').textContent === u05Payload.ofertasDisponiveis.find(o => o.farmaciaId === %d).farmacia.nome
                  && cheap[0].querySelector('h3').textContent === u05Payload.ofertasDisponiveis.find(o => o.farmaciaId === %d).farmacia.nome
                  && !document.querySelector('.unavailable-offers .nearest-badge');
            })()""" % (nearest["farmaciaId"], cheapest["farmaciaId"]))

        self.js("ordenacaoOfertas.value='distancia'; ordenacaoOfertas.dispatchEvent(new Event('change'))")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'")
        distance_sorted = self.capture_api(1001)
        self.check("CT18: ordenação por proximidade mantém o destaque independente",
            "document.querySelectorAll('.nearest-badge').length === 1 && ordenacaoOfertas.value === 'distancia'")
        assert distance_sorted["ordenacaoAplicada"] == "distancia"
        self.shot("u05-cep-ordenacao")

        self.js("removeLocation.click()")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false' && window.pharmafindLocalizacao === null")
        removed = self.capture_api(1001)
        assert removed["localizacao"] == {"origem": None, "status": "nao_informada"}
        self.check("remover CEP limpa sessionStorage e recalcula sem localização",
            "sessionStorage.getItem('pharmafindCep') === null && document.querySelectorAll('.nearest-badge').length === 0 && comparisonPanel.textContent.includes('Localização não informada')")
        self.shot("u05-sem-localizacao")

        self.js("cepOpen.click(); cepInput.value='99999-999'; saveCep.click()")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false' && comparisonPanel.textContent.includes('CEP não contemplado')")
        unmapped = self.capture_api(1001)
        assert unmapped["localizacao"] == {"origem": "cep", "status": "nao_mapeado"}
        self.check("CT11: CEP válido não mapeado preserva preços e não inventa distância",
            "document.querySelectorAll('.available-offers article').length === 2 && !comparisonPanel.textContent.includes(' km')")
        self.js("removeLocation.click()")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false' && window.pharmafindLocalizacao === null")

        self.command("Browser.setPermission", {"permission": {"name": "geolocation"},
            "setting": "granted", "origin": "http://localhost:5501"})
        self.command("Emulation.setGeolocationOverride", {
            "latitude": -15.9932, "longitude": -48.0534, "accuracy": 10})
        self.js("locOpen.click(); allow.click()")
        self.wait("window.pharmafindLocalizacao?.origem === 'gps' && comparisonPanel.getAttribute('aria-busy') === 'false'")
        gps_payload = self.capture_api(1001)
        gps_request = self.capture_request(1001)
        assert gps_payload["localizacao"] == {"origem": "gps", "status": "calculavel"}
        assert gps_request["localizacao"] == {"origem": "gps", "latitude": -15.9932, "longitude": -48.0534}
        self.check("CT11/CT13: GPS autorizado usa ponto sintético em memória",
            "window.__pharmafindGpsCalls === 1 && sessionStorage.getItem('pharmafindCep') === null && localStorage.length === 0 && document.querySelectorAll('.nearest-badge').length === 1")
        self.shot("u05-gps-sintetico")

        self.command("Browser.setPermission", {"permission": {"name": "geolocation"},
            "setting": "denied", "origin": "http://localhost:5501"})
        self.js("locOpen.click(); allow.click()")
        self.wait("document.querySelector('#toastStatus')?.textContent.includes('GPS recusado') && comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.check("CT12: GPS negado mantém comparação por preço",
            "window.pharmafindLocalizacao === null && document.querySelectorAll('.available-offers article').length === 2 && sessionStorage.getItem('pharmafindCep') === null")

        self.js("""window.__nativeGeolocation = navigator.geolocation;
            Object.defineProperty(navigator, 'geolocation', {configurable:true, value:{
              getCurrentPosition(ok, fail) { fail({code:2}); }
            }}); locOpen.click(); allow.click();""")
        self.wait("document.querySelector('#toastStatus')?.textContent.includes('GPS indisponível') && comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.check("GPS indisponível continua sem bloquear preços",
            "window.pharmafindLocalizacao === null && document.querySelectorAll('.available-offers article').length === 2")

        self.js("""Object.defineProperty(navigator, 'geolocation', {configurable:true, value:{
              getCurrentPosition(ok, fail) { fail({code:3}); }
            }}); locOpen.click(); allow.click();""")
        self.wait("document.querySelector('#toastStatus')?.textContent.includes('Tempo de espera do GPS') && comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.check("GPS timeout é comunicado e a comparação permanece disponível",
            "window.pharmafindLocalizacao === null && document.querySelectorAll('.available-offers article').length === 2")

        self.js("""Object.defineProperty(navigator, 'geolocation', {configurable:true, value:null});
            locOpen.click(); allow.click();""")
        self.wait("document.querySelector('#toastStatus')?.textContent.includes('Localização indisponível') && comparisonPanel.getAttribute('aria-busy') === 'false'")

        self.js("""window.__pendingGps = [];
            Object.defineProperty(navigator, 'geolocation', {configurable:true, value:{
              getCurrentPosition(ok, fail) { __pendingGps.push({ok, fail}); }
            }}); locOpen.click(); allow.click();""")
        self.js("cepOpen.click(); cepInput.value='72444-240'; saveCep.click()")
        self.wait("window.pharmafindLocalizacao?.cep === '72444-240' && comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.js("__pendingGps[0].ok({coords:{latitude:0, longitude:0}})")
        self.check("GPS antigo não sobrescreve CEP informado depois",
            "window.pharmafindLocalizacao?.cep === '72444-240' && sessionStorage.getItem('pharmafindCep') === '72444240'")

        self.js("locOpen.click(); allow.click()")
        self.js("cepOpen.click(); cepInput.value='72620-100'; saveCep.click()")
        self.wait("window.pharmafindLocalizacao?.cep === '72620-100' && comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.js("__pendingGps[1].fail({code:1})")
        self.check("erro GPS antigo não apaga CEP mais recente",
            "window.pharmafindLocalizacao?.cep === '72620-100' && sessionStorage.getItem('pharmafindCep') === '72620100'")

        self.js("locOpen.click(); allow.click(); locOpen.click(); decline.click()")
        self.js("__pendingGps[2].ok({coords:{latitude:0, longitude:0}})")
        self.check("continuar sem localização invalida callback GPS pendente",
            "window.pharmafindLocalizacao === null && sessionStorage.getItem('pharmafindCep') === null")

        self.js("locOpen.click(); allow.click(); locOpen.click(); allow.click()")
        self.js("__pendingGps[3].ok({coords:{latitude:0, longitude:0}})")
        self.check("nova solicitação GPS invalida resposta anterior",
            "window.pharmafindLocalizacao === null")
        self.js("__pendingGps[4].ok({coords:{latitude:-15.9, longitude:-48.0}})")
        self.wait("window.pharmafindLocalizacao?.origem === 'gps' && comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.check("callback da solicitação GPS mais recente é aplicado",
            "window.pharmafindLocalizacao?.latitude === -15.9 && sessionStorage.getItem('pharmafindCep') === null && !Object.values(sessionStorage).some(value => /latitude|longitude/.test(value))")
        self.report["location"]["checks"] = [
            "CEP em sessionStorage entre home/consulta",
            "RF19 independente de menor preço/ordenação",
            "remoção e CEP não mapeado sem perda de preços",
            "GPS nativo autorizado/negado e falhas controladas",
            "callbacks GPS antigos ignorados após CEP, remoção e nova solicitação",
        ]
        self.js("Object.defineProperty(navigator, 'geolocation', {configurable:true, value:__nativeGeolocation})")

    def cors(self):
        results = self.report["cors"] = []
        for origin in ("http://localhost:5501", "http://127.0.0.1:5501", "http://nao-autorizada.invalid"):
            for method in ("GET", "POST", "OPTIONS"):
                path = "?termo=Dipi" if method == "GET" else "/1001/comparacao"
                headers = {"Origin": origin, "Content-Type": "application/json"}
                if method == "OPTIONS":
                    headers.update({"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
                request = urllib.request.Request(f"http://localhost:{self.api_port}/api/v1/medicamentos" + path,
                    data=b'{}' if method == "POST" else None, headers=headers, method=method)
                try:
                    response = urllib.request.urlopen(request, timeout=15)
                except urllib.error.HTTPError as error:
                    response = error
                with response:
                    allowed = origin != "http://nao-autorizada.invalid"
                    assert response.code == (200 if allowed else 403)
                    assert response.headers.get("Access-Control-Allow-Origin") == (origin if allowed else None)
                    if method == "OPTIONS" and allowed:
                        assert "POST" in response.headers["Access-Control-Allow-Methods"]
                        assert "content-type" in response.headers["Access-Control-Allow-Headers"].lower()
                    results.append({"origin": origin, "method": method, "status": response.code,
                        "allowOrigin": response.headers.get("Access-Control-Allow-Origin"), "passed": True})

    def controlled(self):
        self.goto("consulta.html?termo=Dipi")
        self.wait("document.querySelectorAll('.offer-button').length === 2")
        self.js("window.realFetch = window.fetch")
        payload = self.report["comparisons"]["1001"]
        scenarios = [
            ("HTTP 400 controlado", "Promise.resolve(new Response('{}', {status:400}))", "dados inválidos"),
            ("HTTP 404 controlado", "Promise.resolve(new Response('{}', {status:404}))", "não foi encontrado"),
            ("HTTP 503 controlado", "Promise.resolve(new Response('{}', {status:503}))", "temporariamente"),
            ("HTTP 500 controlado", "Promise.resolve(new Response('interno', {status:500}))", "não conseguiu"),
            ("JSON inválido", "Promise.resolve(new Response('{'))", "JSON inválido"),
            ("estrutura inválida", "Promise.resolve(new Response(JSON.stringify({ofertasDisponiveis:{}})))", "incompatível")
        ]
        for name, response, message in scenarios:
            self.js(f"window.fetch = () => {response}")
            self.select()
            self.check("stub complementar: " + name, f"comparisonPanel.textContent.includes({json.dumps(message)}) && !comparisonPanel.textContent.includes('conectar') && !document.querySelector('.summary-grid') && comparisonPanel.getAttribute('aria-busy') === 'false'")
            self.js("document.querySelector('.comparison-header button').click()")
        self.js("window.fetch=realFetch")
        self.select()
        self.check("recuperação após resposta malformada", "document.querySelectorAll('.available-offers article').length === 2")
        self.js("window.realRender=renderizarComparacao; renderizarComparacao=()=>{throw new TypeError('jdbc:detalhe-interno')}; document.getElementById('ordenacaoOfertas').dispatchEvent(new Event('change'))")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.check("stub de processamento inesperado: mensagem genérica sem detalhes", "comparisonPanel.textContent.includes('Não foi possível consultar as ofertas') && !/conectar|jdbc:|detalhe-interno/.test(comparisonPanel.textContent)")
        self.js("renderizarComparacao=realRender")
        self.js(f"window.fixture={json.dumps(payload)}")
        for opening, closing, expected in (("08:15", None, "abre às 08:15"), (None, "20:45", "fecha às 20:45"), (None, None, "Horário não informado")):
            hours = json.dumps({"horarioAbertura": opening, "horarioFechamento": closing})
            self.js("window.hours=" + hours + "; window.fetch=()=>Promise.resolve(new Response(JSON.stringify({...fixture,"
                "ofertasDisponiveis:fixture.ofertasDisponiveis.map(o=>({...o,dataAtualizacao:null,"
                "farmacia:{...o.farmacia,...hours}}))})));"
                "document.getElementById('ordenacaoOfertas').dispatchEvent(new Event('change'));")
            self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'")
            self.check("stub de cartão: " + expected, f"document.querySelector('.available-offers').textContent.includes({json.dumps(expected)}) && document.querySelector('.available-offers').textContent.includes('Data de atualização não disponível')")
        self.js("window.fetch=(url,opts)=>new Promise((resolve,reject)=>opts.signal.addEventListener('abort',()=>reject(opts.signal.reason))); document.getElementById('ordenacaoOfertas').dispatchEvent(new Event('change'))")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'", timeout=20)
        self.check("stub de rede pendurada: timeout encerra carregamento", "comparisonPanel.textContent.includes('demorou mais') && !document.querySelector('.comparison-loading')")
        self.js(f"""window.fixture={json.dumps(payload)}; window.pending=[]; window.fetch=(url,opts)=>new Promise(resolve=>pending.push({{resolve,signal:opts.signal,url}}));
            window.savedSelect=document.getElementById('ordenacaoOfertas'); savedSelect.focus(); savedSelect.value='distancia'; savedSelect.dispatchEvent(new Event('change'));""")
        self.check("stub lento: controle permanece conectado/focado durante carga", "document.activeElement === savedSelect && savedSelect.isConnected && !!document.querySelector('.comparison-loading')")
        self.key("Tab", shift=True)
        self.js("pending[0].resolve(new Response(JSON.stringify(fixture)))")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.check("stub lento: resposta não rouba foco de quem saiu do seletor", "document.activeElement.textContent === 'Voltar à pesquisa' && document.getElementById('ordenacaoOfertas') === savedSelect")
        self.js("savedSelect.value='preco'; savedSelect.dispatchEvent(new Event('change')); savedSelect.value='distancia'; savedSelect.dispatchEvent(new Event('change'))")
        self.check("trocas rápidas abortam requisição anterior", "pending[1].signal.aborted && !pending[2].signal.aborted")
        self.js("pending[2].resolve(new Response(JSON.stringify({...fixture,avisos:['RESPOSTA RECENTE']})))")
        self.wait("comparisonPanel.textContent.includes('RESPOSTA RECENTE')")
        self.js("pending[1].resolve(new Response(JSON.stringify({...fixture,avisos:['RESPOSTA ANTIGA']})))")
        time.sleep(.15)
        self.check("resposta de ordenação antiga não sobrescreve recente", "comparisonPanel.textContent.includes('RESPOSTA RECENTE') && !comparisonPanel.textContent.includes('RESPOSTA ANTIGA')")
        self.js("savedSelect.dispatchEvent(new Event('change')); document.querySelector('.comparison-header button').click(); pending[3].resolve(new Response(JSON.stringify(fixture)))")
        time.sleep(.15)
        self.check("voltar durante requisição aborta e não reabre painel", "pending[3].signal.aborted && comparisonPanel.hidden && document.activeElement === searchInput")
        self.js("window.pending=[]; searchInput.value='Dipi'; searchForm.requestSubmit(); searchInput.value='Loratadina'; searchInput.dispatchEvent(new Event('input'))")
        self.wait("pending.length === 2")
        self.js("pending[1].resolve(new Response(JSON.stringify({quantidade:1,medicamentos:[{id:1005,nome:'Loratadina',dosagem:'10 mg',apresentacao:'12 comprimidos'}]})))")
        self.wait("productsGrid.textContent.includes('Loratadina')")
        self.js("pending[0].resolve(new Response(JSON.stringify({quantidade:1,medicamentos:[fixture.medicamento]})))")
        time.sleep(.15)
        self.check("pesquisas rápidas: cancelamento e resposta antiga descartada", "pending[0].signal.aborted && productsGrid.textContent.includes('Loratadina') && !productsGrid.textContent.includes('Dipirona') && loadingState.hidden")
        self.js("window.fetch=realFetch")
        self.search("Dipi")
        self.select()
        self.check("rede real restaurada após stubs complementares", "document.querySelectorAll('.available-offers article').length === 2")

    def failure(self, name, message):
        # Mantém o medicamento selecionado para verificar falha de comparação e recuperação.
        self.js("document.getElementById('ordenacaoOfertas').dispatchEvent(new Event('change'))")
        self.wait("comparisonPanel.getAttribute('aria-busy') === 'false'")
        self.check(name + ": comparação limpa dados e encerra carga", f"comparisonPanel.textContent.includes({json.dumps(message)}) && !document.querySelector('.summary-grid') && !document.querySelector('.offers-list') && !/jdbc:|SQLException|stackTrace/.test(comparisonPanel.textContent)")
        self.js("document.querySelector('.comparison-header button').click()")
        self.search("Dipi")
        self.check(name + ": busca comunica falha sem resultados antigos", f"!errorState.hidden && errorState.textContent.includes({json.dumps(message)}) && productsGrid.children.length === 0 && loadingState.hidden")

    def recovery(self, name):
        self.search("Dipi")
        self.wait("document.querySelectorAll('.offer-button').length === 2")
        self.select()
        self.check(name + ": busca e comparação reais recuperadas", "document.querySelectorAll('.available-offers article').length === 2 && errorState.hidden && comparisonPanel.textContent.includes('8,99')")

    def close(self):
        if self.ws:
            try:
                self.js("true")
                self.report["network"] = [{"url": e["params"]["response"]["url"],
                    "status": e["params"]["response"]["status"]} for e in self.events
                    if e["method"] == "Network.responseReceived" and "/api/v1/" in e["params"]["response"]["url"]]
                self.report["runtimeErrors"] = [e["params"] for e in self.events if e["method"] == "Runtime.exceptionThrown"]
                self.command("Browser.close")
            finally:
                self.ws.close()
        if self.browser:
            try:
                self.browser.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.browser.terminate()
                self.browser.wait(timeout=10)
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        if self.profile and self.profile.exists():
            shutil.rmtree(self.profile)
        Handler.api_base_override = None
        self.report["processesStopped"] = self.browser is None or self.browser.poll() is not None
        self.report["passed"] = sum(c["passed"] for c in self.report["checks"])
        self.report["failed"] = sum(not c["passed"] for c in self.report["checks"])
        (self.output / "browser.json").write_text(json.dumps(self.report, ensure_ascii=False, indent=2), encoding="utf-8")
