# AutoClip Android

Android client prototype for turning an authorized YouTube video link into short highlight clips.

## Current status

- Mobile UI: scaffolded.
- Android packaging: GitHub Actions workflow added.
- Processing backend: **not deployed yet**. The app will not generate clips until a compatible backend is deployed and configured.
- YouTube processing: only process videos the user owns or has permission to use. No DRM or paywall circumvention.

## Build APK

Run the **Build AutoClip Android APK** workflow from the Actions tab. The debug APK is uploaded as the `AutoClip-Android-debug` artifact.

## Backend contract expected by the app

Set the GitHub Actions repository secret `VITE_API_BASE_URL` to the HTTPS base URL of the backend.

The client currently expects:
- `POST /api/jobs` JSON body: `{ "url": "...", "clip_count": 5, "aspect_ratio": "9:16", "language": "id" }`
- `GET /api/jobs/{job_id}` to return status, optional progress/message, and completed clips.
- Completed clips may be returned in `clips` or `results`, with `title`, `start_time`, `end_time`, and `download_url`.

Do not put model-provider API keys in the Android app. Keep provider credentials on the backend.

## Next phase

Implement and deploy the processing API and worker, then configure `VITE_API_BASE_URL` and rebuild the APK.
