---
name: persian-tts-writing
description: Write and fix Persian (Farsi) text that will be read by an AI voice (ElevenLabs v3/v4 or any TTS), such as narration, voiceover, YouTube scripts or audiobook text. Use whenever Persian text is written, edited or checked for text-to-speech, when a Persian TTS output mispronounces words, pauses wrongly or sounds flat, or when narration must be split into TTS chunks. Covers punctuation-only pause control, numbers in words, Latin spelling for foreign names, homographs, false ezafe, audio tags with energy steps, chunking (~45 s / 900 chars), request stitching and a pronunciation lexicon. Includes a linter and a chunker.
---

# Persian TTS writing

Text written for the eye fails when a voice reads it. This skill makes Persian text that ElevenLabs (v3/v4) reads correctly on the first take. Every rule here came from a real mistake heard in generated audio.

Full rules (Persian): `references/rules-fa.md`. Read it before writing or fixing narration.

## Workflow
1. **Write beats.** Plain narration, one beat (1-3 sentences) per line. Apply `references/rules-fa.md` while writing: numbers in words, only «.» «،» «...» as pauses, sentences ≤ 20 words, hard foreign names in Latin, no homographs.
2. **Chunk.** `python -X utf8 scripts/tts_chunk.py script.txt > narration.txt`
   Defaults: ~45 s per chunk, max 900 chars, cut only between beats, a tail < 15 s joins the previous chunk.
3. **Lint until 0 ERROR.** `python -X utf8 scripts/tts_lint.py narration.txt`
   Fix every ERROR (forbidden marks, digits, long sentences, Latin words with Persian suffixes, foreign names in Persian script, homographs, copula ezafe risk, tag energy jumps). Read the WARNs and fix the real ones.
4. **Generate with stitching.** For each chunk send the last ~400 chars of the previous chunk as `previous_text` and the first ~400 chars of the next one as `next_text` (tags stripped, lexicon applied). If the model rejects these fields, resend without them. Example: `scripts/tts_generate.py`.
5. **Listen and close the loop.** For each mistake heard:
   - one name misread → add it to `lexicon.json` (`from` = text spelling, `to` = spelling the voice reads right). It is swapped only in the text sent to TTS; the script keeps the real spelling.
   - a general pattern → add a line to `references/rules-fa.md` and, if possible, a pattern to `scripts/tts_lint.py`.

## Settings that work
- Model `eleven_v4` (fallback `eleven_v3`, then `eleven_multilingual_v2`). No SSML or `<break>`: pauses come only from punctuation.
- stability 0.5, similarity_boost 0.8, style 0, speed 1.0, use_speaker_boost on.
- Generate chunk 1 first and listen (tags are sometimes read aloud); then the rest. Take 2-3 versions of a weak chunk instead of rewriting at once.
- Tags (`[measured]`, `[slightly tense]`, `[warm]`) only at sentence start, at most one per two sentences. A chunk starts at energy level ≤ 3 and at most one step above the previous chunk's last tag. Ending tags (`[conclusive]`) only on the last chunk.

## Fixing a reported mistake (editor prompt pattern)
When asked to fix a chunk after a listening note, return JSON so lessons are kept:
```json
{"text": "<fixed chunk>",
 "lexicon": [{"from": "Polymarket", "to": "پالی‌مارکت", "note": "read as play-market"}],
 "rules": ["<one new general rule, if any>"]}
```
Change only what the note asks plus anything that breaks the rules; keep meaning, tone and length. Merge new `lexicon` items into `lexicon.json` and new `rules` into `references/rules-fa.md` so the same mistake never comes back.

## Files
- `references/rules-fa.md`: all rules, in Persian, with examples.
- `scripts/tts_chunk.py`: beats → chunks with `===== تکه N · m:ss تا m:ss =====` headers.
- `scripts/tts_lint.py`: checks a chunked narration file; exit code 1 if any ERROR.
- `scripts/tts_generate.py`: minimal ElevenLabs call per chunk with lexicon swap and stitching (needs `ELEVENLABS_API_KEY`).
- `lexicon.json`: pronunciation swaps.
