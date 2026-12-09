# -*- coding: utf-8 -*-
# 실행: 저장소 루트에서  python tests/test_genre_profile.py
"""장르별 분위기·소재 표를 확인한다. 외부 API는 부르지 않는다.

  1. 생성에 쓰는 장르 9개가 모두 표에 있고, 분위기·추상·구체 소재가 비어 있지 않다
  2. 표의 분위기는 생성 프롬프트의 분위기 목록에 있는 것이다
  3. 구체 소재는 전부 표지 모티프 표에 걸린다 (generic 으로 떨어지지 않는다)
  4. 장르마다 대비 템플릿이 있어, AI가 실패해도 그 장르의 책이 만들어진다
"""
import io
import os
import re
import sys

sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(errors="replace")

import fallback_books  # noqa: E402
import main            # noqa: E402

results = []


def check(label, ok, extra=""):
    results.append(ok)
    print(("  [통과] " if ok else "  [실패] ") + label + (" " + extra if extra else ""))


src = io.open("main.py", encoding="utf-8").read()
fn = src[src.index("async def _produce_candidate_books("):]
genres = re.findall(r"'([^']+)'", fn[fn.index("genres = ["):fn.index("]", fn.index("genres = ["))])

P = main.GENRE_PROFILES
check("생성 장르 9개가 모두 표에 있다", sorted(genres) == sorted(P.keys()), str(set(genres) ^ set(P.keys())))
check("장르마다 분위기·추상·구체 소재가 있다",
      all(p.get("tones") and p.get("abstract") and p.get("concrete") for p in P.values()))

tones_block = fn[fn.index("tones = ["):fn.index("]", fn.index("tones = ["))]
all_tones = [getattr(main, n) for n in re.findall(r"\b(TONE_[A-Z]+)\b", tones_block)] or re.findall(r"'([^']+)'", tones_block)
bad_tone = [t for p in P.values() for t in p["tones"] if t not in all_tones]
check("표의 분위기는 프롬프트 분위기 목록에 있다", not bad_tone, str(bad_tone))

generic = []
for g, p in P.items():
    for kw in p["concrete"]:
        _, key = main._extract_central_motif(kw, g, kw)
        if key == "generic":
            generic.append((g, kw))
check("구체 소재가 모두 표지 모티프에 걸린다", not generic, str(generic))

no_tpl = [g for g in P if not fallback_books.pick(g, "ko") or not fallback_books.pick(g, "ja")]
check("장르마다 대비 템플릿이 있다", not no_tpl, str(no_tpl))

print()
print("결과: " + ("모두 통과" if all(results) else "%d건 실패" % results.count(False)))
sys.exit(0 if all(results) else 1)
