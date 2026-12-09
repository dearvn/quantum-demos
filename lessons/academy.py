"""Qubits & Bonds Academy: lesson index, exporter and exercise checker.

    python lessons/academy.py list                       # lessons and their status
    python lessons/academy.py export                     # whole course as JSON (for any front end)
    python lessons/academy.py check 01                   # grade lessons/01_*/exercise.py
    python lessons/academy.py check 01 --file my.py      # grade another file
    python lessons/academy.py check 01 --solution        # grade the reference solution
    python lessons/academy.py selftest                   # every solution passes, every starter fails

`check` prints one JSON object: {"lesson", "passed", "total", "results": [{"name", "ok", "message"}]}.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import re
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent


# ----------------------------------------------------------------------------- course index

def course() -> dict:
    return json.loads((ROOT / "course.json").read_text())


def lesson_dir(lesson_id: str) -> Path:
    for d in sorted(ROOT.iterdir()):
        if d.is_dir() and d.name.split("_", 1)[0] == lesson_id:
            return d
    raise SystemExit(f"no lesson folder for id {lesson_id!r}")


def find(lesson_id: str) -> dict:
    for item in course()["lessons"]:
        if item["id"] == lesson_id:
            return item
    raise SystemExit(f"lesson {lesson_id!r} is not in course.json")


# ----------------------------------------------------------------------------- markdown -> BBCode

def _inline(s: str) -> str:
    """Escape BBCode brackets, then render `code`, **bold**, *italic* and [links](url)."""
    out, pos = [], 0
    for m in re.finditer(r"`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)", s):
        out.append(_emphasis(_escape(s[pos:m.start()])))
        if m.group(1) is not None:
            out.append(f"[code][color=#ffd166]{_escape(m.group(1))}[/color][/code]")
        else:
            out.append(f"[url={m.group(3)}][color=#4cc9f0]{_escape(m.group(2))}[/color][/url]")
        pos = m.end()
    out.append(_emphasis(_escape(s[pos:])))
    return "".join(out)


def _escape(s: str) -> str:
    return s.replace("[", "\x00").replace("]", "[rb]").replace("\x00", "[lb]")


def _emphasis(s: str) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"[b][color=#ffffff]\1[/color][/b]", s)
    return re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"[i]\1[/i]", s)


def md_to_bbcode(md: str) -> str:
    lines, out, in_code, code = md.splitlines(), [], False, []
    joinable = False  # the last output line is a paragraph or list item that a wrapped line continues
    for line in lines:
        if line.startswith("```"):
            if in_code:
                out.append("[indent][code][color=#a9e0ff]" + "\n".join(code) + "[/color][/code][/indent]")
            code, in_code, joinable = [], not in_code, False
            continue
        if in_code:
            code.append(_escape(line))
            continue
        plain = line.strip() and not re.match(r"^(#{1,6} |> |\s*[-*] |\s*\d+\. )", line)
        if plain and joinable:
            last = out.pop()
            if last.endswith("[/indent]"):
                out.append(last[: -len("[/indent]")] + " " + _inline(line.strip()) + "[/indent]")
            else:
                out.append(last + " " + _inline(line.strip()))
            continue
        joinable = bool(line.strip()) and not line.startswith("#")
        if line.startswith("### "):
            out.append(f"[font_size=19][color=#4cc9f0]{_inline(line[4:])}[/color][/font_size]")
        elif line.startswith("> ") and out and out[-1].startswith("[indent][color=#ffd166]▌"):
            out[-1] = out[-1][: -len("[/color][/indent]")] + " " + _inline(line[2:]) + "[/color][/indent]"
        elif line.startswith("> "):
            out.append(f"[indent][color=#ffd166]▌ {_inline(line[2:])}[/color][/indent]")
        elif re.match(r"^\s*[-*] ", line):
            out.append(f"[indent]• {_inline(re.sub(r'^\s*[-*] ', '', line))}[/indent]")
        elif re.match(r"^\s*\d+\. ", line):
            num, rest = re.match(r"^\s*(\d+)\. (.*)$", line).groups()
            out.append(f"[indent]{num}. {_inline(rest)}[/indent]")
        else:
            out.append(_inline(line))
    return "\n".join(out).strip()


def pages(md: str) -> list[dict]:
    """Split a lesson on its `## ` headings: one page per heading."""
    result, title, body = [], None, []
    for line in md.splitlines():
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            if title is not None:
                result.append({"title": title, "markdown": "\n".join(body).strip()})
            title, body = line[3:].strip(), []
        elif title is not None:
            body.append(line)
    if title is not None:
        result.append({"title": title, "markdown": "\n".join(body).strip()})
    for p in result:
        p["bbcode"] = md_to_bbcode(p["markdown"])
    return result


def export() -> dict:
    data = course()
    for item in data["lessons"]:
        if item.get("status") != "ready":
            continue
        d = lesson_dir(item["id"])
        item["folder"] = d.name
        item["pages"] = pages((d / "lesson.md").read_text())
        item["quiz"] = json.loads((d / "quiz.json").read_text())
        item["starter"] = (d / "exercise.py").read_text()
        if (d / "narration.json").exists():
            item["narration"] = json.loads((d / "narration.json").read_text())
        item["exercise_path"] = str(d / "exercise.py")
        if item.get("demo"):
            item["demo_path"] = str(REPO / item["demo"])
    data["repo"] = str(REPO)
    data["python"] = sys.executable
    return data


# ----------------------------------------------------------------------------- checker

def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _short_error(exc: BaseException) -> str:
    if isinstance(exc, NotImplementedError):
        return "not implemented yet: replace the `raise NotImplementedError` with your code"
    if isinstance(exc, AssertionError):
        return str(exc) or "assertion failed"
    tb = traceback.extract_tb(exc.__traceback__)
    where = next((f"line {f.lineno}: " for f in reversed(tb) if "exercise" in f.filename
                  or f.filename.endswith("solution.py") or "academy_work" in f.filename), "")
    return f"{where}{type(exc).__name__}: {exc}"


def check(lesson_id: str, file: Path | None = None, solution: bool = False) -> dict:
    d = lesson_dir(lesson_id)
    target = file or (d / ("solution.py" if solution else "exercise.py"))
    report = {"lesson": lesson_id, "file": str(target), "passed": 0, "total": 0, "results": []}
    sink = io.StringIO()
    checks = _load_module(d / "checks.py", f"checks_{lesson_id}")
    cases = [(n, f) for n, f in vars(checks).items() if n.startswith("check_") and callable(f)]
    cases.sort(key=lambda nf: nf[1].__code__.co_firstlineno)
    report["total"] = len(cases)
    try:
        with contextlib.redirect_stdout(sink):
            module = _load_module(target, "exercise")
    except BaseException as exc:  # syntax errors and import-time crashes fail every check
        msg = f"your file does not run: {_short_error(exc)}"
        report["results"] = [{"name": _doc(f, n), "ok": False, "message": msg} for n, f in cases]
        return report
    for name, fn in cases:
        try:
            with contextlib.redirect_stdout(sink):
                fn(module)
            report["results"].append({"name": _doc(fn, name), "ok": True, "message": "ok"})
            report["passed"] += 1
        except BaseException as exc:
            report["results"].append({"name": _doc(fn, name), "ok": False, "message": _short_error(exc)})
    report["output"] = sink.getvalue()[-4000:]
    return report


def _doc(fn, name: str) -> str:
    return (fn.__doc__ or name).strip().splitlines()[0]


def selftest() -> int:
    bad = 0
    for item in course()["lessons"]:
        if item.get("status") != "ready":
            continue
        sol = check(item["id"], solution=True)
        start = check(item["id"])
        ok = sol["passed"] == sol["total"] and start["passed"] < start["total"]
        d = lesson_dir(item["id"])
        if (d / "narration.json").exists():
            n_pages = len(pages((d / "lesson.md").read_text()))
            for lang, nar in json.loads((d / "narration.json").read_text()).items():
                if len(nar.get("pages", [])) != n_pages:
                    ok = False
                    print(f"      narration.{lang} has {len(nar.get('pages', []))} pages, lesson has {n_pages}")
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {item['id']} {item['title']:<40} "
              f"solution {sol['passed']}/{sol['total']}  starter {start['passed']}/{start['total']}")
        for r in sol["results"]:
            if not r["ok"]:
                print(f"      solution fails: {r['name']}: {r['message']}")
    return 1 if bad else 0


# ----------------------------------------------------------------------------- CLI

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("export")
    sub.add_parser("selftest")
    c = sub.add_parser("check")
    c.add_argument("lesson")
    c.add_argument("--file", type=Path)
    c.add_argument("--solution", action="store_true")
    args = ap.parse_args()

    if args.cmd == "list":
        for item in course()["lessons"]:
            print(f"{item['id']}  {item['status']:<6} {item['title']}")
        return 0
    if args.cmd == "export":
        json.dump(export(), sys.stdout, ensure_ascii=False)
        return 0
    if args.cmd == "selftest":
        return selftest()
    report = check(args.lesson, args.file, args.solution)
    json.dump(report, sys.stdout, ensure_ascii=False)
    print()
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
