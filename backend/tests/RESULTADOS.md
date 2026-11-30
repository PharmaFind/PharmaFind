# Validação técnica U02 / Issue #11 — PR #36

Data: **26/11/2026**, America/Sao_Paulo (rodada final aproximadamente 22:48).
Executada pelo agente no ambiente local, com autorização do solicitante para instância descartável.

## Referência e ambiente efetivamente utilizados

- Pasta: `C:\Codes\vscode\PharmaFind`; branch `feature/11-backend-java-persistencia`.
- HEAD: `71b69a9abdb3b74d8cd246380d5f0d0e72924d86`.
- Develop e MERGE_HEAD: `53c7ae2cf179ed553d99c5fa21bc4cfb63e7d7bb`, merge do PR #34.
  Os testes usaram a árvore local conciliada com as correções desta validação, ainda sem commit naquela rodada.
- Windows 11 amd64; Temurin **21.0.13+9 LTS**; Maven **3.10.2**;
  Git **2.53.0.windows.1**; MySQL Server/cliente **8.0.45**.
- Spring Boot **3.5.16**, Spring JDBC **6.2.19**, Connector/J **9.7.0**,
  HikariCP **6.3.3** e Tomcat **10.1.55**, conferidos no JAR produzido.
- Surefire **3.5.6**. Python **3.13.3** foi usado somente na orquestração temporária,
  sem dependência Python adicionada ao projeto.
- Issue #11, metadados dos PRs #34/#36 e PRs abertos consultados pelo conector GitHub.
  PR #34 integrado; PR #36 aberto. PRs #35 (frontend) e #38 (documentação) também abertos;
  nenhum arquivo de frontend alterado nesta validação.

## Isolamento e preparação

Somente `pharmafind_test`, na instância criada do zero em
`%TEMP%\pharmafind_u02_bxwkewkk\data`, porta **57141**, bind **127.0.0.1**,
mysqlx desabilitado e `lower_case_table_names=1`. `@@datadir`, `@@port` e `@@bind_address`
foram conferidos antes do DDL. Consulta de existência em `information_schema.schemata`
retornou **0** para `pharmafind_test`, antes de `CREATE DATABASE` sem `IF NOT EXISTS`.

O esquema `database/PharmaFindDB.sql` e a seed `database/seeds/demonstracao.sql`
foram enviados integralmente ao cliente MySQL, sem alterações. Criadas quatro tabelas;
seed confirmou 6 medicamentos, 4 farmácias e 12 ofertas. Não foram executadas migrações,
DROP DATABASE ou alterações em bancos preexistentes.

Conta de teste temporária restrita ao loopback, com `SELECT, UPDATE` em `pharmafind_test.*`.
Senha aleatória somente em memória; configuração JDBC somente no ambiente dos processos filhos.
Não foram persistidas variáveis de ambiente do Windows, credenciais, dumps ou datadirs no Git.
Os serviços `MySQL80`, `wampmysqld64` e `wampmariadb64` permaneceram parados.

## Comandos e resultados

Versões: `java -version`, `mvn -version`, `git --version`, `mysql.exe --version`,
`mysqld.exe --version`. Inspeção do artefato: `jar tf target/pharmafind-backend-0.0.1-SNAPSHOT.jar`.

Comandos Maven executados a partir de `backend/`:

| Comando / ambiente | Descobertos | Executados/aprovados | Falhas/erros | Ignorados | Resultado |
|---|---:|---:|---:|---:|---|
| `mvn clean compile` | — | — | — | — | BUILD SUCCESS; 8 fontes Java compiladas |
| `mvn test`, sem DB_URL/DB_TEST_EXCLUSIVE | 19 | 9 | 0 | 10 | BUILD SUCCESS |
| `mvn -B -ntp test`, MySQL isolado habilitado | 19 | 19 | 0 | 0 | BUILD SUCCESS |
| `mvn -B -ntp package`, mesmo MySQL | 19 | 19 | 0 | 0 | BUILD SUCCESS; JAR executável gerado |

