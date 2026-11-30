# feat(u09): histórico mensal de preços, indicadores e imagens dinâmicas

Refs #19 · SPEC v1.2 RF35–RF38, RN13/RN14, CT21–CT24.
Base proposta: develop ← feature/19-historico-precos. Texto preparado localmente; PR não publicado.

A consulta de ofertas agora oferece histórico sob demanda em cada card, com seis meses, preço da farmácia e média mensal com pesos iguais. O backend seleciona o último registro válido por farmácia/mês e calcula quatro indicadores; o Chart.js local apresenta cruzamentos com mudança de cor linear, lacunas, tooltips, estados de erro/vazio e tabela acessível.

Inclui IMAGEM_URL opcional e seis ilustrações locais, associação pela API e fallback seguro. Migração aditiva e carga reexecutável preservam dados; oferta adicional de Ibuprofeno foi autorizada explicitamente pelo solicitante, totalizando 13 ofertas e 91 pontos. O launcher continua sem migrar bancos existentes; há atualizador separado para pharmafind_demo e demonstração transacional de gravação diária.

Validação: 78 testes Java (10 MySQL), 69 JavaScript, regressão com 104 HTTP/124 verificações de navegador; U09 com 31 verificações de integração/29 HTTP/18 de navegador; U08 com 35 verificações. Zero falhas nas rodadas finais.

Validação real e comandos: [U09-HISTORICO-PRECOS.md](U09-HISTORICO-PRECOS.md). Evidências incluem MySQL descartável, HTTP real, navegador desktop/mobile, regressão U03–U06 e U08. Testes controlados de falha/fallback são identificados. Sem acesso ao banco ou credenciais do solicitante.

Riscos/limites: seed relativa ao mês recusa conflitos com dados antigos, sem reescrevê-los; não há coleta automática ou disponibilidade histórica. Revisão humana independente, publicação, atualização de Issue/Project e merge pendentes. Não concluir a Issue antes dessas etapas.
