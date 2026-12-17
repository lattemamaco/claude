---
name: edit-reel
description: Edit a raw talking-head video into a finished 1080x1920 Instagram Reel. Cuts retakes, fillers and pauses, adds punch-in zooms, word-timed captions, text overlays and -14 LUFS audio, then reviews its own render. Use when the user drops a video in a folder and types /edit-reel, or asks to edit, cut or caption a reel.
---

# edit-reel

Turn one raw talking-head video into a finished Reel. Work in a folder called `edit` next to the raw file. Scripts live in `~/.claude/skills/edit-reel/scripts`. Call that folder $SK.

Inputs to read from the user's message: raw video path, optional style reference (a "style" folder of past reels, an Instagram link, or "none"), one-line topic. If a field is blank, do not stop. Use the default style, and take the topic from the transcript.

## Step 0. Set up
- Check `ffmpeg`, `python3`, and `faster_whisper` (pip install faster-whisper pillow numpy). Install `yt-dlp` only for an Instagram link. Explain each install command before running it.
- `ffprobe` the raw file. Phone clips often store 1280x720 with a rotation tag of -90, which means portrait 720x1280. ffmpeg autorotates. Check the colour tags. BT.709 SDR needs no conversion. HDR or HLG needs tone mapping before any render.
- Copy the raw file into `edit/raw.mp4`. Extract `audio.wav` (mono, 16k).

## Step 1. Learn the style
- With references: pull a frame every 0.5s, run ffmpeg scene detection for cut rhythm, note caption font, size, position, colours, words per line, active-word highlight, zooms, transitions, overlays, first-2-second pace, music. Write everything to `edit/STYLE.md`.
- Without references: copy `$SK/STYLE.default.md` to `edit/STYLE.md` and adjust positions to this video's face location.
- Find the face box from a few frames. Face centre is about (0.49, 0.41) of the frame in the first video. Update `FACE` in `build_reel.py` if it differs.

## Step 2. Transcribe
`python3 -I $SK/scripts/transcribe.py audio.wav transcript`
- It splits the audio into speech islands (silence of 0.3s or more at -60 dB) and transcribes each island alone with `medium.en`. This stops word times drifting across long pauses. A single whole-file pass put words up to 0.75s off.
- Outputs `transcript.json` (words with island numbers and indices) and `transcript.txt`.
- Whisper invents "Thank you", "you", "thing" and "See you next time" on room noise and padding. Treat zero-length words after a phrase and tiny low-energy islands as phantoms. Measure island loudness and peak before trusting a short island.
- Numbers get misheard ("two nights, three days" became "293 days"). Check numbers against the rest of the script and ASK the creator to confirm any number that goes on screen.

## Step 3. Cut list (STOP and wait for the user's OK)
- Write `decisions.json` (see `$SK/decisions.example.json`): `replace` (fix misheard words), `phantom` (word indices to hide with no cut), `drops` (word ranges to cut with a kind and reason).
- Rules: keep the LAST take of a retake. Cut fillers (um, uh, you know, filler like), stutters, false starts. Trim every pause over 0.3s down to 0.10s.
- Mark any creative trim as `"optional": true` (for example a weak first sentence that delays the hook). Recommend it, and let the user veto.
- If a retake leaves a stray word at a splice, re-pick the keep range so both joins land in silence. In the first video, joining the first clean "I see you" to the second take "And I hear you..." fixed a stray "but".
- `python3 -I $SK/scripts/plan_cuts.py` writes `cuts.json`, `cut_list.md`, `clean_script.txt`. Cut points snap to digital silence (-60 dB) or the quietest 10ms frame, then get 8ms fades.
- Check the cuts: `render_audio_preview.py audio.wav preview_audio.wav`, then `verify_audio.py preview_audio.wav`. Compare with `clean_script.txt`. Whisper wording varies between runs, so look for clipped or doubled words only.
- Show the user the cut list (time, removed text, reason), the pause total, the raw and clean durations, the cleaned script, and every open question. Then wait.

## Step 4. Edit and render
`python3 -I $SK/scripts/build_reel.py raw.mp4 final.mp4`
- Pass 1 cuts one ffmpeg clip per segment (alternating 100% and 110% crop centred on the face), then concats. Do NOT put all segments in one filter graph. That ran out of memory.
- Pass 2 adds overlays and burns ASS captions from `build/captions.ass`.
- Audio: gain plus `alimiter`, iterated to -14 LUFS with a peak near -1 dB. `loudnorm` alone stopped at -15.3 LUFS on this very quiet source.
- Output 1080x1920, 30fps, H.264 crf 18, AAC 192k, BT.709 tags, faststart.
- Write `overlays.json` per `$SK/overlays.example.json`. Each overlay triggers on a phrase in the cleaned script (`at`, optional `n` for the nth match) with styles `pill`, `stat`, `hook`. `*word*` marks gold text.