As flags `-B -ntp` apenas controlam a saída do Maven. `package` reexecutou os mesmos
19 testes; não são 38 casos distintos. A rodada sem banco precedeu a rodada integrada.

Habilitação: DB_URL apontou para `jdbc:mysql://127.0.0.1:57141/pharmafind_test`, com
`connectTimeout=2000`, `socketTimeout=5000`, `allowPublicKeyRetrieval=true` e `useSSL=false`
somente nesta instância descartável de loopback; DB_TEST_EXCLUSIVE=true.
DB_USERNAME/DB_PASSWORD foram configuradas no ambiente filho, sem valores sensíveis neste registro.

Surefire conferido diretamente nos XMLs e copiado localmente por rodada:

| Classe | Aprovados na integração | Aprovados em package |
|---|---:|---:|
| PharmaFindApplicationTest | 1 | 1 |
| ConexaoRepositoryTest | 2 | 2 |
| MedicamentoRepositoryTest | 4 | 4 |
| OfertaRepositoryTest | 1 | 1 |
| ConexaoIndisponivelTest | 1 | 1 |
| ConexaoMySqlIntegrationTest | **10** | **10** |

`TEST-com.pharmafind.repository.ConexaoMySqlIntegrationTest.xml` confirmou
`tests="10" failures="0" errors="0" skipped="0"` nas duas rodadas habilitadas.

Preparação e execução foram orquestradas pelo script **temporário, não versionado**
`python -u target/validar_u02.py`. Ele chamou `mysqld --no-defaults --initialize-insecure`
no datadir novo; depois iniciou `mysqld --no-defaults --datadir=<novo> --port=57141
--bind-address=127.0.0.1 --mysqlx=OFF --skip-log-bin --default-time-zone=+00:00 --console`.
O cliente recebeu explicitamente host/porta/conta e os arquivos oficiais por stdin.
Os comandos reproduzíveis do backend estão em [../README.md](../README.md);
a criação/carregamento de banco novo está em [../../database/README.md](../../database/README.md).

## Cobertura e falha controlada de conexão — CT14/CT15

- Pesquisa parcial sem distinguir caixa; IDs existentes/inexistentes; separação das dosagens
  e apresentação própria conferidas por ID. Ordenação textual `1 g` antes de `500 mg` testada separadamente.
- Entradas nula/vazia/branca, limite de 100 e recusa de 101 caracteres; `%`, `_`, barra invertida
  e tentativa `' OR 1=1 --` tratados literalmente. Parâmetros vinculados também verificados com Mockito.
- Ofertas por medicamento, ausência de ofertas, todas indisponíveis, relacionamentos, preços
  BigDecimal com escala, ordenação crescente e empate por ID da farmácia. Oferta 3003/7,50
  indisponível permanece na persistência, antes de 3001/8,99 e 3002/10,99 na ordenação por preço.
- CEP/coordenadas/horários ausentes, delivery nulo e data nula preservados; fixtures temporárias revertidas.
- SELECT 1 real, sessão `+00:00`, modo `STRICT_ALL_TABLES` e leitura do instante UTC da seed conferidos.

`ConexaoIndisponivelTest` executou o driver Connector/J real contra socket reservado em
127.0.0.1 **sem protocolo MySQL**, sem parar serviços. `connectTimeout=1000` e
`socketTimeout=1000`, limite total de 10 s. Nos quatro repositórios, ocorreu
`CannotGetJdbcConnectionException`, com causa SQLException e SQLState iniciado por `08`.
Nenhuma chamada retornou lista vazia ou dados artificiais. Duração: **4,370 s** sem banco,
**4,238 s** na integração, **4,200 s** em package. Não é teste com mock nem teste de resposta HTTP.

## CT17 e preservação dos dados

