# -*- coding: utf-8 -*-
"""일본어 번역 검수(2026-12-21)에서 찾은 오역·불일치를 고친다.

  python scripts/fix_ja_review.py          바뀔 곳만 출력
  python scripts/fix_ja_review.py --apply  실제 저장

책 번호와 한국어 제목이 모두 맞을 때만 고친다. 여러 번 돌려도 결과가 같다.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database  # noqa: E402
import main  # noqa: E402
import models  # noqa: E402

APPLY = "--apply" in sys.argv


# 한국어 원문이 나중에 고쳐졌는데 일본어는 옛 판본 번역으로 남아 있던 책(2·4),
# 원문에 없는 내용이 섞이거나 빠진 책(31), 그 밖의 어긋난 칸.
FIELDS = {
    (2, "깨진 렌즈가 비춘 잃어버린 항해"): {
        "author": "地図製作者テオ（架空）",
        "synopsis": "夢の彫刻家にして地図製作者のテオ。彼が古びて砕けた単眼鏡で影を描くと、レンズの向こうに、目には見えない忘れられた航海の海図がゆっくりと浮かび上がる。荒々しい霧の迷宮のなかで、顧みられなかった警告と迫りくる悲劇の欠片を紡ぎ合わせ、世界を危機から救い、創造と解体の平穏を取り戻す、壮大な叙情大叙事詩。",
        "opening_line": "古びて砕けた単眼鏡を押し上げるたび、ガラスのレンズに染みた朝の光の向こうに、見えない運命の海図が描かれはじめた。",
        "additional_questions": "Q. テオの砕けた単眼鏡が意味する、傷と記憶のつながりとは何でしょうか。|Q. 荒々しい霧の迷宮のなかで、あなたが諦めずに守りたい、もっとも大切な航海の軌跡とは何ですか。",
        "endorsement_quote": "傷ついたレンズの向こうに、忘れられた誰かの軌跡を抱きとめる、まばゆい文学の遊泳。",
        "endorsement_attr": "— 海洋文学評論家（匿名）",
        "publisher_review": "忘れられた欠片の海図をたどり、荒々しい霧の迷宮を進んでいく、私たちすべてのための魂の地図。",
        "tags": "単眼鏡,忘れられた航海,霧の迷宮,記憶の海図を探して",
        "immersion_data": None,   # 원문에 목차가 없다. 화면의 장르별 목차에 맡긴다
    },
    (4, "닳아버린 시선에게 운명을 묻다"): {
        "author": "ハン・ジウ（架空）",
        "synopsis": "古びた路地の小さな眼鏡店を守る老人ハン・ジウは、祖父の形見である古い眼鏡を通して、他人の運命の断片を見るようになる。その眼鏡をかけた者は、それぞれに隠された未来のかけらと向き合う。ジウは、他人の運命をのぞくという行いが祝福なのか呪いなのかを思い悩みながら、生きることの本質を思索していく。",
        "opening_line": "古いレンズの向こうに他人の運命がぼんやりと映るとき、私は静かに、自分のぶんの息をのみこんだ。",
        "additional_questions": "Q. 眼鏡が映した未来のかけらを知ってしまったとき、あなたはそれを変えようとしますか。|Q. すり減った眼が意味する、人生の成熟とは何でしょうか。",
        "endorsement_quote": "他者のまなざしと運命の深さを、じっくりと見つめた、一篇の美しい哲学エッセイ。",
        "endorsement_attr": "— 書評家（匿名）",
        "publisher_review": "古びた路地の眼鏡店という素朴な空間を舞台に、人間の運命のくびきと思索を、あたたかく描き出した秀作。",
        "tags": "#運命,#眼鏡,#思索,#記憶,#路地の眼鏡店",
        "immersion_data": None,
    },
    (31, "분홍빛 펜던트가 찰나의 고백을 읊을 때"): {
        "title": "ピンクのペンダントが刹那の告白を詠うとき",
        "synopsis": "好きな人の前に立つと喉がつかえ、一度も告白できたことのないドヒョンは、風変わりな修理店の店主セアから、秘密めいたハートのペンダントを手に入れる。ところがペンダントは、ここぞという瞬間に、甘い告白を勝手に大音量で響かせてしまう。とんでもなくも温かい騒動のなかで、本当の気持ちの残像と向き合っていく、明るく愉快な癒やしの物語。",
        "publisher_review": "泳ぐように広がる片思いのときめきと、とんでもない告白騒動！ ピンクのハートのペンダントがひそやかに放つ甘い告白は、ぎこちなかった関係の境界を溶かし、心地よい笑いと胸の温まる慰めを届けてくれます。刹那の勇気がほしいあなたに贈る、やさしくて愉快な、贈り物のような物語です。",
        "opening_line": "首にかけたとたん、ペンダントから「あなたが好きです」という機械音が、高性能アンプのようにびりびりと鳴り響いた。",
        "memorable_quote": "忘却のなかに埋めておくには、僕の心の残像は熱すぎるんだ。だからこれは、ペンダントを言い訳にした本物の告白だよ！",
        "tags": "#癒やしの小説,#甘い告白,#ハートペンダント,#韓国小説",
        "additional_questions": "本心を伝えるために、気持ちを代わりに詠ってくれるハートのペンダントがあったら、使ってみたいですか。|完璧な告白よりも、滑稽で不完全な告白のほうが癒やしになるのは、どんな瞬間でしょうか。",
        "characters": "カン・ドヒョン — 告白しようとするたびに指先が震え、言葉に詰まってしまう片思いの達人|ハン・セア — ハートのペンダントを直しながら、とんでもない恋愛指南を浴びせる奇抜な修理店の店主",
    },
    (33, "찬란한 고백의 무지개 꼬리"): {
        "memorable_quote": "あなたのそばにいるだけで、私の世界は虹色に染まるみたい。この告白があなたに届くなら、もう何も望まない。",
        "endorsement_quote": "青春の一瞬と告白の純粋さが、虹猫の軌跡を追って輝く、一冊の美しい成長物語。",
        "core_dilemma": "Q. あなたの胸の中で、届かないまま巡りつづけている甘い告白は何でしたか。いま勇気を出してその告白を伝えられたら、どんな変化が起こるでしょうか。",
        "publisher_review": "幼い頃、誰もが一度は心に抱いた甘い告白の瞬間、そしてその瞬間をためらわせた数多くの境界。キム・ソユルは、神秘的な虹猫を通して、もっとも純粋で輝かしい青春の深みを繊細に描き出す。主人公ハナの指先から始まる震えが、そのまま読者の心臓に共鳴するこの作品は、単なる成長を超えた、存在の美しい遊泳を見せてくれる。忘却の彼方に埋もれていた初恋の残像を呼び起こし、読者に輝く勇気を贈るだろう。",
    },
    (34, "은하수 택배가 배달한 사랑"): {"author": "エララ・ヴォス"},
}

# 목차가 원문과 다르게 새로 지어진 책 — 제목과 요약을 원문에 맞춘다
TOCS = {
    31: [
        ("喉を締めつける片思いの残像", "片思いの相手の前で言葉に詰まるドヒョンは、セアの修理店でハートのペンダントを手に入れ、突拍子もない期待にとらわれる。"),
        ("ハートのペンダントが起こした甘い波紋", "思いもよらない瞬間に、ペンダントから大音量の告白が飛び出し、あたりは笑いと騒動の渦にのみこまれていく。"),
        ("境界を崩す、とんちんかんな共鳴", "とんでもない告白騒動が続くなか、かえって二人のあいだのぎこちない境界が崩れ、温かな感情が芽生えていく。"),
        ("刹那の勇気と愛の摂理", "ついにドヒョンは、ペンダントの機械音ではなく、自分自身の声で心からの告白を成し遂げ、やさしい癒やしが実を結ぶ。"),
    ],
    32: [
        ("古書店、忘れられた軌跡", "古書店でアルバイトをするユイは、思いがけない贈り物のように魔法の望遠鏡を受け取り、日常に静かな波紋が広がる。"),
        ("時間の深淵を見つめる", "望遠鏡を通して過去の残像を覗いたユイは、そこで神秘的な少年アサヒと出会い、胸の奥深くで惹かれ合う共鳴を感じる。"),
        ("境界を崩す刹那", "時間の境界を越えたユイとアサヒの交感はいっそう深まり、たがいへの淡く初々しい恋しさが芽生える。"),
        ("運命の摂理が結んだ遊泳", "二人は時間の制約のなかで愛を守るための選択に向き合い、やがて運命の摂理のなかを永遠に泳いでいく方法を見つけ出す。"),
    ],
    34: [
        ("星が導いた思いがけない贈り物", "平凡な会社員クロエに「銀河急便」で届いた古い望遠鏡が、退屈な日常にときめきの波紋を広げる。"),
        ("夜空に刻まれた軌跡", "望遠鏡で夜空を見つめていたクロエは、見知らぬ男性が送ったメッセージを見つけ、運命的な引力に胸を熱くする。"),
        ("天の川の向こうの深淵", "メッセージの送り主アレックスを探しに出たクロエは、愉快な冒険のなかで、ときにひやりとする真実と向き合いながら、未知の深淵を進んでいく。"),
        ("愛が結んだ刹那の共鳴", "多くの紆余曲折の末にアレックスと出会ったクロエは、彼と過ごす刹那のなかで、本当の愛の共鳴を感じる。"),
        ("星明かりの下、永遠の誓い", "二人はたがいのかけがえのない存在となり、夜空の星明かりの下で永遠の愛を誓い、新しい人生の軌跡をともに描いていく。"),
    ],
}

# 책 번호 → 일본어본 전체에서 바꿀 낱말
WORDS = {
    3: [("ペン先の先", "ペン先")],
    10: [("忘れ去られていた おぞましい", "忘れ去られていたおぞましい")],
    8: [("感性エッセイ", "情感豊かなエッセイ"), ("キタヤマ アオイ", "キタヤマ・アオイ")],
    13: [("賢いフクロウ『ブオン大監』", "賢者として知られる『フクロウ翁』"), ("ブオン大監", "フクロウ翁"), ("フクロウ殿", "フクロウ翁")],
    20: [("#AI加工", "#AI創作")],
    18: [("#AI架空", "#AI創作")],
    23: [("ピョンヌィ", "木漏れ日")],   # 서점 이름 '볕뉘' = 작은 틈으로 드는 볕
    32: [("古い古書店の片隅", "古書店の片隅")],
    33: [("#国内小説", "#韓国小説")],
}
ALL_WORDS = [("エダン", "イーサン"), ("取り戻せない", "取り返しのつかない")]

MESSAGE_WORDS = [("ブオン大監", "フクロウ翁"), ("片眼鏡", "単眼鏡"), ("ペン先の先", "ペン先"),
                 ("@moderator にお声がけ", "@司会者 にお声がけ")]

# 한국어 원문 쪽 오류 (생성 때 섞인 외국어·오타)
KO_WORDS = [("실제 pengalaman에서", "실제 경험에서"), ("하나를 옥죙다", "하나를 옥죈다"), ("하나를 옥죙", "하나를 옥죈")]

changed = 0


def note(where, field, old, new):
    global changed
    changed += 1
    print("%s %s\n   - %s\n   + %s" % (where, field, str(old)[:90], str(new)[:90]))


def swap(text, pairs):
    for a, b in pairs:
        text = text.replace(a, b)
    return text


db = database.SessionLocal()
books = db.query(models.Book).all()
by_id = {b.id: b for b in books}

for b in books:
    ja = main.get_book_i18n(b, "ja")
    if not ja:
        continue
    new = dict(ja)
    new.update({k: v for k, v in FIELDS.get((b.id, b.title), {}).items() if v is not None})
    for k, v in FIELDS.get((b.id, b.title), {}).items():
        if v is None:
            new.pop(k, None)
    if b.id in TOCS and new.get("immersion_data"):
        imm = json.loads(new["immersion_data"])
        rows = imm.get("table_of_contents") or []
        if len(rows) == len(TOCS[b.id]):
            for item, (title, summary) in zip(rows, TOCS[b.id]):
                item["title"], item["summary"] = title, summary
            new["immersion_data"] = json.dumps(imm, ensure_ascii=False)
    for k, v in list(new.items()):
        if isinstance(v, str):
            new[k] = swap(v, WORDS.get(b.id, []) + ALL_WORDS)
    new = main.tidy_i18n_ja(new)
    # 원문의 질문마다 'Q.'가 붙어 있으면 번역에도 붙인다
    ko_q, ja_q = (b.additional_questions or ""), new.get("additional_questions") or ""
    if ko_q.startswith("Q.") and ja_q and not ja_q.startswith("Q."):
        new["additional_questions"] = "|".join(
            q if q.strip().startswith("Q.") else "Q. " + q.strip() for q in ja_q.split("|"))
    diff = [k for k in set(ja) | set(new) if ja.get(k) != new.get(k)]
    real = []
    for k in diff:
        try:   # 목차는 직렬화 모양만 달라진 경우를 거른다
            if k == "immersion_data" and json.loads(ja.get(k) or "null") == json.loads(new.get(k) or "null"):
                continue
        except ValueError:
            pass
        real.append(k)
    for k in sorted(real):
        note("책 %d" % b.id, k, ja.get(k), new.get(k))
    if real:
        b.i18n_ja = json.dumps(new, ensure_ascii=False)
    for col in b.__table__.columns.keys():
        v = getattr(b, col)
        if col != "i18n_ja" and isinstance(v, str) and swap(v, KO_WORDS) != v:
            note("책 %d 원문" % b.id, col, "외국어·오타", "교정")
            setattr(b, col, swap(v, KO_WORDS))

for c in db.query(models.CandidateBook).filter(models.CandidateBook.i18n_ja.isnot(None)).all():
    ja = main.get_book_i18n(c, "ja")
    if not ja:
        continue
    new = {k: swap(v, ALL_WORDS + [("コール・ボス", "コール・ヴォス")]) if isinstance(v, str) else v for k, v in ja.items()}
    new = main.tidy_i18n_ja(new)
    if json.dumps(new, ensure_ascii=False) != json.dumps(ja, ensure_ascii=False):
        note("후보 %d" % c.id, "i18n_ja", "정리 전", "정리 후")
        c.i18n_ja = json.dumps(new, ensure_ascii=False)

for Model in (models.ChatMessage, models.PastChatMessage):
    for m in db.query(Model).filter(Model.content_ja.isnot(None)).all():
        text = swap(m.content_ja, MESSAGE_WORDS)
        text = main.align_book_title_ja(text, m.content, by_id.get(m.book_id))
        if text != m.content_ja:
            note("%s %d" % (Model.__tablename__, m.id), "content_ja",
                 re.sub(r"\s+", " ", m.content_ja), re.sub(r"\s+", " ", text))
            m.content_ja = text

if APPLY:
    db.commit()
    print("저장 완료 — %d곳" % changed)
else:
    db.rollback()
    print("미리보기 — %d곳 (저장하려면 --apply)" % changed)
db.close()
