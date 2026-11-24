# -*- coding: utf-8 -*-
# 실행: 저장소 루트에서  python tests/test_pool_stock.py
"""후보 보관함(pool) 선적재를 확인한다. 외부 API는 부르지 않는다(대비 템플릿으로 만든다).

  1. 보관함이 1권이면 3권까지 채우고, 전부 pool 상태·주인 없음으로 둔다
  2. 기존 보관함 후보를 꺼내 쓰지 않는다(pending 으로 바뀌지 않는다)
  3. 표지와 일본어본이 채워진다
  4. 이미 3권이면 아무것도 만들지 않는다
  5. 사람이 '새 책 생성'을 누르면 보관함 3권이 그대로 나온다(Gemini 호출 없이)
"""
import asyncio
import os
import sys

sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(errors="replace")

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from fastapi import BackgroundTasks  # noqa: E402

import database  # noqa: E402
import main      # noqa: E402
import models    # noqa: E402

eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
models.Base.metadata.create_all(eng)
Session = sessionmaker(bind=eng)
database.SessionLocal = Session
main.database.SessionLocal = Session

calls = {"gemini": 0, "cover": 0}


async def _dead(*a, **k):
    calls["gemini"] += 1
    return None


async def _fake_cover(*a, **k):
    calls["cover"] += 1
    return "/static/covers/test.png"


main.gemini_request = _dead
main.REFILL_RETRY_WAIT = 0
main.generate_book_cover_art = _fake_cover

results = []


def check(label, ok, extra=""):
    results.append(ok)
    print(("  [통과] " if ok else "  [실패] ") + label + (" " + extra if extra else ""))


db = Session()
db.add(models.CandidateBook(title="원래 있던 보관 후보", author="a", genre="SF", synopsis="s", tags="#t",
                            status="pool", cover_image_url="/static/covers/old.png", i18n_ja='{"title":"x"}'))
db.commit()
db.close()

asyncio.run(main._stock_candidate_pool_if_needed())

db = Session()
pool = db.query(models.CandidateBook).filter(models.CandidateBook.status == "pool").all()
check("보관함 1권 → 3권으로 채운다", len(pool) == main.MIN_POOL_CANDIDATES, f"(현재 {len(pool)}권)")
check("보관 후보는 모두 주인이 없다", all(c.created_by is None for c in pool))
old = db.query(models.CandidateBook).filter(models.CandidateBook.title == "원래 있던 보관 후보").first()
check("기존 보관 후보를 꺼내 쓰지 않는다", old is not None and old.status == "pool")
new = [c for c in pool if c.title != "원래 있던 보관 후보"]
check("새 후보에 표지가 있다", all(c.cover_image_url for c in new) and calls["cover"] == len(new))
check("새 후보에 일본어본이 있다", all((c.i18n_ja or "").strip() for c in new))
pending = db.query(models.CandidateBook).filter(models.CandidateBook.status == "pending").count()
check("보여 주는 중(pending) 후보는 만들지 않는다", pending == 0)
db.close()

gemini_before = calls["gemini"]
asyncio.run(main._stock_candidate_pool_if_needed())
db = Session()
pool2 = db.query(models.CandidateBook).filter(models.CandidateBook.status == "pool").count()
check("이미 3권이면 더 만들지 않는다", pool2 == main.MIN_POOL_CANDIDATES and calls["gemini"] == gemini_before)
db.close()


async def _user_generates():
    db = Session()
    user = models.User(email="u@example.com", password_hash="x", nickname="독자")
    db.add(user)
    db.commit()
    cands = await main._produce_candidate_books(db, BackgroundTasks(), owner_user_id=user.id)
    db.commit()
    out = [(c.status, c.created_by == user.id) for c in cands]
    db.close()
    return out


gemini_before = calls["gemini"]
out = asyncio.run(_user_generates())
check("사람이 누르면 보관함 3권이 바로 나온다 (Gemini 호출 없음)",
      len(out) == 3 and all(s == "pending" and mine for s, mine in out) and calls["gemini"] == gemini_before,
      f"({out}, gemini {calls['gemini'] - gemini_before}회)")

print()
print("결과: " + ("모두 통과" if all(results) else "%d건 실패" % results.count(False)))
sys.exit(0 if all(results) else 1)
