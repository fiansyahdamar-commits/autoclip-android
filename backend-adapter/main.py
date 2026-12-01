"""Mobile API adapter for the upstream AutoClip server.

This translates the Android client's /api/jobs contract to the real upstream
AutoClip FastAPI routes. Video analysis and rendering remain in upstream.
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
TIMEOUT = float(os.getenv("UPSTREAM_TIMEOUT_SECONDS", "120"))
app = FastAPI(title="AutoClip Mobile Bridge", version="0.2.0")

# Upstream YouTube task state is currently held in the upstream process memory.
# This map is also in-memory, so both services must remain running.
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
            body = exc.response.json()
            detail = body.get("detail", detail) if isinstance(body, dict) else detail
        except Exception:
            pass
        raise HTTPException(status_code=exc.response.status_code, detail=detail) from exc
    except (httpx.TimeoutException, httpx.RequestError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Cannot reach the AutoClip processing server.",
        ) from exc


@app.get("/health")
async def health() -> dict[str, Any]:
    health_data = await upstream("GET", "/api/v1/health/")
    return {"status": "ok", "upstream": health_data}


@app.post("/api/jobs")
async def create_job(payload: CreateJob) -> dict[str, Any]:
    host = (payload.url.host or "").lower()
    if host not in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}:
        raise HTTPException(status_code=400, detail="Only YouTube video URLs are supported.")

    # This is the upstream's actual request schema: project_name is required.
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
        raise HTTPException(
            status_code=502,
            detail="Upstream AutoClip did not return task_id and project_id.",
        )

    jobs[task_id] = {"project_id": project_id}
    return {
        "id": task_id,
        "project_id": project_id,
        "status": "queued",
        "progress": 1,
        "message": "Video diterima. AutoClip asli sedang mengunduh dan menyiapkan pemrosesan.",
        "editor_applied": False,
        "editor_message": (
            "Pengaturan editor dari APK belum diterapkan ke pipeline asli. "
            "Saat ini mesin memakai konfigurasi AutoClip bawaan."
        ),
        "requested_editor": payload.editor.model_dump(),
        "requested_clip_count": payload.clip_count,
        "requested_aspect_ratio": payload.aspect_ratio,
        "requested_language": payload.language,
    }


@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str) -> dict[str, Any]:
    known = jobs.get(job_id)
    if not known:
        raise HTTPException(
            status_code=404,
            detail="Job tidak ditemukan di bridge ini. Kirim ulang video untuk membuat tugas baru.",
        )

    task = await upstream(
        "GET",
        f"/api/v1/youtube/tasks/{quote(job_id, safe='')}",
    )
    project_id = known["project_id"]
    download_status = str(task.get("status", "pending")).lower()
    download_progress = float(task.get("progress") or 0)

    if download_status in {"failed", "error"}:
        return {
            "id": job_id,
            "project_id": project_id,
            "status": "failed",
            "progress": download_progress,
            "message": task.get("error_message") or "Gagal mengunduh sumber video.",
            "clips": [],
        }

    if download_status != "completed":
        return {
            "id": job_id,
            "project_id": project_id,
            "status": "processing",
            "progress": min(45, download_progress * 0.45),
            "message": "Mengunduh video dan menyiapkan subtitle di server AutoClip.",
            "clips": [],
        }

    project = await upstream(
        "GET",
        f"/api/v1/projects/{quote(project_id, safe='')}",
        params={"include_clips": "true"},
    )
    project_status = str(project.get("status", "pending")).lower()
    raw_clips = project.get("clips") or []
    clips: list[dict[str, Any]] = []

    for item in raw_clips:
        clip_id = str(item.get("id") or "")
        if not clip_id:
            continue
        # Upstream's real download route is project-scoped and accepts clip_id.
        download_url = (
            f"{PUBLIC_UPSTREAM}/api/v1/projects/{quote(project_id, safe='')}"
            f"/download?clip_id={quote(clip_id, safe='')}"
        )
        clips.append({
            "id": clip_id,
            "title": item.get("title") or "AutoClip",
            "start_time": item.get("start_time"),
            "end_time": item.get("end_time"),
            "download_url": download_url,
            "status": str(item.get("status") or ""),
        })

    if project_status == "completed":
        return {
            "id": job_id,
            "project_id": project_id,
            "status": "completed",
            "progress": 100,
            "message": "Pemrosesan AutoClip selesai.",
            "clips": clips,
        }
    if project_status == "failed":
        return {
            "id": job_id,
            "project_id": project_id,
            "status": "failed",
            "progress": download_progress,
            "message": project.get("error_message") or "Pemrosesan AutoClip gagal.",
            "clips": clips,
        }
    return {
        "id": job_id,
        "project_id": project_id,
        "status": "processing",
        "progress": max(46, min(95, download_progress)),
        "message": "Mesin pipeline AutoClip sedang menganalisis dan membuat klip.",
        "clips": clips,
    }
