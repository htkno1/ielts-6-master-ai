# Listening audio assets

## Current status

`exercises.json` contains **no audio**. Every exercise has `audio_status: "not_available"` and `audio_url: null`. This is deliberate: the project does not ship Cambridge/IELTS past-paper recordings or any other copyrighted audio. Each exercise includes a complete natural transcript so that transcript-based study works offline.

**Transcript study is not the same as real listening practice.** Reading a transcript trains reading and vocabulary recognition; it does not train decoding connected speech, word stress, linking, intonation, accents, or listening under time pressure. Treat transcript mode as preparation and feedback, not as a substitute for listening to audio.

## Supplying your own licensed audio

You may attach your own recording, provided you have the right to use it. Suitable sources:

- A recording you made yourself (your own voice reading the supplied transcript, or your own original dialogue).
- Audio you recorded with the permission of everyone speaking.
- A file under a licence that permits your intended use (for example Creative Commons BY or CC0), with attribution retained.
- Public-domain audio.

Do **not** upload official IELTS/Cambridge recordings, commercial course audio, or any file you do not have permission to redistribute, even for personal study.

### Steps

1. Place the audio file on the **server machine** that runs the API, in a directory the backend process can read (for example `C:\Users\admin\ielts-6-master-ai\datasets\listening\audio\`). The API checks that the path exists; a missing file results in HTTP `409`.
2. Note the exercise ID from `exercises.json`: `lis_001` (Section 1), `lis_002` (Section 2), `lis_003` (Section 3), `lis_004` (Section 4).
3. Call the asset-registration endpoint with a Bearer JWT in the `Authorization` header:

   ```http
   POST /api/v1/listening/assets
   Content-Type: application/json
   Authorization: Bearer <access_token>

   {
     "exercise_id": "lis_001",
     "file_path": "C:\\Users\\admin\\ielts-6-master-ai\\datasets\\listening\\audio\\lis_001.mp3",
     "original_source": "Self-recorded by the project author, read from the supplied transcript",
     "license": "CC0 1.0 (author's own recording)"
   }
   ```

   Replace `file_path` with your own absolute or server-resolved path and describe the real source and licence accurately. Do not claim "own recording" for third-party audio.
4. Check registration with `GET /api/v1/listening/assets`. Repeat the POST for each exercise you supply audio for; use the matching `exercise_id` each time.

If the file does not exist at the registered path, the API responds with `409`, and no audio is attached. Registering an asset does **not** alter the shipped dataset's `audio_status` value; the API reports the current exercise metadata and audio status from its own layer. The transcript remains available regardless.

## Recommended practice order

1. Study the transcript once for vocabulary and structure.
2. Listen to your registered audio without reading the transcript and answer the questions under time limits.
3. Listen a second time, then read the transcript and check answers and distractor notes.
4. Repeat later without the transcript.

Keep the original licence notice and source information with any audio you add.
