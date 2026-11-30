# Refinamento visual U09 — antes/depois

Base anterior ao acabamento: e2ee92f. Capturas reais em Brave/CDP no Windows usando os servidores desta pasta, previamente iniciados por Iniciar-PharmaFind.ps1. Nenhum SQL, credencial ou alteração de registros foi usado.

- antes/: 17 capturas do estado inicial, feitas antes de editar o frontend, e JSON de referência.
- depois/: 23 capturas finais, resultado.json e browser.json; 97 verificações aprovadas, 0 falhas e 0 exceções JavaScript. Os hashes identificam os fontes de frontend usados.
- Comparativos principais: historico-320/390/768/1280/1920.png e ofertas-fechadas-1280.png nas duas pastas.
- depois/tooltip-1280.png usa movimento real do ponteiro; dois-historicos.png mostra instâncias independentes.
- carregamento/erro/vazio/insuficiente/virada-ano são estados controlados de teste, identificados no relatório. O caso de calendário valida rótulos/parcial e não afirma registros reais nessas datas.
- matchesBeforeApiSnapshot e apiResponsesUnchanged confirmam igualdade das respostas dos seis medicamentos e 13 históricos antes/depois e durante o teste. Não substituem revisão humana nem auditoria SQL completa.
- contrast: nove pares efetivamente renderizados, entre 5,51:1 e 14,21:1; ver combinações individuais. Sem declaração de conformidade WCAG integral.

Roteiro reproduzível: python -u backend/tests/homologar_u09_visual.py, com a aplicação já iniciada pela U08. Perfil e navegador de teste próprios são encerrados; servidores existentes são preservados. Relatório e comandos completos: [U09-HISTORICO-PRECOS.md](../../../U09-HISTORICO-PRECOS.md).
