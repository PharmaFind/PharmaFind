# Homologação U05 — localização e distância opcional

**Revisão final independente:** aprovada tecnicamente em 29/11/2026 sobre o commit
`56e5937`, após o merge `6ab8523`. Resultados atuais na seção
[Revisão final após a integração U08](#revisão-final-após-a-integração-u08).
Revisão humana do PR #45 e ratificação do desempate continuam pendentes.

## Rodada inicial — registro histórico

- **Issue:** [#14](https://github.com/PharmaFind/PharmaFind/issues/14)
- **PR:** [#45](https://github.com/PharmaFind/PharmaFind/pull/45), direcionado a `develop`
- **Branch:** `feature/14-localizacao-distancia`
- **Execução original:** 29/11/2026; Windows 11 x64
- **Estado:** homologação técnica aprovada; revisão humana e ratificação do desempate ainda pendentes

### Ambiente e isolamento originais

- Temurin OpenJDK 21.0.13.1; Maven 3.10.2; Node.js 26.13.1; Python 3.11.9.
- MySQL Community 8.0.46 em `datadir` temporário novo criado pelo harness; navegador Chrome headless 158.0.8127.88.
- Os testes usaram apenas o banco descartável `pharmafind_test`, criado nessa execução. Nenhum banco preexistente foi usado. As fixtures QA foram inseridas somente nesse banco temporário.
- O servidor Java foi iniciado com diretório de trabalho fora do backend e carregou o mapa pelo JAR. A API já ocupava a porta usual `8080`; o serviço existente foi preservado, e o harness usou porta temporária para sua própria instância, ajustando apenas a cópia servida do JavaScript.
- GPS foi exercitado com coordenadas sintéticas e permissões emuladas no Chrome; nenhuma posição real foi coletada. Coordenadas GPS foram enviadas no corpo HTTP e não persistidas.

### Comandos e resultados originais

Executados a partir da raiz do repositório:

| Comando | Resultado |
|---|---|
| `python -m py_compile backend/tests/homologar.py backend/tests/homologar_u06.py` | Passou |
| `git diff --check` | Passou |
| `node --check frontend/script.js` | Passou |
| `node --check frontend/consulta.js` | Passou |
| `node --test frontend/tests/*.test.cjs` | 52 aprovados, 0 falhas, 0 ignorados |
| `mvn -B -ntp clean test` | 64 aprovados, 0 falhas, 0 erros, 0 ignorados |
| `mvn -B -ntp package` | Build passou; 64 testes, 0 falhas, 0 erros, 0 ignorados |
| `python -u backend/tests/homologar.py --browser` | Passou: 87 requisições HTTP, 90 verificações no navegador, 9 verificações CORS |

Os 10 testes de integração MySQL foram executados (0 ignorados) em cada execução Maven. O harness verificou as métricas monetárias contra consultas independentes ao MySQL, fallback sem localização, CEP mapeado/não mapeado, GPS, 13 entradas inválidas com HTTP 400, JSON incompatível, erros HTTP, recuperação de API/banco e carregamento do JAR fora do diretório do backend.

O mapa dentro de `BOOT-INF/classes/ceps-teste.json` tem o mesmo SHA-256 da fonte oficial `database/seeds/ceps-teste.json` (`4c130d8f15f2f3a54ccb442303580d891a4fa73a5ec907d0e963e51d744e9b15`). Não existe cópia do mapa nos recursos do backend.

### Casos verificados na rodada original

Os IDs abaixo seguem a tabela vigente de cenários em [SPEC.md](SPEC.md): CT08 é ausência de localização e CT09 é CEP mapeado. A lista narrativa da solicitação enumerou alguns cenários sob IDs diferentes; a validação cobriu os comportamentos pedidos e preserva a numeração normativa da SPEC.

| Caso | Resultado e evidência |
|---|---|
| **CT08 — sem CEP/GPS** | Comparação preservada; distâncias `null`; solicitação por distância cai para preço com aviso. Frontend não solicita GPS automaticamente. |
| **CT09 — CEP mapeado** | CEP da home atravessa para a consulta via `sessionStorage`; API calcula distâncias. |
| **CT10 — CEP inválido** | CEP de 7 e 9 dígitos, CEP numérico, origem/tipos inválidos e coordenadas inconsistentes recebem HTTP 400 no envelope existente. |
| **CT11 — CEP válido não mapeado** | HTTP 200, aviso claro, comparação por preço intacta e nenhuma distância inventada. |
| **CT12 — GPS recusado** | Estado negado testado no navegador; preços permanecem disponíveis. |
| **CT13 — GPS autorizado e farmácia sem coordenadas** | GPS sintético autorizado; farmácia fictícia 2004 permanece com distância `null`, verificada via CEP e GPS. |
| **CT18 — ordenação por distância** | Com distância elegível, disponíveis ordenadas por proximidade; se nenhuma disponível tem distância, fallback por preço. Distâncias de indisponíveis não habilitam ranking. |
| **CT19 — empate/coordenada ausente** | Testes de serviço verificam empate por distância e desempate por `farmaciaId`; coordenada ausente fica por último. A extensão por `ofertaId` também é determinística. |
| **RF19 — destaque de proximidade** | Um único destaque é calculado entre ofertas disponíveis com distância conhecida, independente da ordenação e do menor preço; pode coincidir com a oferta mais barata. |
| **Concorrência e remoção** | Callbacks GPS antigos ignorados após novo GPS, CEP ou escolha sem localização; remover localização limpa o estado e refaz a comparação. Fechar diálogo não remove localização aplicada. |

Os testes de Haversine cobrem pontos conhecidos, arredondamento HALF_UP em duas casas, ponto idêntico, antipodais/extremos geográficos, limites e coordenadas ausentes/parciais. O navegador também verificou GPS autorizado, recusado, indisponível e timeout, além da ausência de solicitação automática e de armazenamento de coordenadas em `localStorage`/`sessionStorage`.

### Integridade e evidências originais

Hashes SHA-256 das quatro tabelas (`MEDICAMENTO`, `FARMACIA`, `MEDICAMENTO_FARMACIA`, `HISTORICO_PRECO`) foram iguais antes/depois das consultas HTTP, dos fluxos do navegador e da recuperação após indisponibilidade. Assim, buscas e comparações não alteraram os dados. Os hashes, versões, contagens e verificações originais estão em [report.json da primeira rodada](evidencias/u05/primeira-rodada/report.json).

Capturas do navegador:

- [CEP e destaque de proximidade](evidencias/u05/primeira-rodada/u05-cep-proximidade.png)
- [Ordenação por distância](evidencias/u05/primeira-rodada/u05-cep-ordenacao.png)
- [GPS sintético autorizado](evidencias/u05/primeira-rodada/u05-gps-sintetico.png)
- [Comparação sem localização](evidencias/u05/primeira-rodada/u05-sem-localizacao.png)

### Critérios de aceite da Issue #14

- [x] Consultar medicamentos sem informar localização — **implementado e validado**.
- [x] Calcular distância para CEPs de teste mapeados — **implementado e validado**.
- [x] Rejeitar CEP em formato inválido — **implementado e validado**.
- [x] Manter comparação por preço para CEP válido não mapeado — **implementado e validado**.
- [x] Solicitar GPS somente após ação explícita — **implementado e validado no navegador**.
- [x] Não bloquear a comparação quando o usuário recusa GPS — **implementado e validado**.
- [x] Calcular distâncias somente com coordenadas válidas — **implementado e validado**.
- [x] Não inventar distâncias para farmácias sem coordenadas — **implementado e validado; farmácia 2004 permanece sem distância**.
- [x] Ordenar por proximidade e tratar ausência de distâncias elegíveis — **implementado e validado**; desempate atual validado tecnicamente, mas sua **ratificação pela equipe continua pendente**.
- [x] Identificar a distância em linha reta e aproximada — **implementado e validado**.
- [x] Verificar CT08–CT13, CT18 e CT19 — **comportamentos validados conforme os IDs definidos na SPEC**.

### Pendências e limites da rodada original

- A equipe ainda precisa ratificar o desempate por `distanciaKm ASC`, valores ausentes por último, `farmaciaId ASC` e `ofertaId ASC`; essa pendência não foi convertida em aprovação pelo teste técnico.
- PR #45 aguarda revisão humana; não houve merge nem encerramento da Issue.
- Cobertura de CEP limita-se aos três pontos fictícios documentados; não há geocodificação universal, rota ou estimativa de tempo.

## Revisão final após a integração U08

### Base, ambiente e isolamento

- Issue #14, PR #45 e branch `feature/14-localizacao-distancia` preservados.
  A revisão partiu de `301430e`, já incorporado ao merge local `6ab8523` com
  `origin/develop` em `499cc98`. O fetch confirmou que não havia nova integração necessária.
- Fontes testados no commit `56e5937dd19a7b5fbbce60eb5a7cd2b738db942e`.
  Execução final de **19:29:27 a 19:33:10, America/Sao_Paulo**, em 29/11/2026.
- Windows 11, Temurin Java **21.0.13**, Maven **3.10.2**, Node **22.13.1**,
  npm **10.9.2** (consulta por `npm.cmd`), Python **3.13.3**, MySQL **8.0.45**.
  Brave headless, motor **Chrome/158.0.8127.92**, perfil temporário exclusivo.
- MySQL descartável em loopback, porta **62662**, `datadir` novo em
  `%TEMP%\pharmafind_u03_u04_eql_83zo\data`. A identidade foi conferida antes do provisionamento.
  API com conta somente SELECT em `pharmafind_test`, porta **8080**.
  Nenhuma conexão de teste foi feita em bancos preexistentes, incluindo o `pharmafind_demo` da equipe.
- O servidor existente em **5501** foi preservado e serviu este clone por
  `http://localhost:5501/frontend/`. Os bytes de `script.js`, `consulta.js` e `style.css`
  servidos foram conferidos contra os fontes locais. Não houve substituição da URL da API
  no JavaScript nessa modalidade, nem ampliação de CORS.
- O JAR iniciou com diretório de trabalho externo e carregou a fonte única de CEPs.
  Java, MySQL e navegador próprios foram encerrados; `processesStopped=true` nos relatórios.

### Correções e arquivos

- `frontend/script.js`: GPS na home preserva o termo; Sobre e Como funciona seguem
  para `consulta.html` mesmo sem `heroMedicineSearch`. Na consulta, abre apenas o diálogo;
  GPS continua dependente de ação e permissão. `pagehide` invalida callbacks pendentes;
  `pageshow` restaura a sessão no BFCache e limpa o estado antigo, inclusive o campo de CEP.
- `frontend/sobre.html` e `frontend/como-funciona.html`: indicador de localização e
  botão de remoção usam os mesmos componentes/classes existentes na home e consulta.
  Nenhum redesenho ou alteração de CSS foi necessário.
- `MedicamentoController.java`: rejeita números não finitos antes de converter para
  `BigDecimal`, retornando o envelope `400 PARAMETRO_INVALIDO` para `1e309` e `-1e309`.
  Limites geográficos e métricas monetárias continuam com as validações existentes.
- `frontend/tests/localizacao.test.cjs` e `MedicamentoControllerTest.java`:
  14 novos casos JavaScript e um teste Java com quatro corpos extremos.
- `backend/tests/homologar.py` e `homologar_u06.py`: ampliados os cenários, os hashes
  de fontes e o suporte ao servidor existente. `--sql-regression` executa a suíte U01
  somente no MySQL exclusivo criado pelo harness; exige os dez testes MySQL em cada build.
- `scripts/tests/Test-AmbienteLocal.py`: a cópia descartável inclui agora o mapa
  oficial de CEPs exigido pelo Maven da U05 e verifica localização pelo launcher.
  `Iniciar-PharmaFind.ps1`, `Parar-PharmaFind.ps1`, o módulo auxiliar, os controles PS1
  e o relatório original U08 permanecem idênticos a `6ab8523`.
- `docs/API.md`, este relatório, README e evidências atualizados.
  Sem mudanças de schema, dependências, endpoints, regras monetárias ou desempate.

### Comandos e resultados reais

```powershell
python -u backend/tests/homologar.py --browser --frontend-url http://localhost:5501/frontend/ --sql-regression
python -u scripts/tests/Test-AmbienteLocal.py --porta-controlada
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/Test-Controles.ps1
```

| Verificação | Resultado final |
|---|---|
| `mvn -B -ntp clean test` | **65 aprovados**, 0 falhas, 0 erros, 0 ignorados; **10 MySQL executados** |
| `mvn -B -ntp package` | JAR compilado; **65 aprovados**, 0 falhas, 0 erros, 0 ignorados; **10 MySQL executados** |
| `node --test frontend/tests/*.test.cjs` | **66 aprovados**, 0 falhas/cancelados/ignorados |
| `node --check frontend/script.js` e `frontend/consulta.js` | Ambos passaram |
| `python -m py_compile` dos dois harnesses backend e do teste U08 | Passou |
| HTTP real | **104 requisições verificadas**; **24 entradas inválidas** de localização/ordenação retornaram 400 |
| Navegador | **124 verificações aprovadas**, 0 falhas e 0 exceções JavaScript não tratadas |
| CORS | **9 verificações aprovadas**, duas origens locais aceitas e origem não autorizada recusada |
| Suíte SQL U01 | **389 asserções aprovadas**; instalação, migrações, integridade, seed e remoção protegida em quatro bancos exclusivos da instância descartável |
| Launcher U08 após integração U05 | **35 verificações aprovadas**, `success=true`, `mysqlStopped=true` |
| Controles U08 de consentimento/serviço | **5 aprovados**, sem acionar SCM/UAC reais |
| `git diff --check` e conferência de conflitos | Passaram |

Os dois comandos Maven executam a mesma suíte; não representam 130 testes distintos.
As rodadas com `--reuse-jar` foram diagnósticas e não substituem a execução final acima.

### Cobertura e evidências

- Três CEPs (`72429005`, `72444240`, `72620100`), cada um com e sem hífen,
  produziram comparações equivalentes; CEP inválido e não mapeado cobertos.
- GPS sintético autorizado e negado pelo navegador; indisponibilidade e timeout
  simulados explicitamente. Corridas entre CEP/GPS, remoção e novos pedidos descartam callbacks antigos.
- Navegação GPS e controles das quatro páginas exercitados. Voltar/avançar não
  recupera CEP removido; **BFCache observado nas quatro páginas**. GPS aplicado
  não acompanha navegação nem é recuperado indevidamente ao voltar.
- Controles de localização verificados em **320, 768 e 1280 px** nas quatro páginas.
  Fluxo de comparação também mantém as verificações existentes de teclado, foco e layout.
- Farmácia 2004 segue sem distância; destaques de proximidade e menor preço
  independentes, ranking, empate e fallback preservados. Sem ofertas elegíveis,
  métricas permanecem `null`. Falha e recuperação reais de API/MySQL verificadas.
- Relatório atual: [report.json](evidencias/u05/report.json), incluindo hashes dos
  fontes, versões, chamadas, contagens, histórico e verificações do navegador.
- [Asserções SQL U01](evidencias/u05/u01-sql.json) e [regressão U08](evidencias/u05/u08-report.json).
  O log SQL está em JSON para preservar os espaços finais intencionais de uma fixture,
  com SHA-256 dos bytes originais e sem erros de whitespace no diff.
- Capturas atuais: [proximidade](evidencias/u05/u05-cep-proximidade.png),
  [ordenação](evidencias/u05/u05-cep-ordenacao.png),
  [GPS sintético](evidencias/u05/u05-gps-sintetico.png),
  [sem localização](evidencias/u05/u05-sem-localizacao.png),
  [Sobre](evidencias/u05/u05-localizacao-sobre.png) e
  [Como funciona](evidencias/u05/u05-localizacao-como-funciona.png).
  As duas últimas também foram inspecionadas visualmente.

### Integridade das quatro tabelas

Os valores abaixo foram iguais em `beforeHttpHashes`, `afterHttpHashes`,
`afterBrowserHashes` e `afterRecoveryHashes` do relatório final.
As fixtures de QA são inseridas antes desse marco; os hashes da seed são comparados
separadamente antes/depois dos testes Maven. A regressão U08 também confirmou
preservação das quatro tabelas de sua própria instância descartável.

| Tabela | SHA-256 antes/depois |
|---|---|
| `MEDICAMENTO` | `b7887d6f6def18ce72be6a25d62c7bb01abe591ee7258ccc23169e58b47f8971` |
| `FARMACIA` | `1a6a4c75b8bf332d6fd1473119b84789b18c908aee8c7064f7ad52de53737ac6` |
| `MEDICAMENTO_FARMACIA` | `e071d41aec28d492372c7759b9c572fd6df234804fdeecfbdc4e4e57229b8c1b` |
| `HISTORICO_PRECO` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

### Falhas intermediárias, limites e parecer

O teste Java focado reproduziu **HTTP 500** para `1e309` antes da correção; depois,
os quatro corpos extremos retornaram 400 e a suíte completa passou. A regressão
U08 original falhou ao iniciar o JAR da cópia de teste: o mapa não havia sido copiado
e estava ausente do JAR. A inclusão da fonte oficial corrigiu essa reprodução.

A primeira rodada completa também encontrou uma espera de navegação insuficiente
no harness; uma rodada diagnóstica encontrou a chave `IsThisFirstTime_Log_From_LiveServer`
criada pelo servidor existente. As verificações agora aguardam a página carregada
e conferem o storage da aplicação sem confundir essa chave com coordenadas.
Essas falhas não foram contabilizadas como aprovações da execução final.

Na modalidade com servidor existente, não se reexecutou a substituição temporária
do frontend pelo código histórico `42643dd`; os cenários da versão atual foram
executados integralmente. Dublês de rede/GPS usados para falhas e concorrência
continuam identificados separadamente da integração real.

A U08 usou frontend **57880** e MySQL **57893** na cópia descartável, mantendo a API
em 8080 e preservando a porta externa 5501. A alteração de porta existiu somente
na cópia dos PS1, conforme a opção já disponível. Isso não comprova a inicialização
do launcher original com 5501 livre. Os cenários de navegador/CORS U05 foram
executados separadamente nas origens reais permitidas em 5501.
Permanecem os limites U08 de UAC/SCM e prompts root interativos, Windows 10 e
onboarding por outro integrante, conforme o [relatório original](U08-AUTOMACAO-LOCAL.md).

**Parecer:** não foram encontradas regressões técnicas bloqueadoras nos cenários
executados de U01/U02/U03/U04/U05/U06 e da integração com U08. A U05 está apta
tecnicamente à revisão de merge. A aprovação humana do PR #45 e a ratificação
explícita da coordenação sobre o desempate permanecem pendentes; testes não
substituem essas decisões. Sem U09, merge automático, encerramento de Issue ou push.
