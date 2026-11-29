"""U03/U04: MySQL descartável, Maven e HTTP real, sem dependências Python externas.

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
    args = parser.parse_args()
    for tool in ("mysqld", "mysql", "mysqladmin"):
        require((args.mysql_bin / (tool + ".exe")).is_file(), f"Ferramenta ausente: {tool}")
    maven = shutil.which("mvn.cmd") or shutil.which("mvn")
    require(maven and shutil.which("java"), "Java e Maven devem estar no PATH")
    output = Path(tempfile.mkdtemp(prefix="pharmafind_u03_u04_"))
    print(f"Evidências e datadir: {output}", flush=True)
    report = {"inicioUtc": datetime.now(timezone.utc).isoformat(), "http": [], "maven": []}
    report["baseCommit"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report["branch"] = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    before_log = BACKEND / "target/homologacao-regressao-antes.log"
    if before_log.exists():
        shutil.copyfile(before_log, output / before_log.name)
    mysql_process = app = None
    handles = []
    # Não herdar credenciais/conexões nem flags de debug da sessão do operador.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("DB_", "SPRING_", "LOGGING_")) and k not in ("DEBUG", "MYSQL_PWD")}
    db_port, http_port = free_port(), free_port()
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
        for goals in (("clean", "test"), ("package",)):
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
            shutil.copytree(BACKEND / "target/surefire-reports", output / f"surefire-{label}")
            require(result.returncode == 0 and totals["tests"] >= 44
                    and not any(totals[k] for k in ("failures", "errors", "skipped")), f"Falha Maven: {label}; ver log")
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
        app = subprocess.Popen(["java", "-jar", "target/pharmafind-backend-0.0.1-SNAPSHOT.jar",
                "--server.address=127.0.0.1", f"--server.port={http_port}",
                "--spring.datasource.hikari.connection-timeout=10000", "--spring.datasource.hikari.validation-timeout=1000"],
                cwd=BACKEND, env=app_env, stdout=app_log, stderr=subprocess.STDOUT)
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
                require(set(med) == {"id", "nome", "dosagem", "apresentacao", "categoria", "principioAtivo", "descricao"}, "Contrato medicamento")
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
        fallback = compare(1001, '{"ordenacao":"distancia","localizacao":{"origem":"cep","cep":"72429005"}}')
        require(fallback["ordenacaoAplicada"] == "preco" and fallback["ordenacaoSolicitada"] == "distancia"
                and any("U05" in a for a in fallback["avisos"]), "Fallback U05 sem calcular localização")
        for body in ('{', '[]', '{"ordenacao":{}}', '{"ordenacao":"outra"}', '{} {}', '{} lixo'):
            compare(1001, body, 400)
        report["afterHttpHashes"] = hashes()
        require(report["beforeHttpHashes"] == report["afterHttpHashes"], "GET/POST alteraram os dados")
        report["httpHealthy"] = "passed"
        # Falha de conexão real: encerra exclusivamente o mysqld iniciado acima.
        result = subprocess.run([str(args.mysql_bin / "mysqladmin.exe"), "--no-defaults", "--host=127.0.0.1",
                f"--port={db_port}", "--user=root", "--skip-password", "shutdown"], env=env, capture_output=True, timeout=30)
        require(result.returncode == 0, "Falha ao encerrar MySQL descartável")
        mysql_process.wait(timeout=30)
        require(mysql_process.returncode == 0, "MySQL não encerrou normalmente")
        search("Dipi", 503)
        http("/1001", status=503)
        compare(1001, status=503)
        report["result"] = "passed"
    except Exception as error:
        report["result"] = "failed"
        report["failure"] = f"{type(error).__name__}: {error}"
        raise
    finally:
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
        print(json.dumps({k: v for k, v in report.items() if k not in ("http", "versions")}, ensure_ascii=True), flush=True)
        print(f"Resultado: {report.get('result')}; requisições HTTP: {len(report['http'])}; relatório: {output / 'report.json'}", flush=True)


if __name__ == "__main__":
    main()