O teste alterou a oferta 3001 para **9,49/indisponível**, consultou os novos valores e
conferiu o instante automático contra o relógio do servidor. A transação foi revertida;
nova consulta fora dela comparou todos os campos das ofertas do medicamento 1001 ao estado inicial.

Consulta independente após `test`/`package`, com sessão UTC:

```text
ID_MEDICAMENTO_FARMACIA  PRECO  DISPONIVEL  DATA_ATUALIZACAO
3001                    8.99   1           2026-11-12 12:00:00
```

O arquivo oficial `database/tests/verificar-inicializacao.sql` foi executado antes/depois
e novamente após iniciar a aplicação. Seus sete booleanos permaneceram **1**;
HISTORICO_PRECO permaneceu vazio. Hashes de todos os campos dos três conjuntos:

| Conjunto | SHA-256 idêntico antes/depois |
|---|---|
| medicamentos | `7361a54427631b98e2f0dbb3e03d4b4b55d5dceeb7eeda5d5af2af24d186b967` |
| farmacias | `916558885307058054789d2071dfc02bc22698422b088182f247389d9c544303` |
| ofertas | `a76abc2f8b23810c79d0f83058c8f438c31ef46bfa11fe44f66229a60cc9cf7a` |

## Inicialização e encerramento

Executado: `java -jar target/pharmafind-backend-0.0.1-SNAPSHOT.jar
--server.address=127.0.0.1 --server.port=49744`, com o ambiente filho do banco descartável.
Log às **22:48:53 -03:00**: `Tomcat started on port 49744` e
`Started PharmaFindApplication in 2.179 seconds`. Conexão TCP na porta HTTP confirmada.
Isso comprova inicialização do JAR; a conectividade MySQL é demonstrada pelos dez testes JDBC.

Aplicação encerrada após a verificação. `mysqladmin --no-defaults --host=127.0.0.1
--port=57141 --user=root --skip-password shutdown`: saída **0**, processo MySQL saída **0**,
porta **57141 fechada**. Datadir temporário preservado para inspeção, fora do repositório;
nenhum banco foi apagado. Os serviços existentes continuam parados.

## Falhas de preparação e limitações

- Primeira compilação e tentativa integrada no sandbox falharam antes dos testes:
  cache Maven inacessível em `C:\.m2\repository`. Reexecuções externas autorizadas usaram
  o cache do usuário e passaram; nenhuma configuração permanente do Maven foi alterada.
- Primeira instância temporária, porta 57410: cliente recusou `--no-login-paths`.
  Após retirar a opção, a configuração `--skip-name-resolve` recusou root/127.0.0.1
  (erro 1130). Essa instância, sem banco de teste criado, foi encerrada pelo PID próprio;
  nenhum serviço compartilhado foi interrompido. Datadir preservado.
- Segunda instância, porta 51793: esquema/seed carregados, mas Maven parou no acesso ao cache,
  sem executar testes. Foi encerrada com `mysqladmin shutdown`, saída 0 e porta fechada.
  Terceira instância, porta 57141: rodada completa descrita acima, com sucesso.
- Mockito/JDK emitiram avisos de carregamento dinâmico de agente e class sharing;
  não causaram falhas no Java 21 utilizado.
- Não executados Linux, outro JDK/MySQL, desempenho, concorrência ou reprodução por segundo integrante.
- Não implementados/testados endpoints, handlers HTTP, services de negócio, motor de preços,
  integração do frontend ou gráfico. A aprovação continua exigindo revisão humana independente.
- Na conclusão da rodada de testes, o merge local permanecia aberto por não haver autorização
  para commit. Até aquele momento, nenhum commit, push, PR novo, aprovação, merge remoto
  ou atualização de Issue/Project havia sido realizado. A revisão para publicação está registrada abaixo.

