# -*- coding: utf-8 -*-
# 실행: 저장소 루트에서  python tests/test_genre_profile.py
"""장르별 분위기·소재 표를 확인한다. 외부 API는 부르지 않는다.

  1. 생성에 쓰는 장르 9개가 모두 표에 있고, 분위기·추상·구체 소재가 비어 있지 않다
  2. 표의 분위기는 생성 프롬프트의 분위기 목록에 있는 것이다
  3. 구체 소재는 전부 표지 모티프 표에 걸린다 (generic 으로 떨어지지 않는다)
  4. 장르마다 대비 템플릿이 있어, AI가 실패해도 그 장르의 책이 만들어진다
  5. AI가 책마다 고른 장르가 저장된다
  6. 동시에 그리는 표지끼리, 그리고 지금 보이는 책과 표지 사물이 겹치지 않는다
"""
import io
import os
import re
import sys

sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(errors="replace")
# CI에는 키가 없다. 키가 비면 AI 단계를 건너뛰므로 가짜 값을 넣는다 (호출은 아래에서 가로챈다).
os.environ["GEMINI_API_KEY"] = "test-key"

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

# 5. AI가 책마다 고른 장르가 저장된다 (목록 밖 값은 주 장르로)
import asyncio, json  # noqa: E402
from fastapi import BackgroundTasks  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402
import database, models  # noqa: E402

eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
models.Base.metadata.create_all(eng)
S = sessionmaker(bind=eng)
database.SessionLocal = S
main.database.SessionLocal = S
seen = {}


class _Resp:
    status_code = 200

    def __init__(self, body):
        self._body = body

    def json(self):
        return self._body


async def _fake_gemini(payload, *a, **k):
    prompt = payload["contents"][0]["parts"][0]["text"]
    seen["has_genre_field"] = '"genre": "이 책의 실제 장르' in prompt
    books = [dict(title=f"책{i}", author="가상 작가", genre=g, synopsis="줄거리", tags=["#태그"])
             for i, g in enumerate(["청춘/로맨스", "SF/스페이스 탐험", "목록에 없는 장르"])]
    return _Resp({"candidates": [{"content": {"parts": [{"text": json.dumps(books, ensure_ascii=False)}]}}]})


async def _noop(*a, **k):
    return None

main.gemini_request = _fake_gemini
main.translate_candidates_to_ja = _noop


async def _gen():
    db = S()
    cands = await main._produce_candidate_books(db, BackgroundTasks(), count=3, reuse_pool=False)
    out = {c.title: c.genre for c in cands}
    db.close()
    return out

saved = asyncio.run(_gen())
check("프롬프트 JSON 형식에 장르 칸이 있다", seen.get("has_genre_field") is True)
check("AI가 고른 장르가 책마다 저장된다",
      saved.get("책0") == "청춘/로맨스" and saved.get("책1") == "SF/스페이스 탐험", str(saved))
check("목록 밖 장르는 주 장르로 바뀐다", saved.get("책2") in P, str(saved.get("책2")))

# 6. 표지 사물이 겹치지 않는다: 셋 다 지구본 이야기여도 서로 다른 사물로 그린다
main._MOTIF_CLAIMS.clear()
same = [("별빛 지구본과 낮잠 수리점", "힐링/일상소설", "지구본을 고치는 수리점. 시계와 나침반도 고친다."),
        ("손끝으로 굴리는 고요", "철학적 에세이", "낡은 지구본을 닦으며 모래시계를 바라본다."),
        ("밤하늘 지구본을 칠하는 다락방", "청춘/로맨스", "다락방에서 지구본을 칠하고 바이올린 악보를 펼친다.")]
picked = [main._cover_prompt(t, g, syn)[1] for t, g, syn in same]
check("동시에 그리는 표지 3장은 사물이 모두 다르다", len(set(picked)) == 3, str(picked))
again = main._cover_prompt(same[0][0], same[0][1], same[0][2])[1]
check("같은 책을 다시 그리면 자기 사물은 피하지 않는다", again == picked[0], f"{picked[0]} → {again}")
check("파일 이름의 모티프를 읽는다",
      main._motif_from_cover("/static/covers/cover_cand_5_ab12_m-music_box.png", "", "", "") == "music_box"
      and main._motif_from_cover("/static/covers/cover_book_3_ab_1700000000_m-globe.png", "", "", "") == "globe")

print()
print("결과: " + ("모두 통과" if all(results) else "%d건 실패" % results.count(False)))
sys.exit(0 if all(results) else 1)
