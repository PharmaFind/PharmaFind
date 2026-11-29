# Homologação U05 — localização e distância opcional

- **Issue:** [#14](https://github.com/PharmaFind/PharmaFind/issues/14)
- **PR:** [#45](https://github.com/PharmaFind/PharmaFind/pull/45), direcionado a `develop`
- **Branch:** `feature/14-localizacao-distancia`
- **Execução final:** 29/11/2026; Windows 11 x64
- **Estado:** homologação técnica aprovada; revisão humana e ratificação do desempate ainda pendentes

## Ambiente e isolamento

- Temurin OpenJDK 21.0.13.1; Maven 3.10.2; Node.js 26.13.1; Python 3.11.9.
- MySQL Community 8.0.46 em `datadir` temporário novo criado pelo harness; navegador Chrome headless 158.0.8127.88.
- Os testes usaram apenas o banco descartável `pharmafind_test`, criado nessa execução. Nenhum banco preexistente foi usado. As fixtures QA foram inseridas somente nesse banco temporário.
- O servidor Java foi iniciado com diretório de trabalho fora do backend e carregou o mapa pelo JAR. A API já ocupava a porta usual `8080`; o serviço existente foi preservado, e o harness usou porta temporária para sua própria instância, ajustando apenas a cópia servida do JavaScript.
- GPS foi exercitado com coordenadas sintéticas e permissões emuladas no Chrome; nenhuma posição real foi coletada. Coordenadas GPS foram enviadas no corpo HTTP e não persistidas.

## Comandos e resultados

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

## Casos verificados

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

## Integridade e evidências

Hashes SHA-256 das quatro tabelas (`MEDICAMENTO`, `FARMACIA`, `MEDICAMENTO_FARMACIA`, `HISTORICO_PRECO`) foram iguais antes/depois das consultas HTTP, dos fluxos do navegador e da recuperação após indisponibilidade. Assim, buscas e comparações não alteraram os dados. Os hashes, versões, contagens e verificações detalhadas estão em [report.json](evidencias/u05/report.json).

Capturas do navegador:

- [CEP e destaque de proximidade](evidencias/u05/u05-cep-proximidade.png)
- [Ordenação por distância](evidencias/u05/u05-cep-ordenacao.png)
- [GPS sintético autorizado](evidencias/u05/u05-gps-sintetico.png)
- [Comparação sem localização](evidencias/u05/u05-sem-localizacao.png)

## Critérios de aceite da Issue #14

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

## Pendências e limites

- A equipe ainda precisa ratificar o desempate por `distanciaKm ASC`, valores ausentes por último, `farmaciaId ASC` e `ofertaId ASC`; essa pendência não foi convertida em aprovação pelo teste técnico.
- PR #45 aguarda revisão humana; não houve merge nem encerramento da Issue.
- Cobertura de CEP limita-se aos três pontos fictícios documentados; não há geocodificação universal, rota ou estimativa de tempo.
