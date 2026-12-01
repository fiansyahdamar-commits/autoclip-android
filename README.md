# AutoClip Android

Android client for turning an authorized YouTube video link into short highlight clips with automated editing options.

## Current status
- Mobile app UI and Android packaging workflow are in place.
- The debug APK build workflow has succeeded; download artifact `AutoClip-Android-debug` from GitHub Actions.
- An integration bridge has been added in `backend-adapter/` to connect the Android app to the original AutoClip FastAPI/Celery backend. The bridge is source code only; it is **not hosted or deployed yet**.
- The original AutoClip server still needs a machine with Docker, Redis, persistent storage, FFmpeg, worker services, and a configured AI model provider. The mobile editor controls are currently passed through as requested settings; they are **not yet mapped** to the original processing pipeline.
- Only process videos the user owns or has permission to use. No DRM or paywall circumvention.

## Build APK
Run the **Build AutoClip Android APK** workflow from the Actions tab.

## Backend integration\nSee [`backend-adapter/README.md`](backend-adapter/README.md) for running the bridge beside the original AutoClip server. Set `VITE_API_BASE_URL` to the bridge HTTPS URL before building the APK.\n\n## Backend contract
Set repository secret `VITE_API_BASE_URL` to the HTTPS backend URL.

- `POST /api/jobs` JSON: `url`, `clip_count`, `aspect_ratio`, `language`, and `editor`.
- `editor.preset`: `viral`, `podcast`, `gaming`, or `cinematic`.
- Editor booleans: `subtitles`, `smart_crop`, `remove_silence`, `transitions`, `background_music`, `smart_zoom`, `audio_normalize`.
- `GET /api/jobs/{job_id}` returns status, optional progress/message, and clips/results containing title, start/end time, and download_url.

Keep model-provider API keys on the backend, never in the APK. The backend must validate permissions for video sources and implement each editor option; merely sending the settings does not make rendering functional.
