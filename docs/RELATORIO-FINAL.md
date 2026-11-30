# PharmaFind — Relatório Final de Desenvolvimento, Resultados e Contribuições

> **O melhor preço, de um jeito mais simples.**
> Projeto acadêmico de pesquisa de medicamentos e comparação de ofertas demonstrativas.

| Identificação acadêmica | Informação |
|---|---|
| Instituição | Centro Universitário do Planalto Central Aparecido dos Santos — UNICEPLAC |
| Curso | Análise e Desenvolvimento de Sistemas |
| Disciplina | Programação Web |
| Professor | Romes Heriberto Araújo |
| Turma | ANAD4N1 |
| Ano e data de entrega prevista | 2026 — 30/11/2026 |
| Unidade de encerramento | U11 — [Issue #47](https://github.com/PharmaFind/PharmaFind/issues/47) |

**Equipe e autoria coletiva**

| Integrante | GitHub | Função |
|---|---|---|
| Everton Gabriel Cunha de Oliveira | [@MrEve3](https://github.com/MrEve3) | Desenvolvedor Full Stack |
| Lucas dos Santos Bezerra | [@Lucasdsantosb](https://github.com/Lucasdsantosb) | Desenvolvedor Full Stack |
| Lucas Marques Almeida | [@lucasmarques07](https://github.com/lucasmarques07) | Scrum Master |
| Roberto Carlos Martins | [@Roberto-Goy](https://github.com/Roberto-Goy) | Product Owner |
| Taina Amaral Melo | [@tainayyxy](https://github.com/tainayyxy) | Desenvolvedora Full Stack |
| Júlia Gabrielle da Silva Lima | [@juhgsl](https://github.com/juhgsl) | Analista de requisitos |

A U11 representa a consolidação coletiva dos seis integrantes. A publicação dos arquivos por uma conta não representa autoria individual exclusiva. Os nomes e as contribuições presenciais adotados neste relatório foram fornecidos pela coordenação; pequenas diferenças de grafia nos documentos históricos foram preservadas naqueles documentos. A conferência definitiva da equipe ocorrerá na revisão humana do PR.

**Resumo**

O PharmaFind surgiu da experiência profissional de Roberto Carlos Martins com distribuição de medicamentos e sistemas de cotação. A equipe desenvolveu essa ideia como uma aplicação web que pesquisa apresentações específicas, consulta ofertas persistidas em MySQL e processa preços, distâncias opcionais e séries históricas. A entrega reúne frontend HTML/CSS/JavaScript, API Java com Spring Boot e Spring JDBC, banco relacional e gráficos em Chart.js. A demonstração contém seis medicamentos, quatro farmácias, treze ofertas e noventa e um registros históricos fictícios. Este relatório relaciona as expectativas dos Documentos de Visão às decisões e aos resultados comprovados, apresenta as contribuições dos integrantes e explicita os limites do MVP acadêmico.

**Referência da entrega:** código integrado à `develop` no commit [`d100c13`](https://github.com/PharmaFind/PharmaFind/commit/d100c1314f4a4ed0b4b46cba006d3c282c265186), consultado em 30/11/2026. A U09 foi aprovada por outro integrante no [PR #48](https://github.com/PharmaFind/PharmaFind/pull/48#pullrequestreview-6115788231) e integrada antes da U11. Publicação deste relatório, revisão humana, integração em `develop`, promoção para `main` e envio acadêmico são etapas distintas; este documento não certifica as etapas ainda pendentes.

## Sumário

- [Parte I — Planejamento e expectativas](#parte-i)
  - [1. Origem, problema e proposta de valor](#origem)
  - [2. Expectativas dos Documentos de Visão](#expectativas)
  - [3. Formação da equipe e responsabilidades iniciais](#equipe-inicial)
- [Parte II — Processo de desenvolvimento](#parte-ii)
  - [4. Evolução cronológica](#cronologia)
  - [5. Gestão e colaboração](#gestao)
  - [6. Desenvolvimento orientado por especificações](#sdd)
  - [7. Utilização de inteligência artificial](#ia)
  - [8. Dilemas técnicos e decisões](#decisoes)
  - [9. Feedback acadêmico e evolução da interface](#interface)
  - [10. Contribuições individuais e coletivas](#contribuicoes)
- [Parte III — Resultados e encerramento](#parte-iii)
  - [11. Arquitetura efetivamente entregue](#arquitetura)
  - [12. Modelo de dados e massa demonstrativa](#banco)
  - [13. Processamento econômico, geográfico e temporal](#processamento)
  - [14. Expectativas e resultados: rastreabilidade](#rastreabilidade)
  - [15. Testes, homologação e qualidade](#qualidade)
  - [16. Jornada visual do produto final](#jornada)
  - [17. Limitações e possibilidades futuras](#limites)
  - [18. Aprendizados da equipe](#aprendizados)
  - [19. Conclusão](#conclusao)
  - [20. Fontes, evidências e critérios de leitura](#fontes)

<a id="parte-i"></a>
## Parte I — Planejamento e expectativas

<a id="origem"></a>
### 1. Origem, problema e proposta de valor

A origem do PharmaFind está relacionada à atividade profissional de Roberto Carlos Martins no setor de distribuição de medicamentos. Nesse contexto, ele mantém contato com fabricantes e fornecedores e utiliza sistemas de cotação para comparar condições comerciais. A experiência permitiu identificar uma oportunidade: aproximar essa lógica de comparação do consumidor final, que frequentemente precisa consultar diferentes farmácias, inclusive presencialmente, para encontrar preços acessíveis.

Roberto apresentou a ideia original, posteriormente amadurecida pelos demais integrantes mediante discussões sobre funcionalidades, experiência de uso e possibilidades técnicas. Seu conhecimento do mercado ajudou a compreender as necessidades do público e a orientar o produto. Esse relato foi fornecido pela equipe; não decorre de uma pesquisa de mercado formal, e não são atribuídos ao projeto entrevistas, parcerias ou dados comerciais inexistentes.

O problema definido nos Documentos de Visão é a dispersão das informações: preço, disponibilidade e localização precisam ser consultados separadamente. A proposta de valor consiste em reunir essas informações em uma jornada de pesquisa e comparação de uma apresentação específica de medicamento. A escolha permanece com o visitante, e a eventual compra ocorre fora da aplicação.

O alinhamento com o **ODS 03 — Saúde e Bem-Estar**, conforme a [visão v1.0](visao/DOCUMENTO-DE-VISAO-v1.0.md) e a [visão v2.0](visao/DOCUMENTO-DE-VISAO-v2.0.md), refere-se à organização e à acessibilidade da informação para um medicamento já procurado pelo usuário. A aplicação não recomenda tratamentos ou medicamentos. Na entrega acadêmica, demonstra essa proposta com dados fictícios; não mede impacto efetivo sobre acesso à saúde ou economia de consumidores reais.

<a id="expectativas"></a>
### 2. Expectativas dos Documentos de Visão

As versões de setembro e outubro de 2026 mantiveram o objetivo geral: permitir pesquisar medicamentos e comparar ofertas de farmácias por preço e proximidade. Os objetivos específicos abrangiam pesquisa por nome, exibição dos preços, localização por CEP ou GPS autorizado, ordenação e informações básicas dos estabelecimentos. O público previsto era composto por consumidores adultos e responsáveis por compras de medicamentos no Gama e região, com acesso por computador, tablet ou celular.

Esperava-se reduzir a dispersão das consultas e facilitar a análise das alternativas. No plano acadêmico, isso exigia uma aplicação integrada: armazenar entidades e relacionamentos, recuperar dados, processar regras e apresentar resultados compreensíveis. As páginas eram a interface desse processamento; a entrega dependia também da persistência, da API e da correção dos cálculos.

As sete funcionalidades originalmente previstas para o MVP foram:

| Funcionalidade original | Expectativa |
|---|---|
| Pesquisa de medicamentos | Localizar medicamentos pelo nome. |
| Consulta de ofertas | Listar farmácias com oferta cadastrada. |
| Comparação de preços | Exibir e ordenar valores, destacando o menor preço. |
| Localização por CEP | Definir uma referência de localização informada pelo visitante. |
| Geolocalização | Utilizar a posição do navegador mediante autorização. |
| Comparação por distância | Mostrar proximidade e permitir ordenar as farmácias. |
| Informações das farmácias | Apresentar nome, endereço e horário quando disponíveis. |

A segunda versão acrescentou **ideias complementares de baixa prioridade, fora do MVP**: login simulado, alertas por e-mail, histórico de buscas, favoritos, comparador de múltiplos medicamentos, modo escuro e avaliações simuladas de farmácias. Histórico de buscas e histórico de preços são recursos diferentes. O segundo já aparecia como possibilidade complementar no planejamento por sprints e foi incorporado posteriormente à entrega pela U09.

Os documentos históricos também registram a remoção futura das telas de autenticação e mantêm seções de acesso sem login. Portanto, a existência de um protótipo de login não deve ser interpretada como compromisso de autenticação na versão final. A revisão de escopo procurou preservar o objetivo central; retirar uma funcionalidade dispensável por decisão fundamentada não representa, por si só, falha de entrega.

A [comparação documental das versões](visao/README.md) preserva mudanças de prioridade, protótipos e divergências sem reescrever os objetivos originais. A criação dos PDFs e seu versionamento posterior são eventos distintos.

<a id="equipe-inicial"></a>
### 3. Formação da equipe e responsabilidades iniciais

Os Documentos de Visão definiram papéis complementares. Roberto, como **Product Owner**, deveria esclarecer o problema, orientar prioridades e discutir o valor das funcionalidades. Lucas Marques, como **Scrum Master**, deveria organizar o acompanhamento das atividades, facilitar a comunicação e ajudar na resolução de impedimentos. Júlia, como **analista de requisitos**, deveria levantar, revisar e manter a documentação e os requisitos.

Taina, Lucas Bezerra e Everton assumiram funções de **desenvolvimento Full Stack**, envolvendo interface, backend e integração conforme a divisão de trabalho. Lucas Marques também assumiu responsabilidades técnicas de banco de dados. Essa distribuição orientou o início do projeto; as contribuições efetivamente realizadas estão apresentadas na seção 10, considerando também atividades presenciais não registradas integralmente no GitHub.

<a id="parte-ii"></a>
## Parte II — Processo de desenvolvimento

<a id="cronologia"></a>
### 4. Evolução cronológica

A trajetória começou pela definição do problema e pela concepção da experiência de busca. A prototipação construiu uma identidade visual e páginas que permitiram discutir navegação, apresentação de resultados e acesso. Os Documentos de Visão organizaram esses objetivos antes da consolidação técnica do repositório.

Em novembro, o trabalho passou a ser decomposto em unidades verificáveis. SPEC, contratos e ADRs deram mais precisão às decisões, enquanto a avaliação acadêmica orientou a concentração de esforços na integração. A manutenção do frontend existente tornou possível avançar para banco, API e regras de negócio, seguida das homologações e da análise temporal.

| Marco verificável | Evolução e evidência |
|---|---|
| Setembro de 2026 | Primeira visão; PDF criado em 15/09, conforme [registro documental](visao/README.md). A data do arquivo não é tratada como data de aprovação de todas as atividades. |
| Outubro de 2026 | Segunda visão; PDF criado em 01/10. Mantém o núcleo do MVP, amplia as ideias complementares e apresenta protótipos. |
| 12/11 | Consolidação de contexto, SPEC, API e governança na `develop`, pelos PRs #1 e #5–#8; etapa documental intermediária. |
| 16/11 | Refinamento da SPEC, proposta React/Vite e criação das unidades U09/U10; [ADR 006](ADR/006-frontend-react.md). O feedback geral sobre objetividade foi registrado na [Issue #20](https://github.com/PharmaFind/PharmaFind/issues/20). |
| 23/11 | Reavaliação após esclarecimentos do professor: preservar HTML/CSS/JavaScript e consolidar Java/Spring Boot/JDBC; [Issue #30](https://github.com/PharmaFind/PharmaFind/issues/30) e PR #32. |
| 26–28/11 | Integrações de persistência, visão histórica, frontend e busca/comparação; PRs #34–#41. As versões em Markdown da visão foram integradas pelo [PR #38](https://github.com/PharmaFind/PharmaFind/pull/38). |
| 29/11 | Integração da interface com API/MySQL, automação local e localização opcional; PRs [#43](https://github.com/PharmaFind/PharmaFind/pull/43), [#46](https://github.com/PharmaFind/PharmaFind/pull/46) e [#45](https://github.com/PharmaFind/PharmaFind/pull/45). |
| 30/11 | Histórico, indicadores, imagens e refinamento visual U09 integrados pelo [PR #48](https://github.com/PharmaFind/PharmaFind/pull/48), no commit `d100c13`. Consolidação documental U11 e preparação da entrega acadêmica. |

As datas das integrações decorrem do histórico Git e dos PRs; não se inferem delas datas de reuniões ou o início de cada atividade presencial. A entrega final prevista é **30/11/2026**, e o marco documental de 12/11 permanece como etapa histórica.

<a id="gestao"></a>
### 5. Gestão e colaboração

A equipe utilizou práticas inspiradas no Scrum e no gerenciamento visual. Inicialmente considerou e tentou utilizar o Trello, mas identificou no GitHub Projects recursos suficientes para acompanhar as atividades junto ao código. Por isso, centralizou o gerenciamento no GitHub, articulando Product Backlog, Issues e Kanban.

As Issues transformaram necessidades em unidades com escopo, dependências e critérios de aceite. As branches isolaram o trabalho; os commits registraram alterações; os Pull Requests organizaram a proposta de integração e a revisão por outro integrante. O fluxo adotado é documentado em [CONTRIBUTING](../CONTRIBUTING.md) e no [ADR 002](ADR/002-governanca-git.md):

```mermaid
flowchart LR
    I[Issue] --> B[Branch de trabalho]
    B --> C[Implementação]
    C --> P[Pull Request]
    P --> R[Revisão humana]
    R --> D[Develop]
    D --> M[Main]
```

O diagrama resume o fluxo esperado; a promoção de `develop` para `main` também exige PR e revisão. A governança amadureceu durante o projeto. O histórico anterior às convenções não foi apagado, e a existência de um PR ou checklist não foi considerada prova automática de teste ou aprovação.

A colaboração incluiu discussões presenciais, implementação conjunta e resolução compartilhada de dificuldades. Segundo o relato da coordenação, Roberto acompanhava o andamento, solicitava atualizações e incentivava reuniões pelo Microsoft Teams quando não havia encontros presenciais. Não se atribui uma frequência fixa a essas atividades nem se afirma execução regular de todas as cerimônias formais do Scrum. O uso do Project está documentado pela equipe; este relatório não apresenta uma auditoria de todas as movimentações do quadro.

<a id="sdd"></a>
### 6. Desenvolvimento orientado por especificações

A adoção de **Specification-Driven Development (SDD)** contribuiu para tornar o trabalho mais verificável. Expressões amplas, como “comparar preços”, passaram a especificar quais ofertas são elegíveis, como a média é calculada e o que deve ocorrer quando nenhum valor é calculável. A seleção por ID exato, por exemplo, protegeu a identidade de dosagens e apresentações ao longo das camadas.

| Artefato | Papel no desenvolvimento |
|---|---|
| [Documentos de Visão](visao/README.md) | Registrar problema, objetivos, público e expectativas do produto. |
| [CONTEXTO.md](../CONTEXTO.md) | Consolidar decisões e informações relevantes da equipe. |
| [SPEC.md](SPEC.md) | Especificar requisitos, regras e critérios verificáveis, com RF, RNF, RN e CT. |
| [API.md](API.md) | Definir rotas, campos JSON, validações e erros compartilhados pelas camadas. |
| [ADRs](ADR/) | Registrar contexto, alternativas e consequências das escolhas arquiteturais. |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | Orientar branches, commits, PRs e revisão humana. |
| [AGENTS.md](../AGENTS.md) | Orientar agentes de assistência dentro do escopo autorizado. |
| Issues | Decompor necessidades em unidades de trabalho e critérios de aceite. |
| Relatórios de homologação | Registrar ambiente, execução, resultados, falhas e limites. |

Esses artefatos reduziram ambiguidades e favoreceram a coordenação entre banco, API e interface. Isso não significa ausência de divergências: alguns textos gerais ainda conservam estados antigos, como “histórico pendente”. A U11 não os reescreve retroativamente. O resultado final apresentado aqui foi confrontado com os fontes, as seções finais dos relatórios e as integrações efetivas.

<a id="ia"></a>
### 7. Utilização de inteligência artificial

O projeto utilizou IA generativa, incluindo ChatGPT e Codex, como apoio à engenharia de software. Sua participação abrangeu estruturação de especificações e documentação, implementação e revisão de código, identificação de inconsistências, criação e execução assistida de testes, resolução de problemas e automatização do ambiente.

Os agentes foram orientados pelos requisitos, critérios de aceite, contratos, ADRs e instruções do repositório. A necessidade de comparar documentos com código e executar verificações reais foi mantida: um texto gerado não comprova uma funcionalidade, e um teste sugerido não equivale a um teste executado. As decisões de produto, a distribuição das atividades, a compreensão das entregas, a revisão e a aceitação permaneceram sob responsabilidade dos integrantes. A IA foi um recurso de apoio, sem ocupar um papel na composição da equipe.

<a id="decisoes"></a>
### 8. Dilemas técnicos e decisões

#### 8.1. JSP/Servlets ou Spring Boot

Os Documentos de Visão já indicavam Spring Boot, mas havia dúvidas sobre as exigências acadêmicas e a possibilidade de utilizar JSP e Servlets. Após o esclarecimento do professor de que essas tecnologias não eram obrigatórias, consolidou-se **Java 21, Spring Boot, Spring Web, Spring JDBC e Maven**.

Servlets/JSP seriam uma alternativa válida, com maior configuração manual para a solução REST adotada. Spring Boot facilitou a publicação de endpoints, a configuração e os testes; Spring Web e DTOs organizaram a comunicação JSON. A consequência foi uma API separada da apresentação estática, com responsabilidades explícitas por camada. [ADRs 001](ADR/001-arquitetura.md) e [004](ADR/004-backend-java.md).

#### 8.2. React/Vite ou HTML, CSS e JavaScript

A proposta de 16/11 considerou React e Vite para reutilizar componentes e organizar estados. Essas vantagens precisavam ser confrontadas com o frontend já disponível, o trabalho de migração e o prazo. Após a avaliação de 23/11, optou-se por preservar **HTML/CSS/JavaScript**, concentrando esforços na integração e nos fluxos principais.

React não chegou a ser implementado. A escolha reduziu retrabalho e dispensou um build JavaScript para executar a interface. Em contrapartida, o gerenciamento dos estados e o compartilhamento de funções permaneceram sob responsabilidade dos scripts existentes. A decisão mostra que adequação aos requisitos, recursos e prazo é mais relevante que popularidade de uma ferramenta. [ADR 006](ADR/006-frontend-react.md).

#### 8.3. Spring JDBC ou JPA/Hibernate

O esquema relacional e as consultas de leitura favoreceram Spring JDBC com SQL explícito e parametrizado. A alternativa JPA/Hibernate permitiria abstrair parte do mapeamento, mas acrescentaria conceitos e configuração desnecessários ao escopo. A escolha manteve controle sobre junções, filtros e consultas do histórico, exigindo escrever e manter os repositórios SQL. [ADR 004](ADR/004-backend-java.md).

#### 8.4. Login e cadastro

Lucas Bezerra desenvolveu a página inicial de login, e Everton desenvolveu a página de cadastro. Esses protótipos contribuíram para explorar a interface, embora a autenticação tenha sido posteriormente retirada do MVP. A pesquisa e a comparação não dependiam de uma conta; manter esse requisito acrescentaria coleta de dados e etapas sem necessidade no fluxo central.

A decisão simplificou o acesso e foi refletida no banco novo, que possui quatro tabelas e **não inclui USUARIO**. A remoção em bases antigas é um procedimento separado, com inspeção, backup e autorização do alvo; as fixtures históricas com usuários servem a testes de migração. A retirada do fluxo não apaga o valor do trabalho realizado na prototipação. [SPEC](SPEC.md), [persistência](../database/README.md) e [ADR 003](ADR/003-persistencia-demonstrativa.md).

#### 8.5. Localização e serviços externos

A visão previa CEP, ViaCEP e geolocalização. Como ViaCEP não fornece coordenadas para calcular distância, a solução adotou três **CEPs demonstrativos previamente mapeados**, coordenadas das farmácias e GPS autorizado pelo navegador. Geocodificação abrangente e rotas seriam alternativas com dependências e escopo maiores.

Essa adaptação reduziu a dependência de serviços externos para a localização. O preço pode ser consultado sem posição; CEP não mapeado, GPS negado e coordenadas ausentes não impedem a comparação econômica. A distância calculada é aproximada e em linha reta. A lista limitada de CEPs é uma restrição explícita da demonstração. [ADR 005](ADR/005-localizacao.md).

#### 8.6. Dados reais ou demonstrativos

Uma integração comercial exigiria fontes autorizadas, atualização confiável e acordos com estabelecimentos. Para o contexto acadêmico, adotou-se uma massa fictícia e controlada representando o Gama e região. Isso permitiu reproduzir preços, disponibilidade, empates e séries temporais sem apresentar informação comercial sem origem.

Os **dados são demonstrativos; a persistência, as consultas SQL, a API, as regras e os algoritmos são implementações reais**. A limitação está na representatividade e atualização da informação, não na existência do processamento. Integrações com farmácias parceiras permanecem possibilidades futuras, sem parcerias existentes alegadas. [ADR 003](ADR/003-persistencia-demonstrativa.md).

#### 8.7. Evolução do histórico de preços

O histórico passou de possibilidade complementar a unidade incorporada ao MVP. A ampliação aprovada na [Issue #19](https://github.com/PharmaFind/PharmaFind/issues/19) incluiu seis meses, média mensal das farmácias, quatro indicadores e imagens associadas pelo banco. A alternativa inicial de apenas uma série seria mais simples, mas não ofereceria a mesma referência comparativa.

A versão final utiliza duas séries, expansão por oferta e carregamento sob demanda. Isso acrescentou processamento temporal e complexidade de estados, lacunas e precisão monetária, tratados no backend e nas homologações. A massa passou das doze ofertas anteriores para treze com a oferta adicional de Ibuprofeno autorizada na U09, preservando as anteriores. [Resultado e limites da U09](U09-HISTORICO-PRECOS.md).

<a id="interface"></a>
### 9. Feedback acadêmico e evolução da interface

O feedback geral relatado na [Issue #20](https://github.com/PharmaFind/PharmaFind/issues/20) indicou que o site precisava ser mais objetivo e sugeriu plataformas como a Decolar como referência de experiência orientada à pesquisa. Esse relato não especificava elementos ou erros de tela. A equipe o interpretou como necessidade de dar maior destaque à busca e tornar a sequência pesquisa → seleção → comparação mais direta. A referência foi conceitual, preservando a identidade do PharmaFind.

O registro complementar da avaliação de 23/11 também reconhece a qualidade visual e relaciona limitações técnicas do frontend estático. As correções concretas de contraste, semântica, foco, menus e estados devem ser lidas junto à auditoria e às homologações; não são todas atribuídas à crítica geral inicial.

![Página inicial anterior à U10, com banner amplo e acessos de autenticação](evidencias/relatorio-final/home-antes.png)

*Figura 1 — Interface anterior à U10, recuperada do commit `23c01ff` e executada em navegador real. Resolução: 1280 × 900. O banner ocupa a maior parte da primeira tela e a navegação ainda apresenta login/cadastro.*

![Página inicial final com pesquisa destacada antes do banner complementar](evidencias/relatorio-final/home-depois.png)

*Figura 2 — Versão final `d100c13`, também em 1280 × 900. O campo de pesquisa assume a primeira posição; o banner passa a apoiar a navegação. O CEP visível é o teste `72444-240`, aplicado durante a jornada de captura.*

As imagens foram capturadas em 30/11/2026; a primeira representa a execução atual de fontes históricos, e não uma captura feita naquela data de desenvolvimento. O comparativo abrange a evolução acumulada de U10, U06 e U05 até a versão final. A auditoria U10 está vinculada ao [PR #35](https://github.com/PharmaFind/PharmaFind/pull/35).

Além da hierarquia da home, houve organização de cards e indicadores, separação de ofertas indisponíveis, melhora de contraste e legibilidade, adaptação das larguras e controles de teclado/foco. Na U09, o histórico ganhou painel próprio, legenda, tabela e cores acompanhadas de textos e sinais. As [evidências U10](evidencias/u10/homologacao/correcoes/RELATORIO.md) e o [comparativo U09](evidencias/u09/refinamento/README.md) delimitam o que foi verificado, sem afirmar conformidade integral de acessibilidade.

<a id="contribuicoes"></a>
### 10. Contribuições individuais e coletivas

As atribuições a seguir têm como fonte a coordenação da equipe, incluindo trabalho presencial. Issues, PRs e arquivos fornecem rastreabilidade técnica complementar; seus autores de publicação não determinam sozinhos a autoria de todo o trabalho. Não se utiliza quantidade de commits como indicador de produtividade ou participação.

#### 10.1. Roberto Carlos Martins — Product Owner

Roberto apresentou a ideia original e contribuiu com o conhecimento do setor de distribuição de medicamentos e de sistemas de cotação. Essa experiência ajudou a definir o problema, discutir funcionalidades e orientar a proposta para as necessidades dos consumidores. Acompanhou as entregas, solicitou atualizações e incentivou encontros de alinhamento pelo Microsoft Teams quando não havia reuniões presenciais. Sua contribuição de produto é parte central da origem e da continuidade do projeto, embora não se manifeste principalmente em código. O papel está registrado nas seções de responsabilidades dos [Documentos de Visão](visao/README.md); a origem profissional e o acompanhamento foram relatados pela coordenação para a U11.

#### 10.2. Taina Amaral Melo — Desenvolvedora Full Stack

Taina definiu a direção visual utilizada como referência pelas interfaces e participou das páginas principais, da padronização e do desenvolvimento frontend e backend. Atuou na pesquisa e seleção de medicamentos, **U03/#12**, e nas ofertas e no motor de comparação, **U04/#13**. Também compartilhou com Lucas Bezerra a revisão do frontend, **U10/#20**. Sua atuação combina identidade visual e funcionalidades centrais de busca e processamento de preços. Referências: [#12](https://github.com/PharmaFind/PharmaFind/issues/12), [#13](https://github.com/PharmaFind/PharmaFind/issues/13), [#20](https://github.com/PharmaFind/PharmaFind/issues/20), PRs [#39](https://github.com/PharmaFind/PharmaFind/pull/39), [#40](https://github.com/PharmaFind/PharmaFind/pull/40) e [#35](https://github.com/PharmaFind/PharmaFind/pull/35).

#### 10.3. Lucas dos Santos Bezerra — Desenvolvedor Full Stack

Lucas Bezerra participou de frontend e backend e foi responsável pela página inicial de login, posteriormente retirada do MVP. Atuou na **U05/#14**, com localização e distância opcionais, na **U06/#15**, adaptando a interface ao fluxo integrado, e na revisão compartilhada da **U10/#20**. Sua contribuição apoiou a passagem das páginas demonstrativas para a experiência de busca, seleção e comparação com API, além do uso opcional de CEP/GPS. Referências: [#14](https://github.com/PharmaFind/PharmaFind/issues/14), [#15](https://github.com/PharmaFind/PharmaFind/issues/15), [#20](https://github.com/PharmaFind/PharmaFind/issues/20), PRs [#45](https://github.com/PharmaFind/PharmaFind/pull/45), [#43](https://github.com/PharmaFind/PharmaFind/pull/43) e [#35](https://github.com/PharmaFind/PharmaFind/pull/35).

#### 10.4. Everton Gabriel Cunha de Oliveira — Desenvolvedor Full Stack

Everton participou de frontend e backend e implementou inicialmente a página de cadastro, também retirada do fluxo após o refinamento de escopo. Sua principal unidade foi a **U02/#11**, de inicialização do backend Java e persistência. A estrutura da aplicação, a comunicação com o MySQL e os repositórios JDBC estabeleceram a base técnica para busca, comparação e histórico. Referências: [#11](https://github.com/PharmaFind/PharmaFind/issues/11), [PR #36](https://github.com/PharmaFind/PharmaFind/pull/36) e [evidências do backend](../backend/tests/RESULTADOS.md).

#### 10.5. Júlia Gabrielle da Silva Lima — Analista de requisitos

Júlia elaborou e manteve a documentação original, especialmente os Documentos de Visão. Participou do levantamento, da organização e do acompanhamento dos requisitos, trazendo questionamentos e contribuindo para o alinhamento entre planejamento e produto. As atividades se relacionam à [Issue #2](https://github.com/PharmaFind/PharmaFind/issues/2) e ao versionamento histórico na [Issue #37](https://github.com/PharmaFind/PharmaFind/issues/37). A coordenação realizou a consolidação, a conversão editorial para Markdown com apoio de IA e a publicação técnica pelo [PR #38](https://github.com/PharmaFind/PharmaFind/pull/38). Essa conversão não transfere a autoria dos documentos originais para quem os publicou.

#### 10.6. Lucas Marques Almeida — Scrum Master

Lucas Marques coordenou o acompanhamento das atividades, a organização do GitHub e a integração entre as frentes. Também modelou e manteve o banco de dados e participou de documentação técnica, preparação do ambiente, revisões, testes e homologações. Suas atividades incluem **U01/#10**, integridade complementar **#33**, **U08/#17**, automação **#44** e **U09/#19**, além da organização de SPEC, contratos, ADRs e governança. A revisão das diferentes unidades apoiou a consistência da entrega e a qualidade das integrações, sem substituir a aprovação de outro integrante. Referências: [#10](https://github.com/PharmaFind/PharmaFind/issues/10), [#33](https://github.com/PharmaFind/PharmaFind/issues/33), [#17](https://github.com/PharmaFind/PharmaFind/issues/17), [#44](https://github.com/PharmaFind/PharmaFind/issues/44), [#19](https://github.com/PharmaFind/PharmaFind/issues/19) e PRs #34, #46 e #48.

#### 10.7. Matriz resumida e contribuição coletiva

A matriz registra os principais vínculos informados, sem porcentagens ou hierarquia de valor. “Discussões coletivas” indica participação nas definições, e não atribuição de implementação específica.

| Área | Principais contribuições relatadas |
|---|---|
| Produto | Roberto: origem, conhecimento do mercado e direcionamento; equipe: discussão de escopo e avaliação das funcionalidades. |
| Gestão | Lucas Marques: organização e acompanhamento; Roberto e equipe: alinhamento das prioridades e entregas. |
| Requisitos e documentação | Júlia: visão e requisitos originais; Lucas Marques: consolidação técnica; seis integrantes: U11. |
| Frontend | Taina: direção visual e páginas; Lucas Bezerra: login, integração e revisão; Everton: cadastro e desenvolvimento conforme necessidades. |
| Backend | Everton: fundação e persistência; Taina: busca e motor de preços; Lucas Bezerra: integração/localização; Lucas Marques: histórico e revisão técnica. |
| Banco de dados | Lucas Marques: modelagem, massa, integridade e histórico; desenvolvedores: integração das consultas com a aplicação. |
| Revisão e testes | Lucas Marques: homologações e revisão técnica; desenvolvedores: verificações das funcionalidades e revisões cruzadas registradas nos PRs. |

Os desenvolvedores participaram tanto de frontend quanto de backend conforme as necessidades, e os seis integrantes contribuíram nas discussões e decisões compartilhadas. As atividades presenciais e a implementação conjunta não estão integralmente refletidas no GitHub. A U11 consolida essas contribuições como trabalho coletivo; a revisão humana deve conferir a narrativa e as atribuições antes da integração.

<a id="parte-iii"></a>
## Parte III — Resultados e encerramento

<a id="arquitetura"></a>
### 11. Arquitetura efetivamente entregue

```mermaid
flowchart LR
    U[Usuário] --> F[Frontend HTML/CSS/JavaScript]
    F --> A[API REST / JSON]
    A --> C[Controller e DTO]
    C --> S[Service]
    S --> R[Repository / Spring JDBC]
    R --> DB[(MySQL)]
    F --> G[Chart.js local]
```

O frontend apresenta a jornada, controla seleção, estados e consentimento de localização e consome a API por `fetch`. Controllers recebem as requisições, enquanto DTOs definem os dados de saída. Services aplicam regras de disponibilidade, preço, distância e histórico. Repositories executam consultas parametrizadas no MySQL. Os valores monetários são processados no backend com `BigDecimal`; Chart.js apresenta os dados recebidos, sem recalcular os indicadores de negócio.

| Componente | Versão ou característica conferida |
|---|---|
| Interface | HTML, CSS e JavaScript, sem React/Vite e sem build npm obrigatório. |
| Java | Alvo 21 no `pom.xml`; homologações registram Temurin 21.0.13. |
| Spring Boot | 3.5.16 no `pom.xml` e no JAR inspecionado. |
| Spring Web / Spring JDBC | 6.2.19, conferidos nas bibliotecas do JAR. |
| MySQL Connector/J | 9.7.0, conferido no JAR. |
| Maven | Homologações registram 3.10.2; guia exige 3.9 ou superior. |
| MySQL Server | 8.0.45 observado na coleta U11; esquema exige 8.0.16 ou superior. |
| Chart.js | 4.4.8, distribuído localmente com licença. |
| Execução local | PowerShell U08 inicia o JAR e o servidor estático Python em loopback. |

Fontes: [pom.xml](../backend/pom.xml), [backend](../backend/README.md), [vendor Chart.js](../frontend/vendor/chart-4.4.8.umd.js) e [automação U08](U08-AUTOMACAO-LOCAL.md). A home ainda utiliza recursos externos de apresentação; ter o gráfico local não torna toda a interface independente da rede.

Os endpoints entregues são busca por termo, detalhe por ID, comparação por `POST` e histórico por medicamento/farmácia, descritos na [API](API.md). O `POST` de comparação é uma consulta sem alteração de dados e transporta a localização no corpo, evitando coordenadas na URL. Não há endpoint administrativo, autenticação ou processamento de venda.

<a id="banco"></a>
### 12. Modelo de dados e massa demonstrativa

O [DDL vigente](../database/PharmaFindDB.sql) define quatro tabelas InnoDB sob `utf8mb4_unicode_ci`. O diagrama representa os atributos e vínculos do esquema final; o `UK` composto é detalhado após o desenho.

```mermaid
erDiagram
    MEDICAMENTO ||--o{ MEDICAMENTO_FARMACIA : possui
    FARMACIA ||--o{ MEDICAMENTO_FARMACIA : oferece
    MEDICAMENTO_FARMACIA ||--o{ HISTORICO_PRECO : registra
    MEDICAMENTO {
        int ID_MEDICAMENTO PK
        varchar NOME
        varchar PRINCIPIO_ATIVO
        varchar CATEGORIA
        varchar DOSAGEM
        varchar APRESENTACAO
        varchar DESCRICAO
        varchar IMAGEM_URL
    }
    FARMACIA {
        int ID_FARMACIA PK
        varchar NOME
        varchar ENDERECO
        varchar CEP
        decimal LATITUDE
        decimal LONGITUDE
        time HORARIO_ABERTURA
        time HORARIO_FECHAMENTO
        boolean DELIVERY
    }
    MEDICAMENTO_FARMACIA {
        int ID_MEDICAMENTO_FARMACIA PK
        int ID_MEDICAMENTO FK
        int ID_FARMACIA FK
        decimal PRECO
        boolean DISPONIVEL
        timestamp DATA_ATUALIZACAO
    }
    HISTORICO_PRECO {
        int ID_HISTORICO_PRECO PK
        int ID_MEDICAMENTO_FARMACIA FK
        decimal PRECO
        date DATA_REGISTRO
    }
```

O medicamento tem identidade única por **nome, dosagem e apresentação**. Dipirona 500 mg/20 comprimidos e Dipirona 1 g/10 comprimidos mantêm IDs distintos. `APRESENTACAO` é obrigatória e não vazia; a imagem é uma referência opcional, não um binário armazenado no banco.

`MEDICAMENTO_FARMACIA` materializa a relação entre medicamento e farmácia, com um único registro por par, preço `DECIMAL(10,2)` positivo, disponibilidade restrita a 0/1 e data de atualização que admite desconhecimento histórico. As FKs preservam os vínculos. A farmácia admite CEP nulo ou oito dígitos; latitude/longitude devem estar ambas ausentes ou ambas preenchidas, nos limites de −90 a 90 e −180 a 180. A ausência de coordenadas é válida e não impede a oferta por preço.

`HISTORICO_PRECO` referencia a oferta, garantindo a combinação medicamento/farmácia, preço positivo e unicidade por **oferta + data**. A granularidade é diária. Os campos `DELIVERY` e horários pertencem ao cadastro, mas não representam serviço de entrega ou inferência de “aberto agora” implementados.

#### 12.1. Quantidades extraídas diretamente do MySQL

Na U11, o DDL e as duas seeds oficiais foram carregados sem alterações em uma **instância descartável nova**, identificada antes da carga. As contagens vieram de consultas `SELECT COUNT(*)`, sem estimativas. O banco local preexistente não foi acessado por credenciais; a API em execução foi comparada com as ofertas e os preços mensais da cópia.

| Elemento | Quantidade observada |
|---|---:|
| Medicamentos/apresentações | 6 |
| Farmácias fictícias | 4 |
| Ofertas | 13 |
| Ofertas disponíveis | 9 |
| Ofertas indisponíveis | 4 |
| Registros históricos diários | 91 |
| Medicamentos com referência de imagem | 6 |
| CEPs de teste no JSON oficial | 3 |

Cada oferta tem sete registros distribuídos pelos seis meses, com um ponto adicional intramensal. Os treze conjuntos correspondem aos **78 preços mensais individuais** conferidos com a API. Essa equivalência não constitui auditoria completa de todos os registros do banco preexistente. [Contagens, linhas e hashes da cópia](evidencias/relatorio-final/dados-demonstrativos.json).

A seed original de doze ofertas foi preservada e ampliada pela U09 com Ibuprofeno, oferta 3013, R$ 11,50, disponível. Assim, o antigo cenário “Ibuprofeno sem ofertas” permanece nas evidências e fixtures anteriores, mas já não descreve a massa final da apresentação. Os [scripts e seeds](../database/seeds/README.md) documentam essa evolução. As seis imagens são ilustrações SVG locais, sem marcas comerciais, associadas pelo MySQL/API; [origem e condições](../frontend/assets/medicamentos/README.md).

<a id="processamento"></a>
### 13. Processamento econômico, geográfico e temporal

#### 13.1. Processamento econômico

Seja $P$ o conjunto de preços positivos das ofertas **disponíveis do ID selecionado**. Para $n=|P|>0$:

$$
p_{min}=\min(P),\qquad \bar p=\frac{\sum_{i=1}^{n}p_i}{n},\qquad E=\max(P)-\min(P)
$$

O backend arredonda a média a duas casas com `HALF_UP`. A economia potencial representa a diferença entre os extremos elegíveis, sem promessa de desconto. Para uma única oferta, a média coincide com o preço e a economia é zero; sem ofertas válidas, as três métricas são `null` e a interface informa que não são calculáveis.

O ranking usa preço crescente e, em empate, ID da farmácia. Todas as ofertas disponíveis no menor preço recebem destaque. Ofertas indisponíveis continuam visíveis em lista separada, mas não influenciam mínimo, média, economia ou ranking das disponíveis. A seleção por ID protege a dosagem e a apresentação de comparações indevidas. Fonte: [MotorComparacao.java](../backend/src/main/java/com/pharmafind/service/MotorComparacao.java).

**Exemplo confirmado na aplicação final — Dipirona 500 mg, 20 comprimidos, ID 1001:**

| Farmácia fictícia | Preço | Estado | Participa dos indicadores? |
|---|---:|---|---|
| Demo Ponte Alta | R$ 8,99 | Disponível | Sim |
| Demo Gama Leste | R$ 10,99 | Disponível | Sim |
| Demo Recanto | R$ 7,50 | Indisponível | Não |

Logo, mínimo = **R$ 8,99**; média = `(8,99 + 10,99) / 2` = **R$ 9,99**; economia = `10,99 − 8,99` = **R$ 2,00**. O valor de R$ 7,50 não é apresentado como melhor oferta. A [resposta coletada da API](evidencias/relatorio-final/api-observada.json) conserva os números e as listas.

![Comparação real de Dipirona 500 mg com indicadores e separação de ofertas indisponíveis](evidencias/relatorio-final/comparacao-precos.png)

*Figura 3 — Resultado real de 1001, sem localização: três ofertas cadastradas, duas disponíveis e indicadores econômicos calculados no backend. A indisponível permanece identificada abaixo das elegíveis.*

#### 13.2. Processamento geográfico

O visitante pode informar um dos CEPs demonstrativos `72429005`, `72444240` ou `72620100`, ou autorizar GPS por ação explícita no navegador. Os pontos de CEP são referências de teste documentadas, não centroides postais certificados. As coordenadas das farmácias são fictícias. O GPS preciso não é persistido no banco; o frontend conserva apenas o CEP na sessão e mantém GPS em memória na consulta.

A [DistanciaService](../backend/src/main/java/com/pharmafind/service/DistanciaService.java) implementa Haversine. Com latitudes $\varphi$ e longitudes $\lambda$ em radianos:

$$
a=\sin^2\left(\frac{\Delta\varphi}{2}\right)+\cos(\varphi_1)\cos(\varphi_2)\sin^2\left(\frac{\Delta\lambda}{2}\right)
$$

$$
d=2R\arcsin\left(\sqrt{\min(1,\max(0,a))}\right),\qquad R=6371{,}0088\ \text{km}
$$

A limitação de $a$ a `[0,1]` protege contra imprecisões numéricas. O resultado é arredondado a duas casas com `HALF_UP`. Não representa trajeto rodoviário ou tempo de deslocamento.

No exemplo coletado, o CEP **72444-240** corresponde a `(−15,9893; −48,0425)`. A farmácia Demo Gama Leste está cadastrada em `(−15,9910; −48,0440)`: Haversine resulta em aproximadamente **0,247874 km**, exibidos como **0,25 km**. A Demo Ponte Alta fica a **1,62 km** desse ponto. Assim, ordenar por distância coloca Gama Leste primeiro, embora Ponte Alta mantenha o menor preço. [Coordenadas da cópia](evidencias/relatorio-final/dados-demonstrativos.json), [mapa oficial](../database/seeds/ceps-teste.json) e [resposta por CEP](evidencias/relatorio-final/comparacao-cep.json).

![Ordenação real por distância com CEP demonstrativo e destaque de proximidade separado do menor preço](evidencias/relatorio-final/comparacao-distancia.png)

*Figura 4 — Ordenação por proximidade para 72444-240: a oferta de R$ 10,99 está mais próxima; a de R$ 8,99 continua sendo a mais barata. Os critérios são independentes, sem um score combinado.*

Coordenadas ausentes ficam sem distância e depois das conhecidas na ordenação. Sem localização calculável, a API aplica preço e informa o motivo. O desempate implementado usa distância, farmácia e oferta; o [ADR 005](ADR/005-localizacao.md) ainda registra ratificação específica da equipe como pendência documental, que o sucesso dos testes não substitui.

#### 13.3. Processamento temporal — U09

O histórico é consultado por **medicamento e farmácia**, preservando a apresentação. A janela começa no primeiro dia de cinco meses atrás e termina na data corrente em `America/Sao_Paulo`, formando seis meses calendários. Na captura de 30/11/2026, corresponde a **01/06–30/11/2026**; novembro já não é parcial por ser o último dia do mês.

Para cada farmácia e mês, o backend seleciona o **último preço válido registrado**, sem reconstruir o passado com preços atuais. A média mensal usa um peso por farmácia com registro válido para o mesmo medicamento, incluindo a selecionada. A disponibilidade atual não exclui observações históricas, pois o modelo não armazena disponibilidade passada; isso difere dos indicadores econômicos atuais, que excluem as indisponíveis.

Seja $L_{f,m}$ o último preço válido da farmácia $f$ no mês $m$ e $F_m$ o conjunto de farmácias elegíveis naquele mês:

$$
\bar p_m=\frac{\sum_{f\in F_m}L_{f,m}}{|F_m|}
$$

As variações nominal e percentual seguem:

$$
\Delta p=p_{final}-p_{inicial},\qquad V=\frac{\Delta p}{p_{inicial}}\times100
$$

A variação mensal exige o mês atual e o imediatamente anterior, ambos válidos. A variação do período exige pelo menos dois meses distintos e compara o primeiro e o último mês válidos. Preço inicial não positivo ou insuficiência de dados impede o percentual. O **menor preço registrado** considera todos os pontos diários da oferta, inclusive os intramensais; em empate, escolhe a primeira data.

A diferença para a média atual é $D=p_{atual}-\bar p_{atual}$, e o percentual é $(D/\bar p_{atual})\times100$. O backend usa `BigDecimal` e `HALF_UP` a duas casas. Diferença e percentual utilizam a média exata antes do arredondamento de saída, evitando arredondamento intermediário. Fonte: [HistoricoService.java](../backend/src/main/java/com/pharmafind/service/HistoricoService.java).

**Exemplo real da massa demonstrativa — Dipirona 1 g, 10 comprimidos, ID 1002:**

| Mês de 2026 | Demo Ponte Alta | Demo Gama Sul | Média das duas |
|---|---:|---:|---:|
| Junho | R$ 18,00 | R$ 13,50 | R$ 15,75 |
| Julho | R$ 17,20 | R$ 14,00 | R$ 15,60 |
| Agosto | R$ 16,40 | R$ 14,50 | R$ 15,45 |
| Setembro | R$ 15,60 | R$ 15,00 | R$ 15,30 |
| Outubro | R$ 14,80 | R$ 15,50 | R$ 15,15 |
| Novembro | R$ 14,00 | R$ 16,00 | R$ 15,00 |

Para Ponte Alta, a variação mensal é **−R$ 0,80 / −5,41%**; a acumulada, **−R$ 4,00 / −22,22%**; a diferença para a média atual, **−R$ 1,00 / −6,67%**. O mínimo diário foi **R$ 12,00 em 01/09/2026**, embora o ponto mensal de setembro seja R$ 15,60. Esse caso demonstra por que o mínimo não pode ser obtido apenas dos seis pontos desenhados.

![Histórico real expandido com duas séries, cruzamento de média e quatro indicadores](evidencias/relatorio-final/historico-precos.png)

*Figura 5 — Histórico de Dipirona 1 g na Demo Ponte Alta. A série individual cruza a média entre setembro e outubro; os quatro indicadores são retornados pela API. Captura de área da interface, sem montagem ou alteração de valores.*

![Tabela mensal acessível com preços, média, diferenças e tamanho da amostra](evidencias/relatorio-final/historico-tabela.png)

*Figura 6 — Recorte da tabela aberta no mesmo painel. A amostra de duas farmácias e os valores mensais permitem consultar os resultados sem depender somente de cores ou da leitura do gráfico.*

Na Demo Gama Sul, a série cresce de R$ 13,50 para R$ 16,00: **+18,52%** no período. Na Loratadina/Demo Gama Leste, uma única farmácia compõe a amostra; sua série coincide com a média e a diferença relativa é zero, embora o preço aumente. Portanto, igualdade com a média não equivale a estabilidade temporal. Esses exemplos estão na [API observada](evidencias/relatorio-final/api-observada.json); não foram criados preços para ilustrar tendências.

O gráfico usa segmentos lineares: verde abaixo da média, vermelho acima e cinza em igualdade ou comparação ausente; a média é tracejada. A mudança de cor na interseção é interpolação visual, sem inserir observações. As cores dos indicadores temporais expressam queda/alta separadamente da posição relativa à média.

Meses sem registro permanecem `null`, sem preenchimento artificial ou conexão de lacunas. Zero ou um mês individual produzem estados vazio/insuficiente e não uma variação inventada. A [homologação U09](U09-HISTORICO-PRECOS.md) documenta esses casos com fixtures e estados controlados identificados; as capturas U11 utilizam exclusivamente a massa oficial, sem stubs.

A persistência mantém um ponto positivo por oferta/dia. O [roteiro transacional](../database/Registrar-Preco.sql) demonstra atualização do preço e do ponto diário sob bloqueio da oferta: a última alteração do dia substitui esse ponto, sem histórico intradiário. Não há coleta automática nem escrita pela API pública. A consulta transforma registros em referências econômicas, geográficas e temporais úteis à comparação; recuperar linhas é apenas uma etapa desse processamento.

<a id="rastreabilidade"></a>
### 14. Expectativas e resultados: rastreabilidade

Nesta tabela, “atendido” refere-se ao comportamento demonstrado no escopo acadêmico e às evidências indicadas; não certifica todos os RNFs nem todos os ambientes possíveis.

| Funcionalidade ou requisito | Expectativa original | Resultado final | Situação | Referência |
|---|---|---|---|---|
| Pesquisa | Nome completo/parcial | Busca real no MySQL pela API | Atendido | Visões §14; RF01–02; [U06](U06-HOMOLOGACAO.md) |
| Seleção | Selecionar medicamento | ID exato antes das ofertas, com dosagem/apresentação | Atendido | RF03–04/RN06; [U06](U06-HOMOLOGACAO.md) |
| Consulta de ofertas | Farmácias e preços | Listas disponíveis/indisponíveis por apresentação | Atendido | RF05–07; [API](API.md) |
| Comparação de preços | Ordenar e destacar mínimo | Ranking, empates e mínimo das elegíveis | Atendido | RF08–09/RN02; [backend](../backend/tests/RESULTADOS.md) |
| CEP | Definir localização; ViaCEP previsto no planejamento | Três CEPs mapeados, formato validado e fallback | Atendido com adaptação | RF10–11/RF33; [U05](U05-HOMOLOGACAO.md) |
| Geolocalização | Posição com autorização | Ação explícita, permissão, falhas tratadas | Atendido no escopo verificado | RF12–14; [U05](U05-HOMOLOGACAO.md), GPS sintético/negado |
| Distância | Exibir, ordenar e destacar proximidade | Haversine em linha reta, coordenadas opcionais | Atendido com adaptação | RF15–19; [ADR 005](ADR/005-localizacao.md) |
| Dados das farmácias | Nome, endereço e horários | Campos cadastrados, ausência preservada | Atendido | RF20–21; [API coletada](evidencias/relatorio-final/api-observada.json) |
| Disponibilidade | Considerar ofertas válidas | Indisponíveis visíveis e fora das métricas atuais | Atendido | RN02/RF31; [U05](U05-HOMOLOGACAO.md) |
| Responsividade | Celular, tablet e desktop | Larguras verificadas de 320 a 1920 px | Atendido na amostra verificada | RNF01–03; [U10](evidencias/u10/homologacao/correcoes/RELATORIO.md), [U09](evidencias/u09/refinamento/README.md) |
| Login/cadastro | Protótipos; login fora do MVP na v2 | Retirados do fluxo; banco novo sem USUARIO | Fora do escopo por decisão | Visões §§14/21/27; [SPEC](SPEC.md) |
| Histórico de preços | Complementar no planejamento por sprints | Oferta exata, seis meses e tratamento de lacunas | Incorporado posteriormente | RF35–38; [U09](U09-HISTORICO-PRECOS.md) |
| Média de preços | Comparação; regra detalhada posteriormente | Média atual das elegíveis e média histórica mensal | Incorporado ao refinamento | RF32/RF36; [SPEC](SPEC.md) |
| Economia potencial | Objetivo de apoiar comparação econômica | Diferença entre maior e menor preço válido | Incorporado ao refinamento | RF32/RN12; [U06](U06-HOMOLOGACAO.md) |
| Gráfico histórico | Possibilidade complementar | Chart.js, duas séries, indicadores e tabela | Incorporado posteriormente | RF36–38; [U09](U09-HISTORICO-PRECOS.md) |
| Imagens dinâmicas | Representação visual nos protótipos | Seis referências locais via banco/API e fallback | Incorporado na U09 | [Imagens](../frontend/assets/medicamentos/README.md) |
| Automatização do ambiente | Preparar execução e entrega | Iniciar/Parar, verificações de esquema e processos | Atendido com limites de homologação | [U08](U08-AUTOMACAO-LOCAL.md) |
| Campanha adicional U07 | Consolidar testes/harness | Etapa abrangente dispensada pelo professor, conforme coordenação | Dispensado | [#47](https://github.com/PharmaFind/PharmaFind/issues/47); verificações das unidades preservadas |
| Desempenho até 3 segundos | RNF08–09 e métricas de sucesso da visão | Sem medição final padronizada nas condições previstas | Não verificado | [SPEC](SPEC.md) §3 |
| Leitores de tela e navegadores diversos | Compatibilidade ampla | Evidências concentradas em Brave/Chromium e inspeção semântica | Parcialmente verificado | [Limites U10](evidencias/u10/homologacao/correcoes/RELATORIO.md) |
| Publicação de produção/HTTPS | Possibilidade de deploy; HTTPS em produção | Ambiente acadêmico local documentado | Não verificado em produção | RNF22; [U08](U08-AUTOMACAO-LOCAL.md) |
| Alertas, favoritos, modo escuro e comparador múltiplo | Ideias complementares v2, fora do MVP | Não implementados como parte da entrega | Fora do escopo | Visão v2 §14; [SPEC](SPEC.md) |

<a id="qualidade"></a>
### 15. Testes, homologação e qualidade

O desenvolvimento produziu verificações de banco, regras, contratos e interface ao longo das unidades. A **etapa adicional abrangente da U07 foi dispensada por orientação do professor diante do prazo**, conforme informação da coordenação registrada no escopo da [U11/#47](https://github.com/PharmaFind/PharmaFind/issues/47). Isso não significa ausência de testes. A Issue #16 ainda estava aberta na consulta da U11; a dispensa acadêmica não é apresentada como encerramento administrativo já registrado.

Os resultados abaixo pertencem às execuções indicadas. Teste Java, asserção SQL, requisição HTTP e verificação no navegador são unidades diferentes; as linhas não formam um total único de testes.

| Área | Verificação e resultado registrado | Evidência | Limitação relevante |
|---|---|---|---|
| Integridade e consultas SQL | 389 asserções aprovadas na rodada final complementar #33: índices, FKs, domínio, migração e preservação | [Resultados SQL](../database/tests/RESULTADOS.md); [regressão U05](evidencias/u05/u01-sql.json) | Instâncias descartáveis MySQL 8.0.45; não é migração de banco comercial. |
| Backend e regras | 78 testes Java na rodada final U09, zero falhas/erros/ignorados; dez testes de integração MySQL incluídos | [U09](U09-HISTORICO-PRECOS.md); [regressão](evidencias/u09/regressao-anterior.json) | `clean test` e `package` reexecutam os mesmos casos, não 156 casos diferentes. |
| JavaScript | 69 testes aprovados, sem falhas; validações, localização e interpolação visual | [U09](U09-HISTORICO-PRECOS.md) | Testes de lógica/ambiente controlado complementam o navegador. |
| Contratos HTTP e integração central | 104 requisições HTTP e 124 verificações de navegador aprovadas na regressão usada pela U09 | [Regressão U09](evidencias/u09/regressao-anterior.json) | A regressão usa a seed base de doze ofertas para preservar os cenários originais. |
| Localização e erros | Três CEPs, GPS sintético autorizado/negado, coordenadas ausentes, fallback, concorrência e recuperação | [U05](U05-HOMOLOGACAO.md); [relatório](evidencias/u05/report.json) | Timeout e algumas falhas GPS/rede são simulados e identificados. |
| Interface e acessibilidade básica | Revalidação U10: 428 verificações aprovadas; seis reprovações anteriores corrigidas; 320/390/768/1280/1920 px | [Correções U10](evidencias/u10/homologacao/correcoes/RELATORIO.md) | Essa rodada demonstrativa não homologava API/MySQL; zoom real a 200% e leitor de tela não comprovados. |
| Fluxo integrado de interface | U06: 73 verificações de navegador, 68 HTTP e suíte Java de 45 casos na sua rodada original | [U06](U06-HOMOLOGACAO.md) | Registro histórico anterior a U05/U09; não somar à regressão posterior. |
| Histórico e persistência | U09: 31 verificações de integração, 29 requisições HTTP e 18 verificações de navegador aprovadas | [Resultado U09](evidencias/u09/resultado.json) | Fixtures adicionais para vazio/insuficiente, separadas da massa final. |
| Acabamento do histórico | 97 verificações aprovadas e zero exceções JavaScript; nove pares de contraste entre 5,51:1 e 14,21:1 | [Refinamento U09](evidencias/u09/refinamento/README.md) | Estados de erro, ausência e virada de ano controlados; não equivale a certificação WCAG. |
| Automatização do ambiente | Regressão U09: 35 verificações aprovadas, `success=true`, instância própria encerrada e processos externos preservados | [U08 na U09](evidencias/u09/u08-automacao.json); [relatório original](U08-AUTOMACAO-LOCAL.md) | Frontend em porta controlada na cópia; UAC/SCM reais, Windows 10 e onboarding por outro integrante não comprovados. |
| Coleta documental U11 | SQL direto na cópia oficial; treze ofertas e 78 preços mensais conferidos com a API; doze capturas e seis verificações pontuais de navegador aprovadas | [Manifesto U11](evidencias/relatorio-final/README.md) | Conferência para o relatório, sem nova campanha abrangente de testes. |

As homologações distinguem integração real de dublês: os fluxos principais U05/U06/U09 utilizam HTTP e MySQL; alguns cenários de falha, contrato e concorrência usam respostas controladas explicitamente identificadas. As evidências históricas U10 com dados demonstrativos no frontend não são utilizadas isoladamente para provar integração. Falhas intermediárias e suas correções estão preservadas nos relatórios, sem serem contadas como aprovações.

Na U11, as seis verificações pontuais cobriram os indicadores econômicos, a equivalência das duas séries com a API, a largura da home em três resoluções e a largura do histórico mobile. A inspeção das capturas conferiu imagens e gráficos carregados. Não foram reexecutadas as suítes completas Maven/Node/SQL de homologação. Os snapshots das seis apresentações e dos treze históricos permaneceram iguais antes e depois da coleta; os hashes das quatro tabelas da cópia também foram preservados.

<a id="jornada"></a>
### 16. Jornada visual do produto final

```mermaid
flowchart TD
    H[Entrar na página inicial] --> P[Pesquisar medicamento]
    P --> S[Selecionar dosagem e apresentação]
    S --> O[Consultar ofertas e indicadores]
    O --> L{Informar localização?}
    L -->|CEP de teste ou GPS autorizado| D[Comparar também por distância]
    L -->|Seguir sem localização| E[Comparar por preço]
    D --> T[Expandir histórico da oferta]
    E --> T
    T --> N[Nova pesquisa ou decisão fora da aplicação]
```

![Página inicial final em desktop com campo de pesquisa como ação principal](evidencias/relatorio-final/home-desktop.png)

*Figura 7 — Entrada em desktop, 1920 × 1080. A pesquisa é a ação principal; o visitante pode começar sem fornecer localização.*

![Pesquisa por Dipi com duas apresentações distintas e imagens recuperadas pela API](evidencias/relatorio-final/selecao-medicamento.png)

*Figura 8 — Resultados da pesquisa “Dipi”, iniciada pela home. Os cards distinguem 1 g/10 comprimidos e 500 mg/20 comprimidos; a seleção antecede a comparação. As ilustrações locais chegam por referência dinâmica da API.*

![Diálogo real de CEP com o ponto demonstrativo 72444-240 informado](evidencias/relatorio-final/localizacao-cep.png)

*Figura 9 — Entrada opcional do CEP de teste. Após aplicar e ordenar por proximidade, obtém-se a comparação da Figura 4. Não foi utilizada localização pessoal real.*

| Celular | Tablet |
|---|---|
| ![Home final em viewport de celular de 390 por 844](evidencias/relatorio-final/home-mobile.png) | ![Home final em viewport de tablet de 768 por 1024](evidencias/relatorio-final/home-tablet.png) |

*Figura 10 — Home em 390 × 844 e 768 × 1024, respectivamente. São viewports emulados em navegador real, sem alegação de teste em aparelhos físicos. O CEP demonstrativo foi mantido na sessão durante essa parte da jornada.*

![Histórico expandido em celular com indicadores em grade e gráfico completamente carregado](evidencias/relatorio-final/historico-mobile.png)

*Figura 11 — Histórico real em viewport 390 × 844, capturado em toda a área do painel. A grade organiza os quatro indicadores; a legenda combina cores e texto. A tabela pode ser expandida para consultar os valores.*

As Figuras 3–6 documentam a comparação, os indicadores e a análise temporal; as Figuras 1–2 mostram a evolução anterior/final. Ao todo, são **doze arquivos de captura**, distribuídos nas seções em que comprovam os resultados, evitando repetir a mesma imagem em capítulos diferentes.

<a id="limites"></a>
### 17. Limitações e possibilidades futuras

| Limitação consciente da entrega | Possível evolução, fora desta U11 |
|---|---|
| Farmácias, preços e histórico fictícios; atualização controlada pela equipe | Fontes autorizadas e integração com estabelecimentos parceiros, sem parcerias atuais presumidas. |
| Ausência de painel de ofertas e escrita pela API pública | Gestão de ofertas com regras, permissões e auditoria adequadas. |
| Três CEPs demonstrativos | Geocodificação abrangente e controle de disponibilidade do serviço. |
| Distância em linha reta | Serviços de rotas, com distinção entre distância geográfica, trajeto e tempo. |
| Sem contas, favoritos ou alertas | Funcionalidades personalizadas mediante nova análise de necessidade e privacidade. |
| Um ponto histórico por oferta/dia, sem disponibilidade histórica | Modelo temporal ampliado por decisão específica, se houver necessidade real. |
| Seed relativa ao mês, com recusa de conflitos ao avançar o calendário | Procedimento de manutenção da massa; a consulta já usa janela dinâmica. |
| Ambiente local acadêmico e recursos visuais externos | Infraestrutura de produção, HTTPS, monitoramento e política de distribuição dos recursos. |
| Amostragem de viewports e testes concentrados em Chromium/Windows | Verificações em outros navegadores, dispositivos, leitores de tela e condições de rede. |
| Sem medição final padronizada de desempenho | Plano de medição com equipamento, rede, carga e repetições definidos. |

Não se infere uma plataforma comercial pronta a partir do êxito do protótipo integrado. A implantação de produção, a cobertura nacional de localização e o atendimento integral a todos os requisitos não funcionais não foram comprovados. A conferência coletiva das contribuições, a revisão do PR U11 e as integrações finais permanecem sob controle humano. A gravação e o envio do vídeo acadêmico constituem entrega separada; nenhum vídeo é publicado por esta unidade.

<a id="aprendizados"></a>
### 18. Aprendizados da equipe

A evolução dos requisitos mostrou a importância de distinguir objetivo, protótipo, contrato e comportamento executado. A seleção exata de uma apresentação, a definição de oferta elegível e o tratamento de ausência de dados exigiram decisões que não estavam resolvidas apenas pelo desenho das páginas. A modelagem relacional e as restrições de domínio ajudaram a sustentar essas decisões na persistência.

A integração entre frontend, API e MySQL tornou visível a necessidade de contratos consistentes e estados de carregamento, falha e recuperação. O processamento econômico, geográfico e temporal ampliou o trabalho para além da consulta: foi necessário definir conjuntos elegíveis, precisão, agregações, ordenação e interpretação dos indicadores.

As escolhas de tecnologia e o controle de escopo também produziram aprendizado. Preservar HTML/CSS/JavaScript e retirar autenticação permitiu concentrar esforços no problema principal. Revisões e homologações revelaram inconsistências que a inspeção inicial não havia identificado, reforçando a diferença entre implementação e comprovação.

Por fim, a colaboração e o uso de IA exigiram documentação, rastreabilidade e avaliação humana. Os artefatos orientaram o apoio automatizado, enquanto os integrantes continuaram responsáveis pelo produto e pelo aceite. Essas conclusões decorrem das decisões e evidências registradas; não representam depoimentos individuais ou sentimentos atribuídos aos participantes.

<a id="conclusao"></a>
### 19. Conclusão

O PharmaFind desenvolveu uma proposta originada em uma experiência profissional real e a transformou coletivamente em uma aplicação acadêmica integrada. As expectativas de pesquisa e comparação foram materializadas com seleção de apresentação, ofertas persistidas, indicadores econômicos e localização opcional. O histórico acrescentou análise temporal, média mensal e visualização de dados efetivamente recuperados do MySQL demonstrativo.

O desenvolvimento reuniu conhecimentos de requisitos, modelagem, interface, backend, processamento de dados e colaboração. A reavaliação das tecnologias e do escopo orientou escolhas compatíveis com o prazo e com o objetivo do produto. As contribuições dos seis integrantes compreenderam concepção, documentação, identidade visual, implementação, banco, gestão, revisão e qualidade.

Os resultados comprovam um MVP funcional no ambiente e nos cenários registrados, com limitações explícitas de dados, localização, infraestrutura e cobertura de verificação. O encerramento documental reconhece esses resultados sem confundi-los com operação comercial ou validação universal. A revisão coletiva da U11 e os procedimentos humanos de integração e entrega completam o processo acadêmico.

<a id="fontes"></a>
### 20. Fontes, evidências e critérios de leitura

| Grupo de fontes | Documentos e registros utilizados |
|---|---|
| Planejamento original | [Visão v1.0](visao/DOCUMENTO-DE-VISAO-v1.0.md), [visão v2.0](visao/DOCUMENTO-DE-VISAO-v2.0.md) e [histórico das versões](visao/README.md). |
| Especificação e decisões | [CONTEXTO](../CONTEXTO.md), [SPEC](SPEC.md), [API](API.md), ADRs [001](ADR/001-arquitetura.md), [002](ADR/002-governanca-git.md), [003](ADR/003-persistencia-demonstrativa.md), [004](ADR/004-backend-java.md), [005](ADR/005-localizacao.md) e [006](ADR/006-frontend-react.md). |
| Implementação | [Backend](../backend/src/main/java/com/pharmafind/), [frontend](../frontend/), [DDL](../database/PharmaFindDB.sql), [migrações](../database/migrations/), [seeds](../database/seeds/), [Iniciar](../Iniciar-PharmaFind.ps1) e [Parar](../Parar-PharmaFind.ps1). |
| Qualidade | [Banco](../database/tests/RESULTADOS.md), [backend](../backend/tests/RESULTADOS.md), [U05](U05-HOMOLOGACAO.md), [U06](U06-HOMOLOGACAO.md), [U08](U08-AUTOMACAO-LOCAL.md), [U09](U09-HISTORICO-PRECOS.md) e [U10](evidencias/u10/homologacao/correcoes/RELATORIO.md). |
| Coleta final | [Manifesto U11](evidencias/relatorio-final/README.md), [dados SQL](evidencias/relatorio-final/dados-demonstrativos.json), [API observada](evidencias/relatorio-final/api-observada.json), [comparação por CEP](evidencias/relatorio-final/comparacao-cep.json) e [capturas/hashes](evidencias/relatorio-final/capturas.json). |
| Governança e encerramento | [CONTRIBUTING](../CONTRIBUTING.md), [AGENTS](../AGENTS.md), [manual](GUIA-ONBOARDING-AGENTES.md), [Issue #47](https://github.com/PharmaFind/PharmaFind/issues/47), PRs referenciados e histórico Git da base `d100c13`. |

A origem profissional, a transição Trello/GitHub, o acompanhamento presencial/Teams, as atribuições individuais e a dispensa acadêmica da etapa adicional U07 foram informados pela coordenação na solicitação da U11. Foram utilizados como relatos factuais da equipe, sem fabricar entrevistas ou deduzir participação a partir de commits. Os documentos de visão originais são de Júlia; sua publicação posterior é identificada separadamente.

As evidências de execução descrevem ambientes e rodadas específicos. Menções antigas a pendências foram preservadas nos registros históricos; o estado final foi confrontado com fontes e merges. A consulta de Issues/PRs e a coleta ocorreram em **30/11/2026**, com datas locais em `America/Sao_Paulo`. Novas alterações após `d100c13` exigem nova conferência dos dados e do estado do produto.
