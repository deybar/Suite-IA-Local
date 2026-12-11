# ⚡ Suite IA Local — Macro-Proyecto de Productividad 100% Offline

[![GitHub Pages](https://img.shields.io/badge/Portal_Web-GitHub_Pages-38bdf8?style=for-the-badge&logo=github)](https://deybar.github.io/Suite-IA-Local/)
[![License](https://img.shields.io/badge/Privacidad-100%25_Offline-10b981?style=for-the-badge)](https://deybar.github.io/Suite-IA-Local/)
[![GitFlow](https://img.shields.io/badge/Workflow-GitFlow_%2B_PRs-a855f7?style=for-the-badge&logo=git)](./CONTRIBUTING.md)

**Suite IA Local** es un ecosistema modular de herramientas de escritorio para Windows (PyQt6 + Faster-Whisper + CTranslate2) que operan **100% en CPU local sin nube ni APIs externas**, coordinadas mediante IPC (Named Pipes de Windows) y un lanzador flotante unificado.

> 🌐 **Portal oficial del macro-proyecto:** https://deybar.github.io/Suite-IA-Local/
> 📋 **Tablero Kanban & Roadmap (GitHub Project):** https://github.com/users/deybar/projects/8

---

## 🧩 Repositorios que integran la Suite

| Aplicación | Repositorio | Rol en el Ecosistema | Versión |
| :--- | :--- | :--- | :--- |
| **Lanzador Suite IA** | [deybar/WidgetLanzadorAppsIA](https://github.com/deybar/WidgetLanzadorAppsIA) | Orquestador flotante multi-monitor, atajo global, cierre IPC y lanzador `.exe` | `v2.0.0-dev` |
| **Traductor de Audio** | [deybar/TraductorAudio](https://github.com/deybar/TraductorAudio) | Subtítulos EN→ES, timeline `.json` sincronizado, `CAM++`, glosario e instalador `.exe` | `v2.0.0-dev` |
| **Asistente de Reunión** | [deybar/AsistenteDeReunion](https://github.com/deybar/AsistenteDeReunion) | HUD Zen, renombrado de participantes, `.flac`/`.opus`, `CAM++` e instalador `.exe` | `v2.0.0-dev` |
| **Traductor de Texto** | [deybar/TraductorLocal](https://github.com/deybar/TraductorLocal) | Traducción EN↔ES Markdown/`CF_HTML`, historial `.md`, atajo global e instalador `.exe` | `v2.0.0-dev` |
| **Visor Unificado de Sesiones** | [`viewer/session_viewer.py`](./viewer/session_viewer.py) | Explorador PyQt6 + `QtMultimedia` con *click-to-seek* y actas `.md` | `v2.0.0-dev` |
| **Instalador Modular Windows** | [`installer/suite_installer.py`](./installer/suite_installer.py) | `SuiteIALocal-Installer.exe`: instala Suite completa o apps individuales sin Admin | `v2.0.0-dev` |

> 📦 **Instalación en Windows (GitHub Releases):** descarga `SuiteIALocal-Installer.exe` desde [Releases](https://github.com/deybar/Suite-IA-Local/releases/latest) o el paquete individual de cada repositorio (`%LOCALAPPDATA%\SuiteIALocal`, sin permisos de Administrador).

---

## 🌿 Flujo de Trabajo en Producción (GitFlow)

Este macro-proyecto utiliza **GitFlow con Pull Requests obligatorios hacia `main`**:

```text
main        ──●─────────────────────●──────────────  (Producción estable / Releases vX.Y.Z)
               \                   / (PR + revisión)
develop         ●──●────●────●────●────────────────  (Integración continua)
                    \      /
feature/xxx          ●────●                          (Nuevas funcionalidades)
fix/yyy                   ●──●                       (Corrección de bugs)
```

Consulta la guía paso a paso en [CONTRIBUTING.md](./CONTRIBUTING.md) para crear ramas `feature/*`, `fix/*`, abrir Pull Requests y mantener sincronizados los repositorios de la suite.
