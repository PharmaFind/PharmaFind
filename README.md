# PharmaFind

> **O melhor preço, de um jeito mais simples.**

Projeto acadêmico de Programação Web — Análise e Desenvolvimento de Sistemas, UNICEPLAC.  
Professor: **Romes Heriberto Araújo**.  
Repositório: <https://github.com/PharmaFind/PharmaFind>.

**Entrega acadêmica — U11:** [Relatório final de desenvolvimento, resultados e contribuições](docs/RELATORIO-FINAL.md), com trajetória do projeto, arquitetura, processamento de dados, contribuições dos seis integrantes e evidências reais da versão integrada após a U09 (30/11/2026).

## Como começar a desenvolver (U08)

**Primeira vez no projeto?** Leia o [Manual de instalação, Git e agentes](docs/GUIA-ONBOARDING-AGENTES.md). Ele explica: **clone/pull da `develop` do repositório oficial**, ferramentas Windows/PowerShell (Git, Java 21, MySQL e VS Code; Node/npm opcionais, não exigidos pelo frontend aprovado), instalação do **Codex** e o **prompt-padrão** que lê os arquivos MD e pergunta a Issue antes de programar.

Não comece pela `main`; atualize a `develop` e crie uma branch `feature/<numero-da-issue>-descricao` apenas depois de escolher a tarefa. O agente deve **mostrar o plano e aguardar aprovação** antes de editar arquivos.

## 1. Visão do produto

O **PharmaFind** é uma aplicação web de pesquisa de medicamentos e comparação de ofertas de farmácias **fictícias**. Nesta etapa, os dados representam o **Gama (DF) e arredores**. O visitante pesquisa, seleciona um medicamento/apresentação específica, consulta suas ofertas e compara preços. Se optar por informar localização, pode visualizar a distância **aproximada em linha reta**.

O sistema **não recomenda tratamentos, não vende, não reserva, não processa pagamentos e não disponibiliza ofertas comerciais reais**. Os preços, históricos e farmácias desta demonstração são artificiais e não podem ser usados como referência para compras.

## 2. Entrega e escopo

**Entrega final informada pela equipe: 30/11/2026 (segunda-feira).** A antiga previsão de 19/11 foi substituída. A etapa intermediária de governança e documentação ocorreu em 12/11/2026.

### Fluxo central (prioridade de implementação)

- Pesquisar nome completo/parcial e **selecionar o ID exato** do medicamento antes de mostrar ofertas, sem misturar dosagens/apresentações.
- Listar preço, farmácia, disponibilidade, endereço e horário quando cadastrados.
- Identificar ofertas **indisponíveis**, mas excluí-las de menor preço, média, economia e ranking das disponíveis.
- Calcular menor preço, média aritmética, economia potencial entre a maior e a menor oferta válida e ranking por menor preço.
- Permitir comparar sem localização; CEP de teste mapeado ou GPS consentido permite distância aproximada **em linha reta**, sem rotas ou previsão de deslocamento.
- Tratar medicamento sem oferta, todas indisponíveis, busca vazia, CEP não mapeado, GPS negado e falhas de integração.

### Funcionalidades adicionais incluídas no planejamento

