#!/usr/bin/env python3
"""노트 목록.md와 폴더 목차(index.md)를 다시 만든다. 노트를 더하거나 요지를 고친 뒤에 돌린다.

    python3 tools/build_index.py

노트 목록.md는 모든 노트의 위치와 요지를 한 줄씩 모은 파일이다. 사이트에는 올라가지 않고
(content 밖에 있다), 어떤 내용이 어느 노트에 있는지 빨리 찾는 데 쓴다.

폴더 목차는 사이트에서 폴더를 눌렀을 때 보이는 쪽이다. Quartz가 저절로 붙이는 목록은 고친 날짜
순이라 순서가 뒤섞이므로, 그것은 감추고(custom.scss의 folder-toc) 여기서 적은 목차를 대신 둔다.
- 리스트 폴더(번호 붙은 섹션 폴더가 있는 폴더): 지도 노트, 그다음 0, 1, 2, … 섹션.
- 섹션 폴더: 노트 끝 줄의 `**1 처음 시작하는 세 편** 1/3`의 번호 순서. 번호가 없는 노트(0 큰 그림)는
  제목 순서. 섹션 목차는 unlisted라서 검색, 그래프, 탐색기에는 나오지 않는다.
- 그 밖의 폴더(개념): 제목 순서로 요지와 함께 적는다.
폴더의 `이름/지도` 태그는 탐색기 순서에 쓰이므로 둔다. 태그에는 빈칸을 쓸 수 없어서 빈칸을 뺀다.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
SKIP = {"첨부", "widgets", ".obsidian", "private", "templates"}
FLAT_INTRO = {"개념": "영화를 보다가 나온 용어를 모아 둔다. 용어 하나가 노트 하나이다."}


def lead(text):
    m = re.search(r"> \[!abstract\][^\n]*\n((?:> [^\n]*\n?)+)", text)
    if not m:
        return ""
    return " ".join(line[2:].strip() for line in m.group(1).splitlines())


def position(text):
    m = re.search(r"^\*\*[^*]+\*\* (\d+)/\d+", text, re.M)
    return int(m.group(1)) if m else 0


out = ["# 노트 목록", "", "`python3 tools/build_index.py`로 만든 파일이다. 손으로 고치지 않는다.", ""]
count = 0
LISTS = []  # (리스트 이름, [(섹션 폴더 이름, [(번호, 노트 제목)])])
FLAT = []  # (폴더 이름, [(노트 제목, 요지)])
for folder, dirs, files in sorted(os.walk(CONTENT)):
    dirs[:] = sorted(d for d in dirs if d not in SKIP)
    notes = []
    for name in files:
        if not name.endswith(".md") or (name == "index.md" and folder != CONTENT):
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            text = f.read()
        notes.append((position(text), name[:-3], lead(text)))
    if not notes:
        continue
    rel = os.path.relpath(folder, CONTENT)
    parts = rel.split(os.sep)
    if len(parts) == 2 and re.match(r"\d+ ", parts[1]):
        entry = next((x for x in LISTS if x[0] == parts[0]), None)
        if entry is None:
            entry = (parts[0], [])
            LISTS.append(entry)
        entry[1].append((parts[1], sorted((n, t) for n, t, _ in notes)))
    elif len(parts) == 1 and rel != "." and not any(re.match(r"\d+ ", d) for d in dirs):
        FLAT.append((parts[0], sorted((t, s) for _, t, s in notes)))
    out += [f"## {'첫 화면' if rel == '.' else rel}", ""]
    for _, title, summary in sorted(notes):
        out.append(f"- **{title}**: {summary}" if summary else f"- **{title}**")
        count += 1
    out.append("")

with open(os.path.join(ROOT, "노트 목록.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))


def unit_number(name):
    return int(name.split(" ", 1)[0])


def tag(name):
    return name.replace(" ", "")


def write_if_changed(path, text):
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


GENERATED = "%% python3 tools/build_index.py로 만든 목차이다. 손으로 고치지 않는다. %%"
for name, units in LISTS:
    units.sort(key=lambda u: unit_number(u[0]))
    lines = [
        "---",
        f'title: "{name}"',
        "tags:",
        f"  - {tag(name)}/지도",
        "cssclasses:",
        "  - folder-toc",
        "---",
        "",
        GENERATED,
        "",
        f"[[{name} 지도]]에서 시작한다. 섹션은 리스트의 순서대로 놓았고, 노트가 있는 섹션만 보인다.",
        "",
    ]
    for unit, unit_notes in units:
        lines.append(f"- [[{name}/{unit}/index|{unit}]] ({len(unit_notes)}개)")
        unit_lines = [
            "---",
            f'title: "{unit}"',
            "unlisted: true",
            "cssclasses:",
            "  - folder-toc",
            "---",
            "",
            GENERATED,
            "",
            f"[[{name}/index|{name}]] · [[{name} 지도]]",
            "",
        ]
        unit_lines += [f"{i}. [[{title}]]" for i, (_, title) in enumerate(unit_notes, 1)]
        write_if_changed(os.path.join(CONTENT, name, unit, "index.md"), "\n".join(unit_lines) + "\n")
    write_if_changed(os.path.join(CONTENT, name, "index.md"), "\n".join(lines) + "\n")

for name, flat_notes in FLAT:
    lines = [
        "---",
        f'title: "{name}"',
        "tags:",
        f"  - {tag(name)}/지도",
        "cssclasses:",
        "  - folder-toc",
        "---",
        "",
        GENERATED,
        "",
    ]
    if name in FLAT_INTRO:
        lines += [FLAT_INTRO[name], ""]
    lines += [f"- [[{title}]]: {summary}" if summary else f"- [[{title}]]" for title, summary in flat_notes]
    write_if_changed(os.path.join(CONTENT, name, "index.md"), "\n".join(lines) + "\n")



# ---- 연표 그림 ----
# 리스트의 지도 노트(영화, 연도, 나라, 본 날)와 연표 노트의 "영향 관계" 목록을 읽어서
# content/widgets/timeline.htm을 만든다. 틀은 tools/timeline_template.htm이다.
import json

EUROPE = "프랑스 이탈리아 독일 서독 영국 소련 스웨덴 스페인 헝가리 그리스 벨기에 스위스 포르투갈".split()
ASIA = "일본 중국 대만 홍콩 인도 필리핀 이란 태국".split()
LANE_FIX = {"와호장룡": 2}  # 나라 표기는 미국/대만이지만 화어권 영화이다.


def lane_of(title, country):
    if title in LANE_FIX:
        return LANE_FIX[title]
    first = country.split("/")[0]
    if first == "한국":
        return 3
    if first in ASIA:
        return 2
    if first in EUROPE:
        return 1
    return 0  # 미국과 중남미


def plain(text):
    return text.replace("[[", "").replace("]]", "").strip()


def note_href(title):
    for folder, _, files in os.walk(CONTENT):
        if title + ".md" in files:
            rel = os.path.relpath(os.path.join(folder, title), CONTENT)
            return "../" + rel.replace(os.sep, "/").replace(" ", "-")
    return ""


def build_timeline(list_name):
    map_path = os.path.join(CONTENT, list_name, f"{list_name} 지도.md")
    edge_path = os.path.join(CONTENT, list_name, f"{list_name} 연표.md")
    template = os.path.join(ROOT, "tools", "timeline_template.htm")
    if not (os.path.exists(map_path) and os.path.exists(edge_path) and os.path.exists(template)):
        return None
    films, section = [], ""
    for row in open(map_path, encoding="utf-8").read().splitlines():
        m = re.match(r"## (\d+ .+)", row)
        if m:
            section = m.group(1)
            continue
        m = re.match(r"(\d+)\. (.+) \(([^()]+)\)(.*)$", row)
        if not m:
            continue
        number, raw_title, inside, rest = int(m.group(1)), m.group(2), m.group(3), m.group(4)
        fields = [x.strip() for x in inside.split(", ")]
        year_at = next(i for i, x in enumerate(fields) if re.match(r"\d{4}", x))
        country = fields[year_at + 1] if len(fields) > year_at + 1 else "한국"
        full = plain(raw_title)
        short = full.split(":")[0].split(";")[0].strip()
        seen = re.search(r"· (\d{4}-\d{2}-\d{2})", rest)
        watched = raw_title.startswith("[[")
        films.append({
            "n": number, "t": short, "full": full, "d": ", ".join(fields[:year_at]),
            "y": int(fields[year_at][:4]), "y2": fields[year_at], "c": country,
            "lane": lane_of(short, country), "sec": section,
            "w": (seen.group(1) if seen else "본 영화") if watched else "",
            "href": note_href(short) if watched else "",
        })
    by_title = {f["t"]: f["n"] for f in films}
    by_number = {f["n"]: f for f in films}
    edges, problems = [], []
    for row in open(edge_path, encoding="utf-8").read().splitlines():
        m = re.match(r"- (.+?) → (.+?) · (직접|계보): (.+)$", row)
        if not m:
            continue
        a, b = plain(m.group(1)), plain(m.group(2))
        if a not in by_title or b not in by_title:
            problems.append(f"연표의 영향 관계에 지도에 없는 제목이 있다: {a} → {b}")
            continue
        if by_number[by_title[a]]["y"] > by_number[by_title[b]]["y"]:
            problems.append(f"연표의 영향 관계에서 앞뒤 연도가 뒤집혔다: {a} → {b}")
        edges.append({"a": by_title[a], "b": by_title[b], "k": m.group(3), "r": m.group(4).strip()})
    data = json.dumps({"films": films, "edges": edges}, ensure_ascii=False, separators=(",", ":"))
    html = open(template, encoding="utf-8").read()
    head, _, tail = html.partition("/*DATA*/")
    _, _, tail = tail.partition("/*DATA*/")
    os.makedirs(os.path.join(CONTENT, "widgets"), exist_ok=True)
    write_if_changed(os.path.join(CONTENT, "widgets", "timeline.htm"), head + data.replace("</", "<\\/") + tail)
    return len(films), len(edges), problems


timeline_report = ""
for name, _ in LISTS:
    result = build_timeline(name)
    if result:
        timeline_report = f" 연표에 영화 {result[0]}편과 영향 관계 {result[1]}개를 넣었다."
        for problem in result[2]:
            print("확인:", problem)

print(f"노트 {count}개를 적었다. 리스트 {len(LISTS)}개와 폴더 {len(FLAT)}개의 목차를 고쳤다.{timeline_report}")
