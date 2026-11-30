"""Homologação U03/U04/U05: MySQL descartável, Maven e HTTP real.

Uso na raiz: python -u backend/tests/homologar.py
Nunca se conecta a uma instância preexistente. Datadir e evidências são preservados
em uma pasta temporária nova. A conta HTTP tem somente SELECT.
"""

import argparse
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
TABLES = ("MEDICAMENTO", "FARMACIA", "MEDICAMENTO_FARMACIA", "HISTORICO_PRECO")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql-bin", type=Path,
                        default=Path("C:/Program Files/MySQL/MySQL Server 8.0/bin"))
    parser.add_argument("--browser", action="store_true",
                        help="Homologar U05/U06 no navegador; frontend :5501 e API em porta temporária")
    parser.add_argument("--reuse-jar", action="store_true",
                        help="Depurar apenas o harness com JAR já construído; não substitui a rodada final Maven")
    parser.add_argument("--frontend-url", help="Reutilizar servidor deste clone em http://localhost:5501/frontend/; API isolada em 8080")
    parser.add_argument("--sql-regression", action="store_true", help="Executar também a suíte SQL U01 na instância descartável")
    args = parser.parse_args()
    if args.browser:
        from homologar_u06 import BrowserQA
    for tool in ("mysqld", "mysql", "mysqladmin"):
        require((args.mysql_bin / (tool + ".exe")).is_file(), f"Ferramenta ausente: {tool}")
    maven = shutil.which("mvn.cmd") or shutil.which("mvn")
    require(maven and shutil.which("java"), "Java e Maven devem estar no PATH")
    output = Path(tempfile.mkdtemp(prefix="pharmafind_u03_u04_"))
    print(f"Evidências e datadir: {output}", flush=True)
    report = {"inicioUtc": datetime.now(timezone.utc).isoformat(), "http": [], "maven": []}
    report["baseCommit"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report["branch"] = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    report["sourceHashes"] = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
        "database/seeds/ceps-teste.json", "backend/pom.xml", "frontend/script.js", "frontend/consulta.js",
        "frontend/index.html", "frontend/consulta.html", "frontend/sobre.html", "frontend/como-funciona.html",
        "frontend/tests/consulta.test.cjs", "frontend/tests/localizacao.test.cjs",
        "backend/src/main/java/com/pharmafind/controller/MedicamentoController.java",
        "backend/src/test/java/com/pharmafind/controller/MedicamentoControllerTest.java",
        "backend/tests/homologar.py", "backend/tests/homologar_u06.py",
        "Iniciar-PharmaFind.ps1", "Parar-PharmaFind.ps1", "scripts/PharmaFind.Local.ps1",
        "scripts/tests/Test-AmbienteLocal.py", "scripts/tests/Test-Controles.ps1")}
    report["sourceGitBlobs"] = {name: subprocess.check_output(["git", "hash-object", name],
        cwd=ROOT, text=True).strip() for name in report["sourceHashes"]}
    before_log = BACKEND / "target/homologacao-regressao-antes.log"
    if before_log.exists():
        shutil.copyfile(before_log, output / before_log.name)
    mysql_process = app = browser = None
    handles = []
    # Não herdar credenciais/conexões nem flags de debug da sessão do operador.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("DB_", "SPRING_", "LOGGING_")) and k not in ("DEBUG", "MYSQL_PWD")}
    db_port, http_port = free_port(), 8080 if args.frontend_url else free_port()
    if args.frontend_url:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", http_port))
    report.update(mysqlPort=db_port, httpPort=http_port)

    def sql(statement, database=None):
        command = [str(args.mysql_bin / "mysql.exe"), "--no-defaults", "--host=127.0.0.1",
                   f"--port={db_port}", "--user=root", "--skip-password", "--connect-timeout=2",
                   "--default-character-set=utf8mb4", "--batch", "--raw", "--skip-column-names"]
        if database:
            command.append(database)
        result = subprocess.run(command, input="SET SESSION time_zone='+00:00';\n" + statement,
                                text=True, encoding="utf-8", capture_output=True, env=env, timeout=30)
        # Não incluir SQL/credenciais em erros do provisionamento de contas.
        require(result.returncode == 0, "Falha MySQL; consulte o datadir temporário")
        return result.stdout.strip()

    def hashes():
        return {table: hashlib.sha256(sql(f"SELECT * FROM {table} ORDER BY 1;", "pharmafind_test")
                                     .encode("utf-8")).hexdigest() for table in TABLES}

    def http(path, body=None, status=200, method="GET"):
        data = None if body is None else body.encode("utf-8")
        request = urllib.request.Request(f"http://127.0.0.1:{http_port}/api/v1/medicamentos" + path,
                                         data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            response = urllib.request.urlopen(request, timeout=20)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read().decode("utf-8")
            payload = json.loads(raw, parse_float=Decimal)
            report["http"].append({"method": method, "path": path, "body": body,
                                   "status": response.code, "response": payload, "raw": raw})
            require(response.code == status, f"{method} {path}: esperado {status}, obtido {response.code}")
            require("application/json" in response.headers.get("Content-Type", ""), "Content-Type JSON")
        if status >= 400:
            code = {400: "PARAMETRO_INVALIDO", 404: "MEDICAMENTO_NAO_ENCONTRADO", 503: "DADOS_INDISPONIVEIS"}[status]
            require(set(payload) == {"erro"} and payload["erro"]["codigo"] == code, "Envelope de erro")
            require(payload["erro"]["detalhes"] == [], "Detalhes não devem expor dados internos")
            require(not re.search(r"jdbc:|SQLException|SELECT |password|stackTrace|com\.mysql", raw, re.I),
                    "Vazamento de dados internos")
        return payload

    def search(term, status=200):
        return http("?" + urllib.parse.urlencode({"termo": term}), status=status)

    def compare(med, body="{}", status=200):
        return http(f"/{med}/comparacao", body, status, "POST")

    def verify_comparison(med):
        result = compare(med)
        rows = sql(f"SELECT ID_MEDICAMENTO_FARMACIA, ID_FARMACIA, PRECO, DISPONIVEL "
                   f"FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO={med} ORDER BY PRECO,ID_FARMACIA;",
                   "pharmafind_test")
        offers = [line.split("\t") for line in rows.splitlines()] if rows else []
        valid = [row for row in offers if row[3] == "1"]
        unavailable = [row for row in offers if row[3] == "0"]
        prices = [Decimal(row[2]) for row in valid]
        expected = {"totalOfertas": len(offers), "totalDisponiveis": len(valid),
                    "menorPreco": min(prices) if prices else None,
                    "mediaPreco": (sum(prices) / len(prices)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP) if prices else None,
                    "economiaPotencial": max(prices) - min(prices) if prices else None}
        require(result["resumo"] == expected, f"Métricas API diferentes do MySQL: {med}")
        require(result["medicamento"] == http(f"/{med}"), "U03/U04: medicamento incompatível")
        require(result["localizacao"] == {"origem": None, "status": "nao_informada"}, "Sem localização")
        require(result["ordenacaoAplicada"] == result["ordenacaoSolicitada"] == "preco", "Ordenação padrão")
        for key, expected_rows in (("ofertasDisponiveis", valid), ("ofertasIndisponiveis", unavailable)):
            actual = result[key]
            require([o["ofertaId"] for o in actual] == [int(r[0]) for r in expected_rows], "IDs/ranking")
            for offer, row in zip(actual, expected_rows):
                require(offer["farmaciaId"] == int(row[1]) and offer["preco"] == Decimal(row[2]), "Par oferta/farmácia/preço")
                require(offer["disponivel"] == (row[3] == "1"), "Disponibilidade")
                require(offer["menorPreco"] == (row[3] == "1" and Decimal(row[2]) == expected["menorPreco"]), "Destaque/empate")
                require(offer["distanciaKm"] is None, "Distância não calculada na U04")
                name_address = sql(f"SELECT NOME,ENDERECO FROM FARMACIA WHERE ID_FARMACIA={int(row[1])};", "pharmafind_test").split("\t")
                require([offer["farmacia"]["nome"], offer["farmacia"]["endereco"]] == name_address, "Dados da farmácia")
                for field in ("horarioAbertura", "horarioFechamento"):
                    value = offer["farmacia"][field]
                    require(value is None or re.fullmatch(r"\d{2}:\d{2}", value), "Horário fora de HH:mm")
        return result

    try:
        if args.browser:
            test_files = sorted(str(path.relative_to(ROOT)) for path in (ROOT / "frontend/tests").glob("*.test.cjs"))
            require(test_files, "Nenhum teste JavaScript foi encontrado")
            commands = (["node", "--check", "frontend/script.js"],
                       ["node", "--check", "frontend/consulta.js"],
                       ["node", "--test", *test_files])
            for command in commands:
                result = subprocess.run(command, cwd=ROOT, env=env, text=True, encoding="utf-8",
                                        capture_output=True, timeout=30)
                require(result.returncode == 0, "Falha nos testes JavaScript: " + " ".join(command))
                if "--test" in command:
                    (output / "frontend.tap").write_text(result.stdout, encoding="utf-8")
                    frontend_totals = {}
                    for key in ("tests", "pass", "fail", "cancelled", "skipped"):
                        match = re.search(r"^(?:#|ℹ)\s+" + re.escape(key) + r"\s+(\d+)$",
                                          result.stdout, re.M)
                        require(match is not None, f"Resumo Node não encontrado para {key}")
                        frontend_totals[key] = int(match[1])
                    report["frontendTests"] = frontend_totals
        for command in (["java", "-version"], [maven, "-version"], [str(args.mysql_bin / "mysqld.exe"), "--version"]):
            result = subprocess.run(command, cwd=BACKEND, env=env, text=True, capture_output=True, timeout=30)
            require(result.returncode == 0, "Falha ao consultar versão")
            report.setdefault("versions", []).append(result.stdout + result.stderr)
        subprocess.run([str(args.mysql_bin / "mysqld.exe"), "--no-defaults", "--initialize-insecure",
                        f"--datadir={output / 'data'}"], env=env, capture_output=True, check=True, timeout=120)
        db_log = (output / "mysql.log").open("w", encoding="utf-8")
        handles.append(db_log)
        mysql_process = subprocess.Popen([str(args.mysql_bin / "mysqld.exe"), "--no-defaults",
                f"--datadir={output / 'data'}", f"--port={db_port}", "--bind-address=127.0.0.1",
                "--mysqlx=OFF", "--skip-log-bin", "--default-time-zone=+00:00", "--console"],
                env=env, stdout=db_log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 60
        while True:
            try:
                identity = sql("SELECT @@datadir,@@port,@@bind_address,@@version;")
                break
            except AssertionError:
                require(mysql_process.poll() is None and time.monotonic() < deadline, "MySQL não iniciou")
                time.sleep(.3)
        parts = identity.split("\t")
        require(Path(parts[0]).resolve() == (output / "data").resolve()
                and int(parts[1]) == db_port and parts[2] == "127.0.0.1", "Instância não é a criada pelo harness")
        report["mysqlIdentity"] = identity
        if args.sql_regression:
            command = [str(Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"),
                       "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "database/tests/Executar-Testes.ps1"),
                       "-MySqlPath", str(args.mysql_bin / "mysql.exe"), "-Port", str(db_port),
                       "-TestId", secrets.token_hex(6), "-SkipPassword"]
            with (output / "u01-sql.log").open("w", encoding="utf-8") as log:
                result = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180)
            report["sqlRegression"] = {"exit": result.returncode, "isolatedInstance": True}
            require(result.returncode == 0, "Suíte SQL U01 falhou; ver u01-sql.log")
        require(sql("SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='pharmafind_test';") == "0", "Banco já existe")
        sql("CREATE DATABASE pharmafind_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        for path in (ROOT / "database/PharmaFindDB.sql", ROOT / "database/seeds/demonstracao.sql"):
            sql(path.read_text(encoding="utf-8"), "pharmafind_test")
        report["seedHashes"] = hashes()
        password = secrets.token_hex(24)
        sql(f"CREATE USER 'pf_test'@'127.0.0.1' IDENTIFIED BY '{password}';"
            f"CREATE USER 'pf_http'@'127.0.0.1' IDENTIFIED BY '{password}';"
            "GRANT SELECT,UPDATE ON pharmafind_test.* TO 'pf_test'@'127.0.0.1';"
            "GRANT SELECT ON pharmafind_test.* TO 'pf_http'@'127.0.0.1';")
        db_env = dict(env, DB_URL=f"jdbc:mysql://127.0.0.1:{db_port}/pharmafind_test?connectTimeout=1000&socketTimeout=2000&allowPublicKeyRetrieval=true&useSSL=false",
                      DB_USERNAME="pf_test", DB_PASSWORD=password, DB_TEST_EXCLUSIVE="true")
        report["buildReused"] = args.reuse_jar
        for goals in (() if args.reuse_jar else (("clean", "test"), ("package",))):
            label = "-".join(goals)
            print(f"Maven {label} com MySQL real...", flush=True)
            started = time.time()
            with (output / f"maven-{label}.log").open("w", encoding="utf-8") as log:
                result = subprocess.run([maven, "-B", "-ntp", *goals], cwd=BACKEND, env=db_env,
                                        stdout=log, stderr=subprocess.STDOUT, timeout=300)
            suites = [ET.parse(p).getroot() for p in (BACKEND / "target/surefire-reports").glob("TEST-*.xml")
                      if p.stat().st_mtime >= started]
            totals = {k: sum(int(s.get(k, 0)) for s in suites) for k in ("tests", "failures", "errors", "skipped")}
            report["maven"].append({"command": "mvn -B -ntp " + " ".join(goals), "exit": result.returncode, **totals})
            mysql_tests = [s for s in suites if s.get("name", "").endswith("ConexaoMySqlIntegrationTest")]
            integration_total = sum(int(s.get("tests", 0)) for s in mysql_tests)
            report["maven"][-1]["mysqlTests"] = integration_total
            shutil.copytree(BACKEND / "target/surefire-reports", output / f"surefire-{label}")
            require(result.returncode == 0 and totals["tests"] >= 44
                    and not any(totals[k] for k in ("failures", "errors", "skipped")), f"Falha Maven: {label}; ver log")
            require(integration_total == 10, "Os dez testes MySQL devem ser executados")
        seed_map_path = ROOT / "database/seeds/ceps-teste.json"
        require(not (BACKEND / "src/main/resources/ceps-teste.json").exists(),
                "Existe uma cópia não oficial do mapa de CEPs no backend")
        jar_path = BACKEND / "target/pharmafind-backend-0.0.1-SNAPSHOT.jar"
        with zipfile.ZipFile(jar_path) as jar:
            packaged_map = jar.read("BOOT-INF/classes/ceps-teste.json")
        require(packaged_map == seed_map_path.read_bytes(), "O JAR não contém a fonte oficial de CEPs sem alterações")
        report["jarMapSha256"] = hashlib.sha256(packaged_map).hexdigest()
        report["jarMapSource"] = "database/seeds/ceps-teste.json"
        require(hashes() == report["seedHashes"], "Maven alterou os registros da seed")
        # Somente fixtures adicionais no banco recém-criado; esquema/seed oficiais intactos.
        sql("""
            INSERT INTO FARMACIA (ID_FARMACIA,NOME,ENDERECO,HORARIO_ABERTURA,HORARIO_FECHAMENTO)
              VALUES (9001,'Farmácia fixture','Endereço fictício','08:15:30','20:45:59');
            INSERT INTO MEDICAMENTO (ID_MEDICAMENTO,NOME,PRINCIPIO_ATIVO,CATEGORIA,DOSAGEM,APRESENTACAO,DESCRICAO) VALUES
              (9001,'QA arredondamento','QA','Fixture','1 mg','1 unidade','Fixture'),
              (9002,'QA dízima','QA','Fixture','1 mg','1 unidade','Fixture'),
              (9003,CONCAT('QA %_',CHAR(92),' literal'),'QA','Fixture','1 mg','20 unidades','Fixture'),
              (9004,CONCAT('QA %_',CHAR(92),' literal'),'QA','Fixture','1 mg','10 unidades','Fixture');
            INSERT INTO MEDICAMENTO_FARMACIA
              (ID_MEDICAMENTO_FARMACIA,ID_MEDICAMENTO,ID_FARMACIA,PRECO,DISPONIVEL,DATA_ATUALIZACAO) VALUES
              (9001,9001,9001,1.00,1,NULL),(9002,9001,2001,1.01,1,NULL),
              (9003,9002,2001,1.00,1,NULL),(9004,9002,2002,1.00,1,NULL),(9005,9002,2003,2.00,1,NULL),
              (9006,9003,2001,3.00,1,NULL);
            """, "pharmafind_test")
        report["beforeHttpHashes"] = hashes()
        app_env = dict(db_env, DB_USERNAME="pf_http", DB_TEST_EXCLUSIVE="false")
        app_log = (output / "app.log").open("w", encoding="utf-8")
        handles.append(app_log)
        app = subprocess.Popen(["java", "-jar", str(jar_path),
                "--server.address=127.0.0.1", f"--server.port={http_port}",
                "--spring.datasource.hikari.connection-timeout=10000", "--spring.datasource.hikari.validation-timeout=1000"],
                cwd=output, env=app_env, stdout=app_log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 60
        while True:
            try:
                with socket.create_connection(("127.0.0.1", http_port), timeout=.3):
                    break
            except OSError:
                require(app.poll() is None and time.monotonic() < deadline, "Aplicação não iniciou")
                time.sleep(.3)
        # CT01/03/20: busca, seleção e contrato comum entre GET e POST.
        for term in ("Dipi", "Dipirona", "dIpI", "  Dipi  "):
            result = search(term)
            require(result["termo"] == term.strip() and result["quantidade"] == 2, "Busca normalizada")
            require({m["id"] for m in result["medicamentos"]} == {1001, 1002}, "Dosagens preservadas")
            for med in result["medicamentos"]:
                require(set(med) == {"id", "nome", "dosagem", "apresentacao", "categoria", "principioAtivo", "descricao", "imagemUrl"}, "Contrato medicamento")
                require(med == http(f"/{med['id']}"), "Seleção pelo ID")
        for term in ("inexistente-qa", "' OR 1=1 --", "Dipi%", "Dipi_", "x" * 100):
            require(search(term)["medicamentos"] == [], "Busca vazia/literal")
        for term in ("%", "_", "\\", "%_\\"):
            require({m["id"] for m in search(term)["medicamentos"]} == {9003, 9004}, "Escape literal SQL")
        http("", status=400)
        for term in ("", "  ", "x" * 101):
            search(term, 400)
        for med in ("-1", "0", "abc", "2147483648"):
            http(f"/{med}", status=400)
            compare(med, status=400)
        http("/999999", status=404)
        compare(999999, status=404)
        # CT02–07 e precisão: todas as métricas são recalculadas a partir de SELECT independente.
        results = {med: verify_comparison(med) for med in (1001, 1002, 1003, 1004, 1005, 1006, 9001, 9002, 9003, 9004)}
        require(results[1001]["resumo"] == {"totalOfertas": 3, "totalDisponiveis": 2,
                "menorPreco": Decimal("8.99"), "mediaPreco": Decimal("9.99"), "economiaPotencial": Decimal("2.00")}, "CT02")
        require(any("Nenhuma oferta cadastrada" in a for a in results[1004]["avisos"]), "CT05 aviso")
        require(any("nenhuma está disponível" in a for a in results[1003]["avisos"]), "CT06 aviso")
        require(results[9001]["resumo"]["mediaPreco"] == Decimal("1.01"), "HALF_UP")
        require(results[9002]["resumo"]["mediaPreco"] == Decimal("1.33"), "Dízima")
        require(results[9001]["ofertasDisponiveis"][0]["dataAtualizacao"] is None, "Data desconhecida")
        require(results[1001]["ofertasDisponiveis"][0]["dataAtualizacao"] == "2026-11-12T12:00:00Z", "Instante UTC da seed")
        require(compare(1001, None) == results[1001], "Corpo ausente equivale a {}")
        for body in ('{"ordenacao":"preco","localizacao":null}', '{}   '):
            require(compare(1001, body) == results[1001], "Parâmetros opcionais")
        fallback = compare(1001, '{"ordenacao":"distancia"}')
        require(fallback["ordenacaoAplicada"] == "preco" and fallback["ordenacaoSolicitada"] == "distancia"
                and any("Localização não informada" in a for a in fallback["avisos"]), "CT08 fallback sem localização")
        unmapped = compare(1001, '{"ordenacao":"distancia","localizacao":{"origem":"cep","cep":"99999999"}}')
        require(unmapped["localizacao"] == {"origem": "cep", "status": "nao_mapeado"}
                and unmapped["ordenacaoAplicada"] == "preco"
                and all(o["distanciaKm"] is None for key in ("ofertasDisponiveis", "ofertasIndisponiveis")
                        for o in unmapped[key])
                and any("não contemplado" in a for a in unmapped["avisos"]), "CT11 CEP válido não mapeado")
        mapped_body = '{"ordenacao":"distancia","localizacao":{"origem":"cep","cep":"72429005"}}'
        mapped = compare(1001, mapped_body)
        require(mapped["localizacao"] == {"origem": "cep", "status": "calculavel"}
                and mapped["ordenacaoAplicada"] == "distancia"
                and all(o["distanciaKm"] is not None for o in mapped["ofertasDisponiveis"]),
                "CT09 CEP mapeado calcula e ordena ofertas disponíveis")
        tested_ceps = []
        for cep in ("72429005", "72444240", "72620100"):
            plain = compare(1001, json.dumps({"ordenacao": "distancia", "localizacao": {"origem": "cep", "cep": cep}}))
            formatted = compare(1001, json.dumps({"ordenacao": "distancia", "localizacao": {"origem": "cep", "cep": cep[:5] + "-" + cep[5:]}}))
            require(plain == formatted and plain["localizacao"]["status"] == "calculavel",
                    "CEP com/sem hífen deve produzir a mesma comparação: " + cep)
            tested_ceps.append(cep)
        require([o["distanciaKm"] for o in mapped["ofertasDisponiveis"]]
                == sorted(o["distanciaKm"] for o in mapped["ofertasDisponiveis"]),
                "Ordenação crescente por distância")
        mapped_1002 = compare(1002, mapped_body)
        farmacia_2004 = [o for group in ("ofertasDisponiveis", "ofertasIndisponiveis")
                         for o in mapped_1002[group] if o["farmaciaId"] == 2004]
        require(len(farmacia_2004) == 1 and farmacia_2004[0]["distanciaKm"] is None,
                "Farmácia 2004 permanece sem distância")
        gps = compare(1001, '{"ordenacao":"distancia","localizacao":{"origem":"gps","latitude":-15.9932,"longitude":-48.0534}}')
        require(gps["localizacao"]["status"] == mapped["localizacao"]["status"]
                and [o["distanciaKm"] for o in gps["ofertasDisponiveis"]]
                == [o["distanciaKm"] for o in mapped["ofertasDisponiveis"]],
                "GPS sintético coincide com o ponto aprovado do CEP")
        gps_1002 = compare(1002, '{"ordenacao":"distancia","localizacao":{"origem":"gps","latitude":-15.9932,"longitude":-48.0534}}')
        farmacia_2004_gps = [o for group in ("ofertasDisponiveis", "ofertasIndisponiveis")
                            for o in gps_1002[group] if o["farmaciaId"] == 2004]
        require(len(farmacia_2004_gps) == 1 and farmacia_2004_gps[0]["distanciaKm"] is None,
                "CT13: GPS autorizado não inventa distância da farmácia 2004")
        indisponiveis_com_distancia = compare(1003, mapped_body)
        require(indisponiveis_com_distancia["localizacao"]["status"] == "calculavel"
                and indisponiveis_com_distancia["ordenacaoAplicada"] == "preco"
                and all(o["distanciaKm"] is not None
                        for o in indisponiveis_com_distancia["ofertasIndisponiveis"])
                and any("Nenhuma oferta disponível possui distância conhecida" in aviso
                        for aviso in indisponiveis_com_distancia["avisos"]),
                "Distâncias indisponíveis são exibidas, mas não habilitam ranking")
        invalid_locations = (
            '{"localizacao":{"origem":"cep","cep":"7242900"}}',
            '{"localizacao":{"origem":"cep","cep":"724290055"}}',
            '{"localizacao":{"origem":"cep","cep":"72429005","latitude":0}}',
            '{"localizacao":{"origem":"cep","cep":72429005}}',
            '{"localizacao":{}}',
            '{"localizacao":"72429005"}',
            '{"localizacao":{"origem":"outro","cep":"72429005"}}',
            '{"localizacao":{"origem":"gps","latitude":-15.9}}',
            '{"localizacao":{"origem":"gps","latitude":"-15.9","longitude":-48}}',
            '{"localizacao":{"origem":"gps","latitude":91,"longitude":0}}',
            '{"localizacao":{"origem":"gps","latitude":0,"longitude":181}}',
            '{"localizacao":{"origem":"gps","latitude":1e309,"longitude":0}}',
            '{"localizacao":{"origem":"gps","latitude":-1e309,"longitude":0}}',
            '{"localizacao":{"origem":"gps","latitude":0,"longitude":1e309}}',
            '{"localizacao":{"origem":"gps","latitude":0,"longitude":-1e309}}',
            '{"localizacao":{"origem":"gps","latitude":-91,"longitude":0}}',
            '{"localizacao":{"origem":"gps","latitude":0,"longitude":-181}}',
            '{"localizacao":{"origem":"gps","latitude":null,"longitude":0}}',
            '{"localizacao":{"origem":"gps","latitude":true,"longitude":0}}',
            '{"localizacao":{"origem":"gps","latitude":[],"longitude":0}}',
            '{"localizacao":{"origem":"gps","latitude":{},"longitude":0}}',
            '{"localizacao":{"origem":"gps","longitude":0}}',
            '{"localizacao":{"origem":"gps","cep":"72429005","latitude":0,"longitude":0}}',
            '{"ordenacao":1}',
        )
        for body in invalid_locations:
            compare(1001, body, 400)
        report["u05HttpChecks"] = {
            "mappedCep": True, "unmappedCep": True, "validGps": True,
            "mappedCepsWithAndWithoutHyphen": tested_ceps,
            "invalidInputs400": len(invalid_locations), "invalidCep400": True,
            "unavailableDoesNotEnableRanking": True, "pharmacy2004NoDistance": True,
            "pharmacy2004NoDistanceWithGps": True, "jarMapIndependentOfCwd": True
        }
        for body in ('{', '[]', '{"ordenacao":{}}', '{"ordenacao":"outra"}', '{} {}', '{} lixo'):
            compare(1001, body, 400)
        report["afterHttpHashes"] = hashes()
        require(report["beforeHttpHashes"] == report["afterHttpHashes"], "GET/POST alteraram os dados")
        report["httpHealthy"] = "passed"
        if args.browser:
            browser = BrowserQA(ROOT, output, report, frontend_url=args.frontend_url)
            browser.healthy()
            browser.controlled()
            report["afterBrowserHashes"] = hashes()
            require(report["beforeHttpHashes"] == report["afterBrowserHashes"], "Navegador alterou os dados")
        # Falha de conexão real: encerra exclusivamente o mysqld iniciado acima.
        result = subprocess.run([str(args.mysql_bin / "mysqladmin.exe"), "--no-defaults", "--host=127.0.0.1",
                f"--port={db_port}", "--user=root", "--skip-password", "shutdown"], env=env, capture_output=True, timeout=30)
        require(result.returncode == 0, "Falha ao encerrar MySQL descartável")
        mysql_process.wait(timeout=30)
        require(mysql_process.returncode == 0, "MySQL não encerrou normalmente")
        search("Dipi", 503)
        http("/1001", status=503)
        compare(1001, status=503)
        if browser:
            browser.failure("mysql-indisponivel", "temporariamente indisponíveis")
            mysql_process = subprocess.Popen(mysql_process.args, env=env, stdout=db_log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 60
            while True:
                try:
                    sql("SELECT 1;")
                    break
                except AssertionError:
                    require(mysql_process.poll() is None and time.monotonic() < deadline, "MySQL não reiniciou")
                    time.sleep(.3)
            browser.recovery("mysql-restabelecido")
            app_command = app.args
            stop(app)
            browser.failure("api-indisponivel", "conectar à API")
            app = subprocess.Popen(app_command, cwd=BACKEND, env=app_env, stdout=app_log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 60
            while True:
                try:
                    with socket.create_connection(("127.0.0.1", http_port), timeout=.3):
                        break
                except OSError:
                    require(app.poll() is None and time.monotonic() < deadline, "API não reiniciou")
                    time.sleep(.3)
            browser.recovery("api-restabelecida")
            browser.js("true")
            require(not any(e["method"] == "Runtime.exceptionThrown" for e in browser.events),
                    "Exceção JavaScript não tratada no navegador")
            report["afterRecoveryHashes"] = hashes()
            require(report["beforeHttpHashes"] == report["afterRecoveryHashes"], "Recuperação alterou os dados")
        report["result"] = "passed"
    except Exception as error:
        report["result"] = "failed"
        report["failure"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        if browser:
            browser.close()
        stop(app)
        if mysql_process and mysql_process.poll() is None:
            subprocess.run([str(args.mysql_bin / "mysqladmin.exe"), "--no-defaults", "--host=127.0.0.1",
                    f"--port={db_port}", "--user=root", "--skip-password", "shutdown"], env=env, capture_output=True, timeout=30)
            if mysql_process.poll() is None:
                try:
                    mysql_process.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    stop(mysql_process)
        for handle in handles:
            handle.close()
        report["processesStopped"] = all(p is None or p.poll() is not None for p in (app, mysql_process))
        report["fimUtc"] = datetime.now(timezone.utc).isoformat()
        (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        if args.browser and not args.reuse_jar and report.get("result") == "passed":
            evidence = ROOT / "docs/evidencias/u05"
            evidence.mkdir(parents=True, exist_ok=True)
            compact = {k: v for k, v in report.items() if k != "http"}
            compact["httpChecks"] = len(report["http"])
            (evidence / "report.json").write_text(json.dumps(compact, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
            for screenshot in output.glob("u05-*.png"):
                shutil.copyfile(screenshot, evidence / screenshot.name)
        print(json.dumps({k: v for k, v in report.items() if k not in ("http", "versions", "browser")}, ensure_ascii=True), flush=True)
        print(f"Resultado: {report.get('result')}; requisições HTTP: {len(report['http'])}; relatório: {output / 'report.json'}", flush=True)


if __name__ == "__main__":
    main()
