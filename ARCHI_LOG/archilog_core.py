"""
ARCHI.LOG 핵심 로직 (화면과 분리된 순수 파이썬 코드)
-----------------------------------------------------
같은 건물도 사람마다 다르게 본다.
내가 찍은 건축물을 올리고, 여러 사람이 '어떤 관점으로 봤는지'를 골라 댓글을 단다.
글과 댓글이 쌓이면 '시선 분포'를 계산한다.

이 파일은 Streamlit 화면(app.py)과 터미널 버전(cli.py)이 함께 사용한다.
[강의 n강] 주석은 해당 코드에 쓰인 수업 개념이다.
"""

import json      # [9강 파일] 여러 줄 본문, 리스트(태그·댓글)를 그대로 저장하기 위해 JSON 사용
import os
from datetime import datetime

import numpy as np  # [11강 수치 데이터] 비율 계산

# ------------------------------------------------------------------
# 기본 설정 값  [2강 변수와 데이터형]
# ------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "posts.json")
IMAGE_DIR = os.path.join(BASE_DIR, "images")

# 건축을 보는 6가지 관점  [7강 딕셔너리] 관점 이름 → 설명
VIEWS = {
    "형태": "매스, 비례, 볼륨, 실루엣",
    "빛": "채광, 그림자, 시간에 따른 변화",
    "재료": "물성, 질감, 디테일, 마감",
    "동선": "움직임, 진입, 시퀀스, 흐름",
    "맥락": "대지, 주변 환경, 도시와의 관계",
    "감정": "분위기, 느낌, 기억, 경험",
}
VIEW_NAMES = list(VIEWS.keys())  # [6강 리스트] 순서가 항상 같도록 리스트로 고정

CATEGORIES = ["주거", "종교", "문화", "교육", "업무", "상업", "공공", "조경", "기타"]


# ------------------------------------------------------------------
# 1. 파일 저장 / 불러오기  [8강 함수] [9강 파일과 예외처리]
# ------------------------------------------------------------------
def load_posts(path=DATA_FILE):
    """저장 파일에서 게시물 리스트를 불러온다. 파일이 없거나 깨져도 빈 리스트로 시작한다."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            posts = json.load(f)
        return posts
    except FileNotFoundError:          # 첫 실행: 아직 파일이 없음
        return []
    except json.JSONDecodeError:       # 파일 내용이 손상됨 → 백업해 두고 빈 상태로 시작
        backup = path + ".broken"
        os.replace(path, backup)
        print(f"[경고] 저장 파일이 손상되어 {backup} 로 옮겼습니다.")
        return []


def save_posts(posts, path=DATA_FILE):
    """게시물 리스트 전체를 파일에 저장한다. 한글이 깨지지 않도록 ensure_ascii=False."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)


def save_image(file_name, data, post_id, image_dir=IMAGE_DIR):
    """업로드한 사진(bytes)을 images 폴더에 저장하고, 저장 경로(파일 이름)를 돌려준다."""
    os.makedirs(image_dir, exist_ok=True)
    ext = os.path.splitext(file_name)[1].lower() or ".jpg"   # [10강 텍스트] 확장자 분리
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    new_name = f"post{post_id}_{stamp}{ext}"
    with open(os.path.join(image_dir, new_name), "wb") as f:
        f.write(data)
    return new_name


def image_path(name, image_dir=IMAGE_DIR):
    """저장된 사진 이름 → 실제 경로. 파일이 없으면 None."""
    path = os.path.join(image_dir, name)
    if os.path.exists(path):
        return path
    return None


# ------------------------------------------------------------------
# 2. 입력 정리 도우미  [10강 텍스트]
# ------------------------------------------------------------------
def split_tags(text):
    """'빛, 여백 #미니멀리즘' 같은 입력을 ['빛', '여백', '미니멀리즘'] 으로 바꾼다."""
    text = text.replace("#", ",")
    tags = []
    for word in text.split(","):          # [5강 반복구조]
        word = word.strip()
        if word and word not in tags:     # [4강 선택구조] 빈 값·중복 제외
            tags.append(word)
    return tags


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def next_id(items):
    """리스트 안 딕셔너리들의 id 중 가장 큰 값 + 1"""
    if not items:
        return 1
    return max(item["id"] for item in items) + 1


# ------------------------------------------------------------------
# 3. 게시물 작성 / 조회 / 수정 / 삭제
# ------------------------------------------------------------------
def add_post(posts, title, content, author, my_view,
             building="", architect="", location="", category="기타",
             tags_text="", images=None):
    """새 게시물을 만들어 리스트 맨 앞에 추가한다. 제목·본문·작성자는 필수."""
    title, content, author = title.strip(), content.strip(), author.strip()
    if not title or not content or not author:            # [4강] 입력 검증
        raise ValueError("제목, 본문, 작성자는 꼭 입력해야 합니다.")
    if my_view not in VIEWS:
        raise ValueError(f"관점은 {', '.join(VIEW_NAMES)} 중 하나여야 합니다.")

    post = {                                               # [7강 딕셔너리] 게시물 1개
        "id": next_id(posts),
        "title": title,
        "author": author,
        "my_view": my_view,
        "building": building.strip(),
        "architect": architect.strip(),
        "location": location.strip(),
        "category": category,
        "tags": split_tags(tags_text),
        "content": content,
        "images": images or [],
        "created_at": now_text(),
        "comments": [],                                    # 댓글 리스트
    }
    posts.insert(0, post)                                  # 최신 글이 위로
    return post


