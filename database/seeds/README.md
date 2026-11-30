# Massa demonstrativa U01 / Issue #10

`demonstracao.sql` é a carga versionada para MySQL com o esquema final da U01/#33 (003b). O MVP não possui autenticação nem cadastro e a instalação nova não cria USUARIO. São **6 apresentações,
4 farmácias fictícias e 12 ofertas na seed base U01**, antes da [extensão U09](#extensão-u09--30112026), com IDs e valores fixos. O catálogo utiliza nomes
de medicamentos para demonstrar a pesquisa; não é orientação clínica. Nomes de farmácias,
endereços, preços, disponibilidade, horários e datas são artificiais e não representam
estabelecimentos nem ofertas comerciais reais. Os nomes de instituições nas fontes dos
CEPs servem somente como referências geográficas, sem vínculo com essas farmácias.

## Inicializar e reproduzir

No terminal do repositório, o comando abaixo cria **um banco novo `pharmafind_demo`**,
aplica `PharmaFindDB.sql` e a carga, solicitando a senha do `root` somente no terminal:

```powershell
.\database\Inicializar-Demonstracao.cmd 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'
```

O cliente usa `127.0.0.1:3306`, modo em lote e parada no primeiro erro. Primeiro consulta
a existência do alvo sem alterar registros; depois abre a conexão de carga. Cada ação
solicita a senha duas vezes, sem armazená-la. O SQL temporário
não contém credenciais e é removido ao fim. **Se o banco já existir, a criação falha
antes de selecionar ou modificar esse banco.** Não há `DROP DATABASE` no inicializador.

Para executar novamente **somente a carga** nesse banco, depois de verificar que se trata
da sua demonstração local já inicializada:

```powershell
.\database\Inicializar-Demonstracao.cmd 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' --reaplicar
```

A carga idêntica não duplica dados nem atualiza preços/datas. Só registros ausentes
são inseridos. Se algum ID, conteúdo, par medicamento/farmácia ou cenário da seed conflitar,
a carga falha com `3819` na restrição temporária **`CK_U01_SEED_CONFLITO`**, antes das
inserções nas tabelas da aplicação. Um preço alterado pela equipe é preservado; a seed
não é um comando de reset. Registros de outros IDs e o histórico são preservados.
Não contorne conflitos com `IGNORE`, `REPLACE` ou exclusões: confira o registro e decida
com a equipe se deve manter a base ou usar outra cópia de desenvolvimento.

Também é possível executar `demonstracao.sql` em outro banco de desenvolvimento já
preparado, selecionando-o explicitamente num cliente MySQL. Faça isso **fora de outra
transação**, sem escritas concorrentes e parando no primeiro erro. Não use clientes
configurados para continuar após erros. Ao encontrar um erro numa sessão interativa,
interrompa e execute `ROLLBACK;` antes de investigar. A transação protege as inserções;
tabelas temporárias `u01_seed_*` existem apenas na sessão e não alteram o esquema permanente.

Para uma validação isolada do inicializador, o terceiro argumento aceita exclusivamente
um clone `pharmafind_u01_test_inicializado_<identificador>`, com modo `--criar` ou
`--reaplicar`. Não aceita um nome arbitrário de banco real. Antes de SQL, identifique
os nomes exatos, consulte sua existência com autorização e só crie um clone ausente.
Depois da criação, `tests/verificar-inicializacao.sql` fornece contagens e hashes;
reaplique a massa e compare os hashes. O clone pode permanecer para inspeção.
Esse modo é para testes autorizados e não altera o alvo padrão `pharmafind_demo`.

## Cenários e IDs estáveis

| Medicamento | ID | Ofertas | Caso de demonstração |
|---|---:|---:|---|
| Dipirona 500 mg, 20 comprimidos | 1001 | 3 | Duas disponíveis: R$ 8,99/R$ 10,99; R$ 7,50 indisponível (CT02). |
| Dipirona 1 g, 10 comprimidos | 1002 | 2 | Outra apresentação/ID; inclui oferta em farmácia sem coordenadas (CT03/CT13). |
| Paracetamol 750 mg, 20 comprimidos | 1003 | 3 | Todas indisponíveis (CT06). |
| Ibuprofeno 400 mg, 10 cápsulas | 1004 | 0 | Medicamento sem oferta cadastrada (CT05). |
| Loratadina 10 mg, 12 comprimidos | 1005 | 1 | Única oferta disponível por R$ 12,00 (CT04). |
| Omeprazol 20 mg, 28 cápsulas | 1006 | 3 | Duas ofertas empatadas em R$ 15,90 e outra de R$ 18,50 (CT07). |

Farmácias: `2001` Demo Ponte Alta, `2002` Demo Gama Leste, `2003` Demo Recanto e `2004`
Demo Gama Sul. A última não possui CEP, coordenadas ou horários, para validar informação
ausente. As outras têm coordenadas sintéticas fixas e horários demonstrativos. Ofertas:
IDs `3001`–`3012`, **8 disponíveis e 4 indisponíveis**. Em UTC, todas começam com
`2026-11-12 12:00:00`, uma **data de fixture**, não de coleta real. O automatismo do esquema
atualiza esse instante quando a equipe modifica preço/disponibilidade posteriormente.

Não se cria USUARIO nem se insere histórico. Bases anteriores devem passar pela 003a/003b antes de usar esta versão da seed; a retirada de USUARIO é separada e controlada (003c). A política de registros históricos
e os dados de evolução pertencem à U09. Esta carga não calcula o resumo da API.

## CEPs e pontos de teste

`ceps-teste.json` é a **fonte única do mapeamento local**, versionada para a U05/U02.
Não cria tabela ou endpoint. O Maven inclui esse arquivo no JAR como `ceps-teste.json`;
`LocalizacaoService` valida a estrutura, os CEPs, a presença/tipo das coordenadas e seus
limites ao carregar o recurso. Não há cópia no diretório de recursos do backend nem
dependência do diretório de execução. Nenhuma consulta externa é necessária; GPS continua
opcional e depende de consentimento. Não se grava a localização do visitante nessa massa.

Cada item possui `cep` (string de oito dígitos), `latitude`, `longitude`, região,
`naturezaCoordenadas`, descrição da origem, URL da fonte do CEP e data da consulta.
`fonteCoordenadas: null` identifica um ponto **definido manualmente para a fixture**,
sem alegar levantamento externo. Os valores estão em graus decimais, convenção WGS84,
com sinal negativo para sul/oeste. A precisão textual não certifica precisão geográfica.

| CEP | Referência que confirma o CEP | Ponto representativo (latitude, longitude) | Origem do ponto |
|---|---|---|---|
| `72429005` | [IFB Campus Gama](https://www.ifb.edu.br/gama/contato) | `-15.9932, -48.0534` | Fixture definida manualmente para o Gama/Ponte Alta. A página confirma o CEP, não essas coordenadas. |
| `72444240` | [CPL/UnB, Campus Gama](https://cpl.unb.br/contato/) | `-15.9893, -48.0425` | Arredondamento a quatro casas do ponto publicado: `-15.989259728169667, -48.042460216971314`. |
| `72620100` | [IFB Campus Recanto das Emas, lista das unidades](https://www.ifb.edu.br/reitori/30807-localizacao-e-contatos-das-unidades-do-ifb) | `-15.9150, -48.0850` | Fixture definida manualmente para Recanto das Emas/Monjolo. A fonte confirma o CEP, não essas coordenadas. |

Fontes consultadas em **17/11/2026**. Esses pontos são referências limitadas de demonstração,
**não centroides oficiais de CEP nem localização exata de todos os endereços**.
Coordenadas das farmácias são outras fixtures sintéticas, não posições dessas instituições.
Distâncias futuras serão aproximadas em linha reta entre os pontos cadastrados, sem
rota ou tempo de deslocamento. Um CEP fora do JSON, como `99999999`, permanece não mapeado;
preços continuam consultáveis com HTTP 200 e aviso. Não oferecer geocodificação universal.

## Verificação

Execute [o runner de testes](../README.md#testes-reproduzíveis-no-terminal-windows) para
validar carga inicial e repetida, conflitos, preservação de dados e o JSON **em bancos
descartáveis novos e migrados**. Isso não inicializa `pharmafind_demo`.

A suíte ampliada de esquema/migração/seed/CEPs passou no MySQL 8.0.45, em execução
pelo usuário. O inicializador passou na criação e reaplicação de um clone descartável:
sete booleanos em `1` antes/depois e três hashes preservados. Evidências e limitações
em [RESULTADOS.md](../tests/RESULTADOS.md). A integração HTTP/browser de CT09/CT13 e
a validação do JAR são registradas em [docs/U05-HOMOLOGACAO.md](../../docs/U05-HOMOLOGACAO.md).

## Compatibilidade após a correção #33

APRESENTACAO é campo próprio, obrigatório: 1001/20 comprimidos, 1002/10 comprimidos,
1003/20 comprimidos, 1004/10 cápsulas, 1005/12 comprimidos, 1006/28 cápsulas.
As descrições foram preservadas. A carga compara apresentação em binário junto aos
atributos anteriores e detecta a mesma identidade sob outro ID conforme utf8mb4_unicode_ci.
Conteúdo divergente interrompe a carga antes de inserir registros do domínio.
Os SELECTs de medicamentos enumeram as colunas, evitando depender da posição da coluna adicionada.

A seed não preenche apresentações desconhecidas em uma base anterior: seguir o procedimento
[003](../README.md). O script opcional de preenchimento das seis fixtures exige conteúdo
original compatível e não altera descrições, IDs, ofertas, preços ou datas.
Não executar a seed para “consertar” dados de desenvolvimento alterados legitimamente.
A demonstração mantém 6 medicamentos, 4 farmácias, 12 ofertas e todos os cenários originais.
CEP/coordenadas ausentes da farmácia 2004 continuam NULL; coordenadas parciais são rejeitadas.

O inicializador aceita também porta e opção explícita --sem-senha para uma instância
local descartável: `caminho_mysql --criar|--reaplicar clone_descartavel porta --sem-senha`.
O padrão continua root/127.0.0.1:3306 com senha no prompt, sem armazenamento.
Esta extensão foi usada apenas na instância temporária de teste; consulte RESULTADOS.md.

## Extensão U09 — 30/11/2026

`historico-imagens.sql`, após migração 004, complementa a seed U01: 6 imagens locais, oferta adicional 3013/1004/2001 por R$ 11,50 (autorizada pelo solicitante), total de 13 ofertas e 91 pontos (seis meses mais um ponto intramensal por oferta). Não muda os 12 preços/IDs anteriores. O cenário demonstrativo antigo de Ibuprofeno sem ofertas passa a fixture de teste separada; os registros históricos anteriores deste documento permanecem relatos da U01.

A âncora da seed é o mês corrente em UTC−03; o backend usa America/Sao_Paulo. Datas mensais no dia 20 dos meses encerrados e dia 1 do corrente, com mínimo intramensal no dia 1 de dois meses atrás. Não há números aleatórios. Os preços finais equivalem aos atuais. Ofertas atualmente indisponíveis preservam seu histórico. Reexecução idêntica no mesmo mês não duplica dados; conteúdo divergente causa recusa transacional, sem sobrescrita. Ao avançar o mês, não reescreve silenciosamente observações antigas: conflitos exigem revisão da massa; a consulta continua dinâmica. Nunca reaplicar para forçar atualizações em base real.

Imagens: seis SVGs originais em [frontend/assets/medicamentos](../../frontend/assets/medicamentos/README.md), genéricos e sem marca comercial. A associação nome/dosagem/apresentação/arquivo fica no MySQL. Comandos e evidências: [U09](../../docs/U09-HISTORICO-PRECOS.md).
