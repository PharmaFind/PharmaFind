# Evidências do relatório final — U11 / #47

Coleta documental de **30/11/2026**, em `America/Sao_Paulo`. Referência: commit
`d100c1314f4a4ed0b4b46cba006d3c282c265186`, integrado à `develop` pelo PR #48.
Branch documental: `feature/47-relatorio-final`. A U11 é contribuição coletiva dos
seis integrantes; revisão e integração continuam sob controle humano.

## Ambiente e método

- Windows 11, Python 3.13.3, Brave headless com Chromium `158.0.8127.92`,
  automação CDP/websocket-client já utilizada pelos harnesses do repositório.
- Aplicação existente em API `127.0.0.1:8080` e frontend `127.0.0.1:5501`, preservada.
  O mecanismo `BrowserQA` de `backend/tests/homologar_u06.py` conferiu os bytes
  servidos de `script.js`, `consulta.js` e `style.css` contra o clone; a inspeção
  preliminar também conferiu index/consulta HTML e historico JS/CSS.
- Não houve build ou alteração de frontend/backend/banco/contrato na U11. Não
  foram fornecidas credenciais do banco existente nem usados GPS pessoal ou stubs.
- Pesquisa `Dipi`, seleção por ID e comparação real; CEP demonstrativo `72444-240`,
  ordenação por distância e abertura do histórico de 1002/2001. Imagens completas,
  fontes e renderização foram aguardadas; os dados do gráfico foram comparados à API.
- Desktop 1920 × 1080, tablet 768 × 1024 e celular 390 × 844; antes/depois em
  1280 × 900. Capturas de painel preservam toda a área do componente, podendo ter
  altura maior que a viewport. São viewports emulados, não aparelhos físicos.
- Fontes tipográficas e recursos visuais externos foram carregados pelo navegador.
  Não foram criadas imagens para representar o funcionamento da aplicação.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `home-desktop.png` | Entrada final sem localização, pesquisa prioritária. |
| `selecao-medicamento.png` | Busca `Dipi`, resultados e apresentações distintas com imagens dinâmicas. |
| `comparacao-precos.png` | 1001, indicadores reais e separação de indisponíveis. |
| `localizacao-cep.png` | Entrada do CEP de teste, antes de aplicar. |
| `comparacao-distancia.png` | 1001 ordenado por distância para o CEP de teste. |
| `historico-precos.png` | 1002/2001, gráfico expandido e quatro indicadores. |
| `historico-tabela.png` | Recorte da tabela aberta, com preços e amostra visível. |
| `home-mobile.png` e `home-tablet.png` | Home adaptada às duas larguras, mantendo o CEP de teste na sessão. |
| `historico-mobile.png` | Painel histórico completo na largura 390. |
| `home-antes.png` e `home-depois.png` | Comparação de fontes pré-U10 e versão final em igual resolução. |
| `capturas.json` | Commit, data, viewports, recortes, hashes PNG, verificações de navegador e origem histórica. |
| `dados-demonstrativos.json` | Contagens SQL, ofertas, pontos diários, coordenadas de farmácias e hashes da cópia oficial. |
| `api-observada.json` | Comparações dos seis medicamentos e históricos das treze ofertas na aplicação existente. |
| `comparacao-cep.json` | Resposta real de 1001 com distância e CEP demonstrativo. |
| `validacao.json` | Conferência de links, âncoras, integridade PNG, números e sintaxe Mermaid. |

São **12 PNGs e cinco JSONs de evidência**, além deste manifesto. As capturas
foram inspecionadas visualmente para selecionar estados utilizáveis no relatório.

## Cópia SQL descartável

Uma instância MySQL **8.0.45** foi inicializada em novo datadir sob
`backend/target/u11-coleta/`, ignorado pelo Git, com porta livre e bind de loopback.
`@@datadir` e `@@port` foram conferidos antes de criar somente nessa instância o
banco `pharmafind_demo`. A carga utilizou, sem editar:

1. `database/PharmaFindDB.sql`;
2. `database/seeds/demonstracao.sql`;
3. `database/seeds/historico-imagens.sql`.

