"""
Script de empaquetado reproducible para Windows (Suite-IA-Local Hub):
1. SuiteIALocal-Installer.exe (--onefile GUI instalador modular)
2. VisorSesiones-win64-portable.zip + instalador Inno Setup opcional (--onedir)
3. SHA256SUMS.txt unificado
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_iscc() -> str:
    which = shutil.which("ISCC") or shutil.which("iscc")
    if which:
        return which
    candidates = [
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return ""


def _zip_dir_flat(src_dir: str, zip_path: str):
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, _, files in os.walk(src_dir):
            for fname in sorted(files):
                full = os.path.join(root, fname)
                rel = os.path.relpath(full, src_dir).replace("\\", "/")
                zf.write(full, arcname=rel)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_sha256sums(out_dir: str):
    entries = []
    for fname in sorted(os.listdir(out_dir)):
        if fname.lower().endswith((".zip", ".exe")):
            full = os.path.join(out_dir, fname)
            if os.path.isfile(full):
                entries.append(f"{_sha256_file(full)}  {fname}")
    sums_path = os.path.join(out_dir, "SHA256SUMS.txt")
    with open(sums_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(entries) + ("\n" if entries else ""))


def main():
    parser = argparse.ArgumentParser(description="Build Windows artifacts for Suite-IA-Local")
    parser.add_argument("--version", default="2.0.0")
    parser.add_argument("--skip-inno", action="store_true")
    parser.add_argument("--output-dir", default=os.path.join(REPO_ROOT, "dist"))
    args = parser.parse_args()

    out_dir = os.path.abspath(args.output_dir)
    stage_root = os.path.join(out_dir, "stage")
    work_dir = os.path.join(REPO_ROOT, "build", "work")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(stage_root, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    # 1. Compilar Instalador Híbrido Modular (--onefile con icono oficial)
    inst_name = "SuiteIALocal-Installer"
    ico_path = os.path.join(REPO_ROOT, "installer", "suite_ia_installer.ico")
    inst_cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--name",
        inst_name,
        "--distpath",
        out_dir,
        "--workpath",
        os.path.join(work_dir, "installer"),
        "--specpath",
        os.path.join(work_dir, "installer"),
    ]
    if os.path.isfile(ico_path):
        inst_cmd.extend(["--icon", ico_path])
    inst_cmd.append(os.path.join(REPO_ROOT, "installer", "suite_installer.py"))
    subprocess.run(inst_cmd, cwd=REPO_ROOT, check=True)
    inst_base = os.path.join(out_dir, f"{inst_name}.exe")
    inst_ver = os.path.join(out_dir, f"{inst_name}-{args.version}.exe")
    if os.path.isfile(inst_base):
        shutil.copy2(inst_base, inst_ver)

    # 2. Compilar Visor Unificado de Sesiones (--onedir)
    visor_name = "VisorSesiones"
    visor_cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onedir",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--name",
        visor_name,
        "--distpath",
        stage_root,
        "--workpath",
        os.path.join(work_dir, "viewer"),
        "--specpath",
        os.path.join(work_dir, "viewer"),
        "--hidden-import",
        "PyQt6.QtMultimedia",
    ]
    if os.path.isfile(ico_path):
        visor_cmd.extend(["--icon", ico_path])
    visor_cmd.append(os.path.join(REPO_ROOT, "viewer", "session_viewer.py"))
    subprocess.run(visor_cmd, cwd=REPO_ROOT, check=True)
    visor_stage = os.path.join(stage_root, visor_name)
    visor_zip = os.path.join(out_dir, f"{visor_name}-win64-portable.zip")
    _zip_dir_flat(visor_stage, visor_zip)

    if not args.skip_inno:
        iscc = _find_iscc()
        iss = os.path.join(REPO_ROOT, "build", "VisorSesiones.iss")
        if iscc and os.path.isfile(iss):
            subprocess.run(
                [
                    iscc,
                    f"/DAppVersion={args.version}",
                    f"/DSourceDir={visor_stage}",
                    f"/DOutputDir={out_dir}",
                    iss,
                ],
                cwd=REPO_ROOT,
                check=True,
            )

    _write_sha256sums(out_dir)
    print(f"[OK] Suite-IA-Local v{args.version} empaquetado en {out_dir}")


if __name__ == "__main__":
    main()