Correções: conflitos de README/API conciliados; documentos mesclados ajustados ao esquema de
quatro tabelas e à fundação Java real; teste de medicamentos/ofertas validado por ID, com ordenação
separada; import duplicado removido; casos de borda, falha real de conexão e verificação de rollback
adicionados. SQL de produção, esquema/seed e registros históricos do banco foram preservados.

Conferência final: `git ls-files -u` sem entradas; `git diff --check` e
`git diff --cached --check` sem erros. Somente README/API foram adicionados ao índice
para marcar a resolução, além do conteúdo já preparado pelo merge antes desta validação.
`git diff MERGE_HEAD -- database` e `git diff HEAD -- backend/src/main backend/pom.xml`
sem diferenças: contribuições SQL do PR #34 e código de produção do PR #36 preservados.

Arquivos desta validação: README.md, CONTEXTO.md, backend/README.md,
backend/src/test/java/com/pharmafind/repository/{ConexaoMySqlIntegrationTest,MedicamentoRepositoryTest,ConexaoIndisponivelTest}.java,
backend/tests/RESULTADOS.md, docs/API.md, docs/ADR/003-persistencia-demonstrativa.md
e docs/GUIA-ONBOARDING-AGENTES.md. As demais alterações já preparadas no índice pertencem
ao merge da develop, não a novas mudanças no banco por esta validação.

Artefatos locais ignorados pelo Git: `target/surefire-reports/` e
`target/validacao-u02/{sem-mysql,integracao,package}/`, logs e `summary.json`.
Este documento é o registro curado versionável; os artefatos brutos e datadirs não integram a entrega.

**Parecer técnico:** fundação U02 apta à revisão humana. Fechamento da Issue depende também da
reprodução por outro integrante e da revisão independente; até lá, preferir `Refs #11` a `Closes #11`.

## Revisão para publicação autorizada — 26/11/2026

O solicitante autorizou posteriormente dois commits e a atualização do PR #36.
O primeiro commit, `21eec81`, concluiu o merge local com pais `71b69a9` e `53c7ae2`,
preservando as resoluções de README/API. As correções adicionais são entregues em commit separado.

Nesta revisão, os XMLs e logs das três rodadas foram conferidos novamente, sem executar
novos testes Maven: 9 aprovados/10 ignorados sem banco e 19 aprovados/0 ignorados tanto na
integração quanto em package, sempre sem falhas/erros. CT17, hashes, inicialização e encerramento
conferem com `target/validacao-u02/summary.json`. Não houve mudança posterior no código testado.

Esquema e seed são idênticos aos do PR #34 (commit `e300e70` e develop `53c7ae2`),
com blobs Git `53c65f097bca12dab452efacbf63f84694e7538b` e
`0edccc8e8200685e49446fe14fac68ad76866160`, respectivamente. A pasta database inteira
permanece igual à develop integrada; código de produção Java/POM permanecem iguais a `71b69a9`.

Revisados arquivos preparados, correções adicionais e novos arquivos; não foram encontradas
credenciais reais ou dados sensíveis nos arquivos destinados à publicação. A busca por nomes
de artefatos e padrões de chaves/tokens também não encontrou candidatos. Compilação, logs e
scripts temporários permanecem locais em `backend/target/`, ignorados pelo Git e fora dos commits.
O histórico e a autoria dos commits originais foram mantidos. Revisão independente e reprodução
por outro integrante continuam pendentes; não há autorização para aprovar, integrar remotamente
ou encerrar a Issue #11.

## Implementação U04 — comparação de ofertas — 28/11/2026

- `git diff --check`: passou após corrigir o espaço em branco detectado na documentação.
- `mvn test` (diretório `backend/`): não executado. O comando `mvn` não está disponível; a verificação de `java`, `mvn`, `mvnw`, `.mvn` e variáveis `JAVA`/`MAVEN` não encontrou toolchain ou Maven Wrapper.
- Build, testes unitários novos CT02–CT07 e integração MySQL permanecem sem execução neste ambiente. A compilação e os testes precisam ser executados com JDK 21 e Maven disponíveis.

