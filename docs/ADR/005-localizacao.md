# ADR 005 — Localização opcional e distância em linha reta

- **Status:** Decisão de localização opcional, consentimento e mapeamento limitado aceita; implementação U05 em revisão no PR #45. Empate da ordenação por distância segue como decisão pendente de ratificação da equipe.
- **Data de registro:** 12/11/2026; **mapeamento U01:** 17/11/2026.

## 1. Contexto

O PharmaFind deve permitir comparar preços mesmo sem localização. O contexto define CEPs de teste da região do Gama ou GPS consentido. Antes desta etapa U01, os CEPs/pontos não haviam sido selecionados. ViaCEP não fornece latitude/longitude. A distância pretendida não é um percurso por vias.

## 2. Decisão

**[CONFIRMADO]** A localização é **opcional**. Quando houver coordenadas do visitante e da farmácia, mostrar distância **aproximada em quilômetros, em linha reta**. O GPS só será solicitado por ação do usuário e mediante permissão do navegador. CEPs serão aceitos **somente conforme tabela de testes mapeada previamente**. Se não houver localização ou se ela falhar, manter a comparação de preços; jamais inventar distância ou rota.

**[IMPLEMENTADO NA U05; revisão do PR #45 pendente]** Calcular distância pelo algoritmo de Haversine, limitar seu intermediário a `[0,1]`, arredondar para duas casas decimais com HALF_UP e, quando o usuário pedir distância sem distância conhecida para ofertas disponíveis, aplicar ordenação por preço com aviso. O contrato está em [`../API.md`](../API.md).

**[MAPEAMENTO U01 AUTORIZADO EM 17/11/2026]** Utilizar `database/seeds/ceps-teste.json`
como fonte única da pequena lista local, sem nova tabela ou endpoint. O Maven a empacota
no JAR e o backend valida a estrutura e as coordenadas ao carregar o recurso. Entradas: `72429005`
(IFB Gama), `72444240` (referência pública UnB Gama) e `72620100` (IFB Recanto das Emas),
confirmadas em páginas institucionais indicadas no arquivo.

Cada entrada associa o CEP a **um ponto representativo de teste**, não ao centro postal
ou a todo endereço: os pontos do Gama/Ponte Alta e Recanto são fixtures definidas
manualmente; o do Setor Leste arredonda o ponto publicado pelo CPL/UnB. Campos de origem,
URLs e data de consulta distinguem as fontes. As farmácias da seed têm outros pontos
sintéticos e endereços explicitamente fictícios; a farmácia 2004 não tem coordenadas.
Não há vínculo das instituições reais com farmácias ou ofertas. Ver [fontes e limitações](../../database/seeds/README.md#ceps-e-pontos-de-teste).

## 3. Justificativa

A abordagem evita dependência de serviços pagos/instáveis, respeita consentimento e é compatível com o prazo. Coordenadas de farmácias fictícias e CEPs de teste permitem validar contas geometricamente sem alegar geolocalização universal.

## 4. Alternativas consideradas

- ViaCEP sozinho para distância: inadequado, pois não retorna coordenadas.
- Geocodificação arbitrária de qualquer CEP: complexidade e dependência externa desnecessárias ao MVP.
- Rotas/tempo de deslocamento por mapas: fora do escopo e não equivalentes à distância em linha reta.
- Tornar CEP obrigatório: contraria a decisão do grupo.

## 5. Consequências

A lista e a origem dos pontos estão documentadas; a integração consulta somente as entradas previstas. GPS negado, CEP não mapeado e coordenadas ausentes mantêm a comparação por preço; a distância não representa trajeto nem tempo de viagem. O GPS do visitante não é persistido. A homologação fim a fim de CT08–CT13/CT18–CT19 é registrada separadamente em [U05-HOMOLOGACAO.md](../U05-HOMOLOGACAO.md).

## 6. Status da decisão

**Aceita:** localização opcional, consentimento, mapeamento limitado e linha reta. **Autorizado na U01:** JSON e pontos demonstrativos documentados; validações SQL de CEPs/coordenadas passaram na suíte ampliada ([evidência](../../database/tests/RESULTADOS.md)). **Implementado no PR #45:** resolução limitada de CEP, GPS consentido pelo frontend, Haversine com duas casas, fallback por preço, distância elegível apenas para ofertas disponíveis no ranking, e farmácias sem coordenadas por último.

**Desempate de distância [PENDENTE DE RATIFICAÇÃO DA EQUIPE]:** esta implementação preserva o comportamento já existente: `distanciaKm ASC`, valores ausentes por último, `farmaciaId ASC` e `ofertaId ASC`. O mesmo critério é usado pelo destaque visual da farmácia mais próxima; a execução dos testes não equivale à aprovação do critério pela equipe.

**Complemento U01/#33 (23/11/2026):** o banco passou a rejeitar CEP que não seja NULL ou oito
dígitos e coordenadas fora dos limites ou parcialmente preenchidas. Ausência de ambas continua
válida. Isso não calcula distância nem implementa geolocalização. O MVP não possui autenticação
nem cadastro; não se persistem coordenadas de visitantes em uma tabela USUARIO.
