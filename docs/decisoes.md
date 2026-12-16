# Registro de decisões

Log das decisões tomadas em cada tarefa, da mais antiga para a mais recente. As decisões de arquitetura também ganham um ADR em [`docs/adr/`](adr/).

O projeto se chamava Jarvis até 2026-11-25 (D39). As entradas e os ADRs anteriores mantêm o nome antigo.

## H01: Estrutura inicial do projeto

### T01: Criar repositório (core/, mcp/, clients/) com README

**D01 · 2026-11-23 · Idioma do repositório: PT-BR**
Todo o repositório usa português do Brasil, código incluído: nomes de pastas, módulos, variáveis, funções, comentários, commits e documentação.
*Motivo:* escolha do autor para a fase inicial do projeto. Pode ser revista mais tarde.

**D02 · 2026-11-23 · Servidores MCP com layout `src/` dentro de `mcp/`**
A pasta `mcp/` fica com esse nome e **não** tem `__init__.py`. Cada servidor é um pacote próprio no layout `src/`, por exemplo `mcp/tarefas/src/jarvis_tarefas/`.
*Motivo:* o SDK oficial de MCP para Python também se chama `mcp`. Se `mcp/` fosse um pacote e a raiz do repositório entrasse no `sys.path` (`python -m` ou pytest), o `import mcp` carregaria a pasta local no lugar do SDK. Com o layout `src/`, cada pacote só pode ser importado depois de instalado, o que evita esse conflito.

**D03 · 2026-11-23 · Nomes das pastas principais**
`mcp/` mantém o nome, porque é o nome do protocolo. As demais pastas principais ficam em português: `clients/` vira `clientes/` e `core/` vira `cerebro/` (sem acento, como pede a D04).
*Motivo:* consequência da D01. "Cérebro" é como o projeto já chama o orquestrador.

**D04 · 2026-11-23 · Convenções de nomes no código**
- Nomes de código e de arquivos sem acento e sem cedilha (`cerebro`, `configuracao`). Acentos são permitidos em comentários, docstrings, mensagens e documentação.
- Seguir a PEP 8: funções, variáveis, módulos e pacotes em `snake_case`, classes em `PascalCase` e constantes em `MAIUSCULAS_COM_SUBLINHADO`.

*Motivo:* acentos em pacotes, módulos e arquivos dão problema com ferramentas (uv, Docker) e com sistemas de arquivos diferentes (Windows e Linux).

**D05 · 2026-11-23 · Cliente do PC separado do cérebro desde a v0**
O cliente do PC (microfone e caixa de som) é um processo separado do cérebro desde a v0, mesmo com os dois rodando na mesma máquina.
*Motivo:* na v1 o cérebro vai para o Raspberry Pi sem reescrever nada. A contrapartida é definir já na v0 como o cliente manda áudio para o cérebro e recebe a resposta.

**D06 · 2026-11-23 · Documentação: README por pasta e site no GitHub Pages**
Cada pasta principal tem um README curto explicando o que mora ali. Mais tarde, a documentação do projeto vai ser publicada no GitHub Pages.
*Motivo:* quem cai numa pasta pelo GitHub entende o contexto na hora. O site reúne tudo num lugar só.

**D17 · 2026-11-24 · Palavra de ativação detectada no cliente**
Cada cliente detecta "hey Jarvis" no próprio aparelho e só envia áudio ao cérebro depois da ativação. O cérebro não recebe áudio contínuo.
*Motivo:* com o cliente separado do cérebro (D05), detectar no cérebro exigiria transmitir o microfone o tempo todo. No cliente, há mais privacidade e menos uso de rede. A contrapartida é que cada cliente precisa da própria detecção: o openWakeWord passa a ser dependência do cliente do PC, e o app Android (v3) vai precisar de uma solução própria.

### T02: Ambiente Python com uv, ruff, pytest e pre-commit

**D07 · 2026-11-23 · Python 3.12**
A versão do Python fica fixada em `.python-version` e é instalada pelo uv.
*Motivo:* as libs de voz (faster-whisper, openWakeWord, Kokoro) dependem de wheels compilados e costumam demorar a dar suporte às versões novas do Python. Se todas tiverem wheel para a 3.13, dá para subir.

**D08 · 2026-11-23 · Workspace do uv com um lock só**
O `pyproject.toml` da raiz define um workspace com os membros `cerebro`, `mcp/*` e `clientes/*`. O repositório tem um único `uv.lock`, e cada parte instala só o que precisa com `uv sync --package <nome>`.
*Motivo:* versões iguais em todo o projeto e imagens Docker enxutas por servidor. Se dois membros um dia precisarem de versões incompatíveis da mesma lib, o membro em conflito sai do workspace.