## Homologação U03/U04 — Issues #12/#13 — 28/11/2026

Os registros anteriores descrevem suas respectivas rodadas. Esta homologação executou
o código integrado dos PRs #39/#40 e corrigiu dois defeitos de contrato da U04.
U03 e U04 estão tecnicamente aptas à revisão para encerramento; a revisão humana,
o merge deste PR e a atualização/encerramento das Issues continuam pendentes.

### Base, escopo e ambiente

- Pasta `C:\Codes\vscode\PharmaFind`; branch `feature/12-13-homologacao-backend`,
  já existente, limpa e idêntica à develop quando o trabalho começou.
- `git fetch origin` e conferência remota: base `4a36771b019b0619be1632b20d541489e3fe7799`.
  Develop local conferida por `git switch develop` e `git merge --ff-only origin/develop`,
  sem mudanças, seguido de retorno à feature. Nenhuma reescrita de histórico.
- PR #39 integrado em `46803f8`; PR #40 em `4a36771`; U02/PR #36 em `0b4a38c`;
  U01/#33/PR #34 em `53c7ae2`, todos ancestrais da base.
  Issues, metadados, revisões dos PRs e ausência de PRs abertos consultados no GitHub.
- Windows 11 amd64, Temurin **21.0.13+9**, Maven **3.10.2**, MySQL **8.0.45**,
  Python **3.13.3**, Git **2.53.0.windows.1**, verificados por seus comandos de versão.
- JAR inspecionado com `jar tf`: Spring Boot **3.5.16**, Spring JDBC **6.2.19**,
  Connector/J **9.7.0**, HikariCP **6.3.3**, Tomcat **10.1.55**.
- Alterações limitadas a backend, testes e documentação U03/U04. `database/` e frontend
  preservados. Não implementados localização, histórico, autenticação ou novos endpoints.

### Defeitos reproduzidos e correções

1. **JSON com conteúdo extra:** `{} {}` era aceito com HTTP 200; o parser lia apenas
   o primeiro objeto. Habilitado `spring.jackson.deserialization.fail-on-trailing-tokens`.
   JSON malformado, tipos incompatíveis e conteúdo após o objeto retornam 400 no envelope
   `PARAMETRO_INVALIDO`, sem expor a exceção do parser.
2. **Horários com segundos:** `LocalTime.toString()` produzia `08:15:30` em vez de
   `08:15`. Aplicado `DateTimeFormatter` fixo `HH:mm`; horários desconhecidos continuam `null`.

Antes das correções, executado em backend:
`mvn -B -ntp '-Dtest=MedicamentoControllerTest,ComparacaoServiceTest' test`.
Resultado: **13 testes, 2 falhas**, exatamente nas duas novas regressões; sem erros.
Depois das correções, ambos passaram na suíte completa e também nas requisições ao JAR.
Nenhum teste ou resultado esperado foi relaxado. Não foi encontrado defeito funcional
na busca/seleção U03 nem nos cálculos monetários existentes da U04.

### Execução reproduzível e isolamento

Comando na raiz: `python -u backend/tests/homologar.py`.
O harness versionado usa somente a biblioteca padrão Python para orquestrar os
binários locais, os testes JUnit existentes e requisições HTTP reais ao JAR.
Os comandos Maven, a partir de backend, são `mvn -B -ntp clean test` e
`mvn -B -ntp package`, sem seleção parcial de testes na homologação completa.

Cada execução cria um datadir novo em `%TEMP%\pharmafind_u03_u04_*`, inicia
`mysqld --no-defaults --initialize-insecure` e depois uma instância exclusiva,
bind `127.0.0.1`, porta livre, mysqlx desligado, fuso UTC. Antes do DDL, confere
`@@datadir`, `@@port`, `@@bind_address`, versão e inexistência de `pharmafind_test`.
Cria esse banco sem `IF NOT EXISTS` e aplica integralmente os arquivos oficiais
`database/PharmaFindDB.sql` e `database/seeds/demonstracao.sql`, sem modificar seu conteúdo.

