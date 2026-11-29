# Backend PharmaFind

Backend Java 21 com Spring Boot, Spring Web, Spring JDBC (`JdbcTemplate`), Maven e MySQL Connector/J. A U03 fornece `GET /api/v1/medicamentos?termo={texto}` e `GET /api/v1/medicamentos/{id}`. A U04 fornece `POST /api/v1/medicamentos/{id}/comparacao`, com métricas monetárias por ID exato. A U05 integra CEPs de teste e GPS opcional ao mesmo fluxo, calcula distâncias Haversine e permite ordenar as ofertas disponíveis por proximidade; a comparação por preço continua sem localização. O JAR inclui o mapa oficial `../database/seeds/ceps-teste.json` como `ceps-teste.json`, validado ao iniciar. A homologação técnica do PR #45 passou; revisão humana permanece pendente. Consulte [U05-HOMOLOGACAO.md](../docs/U05-HOMOLOGACAO.md). O histórico U09 permanece pendente. Iniciar o processo sem banco não comprova persistência operacional.

## Pré-requisitos e banco

- JDK 21 e Maven 3.9 ou superior.
- MySQL 8.0.16 ou superior, com o esquema oficial e a carga fictícia documentados em [`../database/README.md`](../database/README.md).
- Para testes de integração, use exclusivamente o banco descartável `pharmafind_test`, preparado com `database/PharmaFindDB.sql` e `database/seeds/demonstracao.sql` da base atualizada pelo PR #34 (`APRESENTACAO` obrigatória). Confirme previamente a existência e a origem exclusiva do banco. Não recrie nem altere bancos preexistentes sem autorização.

Execute os comandos Maven a partir de `backend/`.

## Configuração

Defina as variáveis no terminal; nenhum segredo deve ser versionado. PowerShell:

```powershell
$env:DB_URL = "jdbc:mysql://127.0.0.1:3306/pharmafind_test"
$env:DB_USERNAME = "seu_usuario"
$credencial = Get-Credential -UserName $env:DB_USERNAME -Message 'Credenciais do banco descartável'
$env:DB_PASSWORD = $credencial.GetNetworkCredential().Password
$env:DB_TEST_EXCLUSIVE = "true" # Somente após confirmar que o banco é exclusivo e descartável.
```

`DB_URL` aceita propriedades Connector/J; ajuste host/porta à instância autorizada. Mantenha as variáveis somente na sessão/processos de teste, sem gravar segredos nas variáveis permanentes do Windows. As sessões configuram fuso `+00:00` e modo estrito. Os instantes são lidos como `Instant`; datas nulas permanecem `null`. Sem `DB_URL`, a configuração de execução mantém o padrão `pharmafind_demo`; isso não autoriza executar testes nesse banco.

## Frontend local

Para desenvolvimento, a interface estática usa `http://localhost:8080/api/v1` e o Live Server deve servir em `http://localhost:5501` ou `http://127.0.0.1:5501`. O controller libera CORS somente para essas duas origens, nos métodos `GET` e `POST`, com cabeçalho `Content-Type`. Se o host ou a porta do servidor estático mudar, atualize a allowlist e o teste de CORS; não use `*` nem trate essa configuração local como allowlist de produção.

## Compilar, testar e iniciar

Primeiro, em um terminal sem `DB_URL` e sem `DB_TEST_EXCLUSIVE`, execute `mvn clean compile` e `mvn test`. Isso executa os testes independentes; a integração aparece como ignorada. Em seguida, configure as variáveis acima no terminal do banco descartável confirmado e execute:

```powershell
mvn test
mvn package
java -jar target/pharmafind-backend-0.0.1-SNAPSHOT.jar
```

`mvn spring-boot:run` também inicia a aplicação. Encerre o processo com Ctrl+C. Ao terminar os testes, remova as variáveis temporárias do terminal:

```powershell
Remove-Item Env:DB_URL,Env:DB_USERNAME,Env:DB_PASSWORD,Env:DB_TEST_EXCLUSIVE -ErrorAction SilentlyContinue
$credencial = $null
```

`ConexaoMySqlIntegrationTest` exige `DB_URL` e `DB_TEST_EXCLUSIVE=true` para toda a classe e espera a seed oficial. A URL deve selecionar `pharmafind_test`; cada teste confirma também `SELECT DATABASE()` antes das operações. Confira `target/surefire-reports/TEST-com.pharmafind.repository.ConexaoMySqlIntegrationTest.xml`: os dez testes devem ter `skipped="0"`, `failures="0"` e `errors="0"`. Sem habilitação explícita, os dez são ignorados; os demais testes não dependem de servidor MySQL.

CT17 altera temporariamente a oferta 3001 para R$ 9,49/indisponível, confere a nova leitura e a data automática, reverte a transação e consulta novamente fora dela para comparar preço, disponibilidade, data e relacionamentos originais. Outro teste cobre data e delivery nulos, também com rollback verificado. Não há atualização permanente nem alteração de esquema nos testes Java.

## Verificar conexão e sessão