- **Histórico de preços com gráfico (U09):** registros fictícios persistidos por medicamento e farmácia; evolução temporal, variação nominal e percentual quando calculáveis. Implementado localmente com Chart.js, duas séries mensais e indicadores; sem previsões ou scraping. [Issue #19](https://github.com/PharmaFind/PharmaFind/issues/19).
- **Revisão integral do frontend (U10):** auditar páginas, responsividade, navegação, acessibilidade e **as observações reais do professor**, ainda a registrar na Issue antes de afirmar correções. [Issue #20](https://github.com/PharmaFind/PharmaFind/issues/20).

**Gestão de escopo em 23/11:** não há congelamento formal do escopo. U09 (histórico/gráfico) e U10 continuam no planejamento; priorizar integração de busca e comparação. Ampliações devem ser registradas em Issue e validadas com PO/equipe quanto a prazo, dependências e evidências. **Responsáveis U02–U07 estão pendentes de validação.**

**Fora da entrega:** autenticação/cadastro no fluxo público, painel administrativo de farmácias, pagamentos, pedidos, integração automática de preços reais, recomendações clínicas, favoritos, alertas, previsão de preços, score combinado preço/distância, geocodificação de qualquer CEP e rotas por ruas.

## 3. Estado do código — U09, 30/11/2026

| Componente | Estado **verificado por inspeção e validações executadas** |
|---|---|
| Frontend | `frontend/consulta.js` busca medicamentos e consulta a comparação pela API; seleção usa o ID exato. A integração U06 foi incorporada à `develop` pelo PR [#43](https://github.com/PharmaFind/PharmaFind/pull/43). A localização opcional U05 está nesta branch, no PR [#45](https://github.com/PharmaFind/PharmaFind/pull/45), aguardando revisão humana. |
| Banco MySQL | Quatro tabelas, `APRESENTACAO` própria e carga com 6 medicamentos, 4 farmácias e 13 ofertas na massa U09 (12 anteriores preservadas), 91 pontos históricos e seis imagens; três CEPs mapeados em JSON. Evidências históricas SQL preservadas em [database/tests/RESULTADOS.md](database/tests/RESULTADOS.md). A integração JDBC foi validada em `pharmafind_test` isolado ([evidências U02](backend/tests/RESULTADOS.md)); revisão humana pendente. |
| Backend Java / Spring Boot | Busca U03, comparação U04 e localização/distância U05 estão implementadas nesta branch; a homologação técnica de U05 está registrada em [docs/U05-HOMOLOGACAO.md](docs/U05-HOMOLOGACAO.md). O PR [#45](https://github.com/PharmaFind/PharmaFind/pull/45) aguarda revisão humana. Histórico mensal U09 implementado localmente para revisão: duas séries, quatro indicadores e imagens dinâmicas. [Reprodução e evidências](docs/U09-HISTORICO-PRECOS.md). |
| API e interface | U06 está integrada à `develop` pelo PR #43. A U05 complementa o mesmo fluxo com CEP/GPS opcional, distância, ordenação e destaque independente de proximidade; evidências de navegador/API/MySQL ficam em [docs/U05-HOMOLOGACAO.md](docs/U05-HOMOLOGACAO.md). |
| Testes, agentes e ambiente | Build Maven e testes Java presentes em `backend/`; evidências e limites históricos em [backend/tests/RESULTADOS.md](backend/tests/RESULTADOS.md). `AGENTS.md` documenta orientações para agentes, **não comprova um agente instalado**. |
| Automação local U08 | Os comandos `Iniciar-PharmaFind.ps1` e `Parar-PharmaFind.ps1`, o módulo auxiliar e os testes foram incorporados da `develop` pelo PR #46 (commit `499cc98`), referente à Issue [#44](https://github.com/PharmaFind/PharmaFind/issues/44). Resultados e limitações da execução original estão em [docs/U08-AUTOMACAO-LOCAL.md](docs/U08-AUTOMACAO-LOCAL.md). |
| Governança GitHub | `main` e `develop` protegidas por regras de PR/revisão. PRs #5–#8 foram integrados à `develop`; PR [#9](https://github.com/PharmaFind/PharmaFind/pull/9) foi **aprovado pela Tainá e integrado à `main` em 16/11/2026**. |
| Trabalho rastreado | Unidades U01–U08 em Issues #10–#17, histórico U09 [#19](https://github.com/PharmaFind/PharmaFind/issues/19), auditoria frontend U10 [#20](https://github.com/PharmaFind/PharmaFind/issues/20) e revisão documental [#18](https://github.com/PharmaFind/PharmaFind/issues/18). Responsáveis de implementação ainda não confirmados. |

A integração U06 e a automação U08 já foram incorporadas à `develop`; a U05 está implementada e homologada tecnicamente nesta branch, com revisão humana do PR #45 e ratificação do desempate por distância ainda pendentes. A [revisão independente após a integração U08](docs/U05-HOMOLOGACAO.md#revisão-final-após-a-integração-u08) registra as correções residuais, testes completos e regressão do launcher, com seus limites. Os resultados se referem aos comandos efetivamente executados e não alteram estados de Issues.

## 4. Arquitetura escolhida para orientar o desenvolvimento

**Decisão atual da coordenação (23/11/2026):** stack simplificada aprovada para implementação, com revisão humana do PR ainda pendente. A escolha não significa componentes já implementados. A proposta React/Vite de 16/11 foi não adotada para este MVP.

| Camada | Escolha para implementação |
|---|---|
| Frontend | **HTML + CSS + JavaScript**, reaproveitando e corrigindo as páginas existentes; **sem React/Vite** nesta entrega. |
| Backend | **Java 21 + Spring Boot (Spring Web)**, API REST/JSON. |
| Persistência | **Spring JDBC / JdbcTemplate** + **MySQL**. |
| Build | Maven (Java). Frontend estático, sem obrigatoriedade de npm/Vite. |
| Gráficos | **Chart.js** como opção para U09 em JavaScript puro, ainda sujeito à implementação/testes. |
| Testes | JUnit/Spring Boot Test para backend; testes JavaScript e de interface a definir na U07. |
| Organização | GitHub Issues, Kanban, branches `feature/*`, PR para `develop`, revisão humana. |

As versões verificadas e as configurações de execução estão em [backend/README.md](backend/README.md). A interface integrada consome os contratos U03/U04/U05 descritos em [docs/API.md](docs/API.md); o CEP de sessão atravessa home e consulta, enquanto coordenadas GPS permanecem em memória na página de consulta. Sem localização, CEP não mapeado ou coordenadas de farmácia ausentes, a comparação por preço continua. O mapa oficial `database/seeds/ceps-teste.json` é incluído no JAR pelo Maven. Histórico U09 acrescentado localmente conforme [documentação própria](docs/U09-HISTORICO-PRECOS.md). As decisões estão explicadas nos [ADRs](docs/ADR/), em especial [ADR 001](docs/ADR/001-arquitetura.md), [ADR 004](docs/ADR/004-backend-java.md) e [ADR 006](docs/ADR/006-frontend-react.md), que registra a não adoção de React no MVP.

## 5. Como executar **o que realmente existe**

### Inicializacao automatizada no Windows (U08 / #44)

Windows 10/11 e **Windows PowerShell 5.1**, **JDK 21** (java e javac), **Maven 3.9+**,
**Python 3.7+** (biblioteca padrao `http.server`) e **MySQL 8.0.16+** instalado/configurado.
Java, Maven e Python devem estar no PATH ou ter seus caminhos informados abaixo.
O cliente MySQL e procurado no PATH e em `Program Files\MySQL\MySQL Server*\bin`.
As portas **8080** e **5501** precisam estar livres. Nao e necessario Node/npm.

Na raiz do clone, em um terminal comum (sem executar o ambiente inteiro como administrador):

```powershell
.\Iniciar-PharmaFind.ps1
```

O comando identifica a raiz pelo local do script, mesmo se chamado de outro diretorio
por caminho absoluto. Verifica ferramentas, porta/servico MySQL e solicita credenciais
com `Get-Credential`. Prefira uma conta local com **SELECT em `pharmafind_demo.*`**,
preparada pela equipe; a automacao nao cria contas nem concede privilegios.
Host fixo: `127.0.0.1`. Se o servico estiver parado, pede confirmacao e solicita UAC
somente para `Start-Service`; Java, Python e Maven continuam com o usuario comum.
Com varias instancias/servicos, informe explicitamente o alvo.

**Primeira execucao:** se `pharmafind_demo` estiver ausente (ou invisivel para a conta),
o comando pede confirmacao antes de chamar **`database/Inicializar-Demonstracao.cmd`**
em modo `--criar`. Esse inicializador verifica a ausencia com a conta administrativa
`root`, pede a senha localmente em duas conexoes e cria apenas a demonstracao ficticia.
Depois informe a conta de leitura da aplicacao. Se o banco existir, o inicializador recusa
cria-lo; nao existe reaplicacao de seed/migracao automatica. Em criacao parcial, preserve
o banco e siga o diagnostico em [database/README.md](database/README.md).

Em bancos existentes, sao consultados metadados de tabelas, colunas, tipos, nulabilidade,
collation, PKs, indices unicos, checks e FKs do DDL oficial, alem do acesso SELECT.
Essa sondagem de compatibilidade nao substitui auditoria dos dados nem procedimento de migracao.
O comando compila com `mvn -B -ntp -DskipTests package` (na primeira vez pode baixar
dependencias), inicia o JAR e aguarda uma consulta JSON real da API, com limite de tempo.
Depois serve **somente `frontend/`** em loopback na porta 5501 e abre
`http://127.0.0.1:5501/consulta.html`. A compilacao de inicializacao nao executa testes.
Busca e comparacao por preco ja estao integradas pelo PR #43. Nesta branch, a U05
acrescenta CEP/GPS opcional e distancia em linha reta, em revisao no PR #45;
o historico U09 esta implementado localmente para revisao (docs/U09-HISTORICO-PRECOS.md). A homologacao original da automacao U08 foi
executada sobre a base anterior a U05; seus resultados e limites estao no relatorio abaixo.

Para encerrar, inclusive em outro terminal/diretorio usando o caminho do script:

```powershell
.\Parar-PharmaFind.ps1
```

Somente os processos registrados por **esta copia** sao encerrados, apos conferir PID,
instante de criacao, executavel, linha de comando e identificador da execucao. MySQL,
bancos e processos externos sao preservados. Repetir o inicio de uma execucao saudavel
nao duplica processos; uma execucao parcial exige encerramento pelo comando acima.
Ha exclusao mutua entre os comandos para evitar duas inicializacoes simultaneas.

Configuracoes alternativas (somente na chamada, sem mudar PATH permanente):

```powershell
.\Iniciar-PharmaFind.ps1 -JavaHome 'C:\Ferramentas\jdk-21' `
  -MavenPath 'C:\Ferramentas\maven\bin\mvn.cmd' `
  -PythonPath 'C:\Python313\python.exe' `
  -MySqlPath 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' `
  -MySqlPort 3306 -MySqlService MySQL80 -TimeoutSeconds 180 -NoBrowser
```

Todos os parametros sao opcionais. `PHARMAFIND_MYSQL_PATH` tambem pode indicar o cliente
na sessao atual. Uma porta MySQL diferente de 3306 so inicia servico quando
`-MySqlService` foi informado; uma instancia sem servico deve ser iniciada manualmente.
`-Credential` aceita um objeto retornado por `Get-Credential`, nunca uma senha literal.
Nao colocar senhas em comandos, arquivos, perfis ou variaveis permanentes.

| Problema | Acao |
|---|---|
| `.ps1` bloqueado pela politica local | Se permitido pela equipe, usar `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Iniciar-PharmaFind.ps1` (e o mesmo para Parar). Vale apenas para esse processo; nao executar `Set-ExecutionPolicy`. Politica corporativa prevalece; usar o procedimento manual se bloquear. |
| Ferramenta ausente / Java diferente de 21 | Instalar conforme o [manual](docs/GUIA-ONBOARDING-AGENTES.md), reabrir terminal ou informar caminhos. |
| MySQL parado / UAC cancelado | Iniciar o servico correto em `services.msc` e tentar novamente; confirmar porta e instancia. |
| Credenciais invalidas / acesso negado | Conferir conta, senha e SELECT em `pharmafind_demo.*`. A senha fica somente em memoria/ambiente dos processos necessarios. |
| Esquema incompativel | Seguir [migracao revisada](database/README.md); a automacao nao altera o banco. |
| Porta ocupada | Encerrar manualmente o servidor conhecido (por exemplo Live Server :5501); o script nao mata ocupantes. |
| Maven falhou | Executar `mvn -B -ntp -DskipTests package` em `backend/`, conferir JDK e acesso ao repositorio Maven. |
| Java encerrou / API nao respondeu | Conferir acesso ao banco e portas; usar o procedimento manual abaixo para diagnostico. Processos desta tentativa sao encerrados com verificacao de identidade. |
| Registro parcial, invalido ou identidade divergente | Executar Parar. Se a identidade nao puder ser comprovada, o processo e preservado. Inspecionar o arquivo informado e o processo no Gerenciador de Tarefas antes de renomear o registro; nao apagar registros para contornar portas ocupadas. |

O registro `run.json` fica em `%LOCALAPPDATA%\PharmaFind\<hash-do-caminho-do-clone>\`,
fora do Git, sem credenciais. Nao sao gravados logs de processos com senha no ambiente;
nao habilite debug/dumps para capturar credenciais. O ambiente DB e configurado apenas
nos filhos necessarios; nao modifica as variaveis da sessao do usuario.

Teste reproduzivel, com datadir novo em `%TEMP%` e portas 8080/5501 livres:
`python -u scripts/tests/Test-AmbienteLocal.py`. Requer os mesmos pre-requisitos;
aceita `--mysql-bin 'C:/caminho/mysql/bin'`. Preserva datadir e relatorio sem senhas,
nao conecta nos bancos existentes e nao para servicos compartilhados.
Resultados e limites: [homologacao da automacao](docs/U08-AUTOMACAO-LOCAL.md).

### Procedimento manual (alternativa)

Prepare o banco e configure as credenciais conforme [backend/README.md](backend/README.md).
Em `backend/`, execute `mvn package` e `java -jar target/pharmafind-backend-0.0.1-SNAPSHOT.jar`.
Em outro terminal, na raiz, execute `python -m http.server 5501 --bind 127.0.0.1 --directory frontend`
e abra `http://127.0.0.1:5501/consulta.html`. Use Ctrl+C em cada terminal para encerrar
esses processos manuais; `Parar-PharmaFind.ps1` encerra apenas os iniciados pela automacao.
Os procedimentos detalhados de frontend e banco a seguir continuam como referencia.

### Frontend HTML/JavaScript integrado à API (U06, PR #43; U05, PR #45)

O PR [#43](https://github.com/PharmaFind/PharmaFind/pull/43) integrou busca e comparação à `develop`; a implementação e homologação técnica U05 estão no PR [#45](https://github.com/PharmaFind/PharmaFind/pull/45), direcionado à `develop` e aguardando revisão humana. Inicie um servidor estático local (por exemplo, o **Live Server** do VS Code na porta `5501`) e abra `http://localhost:5501/frontend/consulta.html` quando a raiz servida for o repositório, ou `http://localhost:5501/consulta.html` quando for `frontend/`. Não abra a página por `file://`. A consulta precisa do backend ativo em `http://localhost:8080` e de uma base configurada conforme [`backend/README.md`](backend/README.md). A API permite para desenvolvimento somente as origens `http://localhost:5501` e `http://127.0.0.1:5501`.

Na branch da PR #45, CEP pode ser definido na home e segue para consulta somente em `sessionStorage` durante a sessão; GPS exige ação/permissão na consulta e fica em memória. A busca chama `GET /api/v1/medicamentos?termo=...`; selecionar uma apresentação chama `POST /api/v1/medicamentos/{id}/comparacao`. Distâncias só aparecem quando calculáveis; a ordenação por proximidade considera ofertas disponíveis e a farmácia mais próxima é destacada independentemente do menor preço. Métricas nulas aparecem como “Não calculável”, ofertas indisponíveis ficam separadas e avisos/falhas da API são apresentados sem detalhes internos. Histórico permanece fora desta integração.

O backend e os comandos Maven estão em [`backend/README.md`](backend/README.md). A aplicação pode iniciar sem banco; isso não comprova persistência operacional. Os testes JDBC efetivamente executados em banco descartável estão em [backend/tests/RESULTADOS.md](backend/tests/RESULTADOS.md).

### Esquema MySQL isolado

O script `database/PharmaFindDB.sql` define tabelas, **mas não cria o banco nem insere registros**. Requer MySQL **8.0.16+**, InnoDB e conexões em modo estrito/UTC. Com MySQL local e permissão adequada:

```bash
mysql -u root -p -e "CREATE DATABASE pharmafind CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p pharmafind < database/PharmaFindDB.sql
```

Execute a criação somente em banco novo. Para banco existente, siga as migrações 001/002 quando aplicáveis e a 003 em etapas, com preenchimento explícito da disponibilidade/apresentação e preservação das datas desconhecidas em [database/README.md](database/README.md), que também documenta os testes isolados. Para criar `pharmafind_demo` com o esquema e a massa fictícia, use `database/Inicializar-Demonstracao.cmd`; consulte [cenários, fontes e reexecução](database/seeds/README.md). A U05 carrega no JAR o mapa oficial `database/seeds/ceps-teste.json`, sem tabela adicional nem geocodificação universal. A branch U02 contém repositórios JDBC de leitura compatíveis com `APRESENTACAO`; os testes Java usam exclusivamente `pharmafind_test` descartável. Nenhum desses comandos sobe aplicação integrada ao frontend; histórico permanece com a U09.

## 6. Organização do repositório

```text
PharmaFind/
├── .github/                # Templates de Issue e PR
├── .vscode/                # Configuração de desenvolvimento existente
├── frontend/               # Páginas HTML/CSS/JS integradas ao fluxo com API
├── backend/                # Fundação Spring Boot/JDBC, build Maven e testes Java
├── Iniciar-PharmaFind.ps1   # Inicialização automatizada local Windows (U08)
├── Parar-PharmaFind.ps1     # Encerramento dos processos desta cópia (U08)
├── scripts/
│   ├── PharmaFind.Local.ps1 # Módulo auxiliar da automação local
│   └── tests/              # Test-AmbienteLocal.py e Test-Controles.ps1
├── database/
│   ├── PharmaFindDB.sql    # Esquema de instalação sem seed
│   ├── migrations/        # Evolução do esquema legado, sem presumir disponibilidade/data
│   ├── seeds/             # Massa SQL fictícia e mapa JSON de CEPs documentados
│   ├── tests/             # Testes SQL isolados e runner PowerShell
│   ├── Inicializar-Demonstracao.cmd # Banco novo pharmafind_demo ou reaplicação da carga
│   └── README.md          # Instalação, migração e testes do banco
├── docs/
│   ├── GUIA-ONBOARDING-AGENTES.md  # Preparação da equipe e prompt Codex
│   ├── API.md              # Contratos U03/U04/U05 implementados; U09 proposto
│   ├── SPEC.md             # SPEC v1.1, refinamento documental
│   ├── U05-HOMOLOGACAO.md  # Evidências e pendências de localização/distância
│   ├── U08-AUTOMACAO-LOCAL.md # Evidências e limites da automação Windows
│   └── ADR/                # Decisões 001 a 006 (ver status de cada ADR)
├── AGENTS.md               # Orientações para agentes, não instalador de IA
├── CONTRIBUTING.md
├── CONTEXTO.md
└── README.md
```

O diretório `backend/` contém a API Java/JDBC U03/U04/U05. A integração U06 foi incorporada à `develop` pelo PR #43; a implementação e homologação técnica de localização U05 estão no PR #45, ainda aguardando revisão humana. O histórico pertence à Issue U09.

## 7. Equipe

| Integrante | Papel informado |
|---|---|
| Lucas Marques (`@lucasmarques07`) | Scrum Master, governança e apoio ao banco |
| Tainá (`@tainayyxy`) | Desenvolvimento |
| Everton (`@MrEve3`) | Desenvolvimento; GitHub confirmado em 16/11 |
| Lucas dos Santos Bezerra (`@Lucasdsantosb`) | Desenvolvimento |
| Júlia Gabrielle | Análise de requisitos |
| Roberto Carlos | Product Owner |

Papéis não equivalem a atribuição automática das Issues. Cada responsável será designado **após confirmar com o time**.

## 8. Trabalho, rastreabilidade e documentos

- [Documento de Visão — versões históricas e evolução](docs/visao/README.md): versões de setembro e outubro de 2026, com rastreabilidade até a SPEC e os ADRs.

- [Issues de implementação #10–#17](https://github.com/PharmaFind/PharmaFind/issues), U09 [#19](https://github.com/PharmaFind/PharmaFind/issues/19), U10 [#20](https://github.com/PharmaFind/PharmaFind/issues/20) e atualização da SPEC v1.1 [#18](https://github.com/PharmaFind/PharmaFind/issues/18).
- [CONTEXTO.md](CONTEXTO.md): situação e decisões; [SPEC.md](docs/SPEC.md): requisitos e testes; [API.md](docs/API.md): contratos propostos.
- [ADRs](docs/ADR/): escolhas e suas justificativas; [AGENTS.md](AGENTS.md): instruções para agentes; [CONTRIBUTING.md](CONTRIBUTING.md): contribuição e revisão.
- [Guia de instalação e preparação dos agentes (U08)](docs/GUIA-ONBOARDING-AGENTES.md): manual Windows/PowerShell, versões, solução de problemas, teste do Codex e fluxo para os integrantes. **Guia publicado na `develop` pelo [PR #23](https://github.com/PharmaFind/PharmaFind/pull/23) e aprimorado na U08.**
- Fluxo de entrega: **Issue → feature/* → PR para develop → revisão humana → merge**; entregas estáveis vão à `main` por PR revisado.

A documentação será atualizada conforme mudanças efetivamente implementadas. **Nenhuma aprovação de PR demonstra, por si só, que a aplicação ou testes integrados funcionam.**

**Atualização documental:** decisão de stack da coordenação em 23/11/2026, sob revisão no PR correspondente à [Issue #30](https://github.com/PharmaFind/PharmaFind/issues/30). Sincronização da U01 entre `main` e `develop` concluída pelo PR #29, integrado em 23/11/2026.

**Correção complementar U01 — [#33](https://github.com/PharmaFind/PharmaFind/issues/33):**
o esquema novo contém quatro tabelas, sem USUARIO; o MVP não possui autenticação nem cadastro.
Foram adicionadas apresentação própria e identidade única do medicamento, domínio de CEP/coordenadas
e integridade diária de histórico. Bases existentes usam 003a/003b; remover USUARIO exige etapa
separada, tabela vazia, ausência de dependências, backup e aprovação do alvo não descartável.
Ver [migração e recuperação](database/README.md) e [execuções reais](database/tests/RESULTADOS.md).
Nenhum banco preexistente da equipe foi migrado por esta entrega. Os testes históricos com stub não comprovavam integração. A rodada final U06 usa navegador, Java e MySQL simultaneamente em ambiente descartável: [reprodução e resultados](docs/U06-HOMOLOGACAO.md).
