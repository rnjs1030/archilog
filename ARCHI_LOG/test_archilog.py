"""
ARCHI.LOG 기능 테스트 — 기획서의 '구현 후 확인할 테스트' 항목을 코드로 확인
실행:  python test_archilog.py
"""

import os
import tempfile

import archilog_core as core

passed = 0


def check(name, condition):
    global passed
    assert condition, f"실패: {name}"
    passed += 1
    print(f"✓ {name}")


tmp = tempfile.mkdtemp()
data = os.path.join(tmp, "data", "posts.json")
imgs = os.path.join(tmp, "images")

# 1. 첫 실행: 저장 파일이 없어도 빈 리스트로 시작
posts = core.load_posts(data)
check("저장 파일이 없어도 정상 시작", posts == [])

# 2. 빈 제목 / 잘못된 관점 거부
for bad in [dict(title=" ", content="본문", author="나", my_view="빛"),
            dict(title="제목", content="본문", author="나", my_view="색깔")]:
    try:
        core.add_post(posts, **bad)
        check("잘못된 입력 거부", False)
    except ValueError:
        pass
check("빈 제목·없는 관점은 저장되지 않음", posts == [])

# 3. 한글·여러 줄 본문·태그 저장 후 다시 불러오기
body = "첫째 줄\n둘째 줄 — 콘크리트와 빛\n셋째 줄"
p = core.add_post(posts, "빛의 교회", body, "나", "빛", architect="안도 다다오",
                  tags_text="빛, #여백, 빛, 미니멀리즘")
check("태그 분리 + 중복 제거", p["tags"] == ["빛", "여백", "미니멀리즘"])
name = core.save_image("photo.JPG", b"fake-image", p["id"], imgs)
p["images"].append(name)
core.save_posts(posts, data)
again = core.load_posts(data)
check("재실행 후 한글·여러 줄 본문 유지", again[0]["content"] == body)
check("사진 파일 저장", os.path.exists(os.path.join(imgs, name)) and name.endswith(".jpg"))

# 4. 댓글과 시선 분포
q = core.add_post(posts, "8 하우스", "경사로", "나", "동선", category="주거")
core.add_comment(posts, p["id"], "민지", "빛", "빛이 좋다", "고요")
core.add_comment(posts, p["id"], "준호", "재료", "콘크리트 질감", "매끈 한")
core.add_comment(posts, p["id"], "서연", "빛", "십자가", "")
try:
    core.add_comment(posts, p["id"], "", "빛", "닉네임 없음")
except ValueError:
    pass
check("닉네임 없는 댓글 거부", len(p["comments"]) == 3)
check("한 단어는 첫 단어만", p["comments"][1]["word"] == "매끈")
counts = core.post_view_distribution(p)
check("관점 개수 집계", counts["빛"] == 2 and counts["재료"] == 1 and counts["형태"] == 0)
check("비율 합 100%", abs(sum(core.to_percent(counts).values()) - 100) < 0.2)
check("작성자와 같은 관점이 최다", "가장 많습니다" in core.compare_with_author(p))
check("다양성: 모두 같으면 0", core.diversity_score({**core.count_views([]), "빛": 5}) == 0)
check("다양성: 고르게 퍼지면 100",
      core.diversity_score(core.count_views(core.VIEW_NAMES)) == 100)

t = core.add_post([], "동률", "본문", "나", "빛")
t["comments"] = [{"view": "빛"}, {"view": "재료"}]
check("동률이면 '똑같이 나뉘었습니다'", "똑같이" in core.compare_with_author(t))

# 5. 검색 / 필터
check("제목 검색", core.search_posts(posts, "8 하우스") == [q])
check("댓글 내용으로도 검색", core.search_posts(posts, "콘크리트") == [p])
check("대소문자 무시", core.search_posts(posts, "8 하우스".upper()) == [q])
check("카테고리 필터", core.filter_posts(posts, "주거") == [q])

# 6. 통계 (집합으로 중복 제거)
stats = core.overall_stats(posts)
check("참여자 수 = 나, 민지, 준호, 서연", stats["people"] == 4)
check("댓글 수", stats["comments"] == 3)
check("개인 프로필", core.person_profile(posts, "민지")["top"] == "빛")

# 7. 수정 / 삭제가 올바른 게시물에 적용
core.edit_post(posts, q["id"], title="8 House", tags_text="중정")
check("수정은 해당 게시물에만", q["title"] == "8 House" and p["title"] == "빛의 교회")
core.delete_comment(posts, p["id"], 1)
check("댓글 삭제", [c["nickname"] for c in p["comments"]] == ["준호", "서연"])
core.delete_post(posts, p["id"], imgs)
check("게시물 + 사진 삭제", core.find_post(posts, p["id"]) is None
      and not os.path.exists(os.path.join(imgs, name)))

# 8. 빈 상태에서도 분석이 오류 없이 동작
check("게시물 0개 분석", core.overall_stats([])["posts"] == 0
      and core.to_percent(core.count_views([]))["빛"] == 0)

# 9. 손상된 파일 → 백업 후 빈 상태로 시작
with open(data, "w", encoding="utf-8") as f:
    f.write("{ 깨진 파일")
check("손상된 저장 파일 처리", core.load_posts(data) == [] and os.path.exists(data + ".broken"))

# 10. 그래프 생성
import archilog_charts as charts
fig = charts.view_strip(counts)
check("한글 글꼴 찾음", charts.FONT_PATH is not None)
check("그래프 생성", fig is not None and charts.word_cloud({"빛": 3, "고요": 1}) is not None)

print(f"\n모든 테스트 통과 ({passed}개)")
