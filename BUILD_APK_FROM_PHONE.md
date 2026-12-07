# Build LEX APK from an Android phone using GitHub

1. Open the LEX GitHub repository.
2. Choose **Add file → Upload files**.
3. Upload every item inside this ZIP to the repository root. Ensure `.github/workflows/android-build.yml` is included. If GitHub's mobile page hides dot-folders, switch the browser to Desktop site or upload the workflow separately.
4. Commit to `main`.
5. Open the repository's **Actions** tab.
6. Select **LEX Android Build** and press **Run workflow**.
7. Wait for the run to finish. A green check means the build job succeeded.
8. Open the successful run, scroll to **Artifacts**, and download `LEX-debug-apk`.
9. Extract that downloaded ZIP and install `app-debug.apk` on the Android device.

If the workflow fails, open the failed job and copy the first actual compiler/build error. Do not repeatedly change random Gradle versions.