def find_post(posts, post_id):
    for post in posts:
        if post["id"] == post_id:
            return post
    return None


def like_post(posts, post_id):
    """좋아요 수를 1 올린다. 예전에 만든 기록에는 likes 가 없으므로 get 으로 0부터 시작"""
    post = find_post(posts, post_id)
    if post is None:
        raise KeyError(f"{post_id}번 게시물이 없습니다.")
    post["likes"] = post.get("likes", 0) + 1
    return post["likes"]


SORT_OPTIONS = ["최신순", "시선 많은 순", "좋아요 순"]


def _by_id(post):
    return post["id"]


def _by_comments(post):
    return (len(post["comments"]), post["id"])


def _by_likes(post):
    return (post.get("likes", 0), post["id"])


def sort_posts(posts, order="최신순"):
    """정렬 기준에 맞춰 새 리스트를 돌려준다 (sorted + key + reverse)"""
    if order == "시선 많은 순":
        return sorted(posts, key=_by_comments, reverse=True)
    if order == "좋아요 순":
        return sorted(posts, key=_by_likes, reverse=True)
    return sorted(posts, key=_by_id, reverse=True)


def edit_post(posts, post_id, **changes):
    """바꾸고 싶은 항목만 골라서 수정한다.  예) edit_post(posts, 3, title='새 제목')"""
    post = find_post(posts, post_id)
    if post is None:
        raise KeyError(f"{post_id}번 게시물이 없습니다.")
    for key, value in changes.items():
        if key == "tags_text":
            post["tags"] = split_tags(value)
        elif key in post and key not in ("id", "comments", "created_at"):
            post[key] = value.strip() if isinstance(value, str) else value
    if not post["title"] or not post["content"]:
        raise ValueError("제목과 본문은 비워둘 수 없습니다.")
    post["edited_at"] = now_text()
    return post


def delete_post(posts, post_id, image_dir=IMAGE_DIR):
    """게시물과 그 게시물의 사진 파일을 함께 삭제한다."""
    post = find_post(posts, post_id)
    if post is None:
        return False
    for name in post["images"]:
        try:
            os.remove(os.path.join(image_dir, name))
        except FileNotFoundError:
            pass                                           # 이미 지워진 사진은 무시
    posts.remove(post)
    return True


# ------------------------------------------------------------------
# 4. 댓글 — "같은 건물, 다른 시선"
# ------------------------------------------------------------------
def add_comment(posts, post_id, nickname, view, text, word=""):
    """댓글에는 닉네임, 관점(필수), 한 단어(선택), 내용이 들어간다."""
    post = find_post(posts, post_id)
    if post is None:
        raise KeyError(f"{post_id}번 게시물이 없습니다.")
    nickname, text, word = nickname.strip(), text.strip(), word.strip()
    if not nickname or not text:
        raise ValueError("닉네임과 댓글 내용을 입력해 주세요.")
    if view not in VIEWS:
        raise ValueError("관점을 하나 골라 주세요.")
    if " " in word:
        word = word.split()[0]                             # '한 단어'만 남긴다

    comment = {
        "id": next_id(post["comments"]),
        "nickname": nickname,
        "view": view,
        "word": word,
        "text": text,
        "created_at": now_text(),
    }
    post["comments"].append(comment)
    return comment


def delete_comment(posts, post_id, comment_id):
    post = find_post(posts, post_id)
    if post is None:
        return False
    for comment in post["comments"]:
        if comment["id"] == comment_id:
            post["comments"].remove(comment)
            return True
    return False


# ------------------------------------------------------------------
# 5. 검색과 필터  [5강 반복] [10강 문자열]
# ------------------------------------------------------------------
def search_posts(posts, keyword):
    """제목·건물명·건축가·본문·태그·댓글에서 키워드를 찾는다 (대소문자 무시)."""
    keyword = keyword.strip().lower()
    if not keyword:
        return list(posts)
    results = []
    for post in posts:
        fields = [post["title"], post["building"], post["architect"],
                  post["location"], post["content"], " ".join(post["tags"])]
        for c in post["comments"]:
            fields.append(c["text"])
            fields.append(c["word"])
        joined = " ".join(fields).lower()
        if keyword in joined:
            results.append(post)
    return results


def filter_posts(posts, category="전체", view="전체"):
    """카테고리 / 작성자 관점으로 거르기. '전체'면 거르지 않는다."""
    results = []
    for post in posts:
        if category != "전체" and post["category"] != category:
            continue
        if view != "전체" and post["my_view"] != view:
            continue
        results.append(post)
    return results


