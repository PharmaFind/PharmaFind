# U06 — Homologação final da PR #43

Execução de **29/11/2026, 16:02:22–16:05:53 (America/Sao_Paulo)**.
Issue [#15](https://github.com/PharmaFind/PharmaFind/issues/15), PR
[#43](https://github.com/PharmaFind/PharmaFind/pull/43), branch
`feature/15-interface-mvp`, destino `develop`.

## Parecer e estado do Git

**Apta com ressalvas não bloqueantes para revisão humana e merge do escopo da PR.**
O fluxo por preço foi comprovado com navegador, Java e MySQL simultâneos, sem
defeito funcional remanescente identificado nos cenários executados. Proximidade
real depende da U05 e não bloqueia a consulta por preço. A Issue #15 não deve ser
encerrada integralmente antes de decidir/concluir seus critérios de localização.
Histórico/gráfico pertence à U09; revisão independente, aceite e merge são humanos.

A inspeção começou em `42643dd2d031c90407b71e1befa743c872692064`, com árvore limpa.
`git fetch origin` confirmou HEAD igual à feature remota; `origin/develop` estava
em `0f98b0c65da74ebddb1fe1a0bc2a6e43a3d0db5f` e já era ancestral da feature.
Não houve necessidade de merge nem conflitos. A consulta de PRs abertos retornou
somente #43; nenhuma outra frente aberta sobrepondo essas alterações foi encontrada.

A rodada final usou essa base **mais as correções deste relatório ainda sem commit**.
Os quatro arquivos de código/teste estão identificados por SHA-256 e por blob Git
em [`evidencias/u06/report.json`](evidencias/u06/report.json), permitindo conferir
o conteúdo testado independentemente das alterações documentais posteriores.
Publicação não equivale a revisão, merge ou encerramento da Issue.

## Ambiente verificado

| Ferramenta | Versão observada |
|---|---|
| Sistema | Windows 11, amd64 |
| PowerShell | 5.1.26100.9818 |
| Java | Temurin 21.0.13+9 LTS |
| Maven | 3.10.2 |
| MySQL | 8.0.45 |
| Node.js | 22.13.1 |
| Python | 3.13.3 |
| Brave | 158.1.100.59; CDP informa Chromium 158.0.8127.92 |
| Automação | CDP + websocket-client 1.9.0, já disponível no ambiente |

Playwright e GitHub CLI não estão disponíveis e não foram instalados. O frontend
continua HTML/CSS/JavaScript, sem dependência de Node em execução.

## Diagnóstico e correções

| Constatação no commit original | Tratamento |
|---|---|
| Preço `null` aceito em oferta disponível e negativa aceita em indisponível | Exigir preço numérico finito, positivo e dentro do limite de `DECIMAL(10,2)` em ambas as listas, conforme o banco. Preço negativo em disponível já era recusado. |
| Métricas nulas aceitas com elegíveis e métricas numéricas aceitas sem elegíveis | Validar presença/domínio das métricas conforme a quantidade; economia zero continua válida. Não recalcular média/economia/ranking. |
| `.map()` sobre arrays não validados; itens nulos na busca | Validar objetos/listas/itens antes de acessar ou mapear. Rejeitar duplicidade de oferta e de farmácia para a mesma apresentação. |
| `99:99` e datas normalizadas pelo `Date`, como 30/02, aceitos | Validar hora real e calendário/instante ISO com offset antes de renderizar. Preservar `null` e conversão para São Paulo. |
| Seletor removido no carregamento e foco restaurado mesmo após o usuário sair | Preservar cabeçalho e controles; atualizar somente `.comparison-content`. Remover a restauração tardia. |
| `TypeError` de estrutura/processamento confundido com falha de conexão | Distinguir erro HTTP, rede, JSON inválido, estrutura incompatível e processamento inesperado; não mostrar detalhes internos. |
| Requisição sem resposta podia permanecer carregando | Limite de 15 segundos; cancelamentos intencionais seguem silenciosos e não sobrescrevem a consulta mais recente. |

Contagens inteiras/coerentes, separação por disponibilidade e IDs de ofertas
duplicados já tinham validações no original; os testes preservam essas regras e
cobrem as estruturas que as contornavam ou causavam exceção. Cancelamento e
proteção contra respostas antigas já existiam e passaram nas regressões.

Os cálculos Java, CORS e esquema/seed não apresentaram defeito nos cenários
executados e foram preservados. Busca pela home, Enter, limite de 100 caracteres
e termos literais funcionaram; `script.js` e `index.html` não precisaram de edição.
A consulta preserva a capitalização enviada pelo usuário e deixa a correspondência
sem distinção de caixa a cargo do backend. A normalização existente de URL remove
espaços nas pontas e limita o termo a 100 caracteres antes da consulta; o servidor
continua retornando 400 para uma requisição HTTP direta acima do limite.

Arquivos de implementação/teste: `frontend/consulta.js`,
`frontend/tests/consulta.test.cjs`, `backend/tests/homologar.py`,
`backend/tests/homologar_u06.py` e `backend/.gitignore` (cache Python).
Documentação afetada: README, CONTEXTO, SPEC, API, backend/README,
backend/tests/RESULTADOS e este registro, além das evidências U06.
Nenhum CSS, página HTML, endpoint ou tabela foi alterado nesta correção final.

## Reprodução e resultados finais

Na raiz, com portas **8080 e 5501 livres**, ferramentas acima e MySQL no caminho
padrão do Windows:

```powershell
python -u backend/tests/homologar.py --browser
git diff --check
```

Para outra instalação, usar `--mysql-bin 'C:/caminho/mysql/bin'`; o Brave está
configurado no roteiro no caminho padrão. O harness cria outra pasta temporária,
confere a identidade do MySQL antes de criar o banco e exporta evidências somente
se a rodada completa passar. O teste do foco original requer o commit `42643dd`
presente no histórico local. O revisor pode reproduzir isoladamente o contrato com
`node --test frontend/tests/consulta.test.cjs`.

| Comando/verificação efetivamente executado | Aprovados | Falhas | Erros | Ignorados |
|---|---:|---:|---:|---:|
| `node --check frontend/consulta.js` | Sintaxe válida | 0 | 0 | 0 |
| `node --test frontend/tests/consulta.test.cjs` | 41 | 0 | 0 | 0 |
| `mvn -B -ntp clean test` | 45 | 0 | 0 | 0 |
| `mvn -B -ntp package` | 45 | 0 | 0 | 0 |
| HTTP real do harness | 68 | 0 | 0 | 0 |
| Brave: fluxo real e cenários complementares identificados | 73 | 0 | 0 | 0 |
| CORS: GET/POST/OPTIONS, duas origens e uma proibida | 9 | 0 | 0 | 0 |

Os dois comandos Maven executam a mesma suíte de 45 testes, não 90 testes distintos.
Os **dez testes de `ConexaoMySqlIntegrationTest` foram executados, sem skips**.
O JAR foi gerado e iniciado por `java -jar`; há também teste JDBC de conexão
indisponível e testes de repositório/controller/service/motor. Não houve exceção
JavaScript não tratada. Os cancelamentos da aplicação foram testados como
comportamento; a suíte Node registrou zero testes cancelados.

O relatório bruto/XMLs/logs permanecem localmente em
`%TEMP%/pharmafind_u03_u04_9cnfcpl7/`, sem versionar binários ou credenciais.
`python -m py_compile backend/tests/homologar.py backend/tests/homologar_u06.py`
também passou. `git diff --check` foi executado durante a revisão do diff.

## Matriz dos casos

Todos os casos abaixo passaram no escopo indicado.

| Caso | Resultado observado |
|---|---|
| CT01 | `Dipi` retorna duas apresentações; seleção por Enter usa IDs individuais. A ordem real da busca coloca 1 g antes de 500 mg. |
| CT02 — 1001 | 3 ofertas, 2 disponíveis; menor 8,99, média 9,99, economia 2,00. Ranking 8,99/10,99; indisponível 7,50 fora dos indicadores e sem destaque. |
| CT03 — 1002 | 2 disponíveis, menor 14,00, média 15,00, economia 2,00; resposta e interface isoladas da apresentação 1001. |
| CT04 — 1005 | 1 disponível, menor/média 12,00, economia 0,00. |
| CT05 — 1004 | Zero ofertas, mensagem específica e três métricas não calculáveis. |
| CT06 — 1003 | 3 indisponíveis, nenhuma elegível, métricas nulas e nenhum destaque. |
| CT07 — 1006 | 3 disponíveis; duas a 15,90, ambas destacadas; média 16,77, economia 2,60; desempate por farmácia 2001/2002. |
| CT08 | Consulta sem CEP/GPS funciona. |
| CT12 | Permissão geolocation negada via navegador; aviso e consulta por preço continuam, sem coordenadas simuladas. Distância real depende da U05. |
| CT14 | MySQL realmente encerrado produz 503 em busca/comparação; API realmente encerrada produz falha de conexão. Restabelecimentos recuperam as duas operações, sem dados antigos. |
| CT16 | Enter, seleção, foco no painel, Tab até voltar/seletor, ordenação por teclado, foco visível e retorno ao campo; larguras 320/390/768/1280 sem overflow nas verificações de layout. |
| CT18 | Distância solicitada sem posição: aviso da API e ordenação aplicada por preço, sem distância inventada. Cálculo de distância permanece U05. |
| CT20 | Termo inexistente: lista vazia, mensagem e possibilidade de nova busca. |
| Home/busca | Botão e Enter, URL/termo preservado nas duas origens, nome completo/parcial, caixa, espaços, caracteres SQL literais, vazio, inexistente, 100 caracteres e URL com 101. |
| Contrato complementar | Preços nulos/negativos/zero/tipo inválido, contagens incoerentes, duplicidades, arrays/itens malformados, métricas incompatíveis, destaques, horas e datas inválidas/nulas. |
| Falhas/concorrência complementares | HTTP 400/404/500/503, JSON inválido, estrutura incompatível, processamento inesperado, timeout, resposta atrasada, ordenações/pesquisas rápidas, cancelamento e voltar durante requisição. |
| Horários/datas nos cartões | Horário completo da seed; abertura/fechamento isolados e ausência em fixtures controladas; data nula; instante UTC convertido para 09:00 em São Paulo. Calendário e mudança de dia são cobertos no Node. Não se declara farmácia aberta/fechada agora. |
| Navegação | As quatro páginas carregam e mantêm acesso à consulta sem links de login/cadastro no fluxo principal. |

## Prova de integração e integridade

Frontend servido por HTTP em `localhost:5501` e `127.0.0.1:5501`; Brave headless
envia suas próprias requisições à API em `localhost:8080`. O JAR recebe uma conta
**somente SELECT** em `pharmafind_test` no MySQL recém-criado na porta **49761**.
Datadir, porta e bind `127.0.0.1` foram conferidos antes do DDL. Esquema e seed
oficiais são carregados sem alteração. As fixtures complementares preexistentes
do harness são inseridas somente nesse banco novo e antes do snapshot HTTP.

CDP registrou **49 respostas reais da API**, incluindo os 503 da interrupção do
MySQL. As respostas das seis apresentações estão em `browser.comparisons`, e as
métricas renderizadas foram comparadas com os JSONs recebidos pelo navegador.
O harness HTTP compara ainda métricas, IDs e ordenação contra SELECT independente.
As respostas fabricadas de `controlled()` são exclusivamente complementares e
não geram eventos de resposta HTTP no CDP; `fetch` é restaurado antes das falhas
reais dos serviços e das recuperações.

GET/POST/OPTIONS permitiram exatamente as duas origens documentadas; preflight
aceitou POST e Content-Type. Origem não autorizada recebeu 403 sem
Access-Control-Allow-Origin em todos os três métodos. Não foi usado wildcard.

SHA-256 de `SELECT * FROM tabela ORDER BY 1`, sessão UTC, após as fixtures:

| Tabela | Antes = após HTTP = após navegador = após recuperação |
|---|---|
| MEDICAMENTO | `b7887d6f6def18ce72be6a25d62c7bb01abe591ee7258ccc23169e58b47f8971` |
| FARMACIA | `1a6a4c75b8bf332d6fd1473119b84789b18c908aee8c7064f7ad52de53737ac6` |
| MEDICAMENTO_FARMACIA | `e071d41aec28d492372c7759b9c572fd6df234804fdeecfbdc4e4e57229b8c1b` |
| HISTORICO_PRECO | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

O histórico estava vazio, conforme a seed; o hash comprova sua preservação, não
implementação da U09. Os hashes da seed oficial também permaneceram iguais após
os testes Maven, antes das fixtures. Nenhuma base da equipe foi usada ou alterada.
`processesStopped=true` no relatório principal e no navegador; somente os
processos criados pelo harness foram encerrados.

## Evidências, histórico e limitações

- [Relatório estruturado final](evidencias/u06/report.json): horários, versões, código testado, contagens, respostas reais, CORS, hashes e encerramento.
- Capturas do fluxo real: [320](evidencias/u06/ofertas-320.png), [390](evidencias/u06/ofertas-390.png), [768](evidencias/u06/ofertas-768.png), [1280](evidencias/u06/ofertas-1280.png). A página mantém rolagem vertical normal.
- A mesma suíte de contrato sobre `42643dd` registrou **18 aprovados e 23 reprovados**, antes da correção. A reprodução no Brave confirmou remoção do seletor/perda de foco e foco roubado após navegação (`baseline42643dd`). Esses resultados são diagnóstico esperado do original, não falhas da rodada final.
- Testes de interface anteriores com stub e números históricos U03/U04 permanecem nos registros anteriores; não são apresentados como execução integrada desta rodada.
- A primeira tentativa restrita falhou no acesso ao repositório Maven; uma rodada posterior passou Java/HTTP e parou por erro de sintaxe no novo roteiro. A depuração corrigiu também uma suposição de ordem da lista (500 mg não é o primeiro item). Uma rodada `--reuse-jar` passou com 70 verificações; a rodada final completa, sem reutilizar build, passou com 73 após ampliar os cenários de erro.
- Acessibilidade básica e responsividade foram exercitadas no Brave; não houve auditoria completa WCAG, leitor de tela ou execução em outros navegadores. A U10 não foi redesenhada.
- Localização/distância real, CEP mapeado e histórico/gráfico permanecem U05/U09. Não há autenticação, cadastro nem integração comercial.
- A execução por outro integrante, revisão independente, merge e decisão de encerramento da Issue seguem pendentes.

## Publicação conferida após a homologação

O código e as evidências foram publicados na mesma PR #43 no commit
`02dd391e563d1ee0a6320bd3c84a16d0b4afc8ef`. O push HTTPS convencional falhou
por ausência de credencial disponível; a publicação utilizou o conector GitHub
com atualização fast-forward, `force=false` e conferência do SHA anterior.
A árvore publicada `f2b041dcd37a3a35dd5cec858b63f8862bf57f17` é idêntica à do
commit local validado `eb448002e0987d39f7b27417c5fcb756db8a3d51`, preservado em
`feature/15-interface-mvp-local-homologacao`. Os quatro blobs de código/teste
publicados também foram conferidos contra o relatório final.

A descrição da PR foi atualizada com as evidências reais. A checagem
“Validar fluxo de Pull Requests” passou no commit publicado. A PR está aberta,
sem conflito de merge e sem revisão humana registrada; não houve aprovação,
merge ou encerramento da Issue pelo agente. A branch local solicitada foi
sincronizada sem reset. Este acréscimo posterior altera somente documentação;
os resultados da rodada final continuam associados aos mesmos arquivos testados.