**D09 · 2026-11-23 · Prefixo `jarvis_` nos nomes importáveis**
As pastas têm nomes curtos (`mcp/agenda/`), mas os pacotes levam o prefixo (`jarvis_agenda`, `jarvis_cerebro`).
*Motivo:* evitar conflito com bibliotecas de mesmo nome (`spotify`, `agenda`), o mesmo problema que a D02 resolve.

**D10 · 2026-11-23 · Testes dentro de cada pacote, com `--import-mode=importlib`**
Cada membro do workspace tem a própria pasta `tests/`. Tudo roda da raiz com `uv run pytest`, e o pytest usa `--import-mode=importlib`.
*Motivo:* os testes ficam perto do código que testam. O modo `importlib` não mexe no `sys.path`, o que evita o conflito da D02, e aceita arquivos de teste com o mesmo nome em pacotes diferentes.

**D11 · 2026-11-23 · Hooks do pre-commit sem testes**
Os hooks são: ruff (lint com `--fix` e formatação), os hooks básicos do `pre-commit-hooks` (espaços no fim da linha, fim de arquivo, YAML/TOML válidos, arquivos grandes) e o `uv-lock`. Os testes não entram, e a detecção de segredos fica para a T05.
*Motivo:* o commit precisa ser rápido, ou o hook vira algo que se pula com `--no-verify`. Os testes rodam no CI (T03).

**D12 · 2026-11-23 · Ferramentas no grupo `dev` da raiz**
`pytest`, `ruff` e `pre-commit` ficam no grupo `dev` do `pyproject.toml` da raiz e valem para todos os membros.
*Motivo:* as ferramentas ficam fora das instalações de produção (`uv sync --no-dev`).

**D13 · 2026-11-23 · Regras do ruff**
O ruff faz o lint e a formatação, com a configuração no `pyproject.toml` da raiz e linhas de até 88 caracteres. Famílias de regras ativas:
- `E` (pycodestyle) e `F` (Pyflakes);
- `I` (ordem dos imports) e `N` (nomes PEP 8);
- `UP` (sintaxe moderna) e `B` (armadilhas comuns);
- `PLC2401` e `PLC2403` (nomes e imports sem caracteres não ASCII).

*Motivo:* pegar bugs cedo, manter o código padronizado e verificar automaticamente as convenções da D04. Com a família `E` completa entra a E501 (linha longa), que às vezes pede quebra de linha manual.

**D14 · 2026-11-23 · Checagem de tipos adiada**
mypy, pyright e ty ficam fora da H01. Voltam numa tarefa futura, quando houver código suficiente para valer a pena.

**D15 · 2026-11-23 · Quebras de linha em LF, garantidas pelo `.gitattributes`**
Todo arquivo de texto é guardado e extraído com LF (`\n`), por meio de um `.gitattributes` na raiz. A exceção são os scripts que só rodam no Windows (`.bat`, `.cmd`), que ficam com CRLF. Arquivos binários (modelos, áudio, imagens) são marcados explicitamente como binários.
*Motivo:* o desenvolvimento é no Windows (CRLF), mas o código roda no Raspberry Pi e no Docker (Linux, LF). Arquivos com CRLF quebram scripts e configurações no Linux. Resolver no `.gitattributes`, em vez de num hook do pre-commit, vale para qualquer clone e não depende de ferramenta instalada. Essa regra também sobrepõe o `core.autocrlf=true`, que o Git for Windows ativa por padrão.

**D16 · 2026-11-23 · `.vscode/settings.json` versionado**
As configurações do VS Code para o projeto ficam no git: LF, linha em branco no fim do arquivo, remoção de espaços no fim da linha e o ruff como formatador ao salvar. Nada específico de uma máquina entra no arquivo, como caminhos de interpretador.
*Motivo:* quem clonar o projeto ganha o mesmo comportamento do editor, e os hooks do pre-commit quase nunca precisam corrigir nada.

### T03: CI no GitHub Actions rodando lint e testes

**D18 · 2026-11-24 · CI em pull requests e em pushes na `main`**
O workflow roda em todo pull request e em todo push na `main`.
*Motivo:* pegar problemas antes do merge e confirmar o estado da `main` depois dele.

**D19 · 2026-11-24 · Dois jobs: `lint` e `testes`**
O job `lint` roda `pre-commit run --all-files`. O job `testes` roda o pytest em todos os pacotes do workspace.
*Motivo:* o `lint` repete os mesmos hooks do commit local, nas mesmas versões, sem duplicar a lista no workflow.

