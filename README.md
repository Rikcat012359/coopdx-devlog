# coopdx-devlog

`DevLog.exe` mostra os dados do sm64coopdx em tempo real e deixa você alterar valores para testar mecânicas.
O exe **não contém mecânicas**: tudo vem deste repositório.

| Arquivo | Para que serve |
|---|---|
| `data/mechanics.json` | descrição, limites e presets das variáveis (o exe baixa ao abrir) |
| `data/manifest.json` | lista dos arquivos do mod que o exe copia para a pasta `mods` |
| `mod/main.lua` | ponte jogo ⇄ exe (raramente muda) |
| `mod/mechanics.lua` | **suas mecânicas** — edite aqui |
| `app/devlog.py` | código do exe (só muda se quiser mudar o programa) |

## Uso
1. Baixe `DevLog.exe` em **Releases → latest** (o GitHub Actions gera sozinho).
2. Abra o exe → **Sincronizar mod** (copia o mod para `%appdata%/sm64coopdx/mods/devlog-bridge`).
3. Abra o sm64coopdx com o mod ligado. A tabela enche sozinha.
4. Duplo clique num valor para alterar, ou escolha um **preset**.

## Editar mecânicas sem mexer no exe
- Mudou valores/limites/presets em `data/mechanics.json` → **Recarregar do site** no exe.
- Mudou a lógica em `mod/mechanics.lua` → **Sincronizar mod** e reinicie o jogo.
- Variáveis novas: `devlog_var("nome", padrão)` em `mod/mechanics.lua`; leia como `DEV.nome`.
- Importante: **você precisa ser o host** (ou jogar solo) com o mod ativado no menu Mods. Quem entra no servidor de outra pessoa só roda os mods do host.
- Digite `/devlog` no chat do jogo para ver se a ponte está funcionando.

O GitHub demora uns minutos para atualizar arquivos "raw". Outro repositório? Crie `devlog_config.json` ao lado do exe: `{"base_url": "https://raw.githubusercontent.com/USUARIO/REPO/main/"}`.

> Protótipo: o formato do `.sav` do `mod_storage` ainda precisa ser confirmado em jogo (botão **Arquivo bruto** ajuda).