### Minimal variant (creator's favourite)
Run `python3 -I $SK/scripts/make_sfx.py` once, copy `$SK/fonts/Poppins-ExtraBold.ttf` to `edit/build/fonts/`, add `"holds"` to decisions.json for any comedic beat, then `python3 -I $SK/scripts/build_reel_minimal.py raw.mp4 final_minimal.mp4`. Style notes are in `$SK/STYLE.minimal.md`. Edit the `HOOK` lines and the special phrases (`mad respect`, `holy cow`) at the top of that script for a new video. The classic pill-and-overlay build is `build_reel.py`.

## Step 5. Review your own work
Do all of these before showing anything:
1. Pull a frame at every overlay and tile them (sheets of 8). Check readability, timing, and no ghosting from two overlays at once.
2. Pull a frame just after every cut. Check face fully in frame, alternating zoom, caption not on the face.
3. Check the first 2.7 seconds at 4 timestamps for the hook.
4. Check the last 3 seconds. Overlays must end before the video ends.
5. Caption width: widest group under 940px at 80px Inter Bold.
6. Safe zones: nothing inside the top 250px or bottom 400px. Hook card top is at y 262 or lower. Caption bottom is at y 1505 or higher up. Pills sit at y 1216 to 1374.
7. Loudness is -14 LUFS plus or minus 0.3, peak under -1 dB. Duration matches `cuts.json`.
Fix, re-render, then show.

## Step 6. Hand off
Give: final video path, 3 hook options for the on-screen title, and a short Instagram caption. Send the file to the user.

## Rules learned from feedback
Add every piece of user feedback below as a dated rule. Keep each rule to one or two lines.

- 2026-12-17 (own review) Overlays that repeat the caption word for word look cluttered. Use overlays for numbers, names, and punchline moments. Keep about one overlay per 6 seconds. Zoom changes carry the rest of the rhythm.
- 2026-12-17 (own review) Minimum on-screen time for an overlay is 0.8s. Merge fast lists ("I see you, I hear you, I feel you") into one card.
- 2026-12-17 (own review) A phrase said twice needs the right `n`. "for two nights" matched the first mention and ghosted over a later overlay.
- 2026-12-17 (own review) Hook text above the head must stay below y 262 and above the hair. Two short lines at 72px fit.
- 2026-12-17 (own review) Sentence case captions read warmer than all caps for heartfelt content.
- 2026-12-17 (creator) Confirmed number: "2 nights, 3 days". Always confirm numbers before burning them in.
- 2026-12-17 (creator) Prefers the minimal style: one heavy lowercase word at a time, like her sample. Funny moments get ALL CAPS gold cards plus a sticker and a sound (MAD RESPECT, HOLY COW with a cow head and a moo).
- 2026-12-17 (creator) Wants a typewriter hook with typing sounds in the first 3 seconds, plus chimes and swooshes where they fit.
- 2026-12-17 (own review) Check actual rendered text width. libass shrinks Poppins to 0.554 of the size you set. Measure with a test frame before trusting any size.
- 2026-12-17 (own review) SFX peaks sit below speech level. Measure SFX windows against speech RMS after mixing.
- 2026-12-17 (creator) Too many zoom-ins. Stay at the original wide framing and punch in only on emphasis moments (MAD RESPECT, HOLY COW, ugly cry, gave it to God, I see you, amazing job, closing line). Use an eased 0.18s zoom to 108 to 112 percent about the face, not a hard crop on every cut.
- 2026-12-17 (creator) Video looked blurry. Source is 720p stretched to 1080p, so denoise lightly (hqdn3d 1.5:1.5:3:3), scale with lanczos once, then sharpen luma only (unsharp 5x5 1.3 plus 3x3 0.6). Never touch colour. Compare face crops at 100 percent before and after.
- 2026-12-17 (creator) Use a real cow photo for the HOLY COW sticker, not a cartoon. Cut it out with a border flood fill on the white background, crop to head and shoulders, fade the lower edge, add a white sticker edge. Photo lives in assets/cow_photo.jpg.
- 2026-12-17 (own review) Keep the final file near 60 MB (crf 21, maxrate 8M). The first crf 16 render was 164 MB, and the creator already hit a storage warning on her device.
- 2026-12-17 (creator) 'Noooo don't zoom in like that.' Zooms are OFF by default (REEL_ZOOMS=0). Keep the original wide framing. Only add a zoom if the creator asks, and ask what kind first (hard cut or smooth).