Conta temporária dos testes JDBC: SELECT/UPDATE, para fixtures com rollback da U02.
Conta HTTP separada: **somente SELECT**. Senha aleatória exclusivamente em memória/
ambiente dos filhos. Nenhum banco preexistente é acessado; nenhum serviço ou política
global do Windows é modificado. Aplicação e MySQL próprios são encerrados ao terminar;
datadir e evidências brutas são preservados, fora do Git.

### Resultados das rodadas

| Rodada | Testes Java | Falhas/erros | Ignorados | HTTP | Resultado |
|---|---:|---:|---:|---:|---|
| Baseline, `mvn -B -ntp clean test`, sem habilitar MySQL | 42 | 0 | 10 | — | 32 aprovados; integração ainda não comprovada |
| Regressões novas, antes da correção | 13 | 2/0 | 0 | — | Dois defeitos reproduzidos |
| MySQL isolado, primeira homologação completa | 44 | 0 | 0 | 68 | clean test, package e HTTP aprovados |
| Repetição com limite do pool de 1 segundo no harness | 44 | 0 | 0 | 1 | clean test/package passaram; primeira busca retornou 503 |

Na primeira homologação completa, pasta `%TEMP%\pharmafind_u03_u04_zavy43xg`,
MySQL **52598**, HTTP **52599**, execução **23:07:16–23:08:56 -03:00**.
Surefire confirmou 44/0/0/0 tanto em clean test quanto em package.
São **44 casos Java distintos**, sendo **10 de integração JDBC**, e **68 requisições HTTP**,
com várias asserções por resposta; package repete os mesmos casos, sem aumentar a cobertura.
Distribuição HTTP dessa rodada: **45 respostas 200, 18 respostas 400, 2 respostas 404 e 3 respostas 503**.

### Cenários econômicos e fluxo integrado

Cada comparação foi conferida contra SELECT independente de ofertas e farmácias.
A busca `Dipi` retornou IDs **1001/500 mg/20 comprimidos** e **1002/1 g/10 comprimidos**;
GET por ID e objeto `medicamento` do POST coincidiram. As ofertas 3001–3003 só apareceram
no ID 1001; 3004–3005, somente no ID 1002. U03 não retorna ofertas na busca ou nos detalhes.

| Cenário | Medicamento | Total/disponíveis | Menor | Média | Economia | Resultado |
|---|---:|---:|---:|---:|---:|---|
| A / CT02 | 1001 | 3/2 | 8,99 | 9,99 | 2,00 | 7,50 indisponível visível, sem destaque; ranking 8,99 → 10,99 |
| B / CT04 | 1005 | 1/1 | 12,00 | 12,00 | 0,00 | Oferta única |
| C / CT05 | 1004 | 0/0 | null | null | null | Arrays vazios e aviso |
| D / CT06 | 1003 | 3/0 | null | null | null | Três indisponíveis, nenhum destaque |
| E / CT07 | 1006 | 3/3 | 15,90 | 16,77 | 2,60 | Farmácias 2001 e 2002 empatadas e destacadas, nessa ordem |
| F / CT03 | 1002 | 2/2 | 14,00 | 15,00 | 2,00 | Outra dosagem, sem mistura com 1001 |
| G / HALF_UP | 9001 (fixture) | 2/2 | 1,00 | 1,01 | 0,01 | Média exata 1,005 arredondada para 1,01 |
| G / dízima | 9002 (fixture) | 3/3 | 1,00 | 1,33 | 1,00 | Média de 1,00/1,00/2,00 |

