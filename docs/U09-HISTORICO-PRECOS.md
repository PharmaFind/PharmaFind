# U09 — Histórico e análise temporal de preços

Implementação local da [Issue #19](https://github.com/PharmaFind/PharmaFind/issues/19), em `feature/19-historico-precos`, baseada em `origin/develop` no commit `33b94999cf42dbb508c41e02c8b9ee1b26bc74ba`. Diagnóstico de 30/11/2026: árvore limpa, branch alinhada após fetch, Issue real consultada sem comentários e sem PR aberto retornado pela busca. Backend JDBC, comparação, localização, U06/U10 e launcher U08 já existiam. HISTORICO_PRECO tinha preço positivo e unicidade oferta/dia, mas não consulta nem carga. Medicamentos não possuíam referência de imagem. Não havia atualização de preços na API.

O solicitante autorizou executar o plano sem aprovação adicional e manter tudo local. Ao identificar que Ibuprofeno não possuía ofertas, autorizou explicitamente uma oferta adicional: **3013, medicamento 1004, farmácia 2001, R$ 11,50, disponível**. A base passa a 13 ofertas, preservando as 12 anteriores. O cenário sem ofertas permanece coberto pelo harness de regressão com a seed base e por fixtures, sem prejudicar a apresentação dos seis medicamentos.

## Implementação e regras

- Backend: HistoricoController/Service/Repository e HistoricoResponse. Consulta parametrizada em lote dos registros do medicamento, sem N+1 por mês/farmácia. Leitura transacional; validação dos IDs e distinção medicamento/farmácia/oferta ausentes. Média e indicadores com BigDecimal; nenhuma regra monetária no JavaScript.
- Janela dinâmica: primeiro dia de cinco meses atrás até hoje, America/Sao_Paulo. Exatamente seis meses, incluindo virada de ano. Atual parcial enquanto a data for anterior ao último dia do mês. Ignora futuro e preço não positivo.
- Representação mensal: último preço válido de cada farmácia no mês/ano. Média com um peso por farmácia, incluindo a selecionada. Disponibilidade **atual** não remove histórico, pois o modelo não registra disponibilidade passada. A média histórica é independente das estatísticas atuais da U04.
- Variação mensal: atual − imediatamente anterior, dividida pelo anterior × 100. Ausência de um desses meses = null. Variação no período: primeiro/último mês válido, com pelo menos dois meses. Menor preço considera todos os pontos, inclusive intramensais; empate usa primeira data. Diferença para média = preço − média; percentual = diferença / média × 100. HALF_UP a duas casas; percentual e diferença usam média exata, sem arredondamento intermediário. Preços ausentes nunca viram zero.
- Gráfico: Chart.js **4.4.8**, arquivo local em frontend/vendor com licença MIT e sem dependência de rede. Duas séries lineares, sem suavização e sem conectar lacunas. Média azul acinzentada tracejada; linha individual verde abaixo/vermelha acima/cinza igual ou indisponível. Callback segment.borderColor produz gradiente com duas paradas no mesmo ponto da interseção linear. Não insere amostras auxiliares. Indicadores temporais usam queda verde/alta vermelha/estabilidade neutra, independentemente da cor da linha.
- UI: expansão independente em cada card, teclado/aria-expanded/aria-controls, lazy loading e cache durante a consulta. Fecha sem renderizar respostas tardias; destrói instâncias ao fechar e descarta cache/requisições ao trocar comparação. Erro permite nova tentativa. Tabela acessível, textos e sinais complementam cores. Avisos mantêm explícitos preços/farmácias fictícios e média restrita à base.
- Imagens: IMAGEM_URL opcional no MySQL; imagemUrl aditivo nos DTOs de busca/detalhes/comparação/histórico. Seis SVGs originais, locais, identificados por nome/dosagem/apresentação; sem fotografia ou marca de terceiros. Não foram encontradas fotografias locais reaproveitáveis na árvore antiga investigada. Associações ficam no seed, sem mapa de IDs no frontend. Caminho aceito: assets/medicamentos/nome.(svg|webp|png); entrada insegura vira null. Fallback genérico para ausência, vazio ou falha, sem loop. [Fontes e condições](../frontend/assets/medicamentos/README.md).

Referência técnica para segmentos: [documentação oficial Chart.js](https://www.chartjs.org/docs/latest/samples/line/segments.html). A mudança contínua de cor usa apenas o gradiente do canvas; o cálculo de indicadores permanece no backend.

## Contrato HTTP

`GET /api/v1/medicamentos/{id}/historico?farmaciaId={id}`

200: medicamento, farmaciaId/farmaciaNome, inicio/fim, status (disponivel/insuficiente/vazio), seis objetos meses e indicadores (ultimoMes, periodo, menorPreco, diferencaMedia). Campos mensais: mes, parcial, preco, media, quantidadeFarmacias, diferencaMonetaria, diferencaPercentual, classificacao. Ausência usa null. O formato substitui o antigo contrato proposto de uma série diária; os três endpoints anteriores conservam seus campos, com imagemUrl aditivo. [Contrato completo](API.md#11-histórico-demonstrativo-de-preços--u09-implementado).

400 para IDs inválidos/ausentes; 404 específico de medicamento/farmácia/oferta; 503 para conexão indisponível, inclusive falha ao abrir transação; 500 inesperado genérico. Envelope existente, sem SQL/credenciais/stack trace.

## Banco e reprodução no pharmafind_demo existente

A migração 004 é aditiva e reexecutável: somente IMAGEM_URL nullable; mantém as quatro tabelas, FKs, collation e unicidade diária. A seed acrescenta a oferta autorizada, seis referências e 91 pontos (sete por oferta em seis meses). Os últimos preços coincidem com as ofertas. Registros anteriores, disponibilidade e datas de atualização das 12 ofertas são preservados. Conflitos de preço, identidade, imagem ou histórico impedem a carga sem sobrescrever observações. O inicializador oficial passa a executar a extensão na criação/reaplicação.

**Seu banco não foi acessado nem modificado nesta entrega.** Com backup recuperável e sem escritas concorrentes, use os comandos abaixo no PowerShell. O atualizador aplica a migração e a carga **somente ao pharmafind_demo já existente**. Senha fica em memória e no ambiente do processo necessário, sem arquivo, argumento de linha de comando ou log. A conta de atualização precisa das permissões DDL/DML; o launcher pode usar outra conta com SELECT.

```powershell
Set-Location 'C:\Codes\vscode\PharmaFind'
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\Parar-PharmaFind.ps1
$mysqlU09 = 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'
$credencialU09 = Get-Credential -Message 'MySQL local: atualizar pharmafind_demo'
.\database\Atualizar-DemonstracaoU09.ps1 -MySqlPath $mysqlU09 -MySqlPort 3306 -Credential $credencialU09
.\Iniciar-PharmaFind.ps1 -MySqlPath $mysqlU09 -MySqlPort 3306 -Credential $credencialU09
Remove-Variable credencialU09
```

Ajuste somente porta/caminho conforme sua instalação. Se usar conta de leitura separada no aplicativo, obtenha outra credencial antes de Iniciar-PharmaFind.ps1. O launcher continua sem executar migrações em bancos existentes. Falha de seed pode deixar apenas a coluna adicionada (DDL faz commit implícito); a conexão é fechada no primeiro erro e reverte a carga transacional. Não usar --force ou recriar o banco para contornar conflito.

Para aplicar manualmente por cliente MySQL interativo (senha solicitada de forma segura):

```powershell
& $mysqlU09 --no-defaults --host=127.0.0.1 --port=3306 --user=root --password --default-character-set=utf8mb4 --skip-force pharmafind_demo
```

Na sessão MySQL, a partir da raiz do repositório:

```sql
SOURCE database/migrations/004-imagem-medicamento.sql;
SOURCE database/seeds/historico-imagens.sql;
SELECT COUNT(*) FROM MEDICAMENTO_FARMACIA; -- 13 na demonstração sem fixtures extras
SELECT COUNT(*) FROM HISTORICO_PRECO; -- 91 na primeira carga
SELECT ID_MEDICAMENTO, IMAGEM_URL FROM MEDICAMENTO ORDER BY 1;
```

Na interface http://127.0.0.1:5501/consulta.html, pesquise Dipi, selecione **Dipirona 1 g, 10 comprimidos** e abra o histórico da Ponte Alta. A curva cruza a média; o mínimo intramensal difere dos pontos mensais. Teste também Ibuprofeno (nova oferta), Paracetamol (todas indisponíveis) e Loratadina (amostra única).

Não há fluxo administrativo na API. Para demonstrar gravação **em banco descartável**, na mesma sessão defina `SET @oferta=9001,@novo_preco=12.00;` e execute `SOURCE database/Registrar-Preco.sql;` usando uma oferta de fixture existente. Bloqueio FOR UPDATE e transação garantem preço+ponto diário; última mudança do dia substitui esse ponto, sem duplicata. Preço sem mudança não cria registro. Oferta inexistente, zero, negativo e fração menor que centavo são recusados. Use cliente com parada no primeiro erro.

## Validação e evidências

Resultados quantitativos finais e comandos estão na seção a seguir. Os arquivos JSON preservam somente respostas de demonstração e hashes de fontes, sem senhas. Capturas: [catálogo desktop](evidencias/u09/catalogo-desktop.png), [histórico desktop](evidencias/u09/historico-desktop.png), [histórico mobile](evidencias/u09/historico-mobile.png). [Relatório integrado](evidencias/u09/resultado.json), [navegador](evidencias/u09/browser.json) e respostas das 13 ofertas em evidencias/u09/.

## Limites e pendências

- Seed demonstrativa é idempotente no mesmo mês. Ao avançar o mês, a geração relativa pode conflitar com observações antigas: a carga recusa a sobrescrita e exige revisão explícita da massa. A consulta de produção continua com janela dinâmica; não há coleta automática nem backfill de observações.
- Não há disponibilidade histórica; a comparação mensal inclui registros válidos mesmo quando a oferta atual está indisponível. Histórico diário consolidado não conserva eventos intradiários.
- O atualizador exige base consolidada 003b; não executa migrações legadas nem remove USUARIO. Seu banco local e suas credenciais não foram utilizados.
- Algumas falhas são controladas: rede rejeitada no browser para testar retry; arquivo de imagem inexistente para testar fallback; testes complementares U06 usam stubs identificados. A integração principal usa MySQL e HTTP reais.
- A primeira execução dentro da sandbox perdeu a conexão CDP. A rodada real encontrou HTTP 500 ao perder o banco antes da transação, corrigido para 503 com teste. O harness anterior precisou aceitar imagemUrl no contrato; tentativas concorrentes de Maven falharam por arquivo JAR bloqueado/relatório incompleto e foram descartadas em favor da rodada serial final. Nenhuma falha foi tratada como teste aprovado.
- Revisão humana independente, publicação da branch/PR, atualização remota da Issue/Project e merge continuam pendentes. Não há autorização para essas ações remotas.

## Entrega para revisão

Arquivos: backend controller/service/repository/DTO de histórico, DTO/model/repositório de medicamento, tratamento de erros, testes Java; frontend historico.js/css, consulta.js/html, Chart.js/licença, seis ilustrações e testes; migração 004, seed histórico/imagens, roteiro transacional e atualizador PowerShell; inicializador U01 e fixture de cópia do harness U08; SPEC v1.2, API, README, contexto, guias da massa e este documento. A lista exata de arquivos/commits está em `git show --stat` e no histórico local da branch.

Título sugerido do PR: **feat(u09): histórico mensal de preços, indicadores e imagens dinâmicas**. Descrição pronta em [U09-PR-PROPOSTO.md](U09-PR-PROPOSTO.md), atualização local proposta da Issue em [U09-ISSUE-PROPOSTA.md](U09-ISSUE-PROPOSTA.md). A aptidão técnica depende das verificações finais registradas abaixo; merge exige revisão humana e proteções do repositório. Não atribui participação ou aprovação a integrantes.

## Resultados finais efetivamente executados

| Execução | Resultado final |
|---|---|
| Harness existente `python -u backend/tests/homologar.py --browser` | passed; 104 requisições HTTP; 124 verificações de navegador, zero falhas/exceções JavaScript. |
| Maven `clean test` e `package`, via harness existente | 78 testes em cada execução, zero falhas/erros/ignorados; incluem 10 testes JDBC com MySQL real. São os mesmos casos reexecutados, não 156 casos distintos. Java 21, MySQL 8.0.45, dependências do pom vigente. |
| Node `node --test frontend/tests/*.test.cjs` | 69 aprovados, zero falhas; inclui interpolação simétrica/assimétrica, igualdade e comparação ausente. |
| Harness U09 `python -u backend/tests/homologar_u09.py` | success=true; 31 verificações de integração; 29 requisições HTTP registradas; 18 verificações de navegador, zero falhas/exceções. |
| U08 `python -u scripts/tests/Test-AmbienteLocal.py --porta-controlada` | success=true; 35 verificações; banco e processo externo preservados; instância descartável encerrada. |
| `git diff --check` e verificação de hashes de fontes homologadas | Sem erros de whitespace; nenhum arquivo de backend/frontend/banco alterado após a rodada final U09. |

Comandos completos de reprodução, na raiz, com Java 21/Maven/MySQL/Node e Python + websocket-client existentes:

```powershell
Set-Location 'C:\Codes\vscode\PharmaFind'
node --test frontend/tests/*.test.cjs
python -u backend/tests/homologar.py --browser
# Aguarde o encerramento do harness anterior antes de usar o JAR ou compilar novamente.
python -u backend/tests/homologar_u09.py
python -u scripts/tests/Test-AmbienteLocal.py --porta-controlada
```

O primeiro harness já executa clean test/package e os 10 testes MySQL com credenciais efêmeras de sua instância; o segundo usa o JAR resultante. Não apontar DB_URL de testes para seu banco. As instâncias dos harnesses usam datadirs novos, portas livres e contam com verificação da identidade. Os processos iniciados foram encerrados; o MySQL do usuário foi preservado. Os datadirs descartáveis são mantidos em Temp como evidência, sem exclusão automática.

Evidências complementares: [regressão U03–U06](evidencias/u09/regressao-anterior.json), [automação U08](evidencias/u09/u08-automacao.json). A regressão usa a seed base U01 para conservar os cenários históricos; o harness U09 prova a extensão completa com 13 ofertas. A execução da regressão gerou capturas U05 no destino histórico do harness; esses arquivos históricos foram repostos byte a byte a partir do Git e os relatórios desta rodada foram preservados somente em evidencias/u09/.

Limites da U08: frontend em porta controlada na cópia de teste, -NoBrowser, sem acionar serviço compartilhado/UAC ou prompts root interativos; não comprova Windows 10 ou onboarding por outro integrante. O navegador real na porta 5501 foi validado separadamente pelos harnesses U09/regressão. A rodada anterior U09 que falhou no estado insuficiente tinha um erro de navegação do próprio teste (tentativa de usar campo de pesquisa oculto); corrigida a volta à pesquisa e repetida integralmente com sucesso.

Commits locais de implementação: `f763a4e` (histórico/gráfico), `1e79302` (massa/imagens) e `45debaa` (homologação); documentação/evidências no commit seguinte. Use `git log -4 --oneline` para as quatro referências finais. Não houve push, PR, merge nem atualização remota da Issue. A árvore final deve ser conferida com `git status --short`; logs auxiliares desta sessão estão em backend/target/u09-local (ignorados).

**Parecer técnico:** apta para revisão humana, com os critérios funcionais demonstrados e as limitações acima explicitadas. A inclusão da oferta de Ibuprofeno tem autorização rastreável nesta sessão. O merge depende de publicação autorizada, revisor independente, proteções e aceite humano. A Issue permanece aberta; nenhum resultado técnico representa aprovação ou participação de integrantes.