**D20 · 2026-11-24 · Versão do uv fixada no `pyproject.toml`**
A versão do uv fica em `[tool.uv] required-version`, no `pyproject.toml` da raiz.
*Motivo:* a mesma regra vale para o ambiente local e para o CI, escrita em um lugar só.

**D21 · 2026-11-24 · Testes isolados por pacote a partir do segundo pacote**
Quando existir o segundo pacote do workspace, o CI passa a testar cada um num ambiente só com as dependências dele:

```bash
uv export --locked --only-group dev -o dev-req.txt
uv run --isolated --locked --package <nome> --with-requirements dev-req.txt pytest <pasta>
```

*Motivo:* no ambiente completo, um pacote pode usar sem querer uma lib que só outro declarou, e o erro só apareceria no Docker. Com um pacote só, o teste isolado não acrescenta nada.

**D22 · 2026-11-24 · Testes em Linux e Windows, lint só em Linux**
O job `testes` roda nos dois sistemas, e o `lint` roda só em Linux. Os testes não dependem de microfone nem de caixa de som: usam áudio falso.
*Motivo:* o cérebro vai rodar em Linux (Raspberry Pi e Docker) e o cliente do PC roda em Windows. O resultado do lint não deveria depender do sistema.

**D23 · 2026-11-24 · `--locked` no CI**
O CI usa `--locked` e falha se o `uv.lock` não corresponder aos `pyproject.toml`.
*Motivo:* sem isso, o CI geraria um lock temporário e aprovaria versões diferentes das que estão no repositório.

**D24 · 2026-11-24 · CI com permissão mínima e actions fixadas por SHA**
O `GITHUB_TOKEN` do workflow tem só `contents: read`, e cada action é fixada pelo SHA do commit.
*Motivo:* limitar o estrago se uma action ou dependência for comprometida. Uma tag pode ser movida para outro código, e um SHA não.

**D25 · 2026-11-24 · Repositório público e `main` protegida**
O repositório passa a ser público, e a `main` só recebe mudanças por pull request com o CI verde. Não é exigida a aprovação de outra pessoa.
*Motivo:* sem bloqueio, o CI só avisa depois que o código já entrou. No plano gratuito do GitHub, a proteção de branch só existe em repositórios públicos. A contrapartida é que todo o histórico fica visível.

**D26 · 2026-11-24 · Histórico publicado sem reescrita**
Os commits existentes vão para o repositório público como estão, com a identidade de autor original.
*Motivo:* escolha do autor. A verificação do histórico não encontrou segredos nos arquivos.

**D27 · 2026-11-24 · Licença GPL-3.0-or-later**
O código do Jarvis é distribuído sob a GPL, versão 3 ou posterior, no lugar da MIT prevista no início. O texto completo fica no arquivo `LICENSE`, na raiz.
*Motivo:* quem distribuir uma versão modificada precisa abrir o código também. A contrapartida é que o código não pode ser incorporado a um produto fechado distribuído a terceiros. Bibliotecas e modelos mantêm as próprias licenças.

### T04: Registrar decisões de arquitetura (ADR)

**D28 · 2026-11-24 · ADRs em `docs/adr/`, no formato de Nygard**
Cada decisão de arquitetura ganha um arquivo numerado com contexto, decisão e consequências. Um ADR aceito não é reescrito: se a decisão mudar, outro o substitui. Os primeiros tratam do [PC como central](adr/0001-pc-como-central.md) (0001), de [um servidor MCP por integração](adr/0002-um-servidor-mcp-por-integracao.md) (0002) e do [cliente separado do cérebro](adr/0003-cliente-separado-do-cerebro.md) (0003).
*Motivo:* preservar o raciocínio das decisões que custam caro para desfazer.

**D29 · 2026-11-24 · Começar só pelo PC, ligado 24 h**
As primeiras implementações são todas no computador, que fica ligado 24 h. O smartphone fica para depois. O PC tem uma RTX 4060 com 8 GB de VRAM.
*Motivo:* escolha do autor para a fase inicial. Com o PC sempre ligado, o processamento pesado pode contar com a GPU.

**D30 · 2026-11-24 · PC como central, Pi reavaliado na v1**
O cérebro, os servidores MCP e o cliente rodam no PC. O Raspberry Pi é reavaliado na v1, com medições. O raciocínio está no [ADR 0001](adr/0001-pc-como-central.md). Onde as decisões anteriores dizem que o cérebro vai para o Pi na v1 (D05, D22), passa a valer esta.
*Motivo:* com o PC ligado 24 h, o motivo principal para começar pelo Pi enfraqueceu.

