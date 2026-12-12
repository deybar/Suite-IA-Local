# Suite IA Local — Ecosistema de Productividad 100% Privado en tu PC

[![GitHub Pages](https://img.shields.io/badge/Portal_Web-GitHub_Pages-38bdf8?style=for-the-badge&logo=github)](https://deybar.github.io/Suite-IA-Local/)
[![Privacidad](https://img.shields.io/badge/Privacidad-100%25_Offline_%C2%B7_Sin_Nube-10b981?style=for-the-badge)](https://deybar.github.io/Suite-IA-Local/)
[![GitFlow](https://img.shields.io/badge/Workflow-GitFlow_%2B_PRs-1e40af?style=for-the-badge&logo=git)](./CONTRIBUTING.md)

**Suite IA Local** reúne 5 herramientas modulares de Inteligencia Artificial para Windows (PyQt6 + **CAM++** + **Faster-Whisper** + **CTranslate2**) diseñadas bajo una promesa simple: **calidad de nivel cloud con soberanía absoluta de tus datos**. Ningún audio, reunión o documento confidencial sale de tu equipo.

> **Portal oficial del ecosistema:** https://deybar.github.io/Suite-IA-Local/
> **Tablero Kanban & Roadmap (GitHub Project):** https://github.com/users/deybar/projects/8

---

## Descargas Oficiales (Windows 10/11 · Sin permisos de Administrador)

| Paquete | Rol en el Ecosistema | Versión | Descarga Directa (GitHub Releases) |
| :--- | :--- | :--- | :--- |
| **Instalador Modular (`SuiteIALocal-Installer.exe`)** | Instala la Suite completa o módulos individuales con verificación SHA-256 e inicialización opcional de modelos (`--prepare-models`) | `v2.0.1` | [Descargar `.exe`](https://github.com/deybar/Suite-IA-Local/releases/latest/download/SuiteIALocal-Installer.exe) · [Releases](https://github.com/deybar/Suite-IA-Local/releases/latest) |
| **Widget Lanzador Apps IA** | Orquestador flotante multi-monitor, atajo global, cierre IPC y lanzador unificado `.exe` | `v2.0.1` | [Portable `.zip`](https://github.com/deybar/WidgetLanzadorAppsIA/releases/latest/download/WidgetLanzadorAppsIA-win64-portable.zip) · [Repo](https://github.com/deybar/WidgetLanzadorAppsIA) |
| **Asistente de Reunión** | Grabación dual, diarización neuronal `CAM++`, modo incógnito, vista miniatura, `.flac`/`.opus` y minutas Markdown | `v2.0.1` | [Portable `.zip`](https://github.com/deybar/AsistenteDeReunion/releases/latest/download/AsistenteDeReunion-win64-portable.zip) · [Repo](https://github.com/deybar/AsistenteDeReunion) |
| **Traductor de Audio** | Subtítulos `EN → ES` en vivo (`Faster-Whisper`), diarización `CAM++` y timeline `.json` sincronizado | `v2.0.1` | [Portable `.zip`](https://github.com/deybar/TraductorAudio/releases/latest/download/TraductorAudio-win64-portable.zip) · [Repo](https://github.com/deybar/TraductorAudio) |
| **Traductor Local (Texto)** | Traducción bidireccional `EN ↔ ES` (`CTranslate2`), Markdown/`CF_HTML`, glosario e historial `.md` | `v2.0.1` | [Portable `.zip`](https://github.com/deybar/TraductorLocal/releases/latest/download/TraductorLocal-win64-portable.zip) · [Repo](https://github.com/deybar/TraductorLocal) |
| **Visor Unificado de Sesiones** | Explorador PyQt6 + `QtMultimedia` con *click-to-seek* sobre audio y actas Markdown/`.json` | `v2.0.1` | [Portable `.zip`](https://github.com/deybar/Suite-IA-Local/releases/latest/download/VisorSesiones-win64-portable.zip) · [`viewer/`](./viewer/session_viewer.py) |

Todos los paquetes se instalan en `%LOCALAPPDATA%\SuiteIALocal` (sin UAC) e incluyen `SHA256SUMS.txt` para validación criptográfica local.

---

## Flujo de Trabajo en Producción (GitFlow)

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

---

## Licencia, Seguridad y Firma Digital Windows

- **Licencia Open Source:** [MIT](./LICENSE) en los 5 repositorios del ecosistema.
- **Política de Firma de Código y Privacidad:** [`docs/CODE_SIGNING_POLICY.md`](./docs/CODE_SIGNING_POLICY.md).
- **Guía de Firma Gratuita (SignPath Foundation / `winget` / Microsoft WDSI):** [`docs/SIGNING_AND_DISTRIBUTION.md`](./docs/SIGNING_AND_DISTRIBUTION.md).

