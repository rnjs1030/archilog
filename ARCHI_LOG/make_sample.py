"""
시연용 샘플 데이터 만들기 (기존 data/posts.json 을 덮어씀)
실행:  python make_sample.py
샘플은 사진 없이 만들어진다 → 앱에서 '수정'하거나 내가 찍은 사진으로 새 글을 올리면 된다.
"""

import archilog_core as core

SAMPLES = [
    {
        "post": dict(title="빛으로 짓는 교회", building="빛의 교회", architect="안도 다다오",
                     location="오사카", category="종교", author="나", my_view="빛",
                     tags_text="빛, 노출콘크리트, 십자가, 어둠",
                     content="벽에 뚫린 십자가 틈 하나로 공간 전체가 완성된다.\n"
                             "조명을 더한 것이 아니라 어둠을 먼저 만들고 빛을 남긴 느낌.\n"
                             "다음 스튜디오 과제에서 '빛을 빼는 설계'를 시도해 보고 싶다."),
        "comments": [
            ("민지", "빛", "고요", "오후에 십자가 빛이 바닥까지 내려오는 순간이 제일 좋았다."),
            ("준호", "재료", "매끈함", "콘크리트가 차갑지 않고 오히려 부드럽다. 거푸집 자국까지 계산된 듯."),
            ("서연", "감정", "숨", "들어가자마자 말소리가 줄어든다. 공간이 사람을 조용하게 만듦."),
            ("도윤", "동선", "꺾임", "입구에서 한 번 꺾어 들어가게 해서 빛을 늦게 만나게 한 게 핵심 같다."),
        ],
    },
    {
        "post": dict(title="걸어서 올라가는 아파트", building="8 하우스", architect="BIG",
                     location="코펜하겐", category="주거", author="나", my_view="동선",
                     tags_text="경사로, 중정, 공동주택",
                     content="자전거를 타고 10층까지 올라갈 수 있는 공동주택.\n"
                             "복도가 아니라 '골목'이 위로 이어진다는 게 신기했다."),
        "comments": [
            ("하은", "형태", "8", "위에서 보면 숫자 8. 두 중정이 생기는 매스 비틀기가 먼저 보였다."),
            ("준호", "형태", "경사", "지붕 녹지가 비스듬히 내려오는 실루엣이 인상적."),
            ("민지", "맥락", "들판", "주변이 넓은 평지라 경사 지붕이 언덕처럼 읽힌다."),
        ],
    },
    {
        "post": dict(title="태운 나무의 안쪽", building="브루더 클라우스 들판 예배당",
                     architect="페터 춤토르", location="메헤르니히", category="종교",
                     author="서연", my_view="재료", tags_text="물성, 목재, 콘크리트, 그을음",
                     content="통나무를 세워 거푸집을 만들고 콘크리트를 부은 뒤 나무를 태워 없앴다.\n"
                             "안쪽 벽에 남은 검은 나무결이 재료의 시간을 보여 준다."),
        "comments": [
            ("나", "재료", "그을음", "냄새까지 남아 있을 것 같은 벽. 재료가 곧 공간."),
            ("도윤", "빛", "구멍", "천장 구멍 하나와 벽의 작은 유리 구슬들로만 빛이 들어온다."),
            ("민지", "재료", "결", "사진으로 봐도 손으로 만지고 싶어지는 질감."),
        ],
    },
    {
        "post": dict(title="벽이 없는 학교", building="롤렉스 러닝 센터", architect="SANAA",
                     location="로잔", category="교육", author="도윤", my_view="형태",
                     tags_text="경계, 곡면, 유리, 열린공간",
                     content="바닥이 언덕처럼 오르내리면서 벽 없이 영역이 나뉜다.\n"
                             "'방'이 아니라 '지형'으로 공간을 나누는 방법."),
        "comments": [
            ("나", "동선", "산책", "어디서든 다른 곳이 보여서 길을 잃어도 괜찮은 느낌."),
            ("하은", "감정", "가벼움", "하얗고 얇아서 건물이 떠 있는 것 같았다."),
        ],
    },
    {
        "post": dict(title="골목을 닮은 집", building="", architect="",
                     location="서울 서촌", category="주거", author="나", my_view="맥락",
                     tags_text="답사, 한옥, 골목, 스케일",
                     content="서촌 답사 기록. 좁은 골목 폭과 낮은 처마가 몸에 딱 맞는 스케일.\n"
                             "새 건물들도 처마 높이를 맞추면 골목이 깨지지 않는다는 걸 봤다."),
        "comments": [
            ("준호", "맥락", "처마선", "처마 높이가 이어지는 게 골목의 리듬을 만드는 듯."),
        ],
    },
]


def main():
    posts = []
    for sample in reversed(SAMPLES):            # 첫 번째 샘플이 피드 맨 위에 오도록
        post = core.add_post(posts, **sample["post"])
        for nickname, view, word, text in sample["comments"]:
            core.add_comment(posts, post["id"], nickname, view, text, word)
    core.save_posts(posts)
    print(f"샘플 게시물 {len(posts)}개를 {core.DATA_FILE} 에 저장했습니다.")


if __name__ == "__main__":
    main()
