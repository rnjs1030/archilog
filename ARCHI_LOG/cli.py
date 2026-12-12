"""
ARCHI.LOG 터미널 버전 — Streamlit 없이 수업에서 배운 범위만으로 실행
실행:  python cli.py
(app.py 와 같은 archilog_core.py, 같은 data/posts.json 을 사용한다)
"""

import os

import archilog_core as core
import archilog_charts as charts

MENU = """
========== ARCHI.LOG ==========
1. 게시물 목록      2. 게시물 읽기
3. 글쓰기           4. 시선(댓글) 남기기
5. 검색             6. 게시물 삭제
7. 시선 분석 그래프 저장
0. 종료
==============================="""


def choose_view():
    for i, name in enumerate(core.VIEW_NAMES, start=1):
        print(f"  {i}. {name} ({core.VIEWS[name]})")
    while True:
        try:
            n = int(input("관점 번호: "))
            if 1 <= n <= len(core.VIEW_NAMES):
                return core.VIEW_NAMES[n - 1]
        except ValueError:
            pass
        print("1~6 사이 숫자를 입력하세요.")


def input_id():
    try:
        return int(input("게시물 번호: "))
    except ValueError:
        print("숫자를 입력하세요.")
        return None


def print_list(posts):
    if not posts:
        print("게시물이 없습니다.")
    for p in posts:
        print(f"[{p['id']:>3}] {p['title']}  · {p['architect'] or p['category']}"
              f"  · 작성자 시선 {p['my_view']}  · 댓글 {len(p['comments'])}")


def print_post(post):
    print(f"\n# {post['title']}  (No.{post['id']})")
    print(f"{post['building']} · {post['architect']} · {post['location']}")
    print(f"글 {post['author']} · {post['created_at']} · 작성자의 시선: {post['my_view']}")
    print("-" * 40)
    print(post["content"])
    print("태그:", ", ".join("#" + t for t in post["tags"]))
    print("-" * 40)
    print(core.compare_with_author(post))
    percents = core.to_percent(core.post_view_distribution(post))
    for name in core.VIEW_NAMES:
        bar = "■" * int(percents[name] // 5)
        print(f"  {name:<3} {bar} {percents[name]}%")
    for c in post["comments"]:
        print(f"  💬 {c['nickname']} [{c['view']}] “{c['word']}” {c['text']}")


def main():
    posts = core.load_posts()
    while True:
        print(MENU)
        menu = input("선택: ").strip()
        try:
            if menu == "1":
                print_list(posts)
            elif menu == "2":
                post = core.find_post(posts, input_id())
                print_post(post) if post else print("없는 번호입니다.")
            elif menu == "3":
                title = input("제목: ")
                author = input("작성자: ")
                building = input("건물 이름(선택): ")
                architect = input("건축가(선택): ")
                print("본문 입력 (빈 줄에서 Enter 두 번이면 끝):")
                lines = []
                while True:
                    line = input()
                    if line == "":
                        break
                    lines.append(line)
                tags = input("태그(쉼표 구분): ")
                print("나는 이 건물을 무엇으로 봤나요?")
                view = choose_view()
                core.add_post(posts, title, "\n".join(lines), author, view,
                              building, architect, tags_text=tags)
                core.save_posts(posts)
                print("저장했습니다.")
            elif menu == "4":
                pid = input_id()
                nickname = input("닉네임: ")
                view = choose_view()
                word = input("이 건물을 한 단어로: ")
                text = input("생각: ")
                core.add_comment(posts, pid, nickname, view, text, word)
                core.save_posts(posts)
                print("시선을 남겼습니다.")
            elif menu == "5":
                print_list(core.search_posts(posts, input("검색어: ")))
            elif menu == "6":
                pid = input_id()
                if input("정말 삭제할까요? (y/n): ").lower() == "y":
                    ok = core.delete_post(posts, pid)
                    core.save_posts(posts)
                    print("삭제했습니다." if ok else "없는 번호입니다.")
            elif menu == "7":
                out = os.path.join(core.BASE_DIR, "output")
                charts.save_figure(charts.view_bars(core.overall_view_distribution(posts),
                                                    "모두의 시선"), os.path.join(out, "views.png"))
                fig = charts.word_cloud(core.word_frequency(posts))
                if fig:
                    charts.save_figure(fig, os.path.join(out, "words.png"))
                print(f"그래프를 {out} 폴더에 저장했습니다.")
            elif menu == "0":
                print("안녕히 가세요.")
                break
            else:
                print("메뉴 번호를 다시 입력하세요.")
        except (ValueError, KeyError) as e:     # 잘못된 입력은 프로그램을 끄지 않고 안내만
            print("⚠", e)


if __name__ == "__main__":
    main()
