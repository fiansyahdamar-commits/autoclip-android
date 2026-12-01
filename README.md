# AutoClip Android

Android client for turning an authorized YouTube video link into short highlight clips with automated editing options.

## Current status
- Mobile app UI and Android packaging workflow are in place.
- The debug APK build workflow has succeeded; download artifact `AutoClip-Android-debug` from GitHub Actions.
- Processing backend and rendering worker are **not deployed yet**. Auto Clip and Pro Editor controls are UI/request settings only until the backend implements them.
- Only process videos the user owns or has permission to use. No DRM or paywall circumvention.

## Build APK
Run the **Build AutoClip Android APK** workflow from the Actions tab.

## Backend contract
Set repository secret `VITE_API_BASE_URL` to the HTTPS backend URL.

- `POST /api/jobs` JSON: `url`, `clip_count`, `aspect_ratio`, `language`, and `editor`.
- `editor.preset`: `viral`, `podcast`, `gaming`, or `cinematic`.
- Editor booleans: `subtitles`, `smart_crop`, `remove_silence`, `transitions`, `background_music`, `smart_zoom`, `audio_normalize`.
- `GET /api/jobs/{job_id}` returns status, optional progress/message, and clips/results containing title, start/end time, and download_url.

Keep model-provider API keys on the backend, never in the APK. The backend must validate permissions for video sources and implement each editor option; merely sending the settings does not make rendering functional.