**D31 · 2026-11-24 · LLM local com vLLM desde a v0**
O LLM roda na GPU do PC com vLLM desde a v0, e não só na v2.
*Motivo:* escolha do autor. A contrapartida é que o vLLM não roda direto no Windows e exige o WSL, e que os 8 GB de VRAM são divididos com a transcrição e com jogos.

**D32 · 2026-11-24 · API do Claude na v0, no lugar do vLLM**
Substitui a D31. Na v0, o cérebro usa a API do Claude, com o SDK oficial, e o LLM local volta para a v2. Só um módulo conhece o Claude: o resto do cérebro usa uma interface própria. O agente e o controle das ferramentas ficam no cérebro.
*Motivo:* o vLLM não roda direto no Windows e disputaria os 8 GB de VRAM com jogos. A contrapartida é o custo por uso, a dependência da internet e o envio do texto das conversas a um serviço externo.

**D33 · 2026-11-24 · Claude Haiku 5.5 como modelo inicial**
O modelo da v0 é o `claude-haiku-5-5`. Se ele errar a escolha das ferramentas, o próximo passo é testar o Sonnet ou o Opus.
*Motivo:* os comandos da v0 são simples, e o Haiku é o modelo atual mais barato.

**D34 · 2026-11-24 · Regras para o texto enviado à API do Claude**
O texto das conversas pode ser enviado à API do Claude na v0, com estas regras:
- o áudio não sai de casa, e a transcrição é local;
- nada é enviado antes da palavra de ativação;
- o cérebro envia só o necessário para cada pedido, e não o histórico inteiro;
- segredos e senhas nunca entram no texto;
- e-mails e agenda só são enviados depois de uma nova decisão, na v3.

*Motivo:* pela política consultada em 2026-11-24, a Anthropic não treina modelos com o conteúdo da API por padrão e o apaga em até 30 dias, com exceções, como conteúdo sinalizado por segurança (até 2 anos). As regras reduzem o que sai de casa.

### T05: Segredos em `.env` com `.env.example`

**D35 · 2026-11-24 · Um `.env` por processo, com `.env.example` versionado**
Cada programa tem o próprio `.env`, fora do git, e um `.env.example` só com os nomes, como em `cerebro/`.
*Motivo:* cada processo tem acesso só às próprias chaves, como prevê o [ADR 0002](adr/0002-um-servidor-mcp-por-integracao.md).

**D36 · 2026-11-24 · Leitura de segredos com `pydantic-settings`**
O código lê o `.env` com `pydantic-settings` e guarda as chaves como `SecretStr`. Entra com o primeiro código do cérebro.
*Motivo:* o programa falha logo ao iniciar se faltar uma chave, e a chave não aparece por engano em logs e mensagens.

**D37 · 2026-11-24 · Detecção de segredos em três camadas**
- No commit, o hook do gitleaks verifica o que está no stage.
- No CI, o job `lint` varre todo o histórico com o gitleaks.
- No GitHub, ficam ativos o Secret scanning e o Push protection.

*Motivo:* o hook do commit só olha o stage e pode ser pulado com `--no-verify`. Num teste, ele não acusou uma chave já commitada, e a varredura do histórico acusou.

**D38 · 2026-11-24 · Chave única do Jarvis, com limite de gasto, e revogação imediata se vazar**
O Jarvis usa uma chave de API só dele, com limite de gasto no Console. Se uma chave vazar, o primeiro passo é revogá-la, e só depois limpar o repositório.
*Motivo:* o repositório é público, e apagar a chave num commit seguinte não a remove do histórico.

## H02: Voz

**D39 · 2026-11-25 · O projeto passa a se chamar Ignis**
O nome muda no repositório, nos pacotes e na documentação. O prefixo importável da D09 passa de `jarvis_` para `ignis_`.
*Motivo:* escolha do autor.

**D40 · 2026-11-25 · Frase de ativação "Arise Ignis", com openWakeWord**
A ativação por voz usa a frase em inglês "Arise Ignis", no lugar de "hey Jarvis", com um modelo próprio treinado para o openWakeWord. Os pedidos continuam em português.
*Motivo:* os modelos prontos do openWakeWord são em inglês e não incluem essa frase. Uma frase em inglês evita treinar em português.

**D41 · 2026-11-25 · Captura contínua no lugar do push-to-talk**
A T06 passa a ser captura contínua do microfone, sem tecla. Continua valendo que nada é enviado antes da ativação (D17 e D34).
*Motivo:* a história H02 pede uso sem teclado.

### T06: Captura contínua do microfone