`ConexaoRepository.conexaoAtiva()` executa `SELECT 1`. Falhas de infraestrutura propagam as exceções controladas do Spring JDBC; não são convertidas em resultado vazio. O teste de integração consulta ainda `@@SESSION.time_zone` e `@@SESSION.sql_mode`, e valida a recuperação dos medicamentos, farmácias, ofertas, nulos e preços da seed.

`ConexaoIndisponivelTest` usa o Connector/J real contra um socket de loopback sem protocolo MySQL, com `connectTimeout=1000` e `socketTimeout=1000`. Confere `CannotGetJdbcConnectionException` e causa SQLState de conexão nos quatro repositórios, sem interromper serviços. U03/U04 mapeiam falhas de conexão para HTTP 503 com envelope uniforme, sem detalhes internos.

Validação local de 26/11/2026: Temurin 21.0.13+9 LTS, Maven 3.10.2, Spring Boot 3.5.16, Spring JDBC 6.2.19 e Connector/J 9.7.0 (versões conferidas no JAR), MySQL Server 8.0.45 em instância temporária isolada. Compilação, 19 testes com integração habilitada, empacotamento e inicialização passaram. CT17 e hashes antes/depois confirmaram a reversão das escritas. Evidências, falhas de preparação e limites em [`tests/RESULTADOS.md`](tests/RESULTADOS.md). A reprodução por outro integrante ainda depende de execução independente.

## Homologação U03/U04/U05 com HTTP e MySQL reais

Na raiz do repositório, com Java 21, Maven e Python 3 no PATH e MySQL Server/cliente
instalados no caminho padrão do Windows:

```powershell
python -u backend/tests/homologar.py
```

Para outra instalação, informe `--mysql-bin 'C:/caminho/mysql/bin'`. Python é somente
o orquestrador de testes, sem bibliotecas externas ou dependência na aplicação.
O script cria uma instância nova em pasta temporária, restrita a `127.0.0.1`, sem
conectar aos bancos existentes. Confere datadir/porta antes de criar `pharmafind_test`,
carrega esquema e seed oficiais, executa `mvn -B -ntp clean test` e `mvn -B -ntp package`
e inicia o JAR com conta de somente leitura. As credenciais aleatórias existem apenas
em memória e no ambiente dos processos filhos; não são gravadas no relatório.

CT01/CT03/CT20, CT02–CT07, precisão monetária, validações, falha real de conexão,
CEP mapeado/não mapeado, GPS sintético, fallback de proximidade e status HTTP são
verificados por HTTP. Fixtures adicionais de arredondamento, apresentações,
caracteres especiais, horários com segundos e datas nulas ficam exclusivamente nesse
banco descartável. O harness confere que o JAR contém bytes idênticos à fonte oficial
do mapa e inicia a aplicação com diretório de trabalho temporário, fora de `backend/`.
Hashes das quatro tabelas comprovam a preservação pela API;
o encerramento do MySQL próprio permite testar HTTP 503 sem parar serviços existentes.
Ao terminar, os processos próprios são encerrados; datadir, logs, XMLs Surefire e
`report.json` são preservados na pasta temporária informada na saída, inclusive em falha.
No relatório, `raw` preserva o JSON HTTP original; decimais da cópia interpretada
`response` são strings para preservar a precisão. Resultados reais e limites em
[`tests/RESULTADOS.md`](tests/RESULTADOS.md).

## Homologação integrada do frontend/API/MySQL / PRs #43 e #45

Na raiz, execute `python -u backend/tests/homologar.py --browser`. O mesmo harness
executa verificações de sintaxe JavaScript, `node --test` em todos os testes
`frontend/tests/*.test.cjs`, os dois comandos Maven acima e os testes HTTP. Enquanto
o JAR e o MySQL descartável estão ativos, serve `frontend/` na porta 5501 e controla
Brave, Chrome ou Edge headless por CDP (`PHARMAFIND_BROWSER` pode apontar para outro
executável compatível). O harness aloca uma porta temporária para a API e ajusta
somente a cópia servida de `consulta.js`; a porta 8080 e serviços preexistentes não
são alterados nem encerrados. A porta 5501 precisa estar livre.
Requer um navegador Chromium compatível e o pacote de teste Python `websocket-client`;
Python/Node são ferramentas de teste, não dependências do frontend em execução.

O navegador usa a URL real da aplicação, sem interceptação no fluxo principal.
Valida navegação CEP home→consulta, CEP não mapeado, GPS autorizado/negado,
indisponível e timeout, callbacks GPS concorrentes, remoção da localização,
RF19 e ordenação. Somente cenários complementares de respostas inválidas,
concorrência de rede e timeout substituem `fetch`, restaurado antes dos testes
de interrupção real dos serviços. O harness verifica hashes após navegador e
recuperação MySQL/API e encerra somente seus processos. Uma rodada completa U05
aprovada exporta relatório e capturas para `docs/evidencias/u05/`; logs e datadir
ficam em `%TEMP%`.
`--reuse-jar` serve apenas para depurar o roteiro e não substitui a homologação final.
Ver [matriz, resultados e limitações U05](../docs/U05-HOMOLOGACAO.md) e [homologação U06](../docs/U06-HOMOLOGACAO.md).
