"""
Cargador unificado de sesiones (.wav/.flac/.opus + .md + .json) para Suite IA Local.
Soporta sesiones de AsistenteDeReunion y TraductorAudio, incluyendo respaldo para .md legados.
"""

import json
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional

AUDIO_EXTENSIONS = (".wav", ".flac", ".opus", ".mp3", ".m4a", ".ogg")

_MD_MEETING_HDR_RE = re.compile(
    r"^>?\s*\*\*\[(?P<range>[^\]]+)\]\s*(?:[^\w\s]*\s*)?(?P<speaker>[^:*]+?):\*\*\s*$"
)
_MD_AUDIO_TRANS_HDR_RE = re.compile(
    r"^###\s+(?:`\[(?P<range>[^\]]+)\]`\s+)?(?:`(?P<clock>[^`]+)`\s+)?[—-]\s+(?P<speaker>.+?)\s*$"
)


def _format_mm_ss(seconds: float) -> str:
    secs = int(max(0, round(float(seconds or 0.0))))
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _parse_range_to_secs(range_str: str):
    parts = re.split(r"\s*(?:➔|->|—|-)\s*", (range_str or "").strip())
    if len(parts) != 2:
        return 0.0, 0.0

    def _to_sec(txt: str) -> float:
        chunks = [c for c in txt.strip().split(":") if c.isdigit()]
        if len(chunks) == 2:
            return float(int(chunks[0]) * 60 + int(chunks[1]))
        if len(chunks) == 3:
            return float(int(chunks[0]) * 3600 + int(chunks[1]) * 60 + int(chunks[2]))
        return 0.0

    s = _to_sec(parts[0])
    e = max(s, _to_sec(parts[1]))
    return s, e


def discover_default_session_dirs(base_dir: Optional[str] = None) -> List[str]:
    """Descubre directorios existentes de sesiones en desarrollo o en %LOCALAPPDATA%\\SuiteIALocal."""
    candidates: List[str] = []
    if base_dir:
        base = os.path.abspath(base_dir)
    else:
        # viewer/ -> Suite-IA-Local/ -> parent ecosystem folder
        viewer_dir = os.path.dirname(os.path.abspath(__file__))
        hub_dir = os.path.dirname(viewer_dir)
        eco_dir = os.path.dirname(hub_dir)
        candidates.extend([
            os.path.join(eco_dir, "AsistenteDeReunion", "reuniones"),
            os.path.join(eco_dir, "TraductorAudio", "transcripciones"),
            os.path.join(hub_dir, "sesiones"),
        ])
        base = eco_dir

    if base_dir:
        candidates.extend([
            os.path.join(base, "AsistenteDeReunion", "reuniones"),
            os.path.join(base, "TraductorAudio", "transcripciones"),
            os.path.join(base, "reuniones"),
            os.path.join(base, "transcripciones"),
            os.path.join(base, "sesiones"),
        ])

    local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    suite_local = os.path.join(local_app, "SuiteIALocal")
    candidates.extend([
        os.path.join(suite_local, "AsistenteDeReunion", "reuniones"),
        os.path.join(suite_local, "TraductorAudio", "transcripciones"),
        os.path.join(suite_local, "reuniones"),
        os.path.join(suite_local, "transcripciones"),
        os.path.join(suite_local, "sesiones"),
    ])

    seen = set()
    existing: List[str] = []
    for cand in candidates:
        norm = os.path.normcase(os.path.abspath(cand))
        if norm not in seen and os.path.isdir(cand):
            seen.add(norm)
            existing.append(os.path.abspath(cand))
    return existing


def _resolve_audio_path(folder: str, stem: str, declared_audio: str = "") -> Optional[str]:
    if declared_audio:
        decl_path = declared_audio if os.path.isabs(declared_audio) else os.path.join(folder, declared_audio)
        if os.path.isfile(decl_path):
            return os.path.abspath(decl_path)

    stem_candidates = [stem]
    if stem.endswith("_refinado"):
        stem_candidates.append(stem[: -len("_refinado")])

    for st in stem_candidates:
        for ext in AUDIO_EXTENSIONS:
            cand = os.path.join(folder, f"{st}{ext}")
            if os.path.isfile(cand):
                return os.path.abspath(cand)
    return None