`SELECT COUNT(*)` nas quatro tabelas confirmou **6 medicamentos, 4 farmácias,
13 ofertas e 91 pontos**. Consultas filtradas confirmaram **9 ofertas disponíveis**
e **6 referências de imagem**. As treze ofertas e os 78 preços mensais individuais
da API existente correspondem aos dados da cópia. Isso não prova a contagem de
todos os registros internos do banco preexistente; as contagens relatadas são da
cópia oficial sem fixtures adicionais.

Os hashes das quatro tabelas ficaram iguais antes/depois das leituras; os
snapshots da API também ficaram iguais antes/depois das capturas. A instância
descartável foi encerrada normalmente por `mysqladmin` na porta identificada,
e o datadir foi preservado. Nenhum banco ou processo externo foi encerrado.

## Interface histórica

`home-antes.png` é uma captura feita em 30/11 da execução de `frontend/` recuperado
por `git archive` do commit **23c01ff58990c8db81a8df8965733c9388813460**, anterior à
integração U10/PR #35. Um servidor temporário próprio serviu esses bytes em
loopback. A branch e a aplicação existente foram preservadas. Não se afirma que
a captura foi feita no dia do commit. O manifesto JSON inclui hashes das fontes
históricas. O servidor temporário e o navegador da rodada final foram encerrados.

O único 404 observado nessa navegação histórica foi a tentativa automática de
`favicon.ico`, ausente na versão antiga. Não é uma imagem quebrada no conteúdo
capturado nem uma falha atribuída à versão final.

## Execuções e limites

Foi utilizado um roteiro **temporário**, em `backend/target/u11-coletar.py`,
reaproveitando o `BrowserQA` existente, sem dependências novas nem infraestrutura
permanente de geração de relatórios. Comandos realmente executados na raiz:

```powershell
python -u backend/target/u11-coletar.py --database --captures
python -u backend/target/u11-coletar.py --captures
python -u backend/target/u11-validar.py --recapturar
```

A primeira chamada concluiu a coleta SQL, mas a conexão CDP foi interrompida
pela execução na sandbox (`WinError 10054`). A captura foi repetida com a permissão
local apropriada. Uma tentativa seguinte parou por comparação textual de JSON
com espaços/formatação diferentes no próprio roteiro, corrigida para comparar
as estruturas serializadas pelo mesmo mecanismo. Não houve mudança na aplicação.

A rodada final concluiu as doze imagens, **seis verificações pontuais aprovadas**,
zero reprovações e zero exceções JavaScript, com `success=true` e
`apiResponsesUnchanged=true`. As tentativas incompletas não foram somadas aos
resultados. Nenhuma suíte abrangente foi reexecutada; os resultados anteriores
permanecem nos relatórios originais referenciados no relatório final.

Na inspeção visual final, a captura de distância foi refeita após aguardar o
desaparecimento natural do aviso transitório de CEP. A tabela histórica foi
recapturada somente em sua área, evitando repetir o gráfico da imagem anterior.
Os hashes e instantes dessas duas recapturas constam em `capturas.json`.

## Conferência documental final

O [resultado da validação](validacao.json) registra a conferência dos links locais
e das 23 âncoras explícitas, doze imagens PNG com assinatura/CRC/descompressão e
SHA-256 válidos, números do relatório e quatro diagramas aprovados pelo parser
Mermaid 11 no navegador isolado. O pacote oficial foi carregado em memória pelo
jsDelivr; não foi instalado no projeto nem enviado o relatório a um serviço de
renderização. A consulta de 16 Issues e 17 PRs citados confirmou suas referências;
os estados observados estão no mesmo JSON. A Issue #47 permanece aberta.

O exame por padrões não encontrou tokens, chaves privadas ou e-mails nos novos
textos/JSONs; a inspeção visual cobriu as doze capturas. `git diff --check` passou.
Essas verificações documentais não substituem a conferência humana de conteúdo.

Para repetir a jornada sem infraestrutura nova, utilizar o sistema iniciado pela
U08 e as operações documentadas em `BrowserQA`: navegar, pesquisar `Dipi`, selecionar
as apresentações, aplicar o CEP de teste e abrir os históricos. Os roteiros
permanentes de homologação devem ser usados apenas com seus alvos e condições
documentados, preservando evidências anteriores.