# ------------------------------------------------------------------
# 6. 시선 분석  [7강 딕셔너리·집합] [11강 NumPy]
# ------------------------------------------------------------------
def count_views(view_list):
    """관점 리스트 → {관점: 개수} (6개 관점 모두 0부터 시작)"""
    counts = {name: 0 for name in VIEW_NAMES}
    for v in view_list:
        if v in counts:
            counts[v] += 1
    return counts


def to_percent(counts):
    """{관점: 개수} → {관점: 비율(%)}. 합이 0이면 모두 0."""
    values = np.array([counts[name] for name in VIEW_NAMES], dtype=float)
    total = values.sum()
    if total == 0:
        percents = np.zeros(len(VIEW_NAMES))
    else:
        percents = values / total * 100
    return {name: round(float(p), 1) for name, p in zip(VIEW_NAMES, percents)}


def post_view_distribution(post):
    """이 건물을 사람들이 어떤 관점으로 봤는가 (댓글 기준)"""
    return count_views([c["view"] for c in post["comments"]])


def compare_with_author(post):
    """작성자의 관점과 댓글 관점들을 비교한 한 줄 해석"""
    counts = post_view_distribution(post)
    total = sum(counts.values())
    if total == 0:
        return "아직 다른 시선이 없습니다. 첫 댓글을 남겨 보세요."
    best = max(counts.values())
    top_views = [v for v in VIEW_NAMES if counts[v] == best]   # 동률이면 여러 개
    same = counts[post["my_view"]]
    percent = same / total * 100
    if len(top_views) > 1:
        return (f"시선이 {', '.join(top_views)} 관점으로 똑같이 나뉘었습니다 "
                f"(각 {best}명). 같은 건물, 다른 시선!")
    top_view = top_views[0]
    if top_view == post["my_view"]:
        return (f"작성자처럼 '{post['my_view']}' 관점으로 본 사람이 가장 많습니다 "
                f"({same}/{total}명, {percent:.0f}%).")
    return (f"작성자는 '{post['my_view']}'에 주목했지만, 다른 사람들은 "
            f"'{top_view}' 관점으로 가장 많이 봤습니다 ({counts[top_view]}/{total}명). "
            f"같은 건물, 다른 시선!")


def diversity_score(counts):
    """시선이 얼마나 다양하게 갈렸는지 0~100 점.
    모두 같은 관점이면 0, 6개 관점에 고르게 퍼지면 100 (정규화한 엔트로피)."""
    values = np.array([counts[n] for n in VIEW_NAMES], dtype=float)
    total = values.sum()
    if total == 0:
        return 0
    p = values[values > 0] / total
    entropy = -(p * np.log(p)).sum()
    return int(round(entropy / np.log(len(VIEW_NAMES)) * 100))


def overall_stats(posts):
    """홈/인사이트 화면 숫자들"""
    people = set()                      # [7강 집합] 참여자 중복 제거
    architects = set()
    comment_count = 0
    for post in posts:
        people.add(post["author"])
        if post["architect"]:
            architects.add(post["architect"])
        for c in post["comments"]:
            people.add(c["nickname"])
            comment_count += 1
    return {
        "posts": len(posts),
        "comments": comment_count,
        "people": len(people),
        "architects": len(architects),
    }


def overall_view_distribution(posts):
    """앱 전체: 작성자 관점 + 모든 댓글 관점"""
    views = []
    for post in posts:
        views.append(post["my_view"])
        for c in post["comments"]:
            views.append(c["view"])
    return count_views(views)


def person_profile(posts, name):
    """한 사람이 주로 쓰는 관점 — '나의 시선'"""
    views = []
    for post in posts:
        if post["author"] == name:
            views.append(post["my_view"])
        for c in post["comments"]:
            if c["nickname"] == name:
                views.append(c["view"])
    counts = count_views(views)
    total = len(views)
    top = max(VIEW_NAMES, key=lambda v: counts[v]) if total else None
    return {"name": name, "total": total, "counts": counts, "top": top}


def all_people(posts):
    names = set()
    for post in posts:
        names.add(post["author"])
        for c in post["comments"]:
            names.add(c["nickname"])
    return sorted(names)


def word_frequency(posts, post_id=None):
    """'한 단어' + 태그 빈도  {단어: 횟수}. post_id를 주면 그 게시물만."""
    freq = {}
    targets = posts if post_id is None else [find_post(posts, post_id)]
    for post in targets:
        if post is None:
            continue
        words = list(post["tags"])
        for c in post["comments"]:
            if c["word"]:
                words.append(c["word"])
        for w in words:
            freq[w] = freq.get(w, 0) + 1
    return freq


def most_debated(posts, top_n=3):
    """시선이 가장 많이 갈린 건물 (댓글 2개 이상)"""
    scored = []
    for post in posts:
        if len(post["comments"]) >= 2:
            scored.append((diversity_score(post_view_distribution(post)), post))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_n]
