# Evidências reais U09 — 30/11/2026

- resultado.json: rodada final do harness U09, 31 verificações de integração, 29 respostas HTTP, hashes dos fontes; success=true e processos encerrados.
- browser.json: 18 verificações reais CDP/Chart.js, sem exceções JS. Falha de rede e 404 de imagem são controlados para retry/fallback; não são falhas da massa demonstrativa.
- historico-*.json: respostas HTTP das 13 ofertas, persistidas no MySQL descartável. Consultas não criam pontos nem mudam preços.
- catalogo-desktop.png, historico-desktop.png, historico-mobile.png: navegador real, sem mocks de dados históricos. O último par mostra Dipirona 1 g na Ponte Alta, cruzamento linear e mínimo intramensal.
- regressao-anterior.json: harness existente, 78 testes Java (10 MySQL), 69 JavaScript, 104 HTTP e 124 verificações de navegador; result=passed.
- u08-automacao.json: 35 verificações da automação U08; success=true. Ver limitations/sourceOverrides: porta controlada na cópia, -NoBrowser e sem UAC/serviço compartilhado.

As consultas principais usam MySQL/Java/HTTP e browser reais. Alguns cenários de falha e concorrência são stubs explicitamente nomeados. Dados, contas e instâncias são descartáveis. Não foram usadas credenciais nem o pharmafind_demo do usuário. Os JSONs de regressão/U08 registram a base anterior aos commits desta sessão e hashes de fonte; não são prova de aprovação humana. Os caminhos Temp registram somente o ambiente de execução, sem segredos. Procedimentos e limitações completos: ../../U09-HISTORICO-PRECOS.md.
