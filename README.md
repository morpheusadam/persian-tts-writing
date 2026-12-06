# persian-tts-writing

A Claude skill for writing Persian (Farsi) text that an AI voice reads correctly: narration, voiceover, YouTube scripts. It was built for ElevenLabs v3/v4, and the rules apply to most TTS engines.

اسکیل Claude برای نوشتن متن فارسی که صدای هوش مصنوعی (ElevenLabs) درست بخواند: مکث فقط با علامت نگارشی، عدد با حروف، اسم خارجی لاتین، رفع هم‌نویسه و کسره‌ی اضافه‌ی اشتباه، تگ لحن پله‌پله، تکه‌بندی ۴۵ ثانیه‌ای و پیوستگی بین تکه‌ها. هر قانون از یک اشتباه واقعی در صدای ساخته‌شده درآمده.

## What is inside
| File | What it does |
|---|---|
| `SKILL.md` | Workflow and settings Claude follows |
| `references/rules-fa.md` | Full rules in Persian, with examples |
| `scripts/tts_chunk.py` | Splits narration into ~45 s / ≤900-char chunks at beat boundaries |
| `scripts/tts_lint.py` | Checks chunks: forbidden marks, digits, abbreviations/units, missing half-spaces, long sentences, foreign names, homographs, ezafe risk, tag energy |
| `scripts/tts_generate.py` | Voices each chunk with ElevenLabs, with lexicon swap and request stitching |
| `lexicon.json` | Pronunciation swaps (`from` → `to`) |

## Install
```bash
git clone https://github.com/morpheusadam/persian-tts-writing ~/.claude/skills/persian-tts-writing
```
Claude Code loads it automatically when you ask for Persian narration or TTS text.

## Use the scripts alone
```bash
python -X utf8 scripts/tts_chunk.py script.txt > narration.txt   # one beat per line in script.txt
python -X utf8 scripts/tts_lint.py narration.txt                # repeat until 0 ERROR
ELEVENLABS_API_KEY=... python -X utf8 scripts/tts_generate.py narration.txt <voice_id>
```
Python 3.8+ is enough; there are no dependencies.

## Credits
Parts of the rules were merged from [denizpan/elevenlabs-skill](https://github.com/denizpan/elevenlabs-skill) and [mmgghh/persian-writing-skills](https://github.com/mmgghh/persian-writing-skills) (both MIT).

## License
MIT