**D42 · 2026-11-25 · Como funciona a captura contínua**
- O cliente do PC mora em `clientes/pc/`, no pacote `ignis_pc`.
- A captura usa `sounddevice`, em 16 kHz e mono. Na memória, o áudio fica em float32, o formato do sherpa-onnx e do Whisper; os 16 bits valem para o envio ao cérebro.
- O microfone é escolhido pelo nome, com o padrão do Windows como reserva.
- Antes da ativação, só os últimos 2 s ficam na memória, descartados continuamente.
- A fala termina com 0,8 s de silêncio, valor inicial e configurável, com limite de 30 s.
- A escuta fica pausada enquanto o Ignis fala.
- Depois da resposta, o Ignis ouve por mais 5 s sem exigir nova ativação.
- O áudio nunca é gravado em disco, exceto em modo de depuração e fora do git.
- Há um modo mudo, para chamadas e jogos.
- Os testes usam áudio de arquivos e um microfone falso no CI.

*Motivo:* manter o uso sem teclado com o mínimo de áudio guardado. Os 5 s depois da resposta deixam a conversa natural, mas permitem que outra pessoa fale, o que a verificação de voz deve fechar.

**D43 · 2026-11-25 · sherpa-onnx para detectar a frase de ativação**
Substitui o openWakeWord da D40. A frase continua "Arise Ignis".
*Motivo:* o sherpa-onnx detecta a frase sem treino e usa a mesma versão no Windows e no Linux, e o modelo é Apache 2.0, segundo o autor. Num teste com voz sintética em inglês, acertou 6 de 6, sem falsos alarmes em 12 frases. Com uma voz em português lendo a frase, não acertou nenhuma, então a pronúncia precisa ser em inglês.

**D44 · 2026-11-25 · Só a frase na voz cadastrada ativa, e as palmas são opcionais**
As palmas deixam o Ignis atento, mas ele só responde à frase de ativação dita pela voz cadastrada, com ou sem palmas antes.
*Motivo:* escolha do autor. Sons parecidos com palmas não bastam para o Ignis responder.

**D45 · 2026-11-25 · Verificação de voz dentro da H02**
O Ignis só atende quem tem a voz cadastrada. A verificação fica no cérebro, antes da transcrição, e entra na H02, e não numa história posterior.
*Motivo:* escolha do autor. A verificação de voz não é uma senha: uma gravação pode enganá-la, então ações sensíveis continuam pedindo confirmação.

**D46 · 2026-11-25 · Frase de ativação "Ignis Arise"**
A frase passa de "Arise Ignis" (D40) para "Ignis Arise".
*Motivo:* no teste com a voz do autor, "Ignis Arise" foi reconhecida bem mais vezes: 11, 18 e 17, contra 5, 5 e 7, nas sensibilidades baixa, média e alta. O número de tentativas não foi registrado.

**D47 · 2026-11-25 · Detecção da frase em duas etapas, com sensibilidade média e iscas**
O cliente detecta "Ignis Arise" com o sherpa-onnx na sensibilidade média (limiar 0,1 e peso 2,0), configurável. Frases parecidas entram como iscas, para competir com a frase certa: "Igris Arise", "Iris Arise", "Ingrid Arise", "Enemies Arise" e "Agnes Arise". O cérebro confirma a ativação: a voz precisa ser a cadastrada e a transcrição precisa começar com "Ignis". As variações aceitas da transcrição são medidas na T07. Variações de pronúncia da frase ficam de fora por enquanto.
*Motivo:* no teste com a voz do autor e um headset, a sensibilidade média reconheceu 8 de 10 "Ignis Arise" e ativou 2 vezes em 10 "Igris Arise". As iscas não impediram essa confusão. A confirmação no cérebro reaproveita a transcrição que já é feita, sem custo extra. O teste deve ser refeito quando o headset for trocado.

**D48 · 2026-11-25 · "Ignis Arise" para acordar, "Ignis" para chamar e conversa sem nome logo depois**
- Com o PC bloqueado ou em repouso, a frase "Ignis Arise" acorda o Ignis.
- Com o PC em uso, basta começar o pedido com "Ignis".
- Logo depois de uma resposta, novos pedidos dispensam o nome por alguns segundos (D42).

Só vai para a API o que foi dito para o Ignis: a regra da D34 sobre a palavra de ativação passa a valer para a frase e para o nome.
*Motivo:* dizer a frase inteira a cada pedido cansa, e tratar toda fala como pedido mandaria conversas e chamadas para a API. "Ignis" sozinho confunde mais que a frase, mas a voz cadastrada e a confirmação no cérebro filtram (D45 e D47).

**D49 · 2026-11-25 · Repouso após 5 minutos sem uso**
O PC está em repouso depois de 5 minutos sem uso do mouse e do teclado. O valor é configurável. A suspensão do Windows não conta como repouso, porque nela o Ignis também para.
*Motivo:* escolha do autor.

