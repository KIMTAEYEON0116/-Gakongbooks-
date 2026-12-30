# -*- coding: utf-8 -*-
# 실행: 저장소 루트에서  python tests/test_library_archive.py
"""책이 아카이브된 뒤에도 내 서재에 내 감상이 남는지 확인한다.

  1. 채팅만 한 책(담기 X)도 아카이브 후 서재에 남는다
  2. 담아 둔 책의 '내가 쓴 글'이 아카이브 후에도 0개가 되지 않는다
  3. 번역본(textJa/textKo)이 함께 내려간다
  4. 남의 글은 섞이지 않는다

아카이브는 실제 함수(_auto_archive_expired_books)로 돌린다. 메모리 SQLite만 쓴다.
"""
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(errors="replace")

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import main    # noqa: E402
import models  # noqa: E402

eng = create_engine("sqlite://")
models.Base.metadata.create_all(eng)
db = sessionmaker(bind=eng)()

me = models.User(email="me@test.com", nickname="나", password_hash="x")
other = models.User(email="o@test.com", nickname="남", password_hash="x")
old = models.get_kst_now() - timedelta(days=30)
chat_only = models.Book(title="채팅만", author="a", genre="g", synopsis="s", tags="", deadline_days=10, created_at=old)
saved = models.Book(title="담은 책", author="a", genre="g", synopsis="s", tags="", deadline_days=10, created_at=old)
db.add_all([me, other, chat_only, saved]); db.flush()
db.add(models.Library(user_id=me.id, book_id=saved.id))
db.add_all([
    models.ChatMessage(book_id=chat_only.id, user_id=me.id, content="좋았어요", content_ja="良かったです"),
    models.ChatMessage(book_id=saved.id, user_id=me.id, content="두 번째", created_at=old + timedelta(hours=2)),
    models.ChatMessage(book_id=saved.id, user_id=me.id, content="첫 번째", created_at=old + timedelta(hours=1)),
    models.ChatMessage(book_id=saved.id, user_id=other.id, content="남의 글"),
])
db.commit()

ok = True


def check(label, cond, detail=""):
    global ok
    print("  [%s] %s %s" % ("통과" if cond else "실패", label, detail))
    ok &= bool(cond)


before = {b["id"]: b for b in main.get_library_books(current_user_id=me.id, db=db)}
archived = main._auto_archive_expired_books(db)
check("두 책 모두 아카이브됨", archived == 2 and db.query(models.ChatMessage).count() == 0)

after = {b["id"]: b for b in main.get_library_books(current_user_id=me.id, db=db)}
check("채팅만 한 책이 서재에 남음", chat_only.id in after)
check("담은 책의 내 글 수 유지", len(after.get(saved.id, {}).get("writings", [])) == len(before[saved.id]["writings"]) == 2)
check("남의 글은 안 섞임", all(w["text"] != "남의 글" for b in after.values() for w in b["writings"]))
check("작성 순서대로 정렬", [w["text"] for w in after[saved.id]["writings"]] == ["첫 번째", "두 번째"])
check("번역본 함께 내려감", after[chat_only.id]["writings"][0]["textJa"] == "良かったです")
check("담기 여부 유지", after[saved.id]["is_saved"] and not after[chat_only.id]["is_saved"])

print("결과:", "전부 통과" if ok else "실패 있음")
sys.exit(0 if ok else 1)
