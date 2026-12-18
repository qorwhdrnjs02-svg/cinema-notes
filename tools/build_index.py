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

print(f"노트 {count}개를 적었다. 리스트 {len(LISTS)}개와 폴더 {len(FLAT)}개의 목차를 고쳤다.")
