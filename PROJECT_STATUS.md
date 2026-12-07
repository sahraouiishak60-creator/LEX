# LEX project status — initial rebuild

Implemented in this source package:
- Compose Android app shell with black/yellow branding.
- Local project list create/delete.
- Wikimedia Commons search for image/video/audio and download.
- Source page, author, and license information display.
- Local video selection, start/end trim, MP4 export using Media3 Transformer.
- TTS preview for Arabic, English, French, Spanish using the device's installed engine.
- GitHub Actions workflow to build and upload a debug APK artifact.

Not implemented yet:
- Full timeline / multi-track editing.
- Combining multiple downloaded clips into a montage.
- Audio track mixing and music catalog integration.
- Caption/subtitle burn-in, transitions, filters, effects.
- Bundled neural AI voices, voice cloning, or cloud AI TTS integration.
- Release signing / Play Store build.

Validation note:
This package was generated as source code. A real Android Gradle build and device test must be performed by GitHub Actions and then on a physical device. Do not claim APK success until the workflow passes.
