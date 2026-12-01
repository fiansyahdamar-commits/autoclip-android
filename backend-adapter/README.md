# AutoClip Android ↔ upstream server bridge

This adapter reuses the processing engine in [zhouxiaoka/autoclip](https://github.com/zhouxiaoka/autoclip). It does not copy or rewrite that engine.

## What it does

- Exposes the Android app contract: `POST /api/jobs` and `GET /api/jobs/{job_id}`.
- Calls upstream `POST /api/v1/youtube/download`; the upstream server handles download, subtitle preparation, and starts its own automatic pipeline.
- Polls the upstream task and project status, then maps completed clips to the upstream clip-download endpoint.

## Run it next to the upstream AutoClip server

The upstream project must already be running with its Docker Compose stack, Redis, Celery worker, persistent `data` and `uploads` storage, FFmpeg, and required speech/model components.

```bash
cd backend-adapter
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
UPSTREAM_AUTOCLIP_URL=http://127.0.0.1:8000 uvicorn main:app --host 0.0.0.0 --port 8010
```

Set the Android build variable `VITE_API_BASE_URL` to the HTTPS URL of this bridge, then rebuild the APK.

## Important limitations / deployment safety

- This is an integration layer, not a hosted server. It does not provision compute, Redis, disk, or a public HTTPS domain.
- The upstream YouTube task status is held in memory by the upstream process, and this bridge keeps a small in-memory task-to-project map. Restarting either process can interrupt mobile status tracking; production should persist job mappings and task state.
- Do not expose this bridge or the upstream API publicly until authentication, per-user quotas, upload limits, and abuse protection are configured. CORS is not authentication.
- The Android editor settings are accepted and reported back, but are **not yet mapped** to the upstream processing configuration. Clip count and aspect ratio are also recorded as requested values only; upstream pipeline defaults still apply.
- The upstream AutoClip engine may require a configured LLM provider for highlight analysis. Local Whisper subtitle support does not mean all AI analysis runs without a model. A local Ollama/LM Studio model can avoid a paid API key if the server has sufficient resources.
- Only process videos the user owns or is authorized to use. This bridge does not bypass DRM, private access, or paywalls.

## Upstream references

- Docker deployment: https://github.com/zhouxiaoka/autoclip/blob/main/docs/DOCKER.en.md
- Compose services: https://github.com/zhouxiaoka/autoclip/blob/main/docker-compose.yml
- API source: https://github.com/zhouxiaoka/autoclip/tree/main/backend/api/v1
- License: MIT (see upstream LICENSE).
