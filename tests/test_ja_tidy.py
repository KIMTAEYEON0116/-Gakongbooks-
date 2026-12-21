# -*- coding: utf-8 -*-
"""일본어 번역본 저장 직전 정리 규칙 점검 (DB·네트워크 불필요).

실행: python tests/test_ja_tidy.py
"""
import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main  # noqa: E402

fails = []


def check(name, cond):
    print(("  OK  " if cond else " FAIL ") + name)
    if not cond:
        fails.append(name)


d = main.tidy_i18n_ja({
    "title": "『ピンクのペンダント』",
    "memorable_quote": "「秘密は暴かれた瞬間に始まる。」",
    "endorsement_quote": "「古い眼鏡」と「新しい目」",
    "immersion_data": json.dumps({"table_of_contents": [
        {"chapter_number": "第1章", "title": "第1章 片思いの残像"},
        {"chapter_number": "第2章", "title": "第二章　時間の残像"},
        {"chapter_number": "第3章", "title": "第三の男"},
        {"chapter_number": "第4章", "title": "第4章"},
    ]}, ensure_ascii=False),
})
toc = [c["title"] for c in json.loads(d["immersion_data"])["table_of_contents"]]
check("제목 전체를 감싼 괄호를 벗긴다", d["title"] == "ピンクのペンダント")
check("인용문 전체를 감싼 괄호를 벗긴다", d["memorable_quote"] == "秘密は暴かれた瞬間に始まる。")
check("문장 속 괄호는 건드리지 않는다", d["endorsement_quote"] == "「古い眼鏡」と「新しい目」")
check("목차 제목의 장 번호를 뗀다", toc[:2] == ["片思いの残像", "時間の残像"])
check("장 번호가 아닌 제목은 그대로 둔다", toc[2] == "第三の男")
check("장 번호뿐인 제목을 빈칸으로 만들지 않는다", toc[3] == "第4章")
check("깨진 목차가 와도 멈추지 않는다", main.tidy_i18n_ja({"immersion_data": "{"})["immersion_data"] == "{")

book = SimpleNamespace(title="깨진 렌즈", i18n_ja=json.dumps({"title": "砕けたレンズ"}, ensure_ascii=False))
check("메시지 속 책 제목을 화면 제목과 맞춘다",
      main.align_book_title_ja("『割れたレンズ』へようこそ", "『깨진 렌즈』에 오신 것을", book) == "『砕けたレンズ』へようこそ")
check("다른 책 제목은 바꾸지 않는다",
      main.align_book_title_ja("『別の本』", "『다른 책』", book) == "『別の本』")
check("책을 못 찾아도 원래 번역을 돌려준다",
      main.align_book_title_ja("『割れた』", "『깨진 렌즈』", None) == "『割れた』")

print("실패 %d건" % len(fails))
sys.exit(1 if fails else 0)
