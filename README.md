# Citron Reborn 🍋

A versão definitiva do Citron — emulador de Nintendo Switch para Android
focado em GPUs **Mali** (alvo principal: **Mali-G610**, 8 GB de RAM),
com meta de rodar **Pokémon Sword a 30 FPS** de forma estável.

## Como este fork funciona

Este repositório é leve de propósito: ele guarda os **patches do Citron
Reborn** e o workflow de build. A cada push, o GitHub Actions:

1. Clona a base pública **Lemon v2.1.0** (commit fixo `ea9941d`);
2. Aplica `patches/apply_citron_reborn.py`;
3. Compila o APK arm64 e publica em **Releases**.

## O que os patches mudam

- **Identidade**: nome Citron Reborn, `applicationId`
  `dev.citronreborn.emulator`, link de código-fonte apontando para este repo.
- **Perfil Mali-G610 por padrão** (os valores do modo Speed da base viram o
  padrão de instalação nova):
  - Resolução interna **0,75x** com filtro bilinear;
  - Precisão de GPU **baixa**;
  - **Shaders assíncronos** ligados (menos travadinhas compilando);
  - Frame pacing mirando **30 FPS**;
  - Mantidos da base: modo handheld, Vulkan, cache de shaders em disco e a
    **conversão de texturas BCn para ASTC/EAC na GPU** — o caminho que faz
    jogos Switch renderizarem em Mali, que não amostra BCn nativamente.
- **Sem phone-home**: verificador de atualização desligado.
- **Lemon Online e Lemon Cheater removidos** da interface e neutralizados
  no código (nunca alcançam serviço nenhum).

## Créditos e licença

Citron Reborn é um fork do **[Lemon](https://github.com/Ghael-V/Lemon-Project)**
(Team Lemon: Ghael, Seak, Sidgey, BitRanger e rcssf), que por sua vez se
apoia no trabalho da comunidade de emulação open-source — yuzu, Eden,
Ryujinx, Sudachi, Citron, Torzu, Suyu e Ryubing. Todos os créditos originais
são preservados no código e na tela "Sobre" do app.

Licença: **GPL-3.0-or-later** (veja `LICENSE`).

## Aviso

Este projeto **não** inclui ROMs, `prod.keys`, `title.keys` nem firmware.
Você precisa fornecer sua própria cópia dos jogos e arquivos do seu console.
Não é afiliado à Nintendo.