def _infer_app(session_id: str, data: Dict[str, Any], folder: str, segments: List[Dict[str, Any]]) -> str:
    declared = str(data.get("app", "")).strip().lower()
    if declared in ("asistente_reunion", "traductor_audio"):
        return declared
    low_id = (session_id or "").lower()
    low_dir = (folder or "").lower()
    if "transcripcion" in low_id or "transcripciones" in low_dir:
        return "traductor_audio"
    if any(seg.get("text_en") or seg.get("text_es") for seg in segments):
        return "traductor_audio"
    return "asistente_reunion"


def _normalize_segments(raw_segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    norm: List[Dict[str, Any]] = []
    for idx, seg in enumerate(raw_segments or [], start=1):
        if not isinstance(seg, dict):
            continue
        s_sec = float(seg.get("start_sec", seg.get("start", 0.0)) or 0.0)
        e_sec = float(seg.get("end_sec", seg.get("end", s_sec)) or s_sec)
        if e_sec < s_sec:
            e_sec = s_sec
        text_en = str(seg.get("text_en", "") or "").strip()
        text_es = str(seg.get("text_es", "") or "").strip()
        text = str(seg.get("text", "") or text_es or text_en).strip()
        speaker = str(seg.get("speaker", "Participante") or "Participante").strip()
        time_range = str(seg.get("time_range") or f"{_format_mm_ss(s_sec)} ➔ {_format_mm_ss(e_sec)}")
        norm.append({
            "id": int(seg.get("id", idx) or idx),
            "start_sec": round(s_sec, 2),
            "end_sec": round(e_sec, 2),
            "time_range": time_range,
            "clock_time": str(seg.get("clock_time", seg.get("timestamp", "")) or ""),
            "speaker": speaker,
            "source": str(seg.get("source", "pc") or "pc"),
            "text": text,
            "text_en": text_en,
            "text_es": text_es,
        })
    return norm


def _parse_md_fallback(md_path: str) -> Dict[str, Any]:
    """Extrae metadatos y segmentos básicos desde un .md heredado sin .json."""
    folder = os.path.dirname(md_path)
    stem = os.path.splitext(os.path.basename(md_path))[0]
    with open(md_path, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()

    declared_audio = ""
    date_str = ""
    segments: List[Dict[str, Any]] = []
    in_frontmatter = False
    cur_seg: Optional[Dict[str, Any]] = None

    for i, ln in enumerate(lines):
        stripped = ln.strip()
        if i == 0 and stripped == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
                continue
            if ":" in ln:
                k, v = ln.split(":", 1)
                k = k.strip().lower()
                v = v.strip().strip('"').strip("'")
                if k in ("audio_file", "archivo_audio"):
                    declared_audio = v
                elif k == "date":
                    date_str = v
                elif k == "fecha" and not date_str:
                    date_str = v
            continue

        m1 = _MD_MEETING_HDR_RE.match(stripped)
        if m1:
            if cur_seg and cur_seg.get("text"):
                segments.append(cur_seg)
            s_sec, e_sec = _parse_range_to_secs(m1.group("range"))
            cur_seg = {
                "id": len(segments) + 1,
                "start_sec": s_sec,
                "end_sec": e_sec,
                "time_range": m1.group("range"),
                "speaker": m1.group("speaker").strip(),
                "text": "",
                "text_en": "",
                "text_es": "",
            }
            continue

        m2 = _MD_AUDIO_TRANS_HDR_RE.match(stripped)
        if m2:
            if cur_seg and (cur_seg.get("text") or cur_seg.get("text_es")):
                segments.append(cur_seg)
            rng = m2.group("range") or "00:00 ➔ 00:00"
            s_sec, e_sec = _parse_range_to_secs(rng)
            cur_seg = {
                "id": len(segments) + 1,
                "start_sec": s_sec,
                "end_sec": e_sec,
                "time_range": rng,
                "clock_time": m2.group("clock") or "",
                "speaker": m2.group("speaker").strip(),
                "text": "",
                "text_en": "",
                "text_es": "",
            }
            continue

        if cur_seg is not None:
            if stripped.startswith("**ES:**"):
                val = stripped[7:].strip()
                cur_seg["text_es"] = (cur_seg["text_es"] + " " + val).strip()
                cur_seg["text"] = cur_seg["text_es"]
            elif stripped.startswith("> *EN:*"):
                val = stripped[7:].strip()
                cur_seg["text_en"] = (cur_seg["text_en"] + " " + val).strip()
            elif stripped.startswith(">"):
                body = stripped.lstrip(">").strip()
                if body:
                    cur_seg["text"] = (cur_seg["text"] + " " + body).strip()

    if cur_seg and (cur_seg.get("text") or cur_seg.get("text_es")):
        segments.append(cur_seg)

    audio_path = _resolve_audio_path(folder, stem, declared_audio=declared_audio)
    if not date_str:
        date_str = datetime.fromtimestamp(os.path.getmtime(md_path)).strftime("%Y-%m-%d %H:%M:%S")
    app = _infer_app(stem, {}, folder, segments)
    dur = max((float(s["end_sec"]) for s in segments), default=0.0)
    speakers = sorted(list({s["speaker"] for s in segments if s.get("speaker")}))

    return {
        "session_id": stem,
        "app": app,
        "title": f"{'Traductor de Audio' if app == 'traductor_audio' else 'Reunión'} — {stem}",
        "date": date_str,
        "duration_seconds": round(dur, 2),
        "duration_formatted": _format_mm_ss(dur),
        "audio_path": audio_path,
        "md_path": os.path.abspath(md_path),
        "json_path": None,
        "speakers": speakers,
        "segments": _normalize_segments(segments),
        "summary": None,
    }


def load_sessions_from_dirs(dirs: List[str]) -> List[Dict[str, Any]]:
    """Carga y normaliza todas las sesiones (.json y .md legados) de los directorios indicados."""
    sessions: List[Dict[str, Any]] = []
    seen_md_paths = set()
    seen_stems = set()

    for raw_dir in dirs or []:
        if not raw_dir or not os.path.isdir(raw_dir):
            continue
        folder = os.path.abspath(raw_dir)
        files = sorted(os.listdir(folder))

        # 1. Priorizar archivos .json de sesión
        for fname in files:
            if not fname.lower().endswith(".json"):
                continue
            jpath = os.path.join(folder, fname)
            try:
                with open(jpath, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception:
                continue
            if not isinstance(data, dict) or "segments" not in data:
                continue

            stem = os.path.splitext(fname)[0]
            session_id = str(data.get("session_id") or stem)
            segments = _normalize_segments(data.get("segments") or [])
            app = _infer_app(session_id, data, folder, segments)

            decl_md = str(data.get("markdown_file") or "")
            md_path = None
            if decl_md:
                cand_md = decl_md if os.path.isabs(decl_md) else os.path.join(folder, decl_md)
                if os.path.isfile(cand_md):
                    md_path = os.path.abspath(cand_md)
            if md_path is None and os.path.isfile(os.path.join(folder, f"{stem}.md")):
                md_path = os.path.abspath(os.path.join(folder, f"{stem}.md"))

            audio_path = _resolve_audio_path(folder, stem, declared_audio=str(data.get("audio_file") or ""))
            dur_sec = float(data.get("duration_seconds", 0.0) or 0.0)
            if dur_sec <= 0.0 and segments:
                dur_sec = max((float(s["end_sec"]) for s in segments), default=0.0)

            speakers = [str(s).strip() for s in (data.get("speakers") or []) if str(s).strip()]
            if not speakers:
                speakers = sorted(list({s["speaker"] for s in segments if s.get("speaker")}))

            date_val = str(data.get("date") or "").strip()
            if not date_val:
                date_val = datetime.fromtimestamp(os.path.getmtime(jpath)).strftime("%Y-%m-%d %H:%M:%S")

            norm_stem = os.path.normcase(os.path.join(folder, stem))
            seen_stems.add(norm_stem)
            if md_path:
                seen_md_paths.add(os.path.normcase(md_path))

            sessions.append({
                "session_id": session_id,
                "app": app,
                "title": str(data.get("title") or session_id),
                "date": date_val,
                "duration_seconds": round(dur_sec, 2),
                "duration_formatted": str(data.get("duration_formatted") or _format_mm_ss(dur_sec)),
                "audio_path": audio_path,
                "md_path": md_path,
                "json_path": os.path.abspath(jpath),
                "speakers": speakers,
                "segments": segments,
                "summary": data.get("summary"),
            })

        # 2. Respaldo para archivos .md heredados sin .json
        for fname in files:
            if not fname.lower().endswith(".md"):
                continue
            mpath = os.path.abspath(os.path.join(folder, fname))
            stem = os.path.splitext(fname)[0]
            if os.path.normcase(mpath) in seen_md_paths:
                continue
            if os.path.normcase(os.path.join(folder, stem)) in seen_stems:
                continue
            try:
                sessions.append(_parse_md_fallback(mpath))
            except Exception:
                continue

    sessions.sort(key=lambda item: (item.get("date") or "", item.get("session_id") or ""), reverse=True)
    return sessions


def filter_segments(
    segments: List[Dict[str, Any]],
    query: str = "",
    speaker: str = "",
) -> List[Dict[str, Any]]:
    """Filtra segmentos por texto (ES/EN) y/o hablante."""
    q = (query or "").strip().lower()
    spk_filter = (speaker or "").strip()
    if spk_filter.lower() in ("todos", "all", ""):
        spk_filter = ""

    result: List[Dict[str, Any]] = []
    for seg in segments or []:
        if spk_filter and seg.get("speaker") != spk_filter:
            continue
        if q:
            haystack = " ".join([
                str(seg.get("text", "")),
                str(seg.get("text_en", "")),
                str(seg.get("text_es", "")),
                str(seg.get("speaker", "")),
            ]).lower()
            if q not in haystack:
                continue
        result.append(seg)
    return result


def find_active_segment_index(segments: List[Dict[str, Any]], position_sec: float) -> int:
    """Retorna el índice del segmento activo para position_sec (o -1 si no hay coincidencia)."""
    pos = float(position_sec or 0.0)
    for idx, seg in enumerate(segments or []):
        s = float(seg.get("start_sec", 0.0) or 0.0)
        e = float(seg.get("end_sec", s) or s)
        if s <= pos <= max(s + 0.15, e):
            return idx
    return -1


def rename_speakers_in_session(session: Dict[str, Any], mapping: Dict[str, str]) -> int:
    """
    Aplica un mapeo de renombrado {nombre_viejo: nombre_nuevo} al .json y .md/.txt asociados
    y actualiza el diccionario session en memoria. Retorna cantidad de segmentos modificados.
    """
    clean_map = {
        str(k): str(v).strip()
        for k, v in (mapping or {}).items()
        if str(v).strip() and str(v).strip() != str(k)
    }
    if not clean_map:
        return 0

    updated = 0
    for seg in session.get("segments", []) or []:
        spk = seg.get("speaker")
        if spk in clean_map:
            seg["speaker"] = clean_map[spk]
            updated += 1

    session["speakers"] = sorted(
        list({s.get("speaker", "") for s in session.get("segments", []) if s.get("speaker")})
    )

    json_path = session.get("json_path")
    if json_path and os.path.isfile(json_path):
        with open(json_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for seg in data.get("segments", []) or []:
            spk = seg.get("speaker")
            if spk in clean_map:
                seg["speaker"] = clean_map[spk]
        summary = data.get("summary")
        if isinstance(summary, dict):
            for c in summary.get("commitments", []) or []:
                if isinstance(c, dict) and c.get("assignee") in clean_map:
                    c["assignee"] = clean_map[c["assignee"]]
            for st in summary.get("study_topics", []) or []:
                if isinstance(st, dict) and st.get("speaker") in clean_map:
                    st["speaker"] = clean_map[st["speaker"]]
        data["speakers"] = sorted(
            list({s.get("speaker", "") for s in data.get("segments", []) if s.get("speaker")})
        )
        tmp_path = f"{json_path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp_path, json_path)

    for sib_path in [session.get("md_path")]:
        paths_to_check = []
        if sib_path:
            paths_to_check.append(sib_path)
            base, _ = os.path.splitext(sib_path)
            txt_cand = f"{base}.txt"
            if os.path.isfile(txt_cand):
                paths_to_check.append(txt_cand)
        elif json_path:
            base, _ = os.path.splitext(json_path)
            for ext in (".md", ".txt"):
                cand = f"{base}{ext}"
                if os.path.isfile(cand):
                    paths_to_check.append(cand)

        for target in paths_to_check:
            if target and os.path.isfile(target):
                with open(target, "r", encoding="utf-8") as fh:
                    content = fh.read()
                for old, new in sorted(clean_map.items(), key=lambda kv: -len(kv[0])):
                    content = content.replace(f"{old}:", f"{new}:")
                    content = content.replace(f"[{old}]", f"[{new}]")
                    content = content.replace(f"— {old}", f"— {new}")
                with open(target, "w", encoding="utf-8") as fh:
                    fh.write(content)

    return updated