Fixtures adicionais somente no banco descartável: farmácia 9001 com horários contendo
segundos; medicamentos 9001/9002 de precisão; 9003/9004 com mesmo nome/dosagem e
apresentações distintas; nomes contendo `%`, `_` e barra invertida; datas de atualização nulas.
Nenhuma fixture substitui dados da seed. Preços zero, negativos e nulos foram cobertos
no teste unitário existente do motor; o esquema oficial impede sua persistência.
`BigDecimal`, HALF_UP, oferta única e desempate por farmaciaId já constavam na seção 6.2
e no PR #40 integrado/revisado. Foram removidas marcações antigas conflitantes de proposta
na SPEC, sem declarar aprovação nova de localização, distância ou histórico.

Outras verificações HTTP: nome completo/parcial, caixa mista, espaços, termo de 100/101
caracteres, ausência/vazio, CT20 sem correspondência, caracteres SQL literais com
correspondências positivas, tentativa de injeção, IDs negativos/zero/não numéricos/
overflow/inexistentes, corpo ausente e `{}`, ordenação inválida, JSON truncado/tipos
incompatíveis/conteúdo extra, fallback por preço com aviso de U05, datas UTC/nulas,
horários HH:mm/nulos e contrato JSON numérico monetário. Nenhum cálculo de localização.

Após o fluxo saudável, `mysqladmin shutdown` encerrou exclusivamente a instância criada;
busca, detalhes e comparação retornaram **503 DADOS_INDISPONIVEIS**, sem SQL,
credenciais ou stack traces. Não são respostas simuladas por mocks.

### Preservação e limitações

Hashes SHA-256 de SELECT de todos os campos, ordenado pela PK, idênticos antes/depois
dos testes JDBC e, em outra comparação de snapshots, antes/depois de GET/POST com fixtures.
Hashes da rodada HTTP completa (iguais nos dois snapshots):

| Tabela | SHA-256 |
|---|---|
| MEDICAMENTO | `b7887d6f6def18ce72be6a25d62c7bb01abe591ee7258ccc23169e58b47f8971` |
| FARMACIA | `1a6a4c75b8bf332d6fd1473119b84789b18c908aee8c7064f7ad52de53737ac6` |
| MEDICAMENTO_FARMACIA | `e071d41aec28d492372c7759b9c572fd6df234804fdeecfbdc4e4e57229b8c1b` |
| HISTORICO_PRECO | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (vazio) |

Evidências por rodada: `report.json`, `maven-clean-test.log`, `maven-package.log`,
`surefire-clean-test/`, `surefire-package/`, `app.log` e `mysql.log` na pasta temporária.
`raw` preserva a resposta HTTP original; a cópia interpretada no relatório registra
decimais como strings para preservar precisão. Este arquivo é a evidência curada versionada.

Limitações/falhas registradas: sandbox impediu acesso ao cache Maven em `C:\.m2\repository`;
reexecução autorizada fora dele usou o cache do usuário. A tentativa isolada
`rujo_ff_` não executou Maven/HTTP e encerrou o próprio MySQL; o harness foi ajustado
para não contabilizar XMLs de rodada anterior quando Maven nem chega aos testes.
Uma chamada inicial ao Maven precisou de aspas no argumento `-Dtest` com vírgula do PowerShell.
A repetição `rsgnkkif` passou os testes/build, mas falhou na primeira conexão HTTP:
inicialização do JAR levou 33,631 s e o pool estava limitado artificialmente a 1 s pelo harness.
Esse limite exclusivo de teste foi elevado para 10 s, sem alteração de produção ou
das asserções/status esperados; o resultado da nova execução consta no complemento abaixo.
Avisos de MockBean obsoleto e Mockito/agente dinâmico não causaram falhas.

Sem bloqueio funcional identificado na rodada completa aprovada. Permanecem revisão
humana deste PR e merge antes do encerramento, além de reprodução por outro integrante.
Não executados Linux, outro JDK/MySQL, desempenho, concorrência, frontend, localização U05
ou histórico U09; essas frentes não fazem parte desta homologação de U03/U04.

### Rodada final e referência do código validado

