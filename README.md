<div align="center">

# Tomô? 🌷

### Lembretes de medicamentos com carinho.

**Seu cuidado de hoje, sem culpa e sem complicação.**

[![Feito com Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Flet](https://img.shields.io/badge/Flet-0.24+-02569B?logo=flutter&logoColor=white)](https://flet.dev)
[![Licença: MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow)]()

</div>

---

## O que é o Tomô?

O **Tomô?** é um aplicativo que ajuda você a lembrar dos seus medicamentos
— com gentileza, sem cobranças e sem julgamentos.

Feito para quem convive com rotinas de medicação: pessoas com condições
crônicas, idosos, cuidadores e qualquer pessoa que já esqueceu uma dose
na correria do dia.

## ✨ Princípios

- 🌱 **Gentileza antes de tudo.** Nada de rankings, streaks ou mensagens
  que façam você se sentir culpado por não conseguir cumprir a rotina.
- 🔒 **Seus dados são seus.** Armazenamento local por padrão. Nada sai
  do seu celular sem você escolher.
- ♿ **Acessibilidade de verdade.** Fonte ajustável, alto contraste,
  leitores de tela e navegação por teclado.
- 💚 **Feito com carinho.** Cores suaves, ilustrações por período do dia
  e pequenas comemorações quando você confirma uma dose.

## 📱 Telas

| Tela | O que faz |
|---|---|
| **Início** | Saudação dinâmica, progresso do dia e próximos horários |
| **Histórico** | Registros por dia, semana e mês — com busca |
| **Meu progresso** | Gráficos e calendário da sua rotina |
| **Perfil** | Dados, notificações, acessibilidade e privacidade |

*(screenshots em breve)*

## 🛠️ Tecnologia

- **Python 3.11+**
- **Flet** (UI Flutter por baixo)
- **SQLite** para armazenamento local (planejado)
- **Ruff** + **pytest** para qualidade

## 🚀 Rodar localmente

```bash
git clone git@github.com:SEU_USUARIO/tomo.git
cd tomo
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
flet run src/tomo/main.py
```
🗺️ Roadmap

    ☑

    Definição de navegação e telas
    □

    Esqueleto das 4 telas principais em Flet
    □

    Cadastro e edição de medicamentos
    □

    Confirmação de dose e histórico
    □

    Notificações locais (Android/iOS)
    □

    Gráficos na tela Meu progresso
    □

    Build para Android (APK)
    □

    Build para iOS

🤝 Como contribuir

Abre uma issue, manda um PR, ou só deixa uma ⭐ se o projeto
fizer sentido pra você. Toda ajuda é bem-vinda.
📄 Licença

MIT — use, modifique e compartilhe.


### `docs/DESIGN.md`

Cole **exatamente** o documento que você escreveu (estrutura de navegação, as 4 telas, os mockups em ASCII). Ele vira a fonte da verdade do design. Isso é ouro para o repositório.

### `src/tomo/main.py` — esqueleto mínimo

```python
"""Entrypoint do app Tomô?."""
import flet as ft

from tomo.app import TomoApp


def run() -> None:
    ft.app(target=TomoApp().build)


if __name__ == "__main__":
    run()
```