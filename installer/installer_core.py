"""
Motor híbrido de instalación y gestión modular para Suite IA Local en Windows
(%LOCALAPPDATA%\\SuiteIALocal, sin requerir permisos de Administrador).

Soporta:
- Instalación individual o de la Suite completa desde GitHub Releases (.zip portables)
  o desde una carpeta local (--local-dist) para compilaciones y pruebas offline.
- Verificación criptográfica SHA-256 mediante SHA256SUMS.txt.
- Accesos directos en Menú Inicio / Escritorio y registro HKCU para Desinstalar en Windows.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

APP_VERSION = "2.0.0"

SUITE_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "widget_lanzador",
        "name": "Widget Lanzador Apps IA",
        "description": "Orquestador flotante multi-monitor, atajo global y estado en vivo.",
        "category": "ORQUESTADOR CENTRAL",
        "tagline": "Centro de control flotante que conecta todas tus aplicaciones locales en un solo clic.",
        "highlights": [
            "Acceso rápido flotante en cualquier escritorio",
            "Estado en vivo de grabación y reloj de reunión",
            "Atajo global y soporte multi-monitor DPI",
            "Gestión centralizada del ecosistema local",
        ],
        "repo": "deybar/WidgetLanzadorAppsIA",
        "folder_name": "WidgetLanzadorAppsIA",
        "exe_name": "WidgetLanzadorAppsIA.exe",
        "zip_asset": "WidgetLanzadorAppsIA-win64-portable.zip",
        "default_selected": True,
        "has_ai_models": False,
        "icon_key": "launcher",
        "accent_bg": "#EFF6FF",
        "accent_fg": "#1D4ED8",
        "banner_start": "#15243D",
        "banner_end": "#1E3A5F",
        "banner_accent": "#60A5FA",
        "wc_colors": ["#1D4ED8", "#0284C7", "#6366F1"],
    },
    {
        "id": "asistente_reunion",
        "name": "Asistente de Reunión",
        "description": "Grabación dual, diarización CAM++, renombrado, compresión y minutas.",
        "category": "REUNIONES E IA LOCAL",
        "tagline": "Graba, separa hablantes con precisión neuronal y genera minutas privadas al instante.",
        "highlights": [
            "Grabación dual (micrófono + audio del PC)",
            "Separación neuronal de hablantes (CAM++)",
            "Modo incógnito y barra flotante miniatura",
            "Minutas Markdown, renombrado y compresión",
        ],
        "repo": "deybar/AsistenteDeReunion",
        "folder_name": "AsistenteDeReunion",
        "exe_name": "AsistenteDeReunion.exe",
        "zip_asset": "AsistenteDeReunion-win64-portable.zip",
        "default_selected": True,
        "has_ai_models": True,
        "icon_key": "meeting",
        "accent_bg": "#ECFDF5",
        "accent_fg": "#047857",
        "banner_start": "#132A2E",
        "banner_end": "#164E4A",
        "banner_accent": "#34D399",
        "wc_colors": ["#047857", "#0D9488", "#06B6D4"],
    },
    {
        "id": "traductor_audio",
        "name": "Traductor de Audio",
        "description": "Subtítulos bilingües EN→ES en vivo y timeline .json sincronizado.",
        "category": "SUBTÍTULOS EN VIVO",
        "tagline": "Escucha videollamadas o audios en inglés y proyecta subtítulos en español sin latencia de nube.",
        "highlights": [
            "Subtítulos bilingües EN → ES en tiempo real",
            "Transcripción local con Faster-Whisper",
            "Timeline .json sincronizado con el audio",
            "100% offline: tu audio nunca sale del PC",
        ],
        "repo": "deybar/TraductorAudio",
        "folder_name": "TraductorAudio",
        "exe_name": "TraductorAudio.exe",
        "zip_asset": "TraductorAudio-win64-portable.zip",
        "default_selected": True,
        "has_ai_models": True,
        "icon_key": "audio_translate",
        "accent_bg": "#ECFEFF",
        "accent_fg": "#0E7490",
        "banner_start": "#12283A",
        "banner_end": "#164E63",
        "banner_accent": "#38BDF8",
        "wc_colors": ["#0369A1", "#06B6D4", "#4F46E5"],
    },
    {
        "id": "traductor_local",
        "name": "Traductor Local (Texto)",
        "description": "Traducción instantánea EN↔ES al seleccionar texto + historial Markdown.",
        "category": "TRADUCCIÓN DE TEXTO",
        "tagline": "Traduce textos técnicos o mensajes al instante desde cualquier app manteniendo privacidad total.",
        "highlights": [
            "Traduce texto seleccionado con atajo global",
            "Motor neuronal CTranslate2 bidireccional EN ↔ ES",
            "Historial automático exportable en Markdown",
            "Glosario técnico personalizable sin nube",
        ],
        "repo": "deybar/TraductorLocal",
        "folder_name": "TraductorLocal",
        "exe_name": "TraductorLocal.exe",
        "zip_asset": "TraductorLocal-win64-portable.zip",
        "default_selected": True,
        "has_ai_models": True,
        "icon_key": "text_translate",
        "accent_bg": "#F5F3FF",
        "accent_fg": "#6D28D9",
        "banner_start": "#1E1B3A",
        "banner_end": "#312E6B",
        "banner_accent": "#A78BFA",
        "wc_colors": ["#6D28D9", "#C026D3", "#2563EB"],
    },
    {
        "id": "visor_sesiones",
        "name": "Visor Unificado de Sesiones",
        "description": "Reproductor con timeline click-to-seek y actas Markdown/.json.",
        "category": "HISTORIAL Y AUDIO",
        "tagline": "Explora grabaciones pasadas y salta exactamente al segundo donde se dijo cada frase.",
        "highlights": [
            "Reproductor sincronizado click-to-seek",
            "Lectura unificada de actas Markdown y .json",
            "Búsqueda rápida por hablante o palabra clave",
            "Compatible con sesiones de toda la Suite",
        ],
        "repo": "deybar/Suite-IA-Local",
        "folder_name": "VisorSesiones",
        "exe_name": "VisorSesiones.exe",
        "zip_asset": "VisorSesiones-win64-portable.zip",
        "default_selected": True,
        "has_ai_models": False,
        "icon_key": "viewer",
        "accent_bg": "#EEF2FF",
        "accent_fg": "#4338CA",
        "banner_start": "#1A223D",
        "banner_end": "#2A3566",
        "banner_accent": "#818CF8",
        "wc_colors": ["#3730A3", "#2563EB", "#9333EA"],
    },
]

_CATALOG_BY_ID: Dict[str, Dict[str, Any]] = {item["id"]: item for item in SUITE_CATALOG}


def get_default_install_root() -> str:
    local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(local_app, "SuiteIALocal")


def parse_sha256sums(text: str) -> Dict[str, str]:
    sums: Dict[str, str] = {}
    for line in (text or "").splitlines():
        clean = line.strip()
        if not clean or clean.startswith("#"):
            continue
        parts = clean.split()
        if len(parts) >= 2:
            digest = parts[0].strip().lower()
            filename = parts[-1].lstrip("*").strip()
            if len(digest) == 64:
                sums[filename] = digest
    return sums


def compute_sha256(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def verify_sha256(filepath: str, expected_hex: str) -> bool:
    if not filepath or not os.path.isfile(filepath) or not expected_hex:
        return False
    return compute_sha256(filepath) == expected_hex.strip().lower()


def _create_windows_shortcut(target_path: str, lnk_path: str, working_dir: str = ""):
    if os.name != "nt":
        return
    os.makedirs(os.path.dirname(lnk_path), exist_ok=True)
    wd = working_dir or os.path.dirname(target_path)
    ps_script = (
        "$WshShell = New-Object -ComObject WScript.Shell; "
        f"$S = $WshShell.CreateShortcut('{lnk_path.replace(chr(39), chr(39)*2)}'); "
        f"$S.TargetPath = '{target_path.replace(chr(39), chr(39)*2)}'; "
        f"$S.WorkingDirectory = '{wd.replace(chr(39), chr(39)*2)}'; "
        "$S.Save()"
    )
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        creationflags=creation_flags,
        check=False,
    )


def _remove_file_if_exists(path: str):
    if path and os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass


class SuiteInstallerEngine:
    """Gestiona instalación, actualización, verificación SHA-256 y desinstalación sin Admin."""

    def __init__(
        self,
        install_root: Optional[str] = None,
        local_dist_dir: Optional[str] = None,
    ):
        self.install_root = os.path.abspath(install_root or get_default_install_root())
        self.apps_dir = os.path.join(self.install_root, "apps")
        self.manifest_path = os.path.join(self.install_root, "installed_manifest.json")
        self.local_dist_dir = os.path.abspath(local_dist_dir) if local_dist_dir else ""

    def load_manifest(self) -> Dict[str, Any]:
        if os.path.isfile(self.manifest_path):
            try:
                with open(self.manifest_path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, dict):
                    data.setdefault("apps", {})
                    return data
            except Exception:
                pass
        return {"installer_version": APP_VERSION, "apps": {}}

    def save_manifest(self, manifest: Dict[str, Any]):
        os.makedirs(self.install_root, exist_ok=True)
        tmp = f"{self.manifest_path}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, self.manifest_path)

    def get_app_exe_path(self, app_id: str) -> str:
        spec = _CATALOG_BY_ID[app_id]
        return os.path.join(self.apps_dir, spec["folder_name"], spec["exe_name"])

    def get_app_status(self, app_id: str) -> Dict[str, Any]:
        spec = _CATALOG_BY_ID[app_id]
        manifest = self.load_manifest()
        rec = manifest.get("apps", {}).get(app_id) or {}
        exe_path = self.get_app_exe_path(app_id)
        installed = os.path.isfile(exe_path)
        return {
            "id": app_id,
            "name": spec["name"],
            "installed": installed,
            "version": rec.get("version", "") if installed else "",
            "exe_path": exe_path if installed else "",
            "installed_at": rec.get("installed_at", "") if installed else "",
        }

    def get_all_statuses(self) -> List[Dict[str, Any]]:
        return [self.get_app_status(item["id"]) for item in SUITE_CATALOG]

    @staticmethod
    def _http_get_bytes(url: str, timeout: int = 30) -> bytes:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": f"SuiteIALocal-Installer/{APP_VERSION}",
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()

    def resolve_release_download(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        api_url = f"https://api.github.com/repos/{spec['repo']}/releases/latest"
        raw = self._http_get_bytes(api_url, timeout=20)
        rel = json.loads(raw.decode("utf-8"))
        assets = rel.get("assets") or []
        zip_url = ""
        sums_url = ""
        for asset in assets:
            name = str(asset.get("name", ""))
            if name == spec["zip_asset"]:
                zip_url = str(asset.get("browser_download_url", ""))
            elif name == "SHA256SUMS.txt":
                sums_url = str(asset.get("browser_download_url", ""))
        if not zip_url:
            raise FileNotFoundError(
                f"El release {rel.get('tag_name', '')} de {spec['repo']} no contiene {spec['zip_asset']}"
            )
        return {
            "tag": str(rel.get("tag_name") or APP_VERSION),
            "zip_url": zip_url,
            "sums_url": sums_url,
        }

    @staticmethod
    def _download_with_progress(
        url: str,
        dest_path: str,
        progress_cb: Optional[Callable[[int, str], None]] = None,
        label: str = "",
    ):
        req = urllib.request.Request(
            url,
            headers={"User-Agent": f"SuiteIALocal-Installer/{APP_VERSION}"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            read_bytes = 0
            with open(dest_path, "wb") as out_f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    read_bytes += len(chunk)
                    if progress_cb and total > 0:
                        pct = int(min(100, (read_bytes * 100) / total))
                        progress_cb(pct, f"Descargando {label}: {pct}%")

    def _register_windows_uninstall(self):
        if os.name != "nt":
            return
        try:
            import winreg

            installer_copy = os.path.join(self.install_root, "SuiteIALocal-Installer.exe")
            uninst_cmd = (
                f'"{installer_copy}" --uninstall'
                if os.path.isfile(installer_copy)
                else f'"{sys.executable}"'
            )
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\SuiteIALocal"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, "Suite IA Local")
                winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
                winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, "Suite IA Local (@deybar)")
                winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, self.install_root)
                winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, uninst_cmd)
                winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 0)
                winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)
        except Exception:
            pass

    def _unregister_windows_uninstall(self):
        if os.name != "nt":
            return
        try:
            import winreg

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\SuiteIALocal"
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key_path)
        except Exception:
            pass

    def _create_app_shortcuts(self, spec: Dict[str, Any], exe_path: str, desktop: bool = False):
        if os.name != "nt":
            return
        appdata = os.environ.get("APPDATA") or ""
        if appdata:
            sm_dir = os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Suite IA Local")
            _create_windows_shortcut(exe_path, os.path.join(sm_dir, f"{spec['name']}.lnk"))
        if desktop:
            userprofile = os.environ.get("USERPROFILE") or os.path.expanduser("~")
            desk_dir = os.path.join(userprofile, "Desktop")
            _create_windows_shortcut(exe_path, os.path.join(desk_dir, f"{spec['name']}.lnk"))

    def _remove_app_shortcuts(self, spec: Dict[str, Any]):
        if os.name != "nt":
            return
        appdata = os.environ.get("APPDATA") or ""
        if appdata:
            sm_lnk = os.path.join(
                appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Suite IA Local", f"{spec['name']}.lnk"
            )
            _remove_file_if_exists(sm_lnk)
        userprofile = os.environ.get("USERPROFILE") or os.path.expanduser("~")
        desk_lnk = os.path.join(userprofile, "Desktop", f"{spec['name']}.lnk")
        _remove_file_if_exists(desk_lnk)

    def _persist_frozen_installer_copy(self):
        if not getattr(sys, "frozen", False):
            return
        os.makedirs(self.install_root, exist_ok=True)
        dest = os.path.join(self.install_root, "SuiteIALocal-Installer.exe")
        if os.path.abspath(sys.executable).lower() != os.path.abspath(dest).lower():
            try:
                shutil.copy2(sys.executable, dest)
            except Exception:
                pass

    def install_app(
        self,
        app_id: str,
        create_desktop_shortcuts: bool = False,
        create_shortcuts: bool = True,
        register_in_windows: bool = True,
        prepare_models: bool = False,
        progress_cb: Optional[Callable[[int, str], None]] = None,
    ) -> Dict[str, Any]:
        if app_id not in _CATALOG_BY_ID:
            raise ValueError(f"Aplicación desconocida: {app_id}")

        spec = _CATALOG_BY_ID[app_id]
        os.makedirs(self.apps_dir, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmpdir:
            zip_name = spec["zip_asset"]
            version_tag = f"v{APP_VERSION}"

            if self.local_dist_dir:
                local_zip = os.path.join(self.local_dist_dir, zip_name)
                if not os.path.isfile(local_zip):
                    raise FileNotFoundError(f"No se encontró paquete local: {local_zip}")
                zip_to_extract = local_zip
                sums_file = os.path.join(self.local_dist_dir, "SHA256SUMS.txt")
                if os.path.isfile(sums_file):
                    with open(sums_file, "r", encoding="utf-8") as sf:
                        sums = parse_sha256sums(sf.read())
                    expected = sums.get(zip_name)
                    if expected and not verify_sha256(zip_to_extract, expected):
                        raise ValueError(f"Checksum SHA-256 inválido para {zip_name}")
                if progress_cb:
                    progress_cb(50, f"Verificado paquete local {zip_name}")
            else:
                if progress_cb:
                    progress_cb(5, f"Consultando último release de {spec['repo']}...")
                rel_info = self.resolve_release_download(spec)
                version_tag = rel_info["tag"]
                zip_to_extract = os.path.join(tmpdir, zip_name)
                self._download_with_progress(
                    rel_info["zip_url"],
                    zip_to_extract,
                    progress_cb=progress_cb,
                    label=spec["name"],
                )
                if rel_info.get("sums_url"):
                    sums_txt = self._http_get_bytes(rel_info["sums_url"], timeout=20).decode("utf-8", errors="replace")
                    expected = parse_sha256sums(sums_txt).get(zip_name)
                    if expected and not verify_sha256(zip_to_extract, expected):
                        raise ValueError(f"Checksum SHA-256 inválido para {zip_name}")

            if progress_cb:
                progress_cb(80, f"Extrayendo {spec['name']}...")

            extract_tmp = os.path.join(tmpdir, "extracted")
            os.makedirs(extract_tmp, exist_ok=True)
            with zipfile.ZipFile(zip_to_extract, "r") as zf:
                zf.extractall(extract_tmp)

            # Acepta tanto raíz plana como carpeta única anidada con el nombre de la app
            source_dir = extract_tmp
            nested = os.path.join(extract_tmp, spec["folder_name"])
            if not os.path.isfile(os.path.join(source_dir, spec["exe_name"])) and os.path.isdir(nested):
                source_dir = nested

            if not os.path.isfile(os.path.join(source_dir, spec["exe_name"])):
                raise FileNotFoundError(f"El paquete {zip_name} no contiene {spec['exe_name']}")

            target_dir = os.path.join(self.apps_dir, spec["folder_name"])
            stage_new = f"{target_dir}.new"
            stage_bak = f"{target_dir}.bak"
            for stale in (stage_new, stage_bak):
                if os.path.exists(stale):
                    shutil.rmtree(stale, ignore_errors=True)

            shutil.copytree(source_dir, stage_new)
            if os.path.exists(target_dir):
                os.replace(target_dir, stage_bak)
            os.replace(stage_new, target_dir)
            if os.path.exists(stage_bak):
                shutil.rmtree(stage_bak, ignore_errors=True)

        exe_path = os.path.join(target_dir, spec["exe_name"])
        self._persist_frozen_installer_copy()
        if create_shortcuts:
            self._create_app_shortcuts(spec, exe_path, desktop=create_desktop_shortcuts)
        if register_in_windows:
            self._register_windows_uninstall()

        models_prepared = False
        if prepare_models and spec.get("has_ai_models", False) and os.path.isfile(exe_path):
            if progress_cb:
                progress_cb(90, f"Preparando modelos de IA para {spec['name']}...")
            try:
                creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                prep = subprocess.run(
                    [exe_path, "--prepare-models"],
                    cwd=target_dir,
                    creationflags=creation_flags,
                    capture_output=True,
                    text=True,
                    timeout=900,
                    check=False,
                )
                models_prepared = (prep.returncode == 0)
            except Exception:
                models_prepared = False

        manifest = self.load_manifest()
        manifest.setdefault("apps", {})[app_id] = {
            "name": spec["name"],
            "folder_name": spec["folder_name"],
            "exe_name": spec["exe_name"],
            "version": version_tag,
            "models_prepared": models_prepared,
            "installed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.save_manifest(manifest)

        if progress_cb:
            progress_cb(100, f"{spec['name']} instalado ({version_tag})")
        return self.get_app_status(app_id)

    def uninstall_app(
        self,
        app_id: str,
        remove_shortcuts: bool = True,
        update_windows_registry: bool = True,
    ) -> bool:
        if app_id not in _CATALOG_BY_ID:
            return False
        spec = _CATALOG_BY_ID[app_id]
        target_dir = os.path.join(self.apps_dir, spec["folder_name"])
        if os.path.exists(target_dir):
            shutil.rmtree(target_dir, ignore_errors=True)
        if remove_shortcuts:
            self._remove_app_shortcuts(spec)

        manifest = self.load_manifest()
        manifest.get("apps", {}).pop(app_id, None)
        self.save_manifest(manifest)

        if update_windows_registry and not manifest.get("apps"):
            self._unregister_windows_uninstall()
        return True

    def uninstall_suite(self, remove_all_shortcuts: bool = True, update_windows_registry: bool = True) -> int:
        count = 0
        for item in SUITE_CATALOG:
            if self.get_app_status(item["id"])["installed"]:
                count += 1
            self.uninstall_app(
                item["id"],
                remove_shortcuts=remove_all_shortcuts,
                update_windows_registry=update_windows_registry,
            )
        return count

    def launch_app(self, app_id: str) -> bool:
        st = self.get_app_status(app_id)
        if not st["installed"] or not st["exe_path"]:
            return False
        subprocess.Popen([st["exe_path"]], cwd=os.path.dirname(st["exe_path"]), close_fds=True)
        return True
