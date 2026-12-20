# Ghost online preview

The production site is [Ghost](https://ghost-threesix.vercel.app/). The public library lives at /app/ and shared links use /lesson/{id}. The creator workspace lives at /app/#studio and the operator dashboard at /monitor/.

## Deployment checklist

Use the website directory as the Vercel project root. Connect a private Blob store and set BLOB_READ_WRITE_TOKEN, GHOST_CREATOR and GHOST_ADMIN in production. Keep the two access keys distinct. Never bundle environment files in the site or APK.

The submission snapshot includes the deployment assets. To regenerate them, use these steps.

- Copy the verified [Depth Anything V2 Small FP16 model](https://huggingface.co/onnx-community/depth-anything-v2-small) under Apache 2.0 from tmp/depth-small.onnx into website/runtime/. See the processor README for the model source.
- From onnxruntime-web 1.22.0 copy ort.wasm.bundle.min.mjs, ort-wasm-simd-threaded.mjs and ort-wasm-simd-threaded.wasm from dist/ into website/runtime/.
- Build the Android preview with gradlew.bat -PsubmissionArm64 assembleDebug. Copy app/build/outputs/apk/debug/app-debug.apk to website/Ghost.apk and match the signing certificate SHA-256 in .well-known/assetlinks.json. Changing the signing key requires updating the fingerprint.
- Copy the credited walkthrough to website/walkthrough.mp4. Verify the public URLs from an anonymous browser after deploying.
- If the domain changes update the Android manifest, GhostActivity and app/cloud.js together.

## Processing

The browser builds per-camera relative depth previews from one to three videos. Keep the tab open. Only the silent replay is stored online. Creation requires a creator invite or existing workspace key. Publication is public and there is currently no self-service removal UI.

The bundled stereo players in demos/ use recordings from [Humyn Labs](https://huggingface.co/datasets/humyn-labs/APAC-Egocentric-Stereo-Labeled) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). They use cropped and reconstructed excerpts. The standalone laptop processor supports separate calibrated workflows.