**D50 · 2026-11-25 · Desbloqueio do Windows pela voz numa história futura**
Desbloquear o Windows com "Ignis Arise" é um objetivo, mas fica para uma história própria, com análise de riscos e um segundo fator.
*Motivo:* um programa comum não consegue desbloquear a tela de bloqueio: é preciso um *credential provider*, componente carregado pelo login do Windows. E a voz é fraca como senha, porque uma gravação poderia abrir a sessão inteira. Até lá, o desbloqueio fica com o Windows Hello.

**D51 · 2026-11-25 · Ignis em segundo plano, com interface própria**
O cliente do PC roda em segundo plano: inicia com o Windows, tem um ícone na bandeja, só permite uma instância e grava os logs em arquivo. O Ignis terá uma interface visual própria e interativa, desenhada numa história futura, assim como a escolha da tecnologia. O Ignis é um agente que controla várias funções do PC, cada uma como ferramenta de um servidor MCP, com confirmação para ações sensíveis.
*Motivo:* requisitos do produto definidos pelo autor.

**D52 · 2026-11-25 · Dois detectores sempre ligados, e o estado do PC decide qual vale**
O cliente tem dois detectores do sherpa-onnx, um para "Ignis Arise" e outro para "Ignis", cada um com as suas iscas (Igris, Iris e Agnes). Os dois recebem todo o áudio. Com o PC bloqueado ou em repouso, só a frase ativa; com ele em uso, a frase ou o nome. Depois de uma ativação, outras são ignoradas por 2 s.
*Motivo:* o sherpa-onnx 2.0.3 ignorou, num teste, as frases passadas a cada fluxo, e usou só as do arquivo de configuração. Os dois detectores juntos custam cerca de 3,5% de um núcleo. A pausa evita que "Ignis Arise" vire duas ativações, porque o detector do nome dispara no "Ignis" e o da frase logo depois.

**D53 · 2026-11-25 · Modelo completo em `%LOCALAPPDATA%\Ignis\modelos`, conferido por SHA-256**
O cliente usa o modelo completo do detector, e não o compactado (int8). O comando `ignis-pc baixar-modelos` baixa o pacote do GitHub, confere o SHA-256 e extrai só os arquivos necessários, pelo nome, em `%LOCALAPPDATA%\Ignis\modelos`. A variável `IGNIS_MODELOS` muda esse lugar.
*Motivo:* com voz sintética, o modelo completo acertou 12 de 12 chamadas pelo nome e o compactado, 9 de 12, com a mesma CPU. A conferência recusa um pacote alterado, e extrair pelo nome impede que um pacote malicioso grave fora da pasta. O `%LOCALAPPDATA%` é onde um programa de segundo plano guarda os seus dados.

**D54 · 2026-11-25 · Estado do PC lido do Windows, com o bloqueio como padrão na dúvida**
O módulo `sessao.py` lê o bloqueio com `WTSQuerySessionInformationW` e o tempo sem uso com `GetLastInputInfo`. Se o Windows não responder, a sessão é tratada como bloqueada.
*Motivo:* na dúvida, exigir "Ignis Arise" é o lado seguro do erro. Só mouse e teclado contam como uso: jogando com controle, o PC entra em repouso depois de 5 minutos.

**D55 · 2026-11-25 · Testes com o modelo real só onde ele foi baixado**
No CI, os testes usam detectores e estados falsos. Os testes que carregam o modelo real são pulados quando ele não está baixado.
*Motivo:* evita baixar 17 MB a cada execução do CI e guardar áudios de teste no repositório.

**D56 · 2026-11-25 · Silero VAD para saber se há fala**
O cliente usa o Silero VAD pelo sherpa-onnx, com limiar 0,5. O modelo, de 0,6 MB e licença MIT, é baixado pelo mesmo `ignis-pc baixar-modelos` e conferido pelo SHA-256.
*Motivo:* o sherpa-onnx já faz parte do cliente, e o detector custa cerca de 0,5% de um núcleo durante um pedido.

**D57 · 2026-11-25 · Fim do pedido pelo primeiro trecho de fala depois do chamado**
O detector de voz é reiniciado no chamado e só funciona durante o pedido. O pedido termina no primeiro trecho de fala concluído depois disso, ou seja, após 0,8 s de silêncio (D42). Se ninguém falar em 3 s, o resultado é "chamou sem pedir". O limite é de 30 s.
*Motivo:* reiniciar no chamado faz a fala do próprio nome não contar, então uma pausa para pensar depois de "Ignis" não encerra o pedido. Fora de um pedido, o detector não gasta CPU, e o contador de amostras do sherpa-onnx, de 32 bits, que estouraria em cerca de 37 h de áudio contínuo, é zerado a cada pedido. Limitações medidas com voz sintética: uma pausa de 1 s no meio do pedido o encerra, e o começo brusco de um ruído pode parecer fala e encerrá-lo antes da hora.

