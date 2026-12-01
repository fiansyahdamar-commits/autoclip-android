"""Mobile API adapter for the upstream AutoClip server.

This service translates the Android client's /api/jobs contract to the
upstream AutoClip FastAPI endpoints. It does not reimplement video processing.
"""
from __future__ import annotations

import os
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, HttpUrl

UPSTREAM = os.getenv("UPSTREAM_AUTOCLIP_URL", "http://127.0.0.1:8000").rstrip("/")
PUBLIC_UPSTREAM = os.getenv("PUBLIC_AUTOCLIP_URL", UPSTREAM).rstrip("/")
TIMEOUT = float(os.getenv("UPSTREAM_TIMEOUT_SECONDS", "45"))
app = FastAPI(title="AutoClip Mobile Bridge", version="0.1.0")

# The upstream YouTube task endpoint stores its task state in process memory.
# Keep this bridge process alive alongside the upstream service.
jobs: dict[str, dict[str, str]] = {}


class EditorOptions(BaseModel):
    preset: str = "viral"
    subtitles: bool = True
    smart_crop: bool = True
    remove_silence: bool = True
    transitions: bool = True
    background_music: bool = False
    smart_zoom: bool = True
    audio_normalize: bool = True


class CreateJob(BaseModel):
    url: HttpUrl
    clip_count: int = Field(default=5, ge=1, le=10)
    aspect_ratio: str = "9:16"
    language: str = "id"
    editor: EditorOptions = Field(default_factory=EditorOptions)


async def upstream(method: str, path: str, **kwargs: Any) -> Any:
    try:
        async with httpx.AsyncClient(base_url=UPSTREAM, timeout=TIMEOUT) as client:
            response = await client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json() if response.content else {}
    except httpx.HTTPStatusError as exc:
        detail = "Upstream AutoClip rejected the request."
        try:
            detail = exc.response.json().get("detail", detail)
        except Exception:
            pass
        raise HTTPException(status_code=exc.response.status_code, detail=detail) from exc
    except (httpx.TimeoutException, httpx.RequestError) as exc:
        raise HTTPException(status_code=503, detail="Cannot reach the AutoClip processing server.") from exc


@app.get("/health")
async def health() -> dict[str, str]:
    upstream_health = await upstream("GET", "/api/health")
    return {"status": "ok", "upstream": upstream_health.get("status", "unknown")}


@app.post("/api/jobs")
async def create_job(payload: CreateJob) -> dict[str, Any]:
    host = payload.url.host or ""
    if host.lower() not in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}:
        raise HTTPException(status_code=400, detail="Only YouTube video URLs are supported.")

    created = await upstream(
        "POST",
        "/api/v1/youtube/download",
        json={
            "url": str(payload.url),
            "project_name": f"AutoClip {str(payload.url)[:80]}",
            "video_category": "default",
        },
    )
    task_id = str(created.get("task_id") or "")
    project_id = str(created.get("project_id") or "")
    if not task_id or not project_id:
        raise HTTPException(status_code=502, detail="Upstream AutoClip did not return task and project IDs.")

    jobs[task_id] = {"project_id": project_id}
    return {
        "id": task_id,
        "project_id": project_id,
        "status": "queued",
        "progress": 1,
        "message": "Video diterima. AutoClip asli sedang mengunduh dan menyiapkan pemrosesan.",
        "editor_applied": False,
        "editor_message": "Pengaturan editor dari APK belum dipetakan ke pipeline asli; proses inti memakai konfigurasi AutoClip bawaan.",
        "requested_editor": payload.editor.model_dump(),
        "requested_clip_count": payload.clip_count,
        "requested_aspect_ratio": payload.aspect_ratio,
    }


@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str) -> dict[str, Any]:
    known = jobs.get(job_id)
    if not known:
        raise HTTPException(status_code=404, detail="Job tidak ditemukan di bridge ini. Coba kirim ulang video.")

    task = await upstream("GET", f"/api/v1/youtube/tasks/{quote(job_id, safe='')}")
    project_id = known["project_id"]
    download_status = str(task.get("status", "pending")).lower()
    progress = float(task.get("progress") or 0)

    if download_status in {"failed", "error"}:
        return {
            "id": job_id, "project_id": project_id, "status": "failed",
            "progress": progress, "message": task.get("error_message") or "Gagal mengunduh sumber video.",
            "clips": [],
        }

    if download_status != "completed":
        return {
            "id": job_id, "project_id": project_id, "status": "processing",
            "progress": min(45, progress * 0.45),
            "message": "Mengunduh video dan menyiapkan subtitle di server AutoClip.",
            "clips": [],
        }

    project = await upstream(
        "GET", f"/api/v1/projects/{quote(project_id, safe='')}",
        params={"include_clips": "true"},
    )
    project_status = str(project.get("status", "pending")).lower()
    raw_clips = project.get("clips") or []
    clips = []
    for item in raw_clips:
        clip_id = str(item.get("id") or "")
        if not clip_id:
            continue
        clips.append({
            "id": clip_id,
            "title": item.get("title") or "AutoClip",
            "start_time": item.get("start_time"),
            "end_time": item.get("end_time"),
            "download_url": f"{PUBLIC_UPSTREAM}/api/v1/files/clips/{quote(clip_id, safe='')}/download",
        })

    if project_status == "completed":
        return {
            "id": job_id, "project_id": project_id, "status": "completed",
            "progress": 100, "message": "Pemrosesan AutoClip selesai.",
            "clips": clips,
        }
    if project_status == "failed":
        return {
            "id": job_id, "project_id": project_id, "status": "failed",
            "progress": progress, "message": project.get("error_message") or "Pemrosesan AutoClip gagal.",
            "clips": clips,
        }
    return {
        "id": job_id, "project_id": project_id, "status": "processing",
        "progress": max(46, min(95, progress)),
        "message": "Mesin pipeline AutoClip sedang menganalisis dan membuat klip.",
        "clips": clips,
    }
