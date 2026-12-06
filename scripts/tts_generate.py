# -*- coding: utf-8 -*-
"""tts_generate.py - voice a chunked Persian narration with ElevenLabs, chunk by chunk.

Usage:  set ELEVENLABS_API_KEY, then
        python -X utf8 tts_generate.py narration.txt <voice_id> [--model eleven_v4] [--out out_dir] [--lexicon ../lexicon.json]

- input = output of tts_chunk.py (chunks headed «===== ... =====»)
- lexicon swap is applied only to the text sent to TTS (whole-word, case-insensitive)
- request stitching: previous_text / next_text = 400 chars of neighbour chunks, tags stripped;
  skipped on eleven_v3 (it rejects them); if any model rejects them, the chunk is resent without them
- language_code "fa" on v3/v4 (--lang), optional fixed --seed for consistent takes
- writes out_dir/chunk-01.mp3, chunk-02.mp3, ... (no external packages needed)
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

TAG = re.compile(r'\[[^\]]*\]\s*')
HEAD = re.compile(r'^=====.*=====\s*$', re.M)
SETTINGS = {'stability': 0.5, 'similarity_boost': 0.8, 'style': 0.0, 'speed': 1.0, 'use_speaker_boost': True}


def load_lexicon(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as f:
        return json.load(f).get('lexicon', [])


def spoken(text, lex):
    for e in lex:
        text = re.sub(r'(?<![\w‌])' + re.escape(e['from']) + r'(?!\w)', e['to'], text, flags=re.I)
    return text


def tts(key, voice, model, text, prev=None, nxt=None, lang=None, seed=None):
    body = {'text': text, 'model_id': model, 'voice_settings': SETTINGS}
    if lang:
        body['language_code'] = lang
    if seed is not None:
        body['seed'] = seed
    if prev:
        body['previous_text'] = prev
    if nxt:
        body['next_text'] = nxt
    req = urllib.request.Request(
        f'https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128',
        data=json.dumps(body).encode('utf-8'),
        headers={'xi-api-key': key, 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path')
    ap.add_argument('voice')
    ap.add_argument('--model', default='eleven_v4')
    ap.add_argument('--out', default='tts_out')
    ap.add_argument('--lexicon', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lexicon.json'))
    ap.add_argument('--seed', type=int, default=None, help='same seed for every chunk (more consistent takes)')
    ap.add_argument('--lang', default='fa', help='language_code sent on v3/v4; "" to skip')
    a = ap.parse_args()
    key = os.environ.get('ELEVENLABS_API_KEY')
    if not key:
        sys.exit('set ELEVENLABS_API_KEY first')
    v3 = a.model.startswith('eleven_v3')  # v3 rejects previous_text/next_text
    lang = a.lang if a.lang and a.model.startswith(('eleven_v3', 'eleven_v4')) else None
    lex = load_lexicon(a.lexicon)
    raw = open(a.path, encoding='utf-8-sig').read().replace('\r', '')
    chunks = [c.strip() for c in HEAD.split(raw) if c.strip()]
    sent = [spoken(c, lex) for c in chunks]
    plain = [TAG.sub('', s).strip() for s in sent]
    os.makedirs(a.out, exist_ok=True)
    for i, text in enumerate(sent):
        prev = plain[i - 1][-400:] if i > 0 and not v3 else None
        nxt = plain[i + 1][:400] if i + 1 < len(sent) and not v3 else None
        try:
            audio = tts(key, a.voice, a.model, text, prev, nxt, lang, a.seed)
        except urllib.error.HTTPError as e:
            if e.code in (400, 422) and (prev or nxt or lang):
                try:  # model without stitching / language_code support
                    audio = tts(key, a.voice, a.model, text, seed=a.seed)
                except urllib.error.HTTPError as e2:
                    sys.exit(f'chunk {i + 1}: HTTP {e2.code} {e2.read()[:300]!r}')
            else:
                sys.exit(f'chunk {i + 1}: HTTP {e.code} {e.read()[:300]!r}')
        dst = os.path.join(a.out, f'chunk-{i + 1:02d}.mp3')
        with open(dst, 'wb') as f:
            f.write(audio)
        print(f'{dst}  ({len(text)} chars)')


if __name__ == '__main__':
    main()