**D58 · 2026-11-25 · Meta de latência contada a partir da percepção do fim da fala**
A meta de menos de 1 s passa a ser contada do momento em que o Ignis percebe o fim da fala até o início da resposta. Antes disso, há o tempo para perceber o fim: os 0,8 s de silêncio da D42.
*Motivo:* com voz sintética, só perceber o fim levou de 0,9 a 1,0 s. A meta antiga, contada do fim real da fala, não seria alcançável com 0,8 s de silêncio.

**D59 · 2026-11-25 · Máquina de estados da escuta**
O cliente fica sempre em um destes estados: esperando, ouvindo o pedido, conversa ou mudo. O que sai dele são eventos: chamado, pedido (com o áudio) e chamado sem pedido. O áudio do pedido tem os 2 s anteriores ao chamado, com a frase, mais tudo até o fim. Depois de cada pedido, a conversa fica aberta por 5 s, e um novo pedido dispensa o nome. Enquanto a T09 não existir, a conversa começa logo após o pedido; depois, passará a começar quando o Ignis terminar de responder. Os detectores de frase continuam recebendo o áudio durante o pedido, mas um novo chamado só vale quando o cliente está esperando.
*Motivo:* juntar as peças num lugar só, testável sem microfone, com o comportamento da D48.

**D60 · 2026-11-25 · "Ignis Arise" com o PC em uso promove o chamado**
Com o PC em uso, o detector do nome dispara no "Ignis" de "Ignis Arise". Se o detector da frase confirmar logo depois, o chamado passa a ser pela frase e o acompanhamento do pedido recomeça, sem contar o "Arise".
*Motivo:* num teste com voz sintética, "Ignis Arise" dito sozinho com o PC em uso virava um pedido com a palavra "Arise". Quando o pedido vem emendado na frase, o detector da frase pode não disparar, e o pedido sai marcado como chamado pelo nome, com o áudio completo.

**D61 · 2026-11-25 · Comando `ignis-pc escutar`, com modo de depuração**
O comando abre o microfone e mostra no terminal cada chamado, cada pedido e quanto o Ignis demorou para perceber o fim da fala. Com `--depurar`, cada pedido é salvo como WAV em `%LOCALAPPDATA%\Ignis\depuracao`, fora do git. Ainda não envia nada ao cérebro.
*Motivo:* testar a escuta com o microfone real antes da T09, e juntar gravações reais para testar a transcrição na T07. Os WAVs guardam a voz em disco, por isso o modo vem desligado.

### T07: Transcrição com faster-whisper em PT-BR, medindo o tempo

**D62 · 2026-11-25 · Whisper large-v3-turbo compactado, na GPU, com a dica "Ignis"**
O cérebro transcreve com o faster-whisper e o modelo large-v3-turbo em `int8_float16`, na GPU: português, a dica "Ignis", sem histórico entre pedidos e sem o filtro de voz do Whisper. O modelo é aquecido ao carregar. Ele vem do repositório `dropbox-dash/faster-whisper-large-v3-turbo` (licença MIT), fixado num commit, e cada arquivo é conferido pelo SHA-256. O comando `ignis-cerebro baixar-modelos` o guarda em `%LOCALAPPDATA%\Ignis\modelos`.
*Motivo:* com voz sintética, levou cerca de 220 ms por pedido e 1,1 GB de memória de vídeo. Sem a dica, escreveu "Igness" e "Ignace" no lugar de "Ignis"; com ela, sempre "Ignis". O modelo small apagou o nome do texto, e na CPU o turbo levou 8,5 s. A primeira transcrição leva quase 1 s, por isso o aquecimento.

**D63 · 2026-11-25 · Sem GPU livre, o Ignis avisa e não transcreve**
O cérebro não usa a CPU como reserva. Um monitor lê a GPU a cada 0,5 s e a considera ocupada quando o uso médio dos últimos 5 s passa de 60% ou quando sobram menos de 300 MB de memória de vídeo. Nesses casos, o cérebro avisa e não transcreve, para não disputar com um jogo. As leituras feitas enquanto o próprio Ignis transcreve são descartadas. O comando `ignis-cerebro gpu` mostra o uso para calibrar o limite.
*Motivo:* escolha do autor. Na CPU, o modelo pequeno apaga o nome do texto, o que impediria a conferência do chamado (D64), e o turbo é lento demais. O Windows não informa o uso da GPU por programa, por isso o uso total é medido e o do Ignis é descontado. O modelo continua ocupando 1,1 GB de memória de vídeo enquanto o cérebro está aberto, mesmo durante um jogo.

