# PharmaFind — Contratos HTTP/JSON do PharmaFind (alinhados à SPEC v1.2)

**Status:** busca, comparação e interface (U03/U04/U06) integradas à `develop` pelo PR [#43](https://github.com/PharmaFind/PharmaFind/pull/43). Localização U05 foi corrigida e homologada tecnicamente no PR [#45](https://github.com/PharmaFind/PharmaFind/pull/45), integrado à `develop` na base desta U09; resultados estão em [U05-HOMOLOGACAO.md](U05-HOMOLOGACAO.md). Histórico U09 implementado localmente para revisão na Issue #19, com [homologação direcionada](U09-HISTORICO-PRECOS.md).
**Documento de referência:** [SPEC v1.2](SPEC.md). **Registro inicial:** 12/11/2026. **Refinamento:** 16/11/2026.
**Arquitetura aprovada pela coordenação em 23/11/2026:** Java 21 + Spring Boot / Spring Web + Spring JDBC + Maven + MySQL; API consumida por **HTML/CSS/JavaScript sem React/Vite**, conforme ADRs 001/004 e a não adoção de React registrada no ADR 006. A comparação usa `BigDecimal` no motor; não altera dados.

## 1. Princípios

- Base: `/api/v1`; conteúdo `application/json; charset=utf-8`; valores monetários em reais, representados no JSON como **números decimais**, com cálculo exato no servidor usando Java `BigDecimal`.
- Rotas de **leitura** para visitantes, **sem login e sem painel administrativo**. Preços/disponibilidade são modificados pela equipe **diretamente no MySQL**, fora desta API.
- Nunca misturar medicamentos por nome parecido: a consulta de ofertas usa **ID exato**, inclusive quando as dosagens diferem (SPEC RN06).
- Arrays vazios são `[]`; informação não disponível é `null`, e não `0` inventado. Respostas de erro têm formato uniforme.
- A API não conhece trajetos de ruas, vendas, reservas, disponibilidade comercial real, previsão de preços ou medicamentos recomendados. O histórico demonstrativo (U09) usa dados fictícios persistidos da oferta exata.
- Todos os exemplos deste documento são **dados artificiais apenas para especificação e teste**. Os IDs, CEPs, preços e datas de exemplo **não descrevem registros já gravados**.
- As rotas de busca e consulta por ID (U03) e de comparação (U04) estão implementadas; o endpoint de histórico está implementado na U09 (seção 11).

## 2. Visão geral dos endpoints

| Método | Rota | Finalidade | Requisitos da SPEC |
|---|---|---|---|
| `GET` | `/api/v1/medicamentos?termo={texto}` | Buscar lista de medicamentos por nome completo ou parcial, sem ofertas. | RF01–RF03, RF25, RN06 |
| `GET` | `/api/v1/medicamentos/{id}` | Ler detalhes de um medicamento específico para seleção. | RF03–RF04, RF26, RN06 |
| `POST` | `/api/v1/medicamentos/{id}/comparacao` | **Consulta sem alteração de dados**: obter ofertas, resumo econômico e distâncias opcionais por CEP mapeado ou GPS autorizado. | RF05–RF23, RF30–RF34, RN01–RN12 |
| `GET` | `/api/v1/medicamentos/{id}/historico?farmaciaId={id}` | Ler histórico temporal **fictício** de uma oferta medicamento/farmácia, sem modificar preços. | RF35–RF38, RN13/RN14, U09 (#19) |

**Por que POST para comparação?** Transporta parâmetros opcionais no corpo, sem expor coordenadas precisas na URL. O endpoint é de leitura (não cria pedido nem modifica ofertas).

## 3. GET `/api/v1/medicamentos?termo={texto}`

**Entrada:** parâmetro de query `termo` obrigatório, string não vazia após remover espaços nas pontas. A busca parcial sem diferenciar maiúsculas/minúsculas e o limite de 100 caracteres foram adotados na U03. Quando o campo está em branco, o cliente deve orientar a informar um termo; se requisitar em branco, o servidor retorna `400`.

```http
GET /api/v1/medicamentos?termo=Dipi HTTP/1.1
Accept: application/json
```

**Resposta 200 — correspondências (exemplo artificial):**

```json
{
  "termo": "Dipi",
  "quantidade": 2,
  "medicamentos": [
    {
      "id": 10,
      "nome": "Dipirona",
      "dosagem": "500 mg",
      "apresentacao": "20 comprimidos",
      "categoria": "Analgésico",
      "principioAtivo": "Dipirona sódica",
      "descricao": "Apresentação demonstrativa de 500 mg"
    },
    {
      "id": 11,
      "nome": "Dipirona",
      "dosagem": "1 g",
      "apresentacao": "10 comprimidos",
      "categoria": "Analgésico",
      "principioAtivo": "Dipirona sódica",
      "descricao": "Apresentação demonstrativa de 1 g"
    }
  ]
}
```

**Resposta 200 — sem correspondências:**

```json
{
  "termo": "termo-inexistente",
  "quantidade": 0,
  "medicamentos": []
}
```

É importante **não** transformar dois registros de dosagens diferentes em um único medicamento. A seleção de um `id` acontece na interface antes de consultar suas ofertas (RF03/RN06).

**Erros:** `400` se `termo` ausente/vazio/com mais de 100 caracteres; `503` se fonte de dados indisponível; `500` para erro inesperado tratado. Respostas usam o envelope de erro da seção 7, sem detalhes internos.

## 4. GET `/api/v1/medicamentos/{id}`

**Parâmetro de caminho:** `id` inteiro positivo existente em `MEDICAMENTO`. Não se aceitam nome de medicamento nem dosagem como substitutos do ID.

```http
GET /api/v1/medicamentos/10 HTTP/1.1
Accept: application/json
```

**Resposta 200 — exemplo artificial:**

```json
{
  "id": 10,
  "nome": "Dipirona",
  "dosagem": "500 mg",
  "apresentacao": "20 comprimidos",
  "categoria": "Analgésico",
  "principioAtivo": "Dipirona sódica",
  "descricao": "Apresentação demonstrativa de 500 mg"
}
```

**Erros:** `400` para ID fora do formato permitido (por exemplo, `abc` ou zero), `404` para ID válido não cadastrado, `503` para banco indisponível e `500` para erro inesperado tratado. Respostas usam o envelope de erro da seção 7, sem detalhes internos.

## 5. POST `/api/v1/medicamentos/{id}/comparacao`

Essa rota agrega as informações do medicamento selecionado e de **todas as suas ofertas cadastradas**, distinguindo as elegíveis das indisponíveis. O backend deve consultar o MySQL, aplicar regras de preço do medicamento **por ID** e retornar métricas. A ordenação e a localização são opcionais.

### 5.1 Requisição: sem localização (padrão)

```http
POST /api/v1/medicamentos/10/comparacao HTTP/1.1
Content-Type: application/json
Accept: application/json

{
  "ordenacao": "preco",
  "localizacao": null
}
```

`{}`, o JSON `null` e o corpo ausente são aceitos como equivalentes (ordenar por preço, sem localização). `ordenacao` aceita `preco` ou `distancia`. Sem localização válida, solicitação por distância é respondida por preço com aviso. Com CEP mapeado ou GPS válido, `status: "calculavel"` e distâncias são calculadas apenas para farmácias com coordenadas válidas.

Um objeto `localizacao` vazio, de tipo incompatível ou sem `origem` é inválido. Os dados de GPS e CEP são mutuamente exclusivos; coordenadas devem ser números JSON, não textos numéricos. O frontend mantém somente o CEP em `sessionStorage` durante a sessão; coordenadas GPS permanecem em memória e não são gravadas no banco.

Coordenadas que excedem a representação numérica finita (por exemplo, `1e309` ou
`-1e309` em latitude/longitude) são rejeitadas com `400 PARAMETRO_INVALIDO`, assim
como coordenadas fora dos limites, tipos incompatíveis ou pares incompletos.
As quatro páginas com CEP usam o mesmo indicador e remoção; ao voltar pelo histórico,
o frontend relê o CEP da sessão e invalida solicitações GPS da página anterior.

O corpo deve conter um único documento JSON. Conteúdo adicional após o objeto
(por exemplo, `{} {}` ou `{} lixo`) recebe `400 PARAMETRO_INVALIDO`.

### 5.2 Requisição: usando CEP de teste

```json
{
  "ordenacao": "distancia",
  "localizacao": {
    "origem": "cep",
    "cep": "72429-005"
  }
}
```

O CEP `72429-005` corresponde à entrada `72429005` do mapa versionado em `database/seeds/ceps-teste.json`, autorizada na U01 com ponto representativo de demonstração. O servidor aceita oito dígitos com ou sem hífen e normaliza a entrada. CEP **bem formado mas não mapeado**, como `99999-999`, retorna preços normalmente, com `status: "nao_mapeado"` (seção 6). O mapa também inclui `72444240` e `72620100`; [fontes e limitações](../database/seeds/README.md#ceps-e-pontos-de-teste).

### 5.3 Requisição: usando GPS já consentido pelo navegador

```json
{
  "ordenacao": "distancia",
  "localizacao": {
    "origem": "gps",
    "latitude": -16.0000000,
    "longitude": -48.0000000
  }
}
```

Coordenadas acima são **somente exemplo de contrato**, não localização real de farmácia ou usuário. O front-end pede permissão **antes** da chamada. O backend **não assume** que permissão foi concedida por existir o campo; o consentimento é mediado pelo navegador e a equipe deve garantir que a interface só envie GPS após ação autorizada. Sem consentimento, o cliente envia `localizacao: null` ou oferece CEP.

### 5.4 Validação de entrada

ID e ordenação são validados na U04. As regras de CEP/GPS abaixo são aplicadas pela U05.

| Campo | Regras |
|---|---|
| `id` | Inteiro positivo; `404` se válido mas inexistente; valor inválido → `400`. |
| `ordenacao` | Opcional: `"preco"` (padrão) ou `"distancia"`; outro valor → `400`. Sem localização válida, `distancia` cai para preço com aviso. |
| `localizacao` | Opcional e anulável. Se não for `null`, deve ser objeto não vazio com `origem` e os campos correspondentes a uma única origem. `{}` recebe `400`. |
| `localizacao.origem` | Texto exato `"cep"` ou `"gps"`; campo ausente, outro tipo ou outro valor recebe `400`. |
| `cep` | Para `origem: cep`, texto de oito algarismos, com ou sem hífen `NNNNN-NNN`; CEP válido não cadastrado retorna `200` com `status: "nao_mapeado"`. CEP numérico, malformado ou combinado com campos GPS recebe `400`. |
| `latitude` | Para `origem: gps`, número JSON no intervalo `[-90,90]`; obrigatório. Texto, `null` ou fora do intervalo recebe `400`. |
| `longitude` | Para `origem: gps`, número JSON no intervalo `[-180,180]`; obrigatório. Texto, `null` ou fora do intervalo recebe `400`. |
| Coordenadas de farmácia | Só calcular distância quando as duas coordenadas existem e são válidas. Nunca usar `(0,0)` como substituto de ausência. |

### 5.5 Resposta 200 — comparação com duas ofertas válidas e uma indisponível

Exemplo integral para **nenhuma localização informada**. Os dados são fictícios, independentes da base atual.

```json
{
  "medicamento": {
    "id": 10,
    "nome": "Dipirona",
    "dosagem": "500 mg",
    "apresentacao": "20 comprimidos",
    "categoria": "Analgésico",
    "principioAtivo": "Dipirona sódica",
    "descricao": "Apresentação demonstrativa de 500 mg"
  },
  "localizacao": {
    "origem": null,
    "status": "nao_informada"
  },
  "ordenacaoSolicitada": "preco",
  "ordenacaoAplicada": "preco",
  "resumo": {
    "totalOfertas": 3,
    "totalDisponiveis": 2,
    "menorPreco": 8.99,
    "mediaPreco": 9.99,
    "economiaPotencial": 2.00
  },
  "ofertasDisponiveis": [
    {
      "ofertaId": 1,
      "farmaciaId": 2,
      "farmacia": {
        "nome": "Farmácia Exemplo A",
        "endereco": "Endereço fictício A - Gama/DF",
        "cep": null,
        "horarioAbertura": "08:00",
        "horarioFechamento": "20:00"
      },
      "preco": 8.99,
      "disponivel": true,
      "dataAtualizacao": "2026-11-12T09:00:00-03:00",
      "distanciaKm": null,
      "menorPreco": true
    },
    {
      "ofertaId": 2,
      "farmaciaId": 3,
      "farmacia": {
        "nome": "Farmácia Exemplo B",
        "endereco": "Endereço fictício B - Gama/DF",
        "cep": null,
        "horarioAbertura": null,
        "horarioFechamento": null
      },
      "preco": 10.99,
      "disponivel": true,
      "dataAtualizacao": null,
      "distanciaKm": null,
      "menorPreco": false
    }
  ],
  "ofertasIndisponiveis": [
    {
      "ofertaId": 3,
      "farmaciaId": 4,
      "farmacia": {
        "nome": "Farmácia Exemplo C",
        "endereco": "Endereço fictício C - Gama/DF",
        "cep": null,
        "horarioAbertura": null,
        "horarioFechamento": null
      },
      "preco": 7.50,
      "disponivel": false,
      "dataAtualizacao": null,
      "distanciaKm": null,
      "menorPreco": false
    }
  ],
  "avisos": [
    "Ofertas demonstrativas: farmácias e preços fictícios.",
    "Preço e disponibilidade podem mudar após a data informada."
  ]
}
```

**Observações contratuais:**

- A oferta C custa menos, porém está **indisponível**: permanece identificada, mas não participa das estatísticas e nunca recebe `menorPreco: true` (RN02/RN07).
- `menorPreco`, `mediaPreco` e `economiaPotencial` são valores monetários **numéricos**; a interface formata `R$ 8,99`. Os exemplos exibem duas casas, mas o JSON numérico não garante preservação textual de zeros finais: **a formatação é responsabilidade do cliente**.
- `horarioAbertura`/`horarioFechamento`: `HH:mm` quando cadastrados, senão `null`. **Não** se declara “aberta agora” por comparação ingênua de horários.
- `dataAtualizacao`: ISO 8601 com offset quando disponível, ou `null` para data desconhecida. A coluna `TIMESTAMP` e a política UTC estão definidas na etapa U01; a U04 serializa o instante em UTC (`Z`). A data do exemplo é artificial, não um registro comprovado.
- Para preço empatado, todas as ofertas disponíveis e válidas no menor valor recebem `menorPreco: true`; ordenação estável é `preco ASC`, depois `farmaciaId ASC`.
- A média usa duas casas decimais com `HALF_UP`. Com uma oferta elegível, menor preço e média são o próprio preço e a economia é `0.00`. Sem oferta elegível, as três métricas são `null`.
- A U06 valida o envelope antes de renderizar: preços positivos e finitos dentro do limite de `DECIMAL(10,2)`, contagens coerentes com as listas, IDs únicos, disponibilidade e destaques compatíveis. Horários devem representar horas reais; datas devem representar instantes válidos com offset, ou `null`. A interface confere os destaques contra o menor preço recebido, sem recalcular média, economia ou ranking. JSON inválido e estrutura incompatível são comunicados separadamente das falhas de rede; requisições sem resposta têm limite de 15 segundos.
- O campo `farmacia` retorna somente dados demonstrativos de exibição. No futuro, a equipe pode decidir um contrato separado para detalhes; **não há endpoint administrativo** no MVP.

### 5.6 Resposta 200 — nenhuma oferta cadastrada

```json
{
  "medicamento": {
    "id": 10,
    "nome": "Dipirona",
    "dosagem": "500 mg",
    "apresentacao": "20 comprimidos",
    "categoria": "Analgésico",
    "principioAtivo": "Dipirona sódica",
    "descricao": "Apresentação demonstrativa de 500 mg"
  },
  "localizacao": { "origem": null, "status": "nao_informada" },
  "ordenacaoSolicitada": "preco",
  "ordenacaoAplicada": "preco",
  "resumo": {
    "totalOfertas": 0,
    "totalDisponiveis": 0,
    "menorPreco": null,
    "mediaPreco": null,
    "economiaPotencial": null
  },
  "ofertasDisponiveis": [],
  "ofertasIndisponiveis": [],
  "avisos": ["Nenhuma oferta cadastrada para este medicamento."]
}
```

**Todas as ofertas indisponíveis:** mesmo envelope, `totalOfertas > 0`, `totalDisponiveis: 0`, `ofertasDisponiveis: []`, array `ofertasIndisponiveis` preenchido e **métricas `null`**. O aviso explica que há ofertas registradas, mas nenhuma disponível; não confundir com ausência de medicamentos na busca.

## 6. Localização e distância

### Estado da localização na resposta

| `localizacao.status` | Significado | Resultado |
|---|---|---|
| `nao_informada` | Nenhuma posição enviada. | `distanciaKm: null` e preços normais. |
| `calculavel` | GPS válido ou CEP **mapeado**. | Distâncias calculadas apenas para farmácias com coordenadas. |
| `nao_mapeado` | CEP tem formato correto, mas não está na pequena base de teste. | `distanciaKm: null`; ordenação por preço substitui distância; aviso claro. |

**Exemplo mínimo de estado sem mapeamento:**

```json
{
  "localizacao": { "origem": "cep", "status": "nao_mapeado" },
  "ordenacaoSolicitada": "distancia",
  "ordenacaoAplicada": "preco",
  "avisos": ["CEP não contemplado na base de testes. Exibindo preços sem distância."]
}
```

O exemplo é **recorte de campos** da resposta `200`, não outro tipo de resposta. As listas de ofertas e `resumo` seguem presentes como na seção 5.5.

**Distância:** calcular em linha reta entre `(latitude, longitude)` do usuário e da farmácia, em quilômetros, por Haversine, limitando o intermediário a `[0,1]` antes da raiz/arco-seno. A distância é arredondada a 2 casas com HALF_UP. `ordenacaoAplicada: "distancia"` somente quando a requisição solicitou distância e pelo menos uma oferta **disponível** tem distância conhecida; ofertas indisponíveis podem exibir sua distância, mas não habilitam nem participam do ranking das disponíveis. Caso contrário, o servidor aplica preço e avisa. Coordenadas ausentes ficam depois das conhecidas no ranking por distância. O desempate implementado é `farmaciaId ASC` e depois `ofertaId ASC`, preservando o comportamento da implementação; a ratificação da equipe continua pendente. Pontos de teste estão na única fonte `database/seeds/ceps-teste.json`, empacotada pelo Maven no JAR. A farmácia fictícia 2004 fica sem coordenadas.

Para `status: "nao_informada"` ou `"nao_mapeado"`, todas as distâncias são `null`. `status: "calculavel"` identifica uma origem GPS ou CEP mapeada; ainda pode haver distância `null` para farmácia sem coordenadas. A ordenação por distância, quando aplicada, usa apenas `ofertasDisponiveis`; as listas de disponíveis e indisponíveis permanecem separadas.

**GPS negado/indisponível:** é um evento tratado **no navegador**, portanto não há resposta HTTP específica para “permissão negada”. O front-end deve oferecer CEP de teste ou consulta sem posição; **não simular coordenadas**.

## 7. Erros HTTP padronizados

### Envelope de erro implementado

```json
{
  "erro": {
    "codigo": "PARAMETRO_INVALIDO",
    "mensagem": "O termo de busca deve ser preenchido.",
    "detalhes": [
      { "campo": "termo", "motivo": "Obrigatório e não vazio." }
    ]
  }
}
```

| HTTP | Código de erro | Quando utilizar |
|---|---|---|
| **400 Bad Request** | `PARAMETRO_INVALIDO` | Termo vazio, CEP com formato inválido, ID malformado, GPS incompleto/fora do intervalo, ordenação desconhecida ou JSON inválido. |
| **404 Not Found** | `MEDICAMENTO_NAO_ENCONTRADO` | ID bem formado inexistente na base. |
| **503 Service Unavailable** | `DADOS_INDISPONIVEIS` | Banco de dados indisponível ou conexão impossível. |
| **500 Internal Server Error** | `ERRO_INTERNO` | Falha não esperada, sem vazar SQL, caminho de arquivo, stack trace ou credenciais. |

**Exemplo 404:**

```json
{
  "erro": {
    "codigo": "MEDICAMENTO_NAO_ENCONTRADO",
    "mensagem": "Medicamento não encontrado.",
    "detalhes": []
  }
}
```

**Exemplo 503:**

```json
{
  "erro": {
    "codigo": "DADOS_INDISPONIVEIS",
    "mensagem": "Não foi possível consultar os dados agora.",
    "detalhes": []
  }
}
```

**Distinções essenciais:** busca por termo sem resultados → `200` com `medicamentos: []`; medicamento cadastrado sem ofertas → `200` com arrays vazios e métricas `null`; CEP de formato válido sem mapeamento → `200` com aviso, **não** `404`; ID de medicamento desconhecido → `404`; falta de permissão de GPS → evento da interface, **não** erro HTTP.

## 8. Modelo de dados e implementação em Java

**Estado do código nesta branch — U01/#10:** o esquema tem as quatro tabelas do MVP, sem USUARIO, InnoDB, par medicamento/farmácia `UNIQUE`, preço `DECIMAL(10,2)` positivo, `DISPONIVEL` restrito a `0/1` e `DATA_ATUALIZACAO TIMESTAMP` automática, permitindo `NULL` desconhecido. Coordenadas permanecem `DECIMAL(10,7)`. A seed versionada fornece 6 medicamentos, 4 farmácias e 12 ofertas; os CEPs ficam em JSON, sem nova tabela. Instalação, migração, UTC e modo estrito em [database/README.md](../database/README.md). **Suíte SQL ampliada e inicialização/reaplicação passaram no MySQL 8.0.45 ([evidência](../database/tests/RESULTADOS.md)); U01 não implementa endpoints.**

**U02–U04:** `backend/` contém aplicação Spring Boot/JDBC e repositórios de leitura, incluindo `MEDICAMENTO.APRESENTACAO` como campo próprio. A U03 implementa busca e consulta por ID. A U04 implementa comparação por ID exato, motor monetário independente, DTOs da resposta e consulta SQL parametrizada de ofertas/farmácias. O histórico está implementado localmente conforme seção 11. Evidências de build/testes e HTTP com MySQL real estão em [backend/tests/RESULTADOS.md](../backend/tests/RESULTADOS.md).

**Separação entre as camadas HTTP e de dados:**

1. **Controller** recebe HTTP, valida campos e devolve códigos/JSON, sem fórmulas monetárias embutidas; U03 já entrega os GET de busca e consulta por ID.
2. **Service** valida termo/ID na U03 e orquestra a comparação na U04; o motor independente calcula métricas com `BigDecimal`. Localização/distância pertencem à U05.
3. **Repository** consulta medicamentos/farmácias/ofertas no MySQL com parâmetros vinculados, sem concatenar entradas do usuário em SQL.
4. **DTOs** representam os contratos JSON definidos aqui, separando-os das entidades persistidas.

O uso de Spring Boot, Spring JDBC e Java 21 consta no ADR 004. Classes da fundação, versões verificadas e comandos estão em [backend/README.md](../backend/README.md). Localização/distância estão implementadas no PR #45; histórico está implementado localmente conforme seção 11. Não persistir GPS do usuário; não criar login administrativo para fazer updates no banco; registrar erros sem dados sensíveis.

## 9. Critérios de aceitação do contrato

| CA | Verificação | Relacionamento |
|---|---|---|
| **CA-API01** | `GET /medicamentos` lista apresentações separadas e permite selecionar o ID certo. | SPEC CT01, CT20; RF01–RF04/RN06 |
| **CA-API02** | `POST /comparacao` retorna estatísticas corretas para 8.99/10.99 e exclui 7.50 indisponível. | CT02; RF31/RF32/RN07 |
| **CA-API03** | Sem oferta: `[]`/`null`, sem valores numéricos inventados. | CT05/CT06; RN08 |
| **CA-API04** | Sem localização e GPS negado não impedem preços. | CT08/CT12; RN10 |
| **CA-API05** | CEP inválido dá `400`; CEP correto mas não mapeado dá `200` + aviso; CEP mapeado e GPS válido calculam distâncias quando possível. | CT09–CT11/CT13; RF10–RF18/RF33; U05 |
| **CA-API06** | ID inexistente dá `404`; falha de banco dá `503` sem rastros internos. | CT14; RNF38 |
| **CA-API07** | Entrada é validada também no servidor e consulta SQL é parametrizada. | CT15; RNF23/RNF24 |
| **CA-API08** | A resposta mantém nomes/preços/datas fictícios e identifica indisponibilidade. | CT02/CT17; RF20/RF30/RF31 |
| **CA-API09** | Série individual recupera somente a oferta do par consultado; média usa o mesmo medicamento exato, com meses em ordem cronológica. | SPEC CT21/CT23; RF35/RN13 |
| **CA-API10** | Variação nominal e percentual corretas apenas com dois meses distintos e preço inicial positivo; caso contrário `null`. | SPEC CT21/CT22; RF37/RF38/RN14 |
| **CA-API11** | A consulta de histórico não gera valores aleatórios; dados fictícios persistidos e estados vazios estão documentados e verificados. | SPEC CT22/CT24; U09 |

**Status dos testes:** CT01/CT03/CT20 e CT02–CT07 têm testes Java e HTTP com MySQL real em [backend/tests/RESULTADOS.md](../backend/tests/RESULTADOS.md). A homologação integrada U05 valida CEP/GPS, estados, distâncias, fallback, browser, hashes MySQL e limites de execução em [U05-HOMOLOGACAO.md](U05-HOMOLOGACAO.md). O desempate de proximidade permanece sujeito a ratificação da equipe; execução técnica não equivale a aprovação.

## 10. Decisões em aberto

- Aprovar o contrato e os campos do histórico U09 antes da implementação.
- Stack aprovada pela coordenação em 23/11: Java 21 + Spring Boot + Spring JDBC + Maven + MySQL e frontend HTML/CSS/JavaScript. A integração de busca/comparação está publicada em `feature/15-interface-mvp`, PR #43, sujeita à revisão humana e ao merge. Testes históricos com stub e testes finais com navegador/Java/MySQL simultâneos estão distinguidos em [U06-HOMOLOGACAO.md](U06-HOMOLOGACAO.md). Versões e reprodução estão em [backend/README.md](../backend/README.md). O professor informou que Spring Boot é permitido.
- Localização/distância U05 está implementada no PR #45; arredondamento é HALF_UP em duas casas e CEP/GPS são opcionais. A homologação real e suas limitações estão em [U05-HOMOLOGACAO.md](U05-HOMOLOGACAO.md).
- A integração JDBC de leitura com a massa fictícia foi validada na U02 ([evidência Java](../backend/tests/RESULTADOS.md)); a suíte SQL ampliada e o inicializador/reaplicação da U01 têm [evidência própria](../database/tests/RESULTADOS.md). O mapa local continua limitado aos três CEPs versionados; nenhuma cobertura geográfica universal é prometida.
- Definir eventual política de cache/logs que evite retenção indevida de GPS; exigir HTTPS se houver publicação em produção.

**Não há endpoints de autenticação (`/login`), administração de farmácias (`/farmacias/atualizar`), pagamentos (`/pagamentos`) ou alertas (`/alertas`) neste MVP.** Também **não há um endpoint genérico `/historico`**: a única rota de histórico prevista é a **consulta de leitura específica** `GET /api/v1/medicamentos/{id}/historico?farmaciaId={id}`, descrita nas seções 2 e 11 para a U09. Não criar endpoints administrativos ou funcionalidades além da SPEC por inferência de tabelas legadas.

## 11. Histórico demonstrativo de preços — U09 (implementado)

`GET /api/v1/medicamentos/{id}/historico?farmaciaId={id}`. Ambos os IDs devem ser inteiros positivos de 32 bits; farmaciaId é obrigatório. Recupera o medicamento exato e a oferta do par, sem misturar apresentações. Apenas leitura, CORS de localhost/127.0.0.1:5501. Mesmo envelope de erro da seção 7.

A ampliação aprovada em 30/11/2026 substitui o antigo contrato **proposto**, que devolvia pontos diários e resumo de uma série. Os três endpoints existentes conservam seus campos e recebem o atributo aditivo `medicamento.imagemUrl` (também nos objetos da busca/detalhe).

### Resposta 200

| Campo | Tipo / significado |
|---|---|
| medicamento | Mesmo objeto de detalhes: id, nome, dosagem, apresentacao, categoria, principioAtivo, descricao, imagemUrl. |
| farmaciaId / farmaciaNome | Inteiro / texto. Farmácia selecionada. |
| inicio / fim | ISO DATE. Primeiro dia de cinco meses atrás e hoje, calendário America/Sao_Paulo. Não inclui datas futuras. |
| status | disponivel (2+ meses individuais), insuficiente (1), vazio (0). |
| meses | Exatamente seis objetos em ordem cronológica, mesmo em histórico vazio. |
| indicadores | ultimoMes, periodo, menorPreco, diferencaMedia. |

Cada objeto de `meses` contém:

```json
{"mes":"2026-11","parcial":true,"preco":14.00,"media":15.50,"quantidadeFarmacias":3,"diferencaMonetaria":-1.50,"diferencaPercentual":-9.68,"classificacao":"abaixo"}
```

Exemplo artificial: em 15/11/2026, a resposta inclui junho–novembro e novembro é parcial. `parcial=false` no último dia. `preco` é o último preço válido da farmácia naquele mês. `media` considera o último preço válido de cada farmácia do **mesmo ID**, com pesos iguais e sem filtro pela disponibilidade atual (não existe disponibilidade histórica no modelo). `quantidadeFarmacias` pode ser 1; a UI identifica amostra única. Mês sem observações individuais usa preco/diferenças null e classificacao indisponivel; mês sem amostra usa media null, quantidadeFarmacias 0. Não há carregamento de valores do mês anterior ou do preço atual.

`classificacao`: abaixo, acima, igual ou indisponivel. Média, diferenças e percentuais usam BigDecimal, HALF_UP a duas casas; percentual e diferença calculados com soma/n exata, evitando arredondar previamente a média. Pode haver diferenças pequenas ao tentar recalcular o percentual a partir da média já arredondada do JSON.

`indicadores.ultimoMes` e `indicadores.periodo` são null quando não calculáveis. Quando disponíveis:

```json
{"mesInicial":"2026-10","mesFinal":"2026-11","precoInicial":15.00,"precoFinal":14.00,"diferencaMonetaria":-1.00,"diferencaPercentual":-6.67,"classificacao":"queda"}
```

- ultimoMes exige atual e imediatamente anterior; nunca atravessa lacunas.
- periodo compara primeiro/último **mês** válido, exigindo dois meses distintos.
- diferença = final − inicial; percentual = diferença / inicial × 100. Classificação: queda, alta, igual.
- menorPreco = `{"preco":13.00,"data":"2026-09-01"}` ou null. Considera todos os registros da farmácia no intervalo, inclusive intramensais; empate usa a primeira data.
- diferencaMedia repete o objeto mensal do mês atual; diferenças null quando não calculáveis. Fórmula percentual = (preço − média) / média × 100. O sinal negativo indica abaixo.

Histórico vazio responde 200, seis meses e métricas individuais null. A média pode existir porque outras farmácias têm registros; isso não cria observações da farmácia selecionada.

### Erros

400 PARAMETRO_INVALIDO para IDs ausentes/inválidos; 404 MEDICAMENTO_NAO_ENCONTRADO, FARMACIA_NAO_ENCONTRADA ou OFERTA_NAO_ENCONTRADA conforme o vínculo ausente; 503 DADOS_INDISPONIVEIS para conexão indisponível; 500 ERRO_INTERNO para falhas inesperadas. Não expõe SQL, credenciais ou stack trace.

### Imagens locais e persistência

`MEDICAMENTO.IMAGEM_URL VARCHAR(255) NULL` é lida pelo JDBC. O DTO só aceita `assets/medicamentos/[a-z0-9-]+.(svg|webp|png)` e retorna null para protocolos/caminhos inseguros. O frontend aplica a mesma restrição defensiva e usa medicamento-placeholder.svg para null/arquivo ausente. Os arquivos são servidos pelo servidor estático existente. Não há endpoint de arquivos arbitrários ou upload.

O histórico mantém um ponto positivo por oferta/dia DATE. Não há API administrativa: `database/Registrar-Preco.sql` demonstra atualização transacional e consolidação diária, sem alterar os GET/POST de leitura. Procedimentos e dados em [U09-HISTORICO-PRECOS.md](U09-HISTORICO-PRECOS.md).
