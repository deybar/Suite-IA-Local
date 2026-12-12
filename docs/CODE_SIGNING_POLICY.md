# Code Signing Policy — Suite IA Local

This document describes the public Code Signing Policy for the **Suite IA Local** Open Source ecosystem maintained by **Deybar Mora Segura (`@deybar`)**, prepared for Windows binary distribution and SignPath Foundation application review.

## 1. Free Code Signing Acknowledgment
- **Target Status:** Application submitted / pending approval with SignPath Foundation.
- **Public Attribution Notice (to display in portal & README once active):**
  > *Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).*

## 2. Repositories Covered (All MIT Licensed)
- Hub, Modular Installer & Session Viewer: https://github.com/deybar/Suite-IA-Local
- Widget Lanzador Apps IA: https://github.com/deybar/WidgetLanzadorAppsIA
- Asistente de Reunión: https://github.com/deybar/AsistenteDeReunion
- Traductor de Audio: https://github.com/deybar/TraductorAudio
- Traductor Local (Texto): https://github.com/deybar/TraductorLocal

## 3. Team Roles and Governance
- **Approvers & Release Maintainers:** `@deybar` (Repository Owner / `CODEOWNERS`).
- **Branch Protection (`main`):** Direct pushes and direct commits to `main` are strictly prohibited. All releases require Pull Requests from `develop` with passing automated CI checks, privacy/security guards (`GitGuardian` + `security_precommit_check.py`), and explicit review approval.

## 4. Build Provenance & Integrity
- Every distributed Windows binary (`.exe`, `-Setup-*.exe`, `-win64-portable.zip`) is built **exclusively inside clean GitHub Actions runners (`windows-latest`)** from immutable tagged commits (`vX.Y.Z`) on `main` via `.github/workflows/release-windows.yml`.
- All artifacts publish cryptographic hashes in `SHA256SUMS.txt` alongside Windows `VERSIONINFO` metadata.

## 5. Privacy Policy
**Suite IA Local** processes audio, meeting recordings, speech recognition, diarization, and text translation **100% locally on the user's device**.
- The software does **not** transmit audio, transcripts, keystrokes, documents, or telemetry to external servers.
- Network requests occur **exclusively** when the user explicitly triggers an update/download of release binaries from GitHub Releases or downloads optional local AI models (Faster-Whisper, CTranslate2/ArgosTranslate, CAM++ ONNX) via `--prepare-models` or first model initialization.
