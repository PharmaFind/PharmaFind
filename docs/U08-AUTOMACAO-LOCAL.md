# Automacao local Windows — U08 / #44

Entrega tecnica em branch exclusiva `feature/44-automacao-ambiente-local`, derivada de
`origin/develop` em `92fd72dfcb629bdbba2217be2cf5f2c56c491f0a` (PR #43 integrado).
Issue: [#44](https://github.com/PharmaFind/PharmaFind/issues/44), complemento da
[#17](https://github.com/PharmaFind/PharmaFind/issues/17). Revisao humana pendente.

## Implementacao

- `Iniciar-PharmaFind.ps1`: raiz pelo script, ferramentas, servico/porta MySQL,
  credenciais, compatibilidade de esquema por leitura, inicializador oficial apenas
  para banco novo confirmado, build Maven, Java :8080, espera JSON com timeout,
  Python :5501 e navegador. Falhas limpam somente processos da tentativa.
- `Parar-PharmaFind.ps1`: encerra Java/Python registrados desta copia, preserva MySQL.
- `scripts/PharmaFind.Local.ps1`: mutex por clone, registro fora do Git,
  identidade por PID/instante/executavel/comando/token, handles e sondagens HTTP/TCP.
- README: primeira execucao, pre-requisitos, caminhos, politica somente por processo,
  erros e procedimento manual preservado.

Nao ha alteracoes de frontend, backend, endpoints, regras ou esquema. Credenciais
existem somente em memoria e no ambiente dos filhos necessarios. Os PS1 nao gravam
logs contendo saidas de processos com credenciais. `run.json` nao contem senhas;
fica em `%LOCALAPPDATA%\PharmaFind\<hash-do-clone>\`, fora do versionamento.

O cliente MySQL 8.0 nao aceita `--no-login-paths`. A sondagem usa `--no-defaults`
e `MYSQL_TEST_LOGIN_FILE` apontando para arquivo inexistente, sem criar arquivo de
credenciais, conforme [documentacao MySQL](https://dev.mysql.com/doc/refman/8.0/en/option-file-options.html).

## Reproducao

```powershell
python -u scripts/tests/Test-AmbienteLocal.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/tests/Test-Controles.ps1
```

A primeira suite exige 8080/5501 livres, MySQL Server/cliente/mysqladmin instalados
e JDK/Maven/Python disponiveis. Aceita `--mysql-bin 'C:/caminho/mysql/bin'`.
Usa uma copia em diretorio com espacos, datadir novo em TEMP e porta MySQL aleatoria,
valida identidade e cria `pharmafind_demo` somente nessa instancia descartavel.
Conta da API recebe exclusivamente SELECT. SQL de provisionamento e senhas aleatorias
sao transmitidos em memoria; nenhum servico/banco preexistente recebe manutencao.
O shutdown normal encerra servidor e monitor MySQL proprios, preservando o datadir.

`--falhas-iniciais` executa apenas as recusas iniciais e sondagens de esquema.
`--abrir-navegador` solicita abertura real na rodada com as portas originais.

Com 5501 ocupada, `--porta-controlada` permite verificar o ciclo de processos:
substitui **apenas a literal 5501 nos dois PS1 da copia descartavel** por uma porta
livre. A API continua em 8080. Frontend, backend, contratos e fontes do repositorio
nao sao modificados por essa opcao. Ela **nao comprova** inicializacao na porta 5501,
CORS ou funcionamento visual no navegador. Nao pode ser combinada com abertura do navegador.

## Execucao em 29/11/2026

Ambiente efetivamente consultado: Windows 11 (build 26200), Windows PowerShell
5.1.26100.9818, Temurin Java 21.0.13, Maven 3.10.2, Python 3.13.3 e MySQL 8.0.45.
Nao houve instalacao de dependencias ou alteracao permanente de PATH/ExecutionPolicy.

Rodada parcial sem portas HTTP: `--falhas-iniciais` passou com 14 verificacoes,
incluindo MySQL inativo/ativo isolado, credenciais incorretas, banco ausente com
recusa de confirmacao, inicializador oficial real, esquema compativel/incompativel,
quatro ferramentas ausentes e hashes preservados.

Os cinco testes controlados de servico passaram: consentimento encaminha somente
`Start-Service`, recusa nao eleva, cancelamento UAC e servico ativo sem porta sao
tratados, porta alternativa sem servico explicito nao inicia instancia desconhecida.
Nao sao testes de SCM ou interface UAC reais.

Comando final: `python -u scripts/tests/Test-AmbienteLocal.py --porta-controlada`.
Rodada de **18:37:42 a 18:40:13, America/Sao_Paulo**, em 29/11/2026:
**34 verificacoes aprovadas**, codigo de saida 0, `success=true`, `mysqlStopped=true`.
API real em **8080**, frontend controlado em **60549** e MySQL descartavel em **60557**.

| Cenario efetivamente executado | Resultado |
|---|---|
| MySQL isolado desligado/ligado; senha incorreta | Recusas/consulta corretas, sem parar servicos existentes |
| Banco ausente, recusa e inicializador oficial | Ausencia preservada sem confirmacao; criacao oficial aprovada no alvo descartavel |
| Esquema compativel/incompativel, conta SELECT | Aceite/recusa corretos sem escritas da sondagem |
| Java, Maven, Python e cliente MySQL ausentes | Quatro falhas claras, sem iniciar a aplicacao |
| Portas 8080 e 60549 ocupadas por processos controlados | Recusa; ocupantes preservados |
| Build Maven, Java e Python reais, raiz/cwd diferentes, caminho com espacos | Inicializacao bem-sucedida na copia com porta controlada |
| Busca HTTP real `Dipi` | Duas apresentacoes distintas |
| Comparacao real de 1001 | 3 ofertas, 2 disponiveis, menor 8,99 / media 9,99 / economia 2,00 |
| Frontend servido por Python | HTTP 200 para consulta.html |
| Repeticao e execucao parcial | Nao duplica processos; execucao parcial exige encerramento |
| Encerramento, repeticao, PIDs externos e registros antigos/corrompidos | Somente processos identificados encerrados; externo preservado; recusas conservadoras |
| Java com JAR invalido e Java ativo sem API | Falha real e timeout de 5 s tratados; processos proprios limpos |
| Integridade e credenciais | Hashes das quatro tabelas iguais; senha ausente nas saidas persistidas verificadas |
| Cleanup do harness | MySQL proprio encerrado normalmente, incluindo monitor; datadir preservado |

Relatorio bruto e logs ficam fora do Git em
`%TEMP%\pharmafind_44_31_grdyn\report.json`. O relatorio registra hashes dos fontes
testados e a substituicao de porta nos dois PS1 da copia; nao contem credenciais.
Na conferencia final, o MySQL80 continuava Running, wampmysqld64 Stopped,
os PIDs MySQL compartilhados 26580/18116 permaneciam e somente o Code PID 19152
ocupava 5501. A porta 8080 ficou livre. Nao restaram instancias MySQL desta sessao.

As rodadas de preparacao detectaram uma opcao de cliente exclusiva do MySQL 8.4,
aspas escapadas nos metadados CHECK e captura de pipe herdado pelos servidores.
Foram corrigidos o cliente/sondagem e o capturador de testes. Foi ajustado tambem
o cleanup do harness para encerrar normalmente o MySQL monitorado no Windows;
as instancias anteriores desta sessao foram identificadas por datadir/porta e encerradas.
Falhas intermediarias nao sao contabilizadas como aprovacoes finais.

## Pendencias para sair de draft

- Executar os arquivos originais com portas 8080/5501 livres, sem substituicao de porta,
  e verificar abertura automatica e fluxo real do navegador/CORS.
- Validar inicio de servico e consentimento UAC interativos em ambiente exclusivo,
  sem interromper o servico compartilhado.
- Validar primeira criacao pelo launcher com as duas solicitacoes de senha root.
  O inicializador oficial foi exercitado com `--sem-senha` exclusivamente na instancia
  descartavel; a recusa sem confirmacao foi exercitada pelo launcher.
- Windows 10 e reproducao por outro integrante ainda nao foram comprovados.
- Revisao independente. Sem merge e sem fechamento automatico da Issue.

O processo externo do VS Code na porta 5501 e o MySQL compartilhado foram preservados.
O solicitante optou explicitamente pela publicacao de **PR draft com essa limitacao**.
Ha trabalho simultaneo na [PR #45 (U05)](https://github.com/PharmaFind/PharmaFind/pull/45),
que tambem modifica README; a integracao desse arquivo exige atencao humana.