**D64 · 2026-11-25 · Conferência do chamado pelo texto**
Nos pedidos que começaram com um chamado, o cérebro procura "Ignis" (ou as variantes "Igness", "Ignes" e "Ignace") nas 4 primeiras palavras da transcrição, descarta o que vem antes e remove o "Arise", se houver. Se o nome não aparecer, o pedido é descartado e nada vai para a API. Pedidos feitos na conversa (D48) não passam pela conferência. Nos WAVs do modo de depuração, o nome do arquivo termina com a origem do pedido: `_frase`, `_nome` ou `_conversa`.
*Motivo:* num teste de ponta a ponta, o cliente confundiu "igreja nova" com "Ignis", e a conferência barrou o pedido. O que vem antes do nome pode ser o fim de outra frase, porque o áudio inclui os 2 s anteriores ao chamado.

**D65 · 2026-11-25 · Bibliotecas da NVIDIA num grupo `gpu`, fora do CI**
As bibliotecas cuBLAS e cuDNN da NVIDIA ficam no grupo de dependências `gpu` da raiz, instalado por padrão pelo `uv sync`. O CI o desliga com `UV_NO_GROUP=gpu`, e os testes que precisam da GPU são pulados lá. O `pyproject.toml` da raiz declara os sistemas em que tudo precisa ser instalável: Windows x64 e Linux x64.
*Motivo:* as bibliotecas passam de 1 GB e seriam baixadas a cada execução do CI. Sem declarar os sistemas, o uv escolheu uma versão do cuBLAS que só existe para Linux. Fica para a v1: no Linux (Raspberry Pi ou Docker), as bibliotecas da NVIDIA são encontradas de outro jeito.

### T08: Integrar o Kokoro TTS com voz em PT-BR

**D66 · 2026-11-25 · Voz `bm_daniel` do Kokoro**
O Ignis fala com a voz `bm_daniel`, masculina e britânica, do Kokoro. Ela é configurável.
*Motivo:* escolha do autor, depois de ouvir as 54 vozes do Kokoro. As três vozes brasileiras, as misturas de vozes e os efeitos para deixar a voz mais grave não agradaram. Uma voz original, comprada (ElevenLabs) ou criada a partir da voz do autor (KVoiceWalk), fica para depois.

**D67 · 2026-11-25 · O Ignis responde no idioma do pedido**
Pedidos em português são respondidos em português, e pedidos em inglês, em inglês. O Whisper detecta o idioma, restrito a português ou inglês. Se detectar outro, transcreve de novo no mais provável dos dois. A voz `bm_daniel` lê o inglês com sotaque britânico e o português com o sotaque dela.
*Motivo:* escolha do autor, que é bilíngue. Num teste com voz sintética, a detecção acertou 12 de 12 pedidos, inclusive os em português que começam com o "Ignis" em inglês e respostas curtas como "sim" e "okay". O custo é uma passada a mais do Whisper pelo áudio: a transcrição subiu de cerca de 220 ms para 400 a 650 ms.

**D68 · 2026-11-25 · Kokoro na CPU, frase por frase, com o texto preparado para a fala**
A voz é gerada pelo kokoro-onnx com o modelo completo do Kokoro, na CPU. O modelo vem da release `model-files-v1.1` do kokoro-onnx, conferido pelos SHA-256 publicados pelo autor, e fica em `%LOCALAPPDATA%\Ignis\modelos`. A resposta é dividida em frases, e frases curtas demais se juntam à seguinte. Antes da síntese, o texto é preparado: valores em reais, horários como "14h30" e, em português, nomes como "Ignis" e "Spotify" são reescritos como devem soar. O comando `ignis-cerebro falar` fala um texto para testes.
*Motivo:* na CPU, a GPU fica livre para o Whisper e para os jogos, e o Kokoro gerou a fala cerca de 5 vezes mais rápido do que ela dura. O modelo compactado (int8) foi 8 vezes mais lento. Frase por frase, a primeira fica pronta em 0,4 a 0,8 s, e não depois do texto inteiro. O espeak-ng, que converte o texto em sons, lia "R$" como "real dólar" e "14h30" como "quatorze agá trinta". Somando a transcrição e a primeira frase, a meta de 1 s (D58) já fica apertada antes do LLM; a T10 mede o tempo de cada etapa.
