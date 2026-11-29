#!/usr/bin/env python3
"""Перевіряє відносні посилання й якорі в усіх .md репо.

Використання: python3 tools/check_links.py [корінь]   (за замовчуванням — корінь репо)
Код виходу 1, якщо є биті посилання.
"""
import glob, os, re, sys

def slug(h):
    return re.sub(r"\s", "-", re.sub(r"[^\w\- ]", "", h.strip().lower()))

root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cache, bad, n = {}, [], 0
for f in glob.glob(os.path.join(root, "**", "*.md"), recursive=True):
    if "Claude outputs" in f:
        continue
    t = open(f, encoding="utf-8").read()
    for m in re.finditer(r"\]\(([^)\s]+)\)", t):
        link = m.group(1)
        if re.match(r"[a-z]+:", link):
            continue
        path, _, anchor = link.partition("#")
        target = os.path.normpath(os.path.join(os.path.dirname(f), path)) if path else f
        n += 1
        if not os.path.exists(target):
            bad.append((f, link, "немає файлу")); continue
        if anchor and os.path.isfile(target):
            if target not in cache:
                cache[target] = {slug(h) for h in re.findall(r"^#+\s+(.*)$", open(target, encoding="utf-8").read(), re.M)}
            if anchor not in cache[target]:
                bad.append((f, link, "немає якоря"))
print(f"Посилань: {n} | битих: {len(bad)}")
for f, l, why in bad:
    print(f"  {os.path.relpath(f, root)}: {l} — {why}")
sys.exit(1 if bad else 0)