- **Commit `23f684c78424792f8f695fe0d76867c3d23b2ec1`** contém exatamente as correções,
  testes Java e harness usados na rodada final. A execução ocorreu sobre a base
  `4a36771` com esses arquivos locais; o commit foi criado depois do sucesso, sem
  alteração posterior de código/testes. O commit seguinte atualiza somente documentação.
- Comando: `python -u backend/tests/homologar.py`, fora do sandbox, autorizado.
  Pasta `%TEMP%\pharmafind_u03_u04_98ti1o95`, **23:22:26–23:28:06 -03:00, 28/11/2026**.
  MySQL **58900**, HTTP **58901**, datadir/porta/bind novamente conferidos antes do DDL.
- `mvn -B -ntp clean test`: **44 testes, 0 falhas, 0 erros, 0 ignorados**, saída 0.
  `mvn -B -ntp package`: mesmos **44/0/0/0**, saída 0; JAR gerado e iniciado.
- **68 requisições HTTP aprovadas**, incluindo os três 503 após desligar o MySQL próprio.
  CT01/CT03/CT20, CT02–CT07 e precisão passaram novamente. As duas regressões corrigidas
  passaram tanto em JUnit quanto por HTTP real. Nenhum resultado esperado foi alterado.
- Hashes antes/depois idênticos aos da tabela acima, nas quatro tabelas.
  `httpHealthy=passed`, `result=passed`, `processesStopped=true` no relatório final.
- Revisados diff de produção, regressões, harness e documentação; `git diff --check`
  e `git diff --cached --check` passaram. Sem alteração em database/ ou frontend e
  sem credenciais, datadirs, JARs ou logs brutos preparados para publicação.
- **U03/#12: tecnicamente apta para encerramento após revisão/merge desta homologação.**
  **U04/#13: tecnicamente apta nas mesmas condições.** Nenhuma pendência funcional bloqueante
  encontrada no escopo; integração do frontend/localização/histórico e execução por outro
  integrante permanecem atividades próprias. Não houve aprovação automática, merge ou
  fechamento de Issues pelo agente.

### Publicação pelo conector GitHub

O push HTTPS convencional falhou por falta de autenticação nesta sessão. A tentativa
com Git Credential Manager, sem interação, confirmou ausência de credencial disponível;
nenhuma configuração global foi alterada. A publicação foi preparada pelo conector GitHub,
que cria novos identificadores de commit. O código correspondente é
`a82768939345a87ca3ce2828f535f8871d2bb540`, com árvore Git
`5f58d8ead8b8c6d5d8f2efcd1e173f6213785ba0`, **idêntica** à do commit local validado
`23f684c78424792f8f695fe0d76867c3d23b2ec1`. Isso confirma igualdade de todos os arquivos,
incluindo os que não foram alterados. Os commits locais originais são preservados em
`feature/12-13-homologacao-backend-local`; a feature solicitada acompanha a publicação.
O PR descreve os commits efetivamente publicados. Não houve force push ou reset.

## Homologação final U06 / PR #43 — 29/11/2026

A rodada integrada acrescenta Brave headless e frontend HTTP ao harness deste
diretório, mantendo MySQL descartável com identidade conferida e conta SELECT
no JAR. O comando é `python -u backend/tests/homologar.py --browser`; ele executa
os testes JavaScript, `mvn -B -ntp clean test`, `mvn -B -ntp package`, HTTP real,
CORS e navegador, incluindo interrupção/recuperação dos serviços próprios.

Os resultados finais, a matriz e as falhas de preparação estão em
[U06-HOMOLOGACAO.md](../../docs/U06-HOMOLOGACAO.md); o relatório resumido fica em
[docs/evidencias/u06/report.json](../../docs/evidencias/u06/report.json).
As contagens anteriores permanecem históricas. Os testes controlados com stub
são complementares; não substituem a execução simultânea de navegador, Java e
MySQL registrada na rodada final. Revisão humana e merge não foram executados.
