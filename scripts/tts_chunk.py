# -*- coding: utf-8 -*-
"""tts_chunk.py - cut a Persian narration into TTS-sized chunks.

Usage:  python -X utf8 tts_chunk.py <script.txt> [--target 45] [--max 900] [--wps 2.4] > narration.txt

Input: plain narration, one beat (1-3 sentences) per line, blank lines between paragraphs.
Output: chunks headed «===== تکه N · m:ss تا m:ss =====», ready for tts_lint.py and for ElevenLabs.

Algorithm (same as a working production pipeline):
- a chunk closes when it reaches ~TARGET seconds of speech or would pass MAX characters
  (ElevenLabs advises < ~900 chars per request for a steady accent and quality);
- it only cuts at line (beat) boundaries, never inside a sentence;
- a very short tail (< 15 s) is merged into the previous chunk when it fits;
- times are estimated from words (~2.4 spoken Persian words per second).
"""
import argparse
import re
import sys

TAG = re.compile(r'\[[^\]]*\]\s*')


def mmss(s):
    s = int(round(s))
    return f'{s // 60}:{s % 60:02d}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path')
    ap.add_argument('--target', type=float, default=45)
    ap.add_argument('--max', type=int, default=900)
    ap.add_argument('--wps', type=float, default=2.4)
    a = ap.parse_args()
    text = open(a.path, encoding='utf-8-sig').read().replace('\r', '')
    beats = [x.strip() for x in text.split('\n') if x.strip()]

    def dur(t):
        return len(TAG.sub('', t).split()) / a.wps

    def size(t):
        return len(TAG.sub('', t))

    chunks, cur = [], []
    for b in beats:
        if cur and (sum(dur(x) for x in cur) >= a.target or size('\n'.join(cur + [b])) > a.max):
            chunks.append(cur)
            cur = []
        cur.append(b)
    if cur:
        if chunks and sum(dur(x) for x in cur) < 15 and size('\n'.join(chunks[-1] + cur)) <= a.max:
            chunks[-1] += cur
        else:
            chunks.append(cur)

    t0, out = 0.0, []
    for i, c in enumerate(chunks, 1):
        t1 = t0 + max(5.0, sum(dur(x) for x in c))
        out.append(f'===== تکه {i} · {mmss(t0)} تا {mmss(t1)} =====\n' + '\n'.join(c) + '\n')
        t0 = t1
    sys.stdout.write('\n'.join(out))


if __name__ == '__main__':
    main()
