#!/usr/bin/env python3
"""agree.py [DAY]   the two page readers, compared on every identifier that either of them finds, not only on the few that a package sent."""
import csv, datetime, os, sys
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r + '/tests'); import recount2 as B
DAY = sys.argv[1] if len(sys.argv) > 1 else '2026-12-26'; P = f'{r}/data/pages/{DAY}/'; day = datetime.date.fromisoformat(DAY)
A = {x['id']: x for x in csv.DictReader((l for l in open(r + '/data/days.tsv') if not l.startswith('#')), delimiter='\t')}
B.read_openai(P + 'openai.md', 'openai.md'); B.read_anthropic(P + 'anthropic.md', 'anthropic.md'); B.read_cohere(P + 'cohere.md', 'cohere.md'); B.read_mistral(P); B.read_google(P, day)
cl = B.changelog_notes(P); mp = open(P + 'google-models.md').read(); bad = same = 0
for i in sorted(set(A) | set(B.FACTS) | set(B.NEAR)):
    b = B.state_of(i, day, mp, cl); b = (b[0], b[1]); a = (A[i]['state'], A[i]['shutdown']) if i in A else ('no announced day', '')
    if b[0] == 'other provider': b = ('no announced day', '')
    if a == b: same += 1
    else: bad += 1; print(f'{i}: first {a}, second {b}  [{A.get(i, {}).get("source", "-")}]')
print(same, 'the same;', bad, 'differ'); sys.exit(bool(bad))
