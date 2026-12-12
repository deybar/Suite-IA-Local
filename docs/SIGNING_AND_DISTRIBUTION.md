# Guía Práctica: Firma Digital Gratuita, Eliminación de SmartScreen y Distribución (`Suite IA Local`)

Esta guía contiene todo lo necesario para eliminar la advertencia azul de **Microsoft Defender SmartScreen** (*"Windows protegió su PC"*) en `SuiteIALocal-Installer.exe` y en las apps de la Suite sin pagar certificados comerciales costosos.

---

## Opción 1 (Recomendada · Gratis Open Source): SignPath Foundation

[SignPath Foundation](https://signpath.org/) otorga certificados de firma digital **Authenticode gratuitos** a proyectos de código abierto aprobados, integrados directamente en GitHub Actions.

### Requisitos ya cumplidos en este ecosistema
- Repositorios públicos en GitHub bajo licencia **MIT** (`LICENSE` añadido en los 5 repositorios).
- Política pública de firma y privacidad publicada en [`docs/CODE_SIGNING_POLICY.md`](./CODE_SIGNING_POLICY.md).
- Binarios compilados exclusivamente en GitHub Actions (`release-windows.yml`) desde tags semánticos sobre `main` protegida.

### Pasos para enviar la solicitud
1. Ingresa a: **https://signpath.org/projects/submit/**
2. Completa el formulario con estos datos listos para copiar:
   - **Project name:** `Suite IA Local`
   - **Project homepage:** `https://deybar.github.io/Suite-IA-Local/`
   - **Source repositories:**
     - `https://github.com/deybar/Suite-IA-Local`
     - `https://github.com/deybar/WidgetLanzadorAppsIA`
     - `https://github.com/deybar/AsistenteDeReunion`
     - `https://github.com/deybar/TraductorAudio`
     - `https://github.com/deybar/TraductorLocal`
   - **Open Source License:** `MIT`
   - **Code Signing Policy URL:** `https://github.com/deybar/Suite-IA-Local/blob/main/docs/CODE_SIGNING_POLICY.md`
   - **Project description:**
     > Modular 100% offline desktop AI productivity suite for Windows (PyQt6 + Faster-Whisper + CTranslate2 + CAM++). Performs live meeting recording/diarization, speech subtitles, and text translation locally on the user's PC with zero cloud telemetry.
   - **Build system:** `GitHub Actions (windows-latest)` — `.github/workflows/release-windows.yml`
3. Una vez aprobado:
   - Vincula tu organización/usuario GitHub en SignPath (`App` → `GitHub` → `SignPath Connector`).
   - Guarda los secretos en GitHub (`SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_SIGNING_POLICY_SLUG`, `SIGNPATH_API_TOKEN` o OIDC).
   - Agrega el paso oficial en `.github/workflows/release-windows.yml` justo antes de publicar en Releases:
     ```yaml
     - name: Firmar binarios con SignPath Foundation
       if: startsWith(github.ref, 'refs/tags/v')
       uses: signpath/github-action-submit-signing-request@v2
       with:
         api-token: ${{ secrets.SIGNPATH_API_TOKEN }}
         organization-id: ${{ secrets.SIGNPATH_ORGANIZATION_ID }}
         project-slug: ${{ secrets.SIGNPATH_PROJECT_SLUG }}
         signing-policy-slug: release-signing
         github-artifact-id: ${{ steps.upload_unsigned.outputs.artifact-id }}
         wait-for-completion: true
         output-artifact-directory: dist-signed
     ```
   - Activa el reconocimiento visible en `README.md` y `docs/index.html`.

---

## Opción 2 (Gratis): Publicación en `winget` (`microsoft/winget-pkgs`)

Publicar la Suite en el gestor oficial **Windows Package Manager (`winget`)** permite instalar sin descargas manuales ni alertas del navegador (*Mark-of-the-Web*):

```powershell
winget install deybar.SuiteIALocal
```

### Pasos para publicar el manifiesto en `winget-pkgs`
1. Instala la herramienta oficial de Microsoft:
   ```powershell
   winget install Microsoft.WingetCreate
   ```
2. Genera automáticamente el manifiesto apuntando al `.exe` del release estable (por ejemplo `v2.0.1`):
   ```powershell
   wingetcreate new https://github.com/deybar/Suite-IA-Local/releases/download/v2.0.1/SuiteIALocal-Installer.exe
   ```
3. Datos sugeridos cuando `wingetcreate` te los pida:
   - **PackageIdentifier:** `deybar.SuiteIALocal`
   - **Publisher:** `Deybar Mora Segura`
   - **PackageName:** `Suite IA Local`
   - **License:** `MIT`
   - **InstallerType:** `portable` (para `SuiteIALocal-Installer.exe`) o `inno` (para los `*-Setup-*.exe`).
4. Envía el Pull Request a `microsoft/winget-pkgs` con `wingetcreate submit`. La validación automática de Microsoft revisa hashes SHA-256 y reputación antes de aprobarlo.

---

## Opción 3 (Gratis inmediata por cada Release): Microsoft Security Intelligence

Mientras se aprueba SignPath, envía el instalador recién liberado para que Microsoft lo analice y reduzca falsos positivos heurísticos:

1. Entra a: **https://www.microsoft.com/en-us/wdsi/filesubmission**
2. Selecciona **Software developer** → **Microsoft Defender SmartScreen** (y si aplica, Microsoft Defender Antivirus).
3. Adjunta `SuiteIALocal-Installer.exe` de la versión publicada (`vX.Y.Z`) e indica que es código limpio compilado en GitHub Actions con PyInstaller (`VERSIONINFO` embebido).
4. En **Windows Defender / VirusTotal**, puedes comprobar previamente el reporte del hash publicado en `SHA256SUMS.txt`.

---

## Opción 4 (Comercial · Confianza Inmediata desde el Día 1): Azure Trusted Signing

Si en algún momento necesitas distribución empresarial masiva sin esperar reputación:
- Servicio: **Microsoft Azure Trusted Signing** (~USD `$9.99/mes`, validación de identidad individual/empresarial directa con Microsoft).
- Ventaja principal: **elimina la pantalla azul de SmartScreen inmediatamente en todas las PCs Windows** sin tokens físicos USB ni certificados EV de USD $300–$500/año.
