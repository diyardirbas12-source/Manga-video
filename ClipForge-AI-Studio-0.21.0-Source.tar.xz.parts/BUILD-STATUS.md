# ClipForge AI Studio — source build verification

The 0.21.0 source archive is split under `ClipForge-AI-Studio-0.21.0-Source.tar.xz.parts/`.
The build requires all parts, in numeric order. The currently uploaded set is incomplete; do not treat it as an installable APK.

## Build
- Reassemble the base64 text parts and decode to tar.xz.
- Verify archive integrity with `tar -tJf`.
- Extract and build with JDK 17, Android SDK 36 and Gradle 8.13.
- Run `gradle :app:testReleaseUnitTest :app:assembleRelease`.
- Verify the signed APK with apksigner before distribution.

The existing 0.19.0 APK is not the 0.21.0 release. Device testing remains necessary.
