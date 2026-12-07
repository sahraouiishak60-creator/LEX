# LEX — Android Video Studio

LEX is an Android video-editing project with a black/yellow interface, a Wikimedia Commons media browser, basic video trimming/export, local project names, and text-to-speech preview.

## Current implemented scope

- Android app (Kotlin + Jetpack Compose), minimum Android 8.0 (API 26).
- Create and delete local project entries.
- Search Wikimedia Commons for images, videos, and audio by MIME type.
- Display attribution/license metadata returned by Commons and open the source file page.
- Download selected media into the app's private external `LEX_Media` folder.
- Pick a video from device storage, trim by start/end seconds, and export MP4 to the app's external Movies/LEX folder.
- Preview speech in Arabic, English, French, and Spanish through the Android TextToSpeech engine installed on the device.

## Important limitations — do not mistake these for completed features

This is a working starter editor, not a full professional NLE yet.

- Text-to-speech uses the device's installed Android TTS engine. It is not an integrated cloud AI voice service, voice cloning, or a bundled multi-speaker AI voice library.
- The Commons browser downloads assets and displays license/author information, but the user must open and verify each source page and comply with the exact license/attribution requirements.
- Downloaded media is stored in app-specific storage. The current editor's trim action selects a video from the Android file picker; it does not yet assemble downloaded media into a multi-track timeline.
- No multi-track timeline, transitions, captions renderer, audio mixing, background music catalog integration, or multi-clip montage is implemented in this version.
- Export uses Media3 Transformer and requires a supported input codec/container. Device performance and available storage affect export time.

## Build on GitHub (phone-friendly)

1. Create or open the repository `sahraouiishak60-creator/LEX`.
2. Upload the **contents** of this ZIP to the repository root (not the outer `LEX` folder).
3. Commit the files to the `main` branch.
4. Open **Actions** → **LEX Android Build** → **Run workflow**.
5. When the workflow succeeds, open the run and download the `LEX-debug-apk` artifact.
6. Extract the artifact ZIP; it contains `app-debug.apk`.

The GitHub Actions workflow builds the APK. This repository does not contain a prebuilt APK.

## Project structure

```text
LEX/
├── .github/workflows/android-build.yml
├── app/
│   ├── build.gradle.kts
│   └── src/main/
│       ├── AndroidManifest.xml
│       ├── java/com/lex/videoeditor/
│       │   ├── MainActivity.kt
│       │   ├── data/
│       │   ├── media/
│       │   └── voice/
│       └── res/
├── build.gradle.kts
├── gradle.properties
└── settings.gradle.kts
```

## Technology

- Android Gradle Plugin 8.7.3
- Kotlin 2.0.21
- Gradle 8.9 (installed in GitHub Actions)
- Android SDK 35
- Jetpack Compose + Material 3
- AndroidX Media3 Transformer 1.5.1
- OkHttp 4.12.0
