# Atualização proposta — Issue #19

Preparada localmente; não publicada.

Implementação local em feature/19-historico-precos: histórico por medicamento/farmácia, seis meses dinâmicos, última observação mensal, média com pesos iguais, quatro indicadores BigDecimal, Chart.js local com cores no cruzamento e tabelas acessíveis; imagens dinâmicas locais via MySQL/API, fallback e migração aditiva.

Decisão rastreável da sessão de 30/11/2026: o solicitante autorizou a oferta adicional 3013 de Ibuprofeno, medicamento 1004/farmácia 2001, R$ 11,50, disponível. A demonstração passa de 12 para 13 ofertas para cobrir os seis medicamentos; as 12 ofertas anteriores são preservadas. Há 91 registros históricos. O cenário sem ofertas continua nos testes com fixtures separadas.

Relatório técnico, execução e evidências em docs/U09-HISTORICO-PRECOS.md e docs/evidencias/u09/. SPEC v1.2 e API refletem o contrato implementado. A reprodução em pharmafind_demo existente usa Atualizar-DemonstracaoU09.ps1, seguida do launcher U08, sem recriar banco.

Estado proposto: implementação tecnicamente validada localmente, aguardando publicação autorizada e revisão humana. Não fechar a Issue nem marcar critérios de PR revisado/merge como concluídos.
