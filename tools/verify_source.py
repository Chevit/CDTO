#!/usr/bin/env python3
"""Перевіряє, що текст PDF дослівно присутній у source/*.md.

Використання:
    python3 verify_source.py наказ.pdf шлях/до/source [--n 6] [--min 97]

Потрібен pdftotext (brew install poppler).
Для кожної сторінки PDF рахує частку n-словних послідовностей, які є в source/.
Сторінки нижче порога виводить разом із фрагментами, яких бракує.
Якщо послідовність низька, а самі слова є (>=98%), це таблиця з іншим
порядком клітинок: таку сторінку треба звірити очима.
Код виходу 1, якщо є сторінки нижче порога.
"""
import argparse, glob, os, re, subprocess, sys

def norm(t):
    t = t.replace("­", "")
    t = re.sub(r"[’‘ʼ`´]", "'", t)
    t = re.sub(r"[“”„«»ˮ\"]", '"', t)
    t = re.sub(r"[–—−]", "-", t)
    t = re.sub(r"(?m)^\s*\d{1,3}\s*$", " ", t)                    # номери сторінок
    t = re.sub(r"Продовження додатка\s*\d+", " ", t)
    t = re.sub(r"(?m)^\s*\|?[-:| ]{3,}\|?\s*$", " ", t)           # розділювачі md-таблиць
    t = re.sub(r"^---\n.*?\n---\n", " ", t, flags=re.S)           # YAML на початку файлу
    t = re.sub(r"\{#[^}]*\}", " ", t)                             # якорі заголовків
    t = re.sub(r"(?m)^(#+\s*)пп?\.\s*", r"\1", t)                  # "### п. 7." -> "7."
    t = re.sub(r"[#*|>\\]", " ", t)
    t = re.sub(r"_{2,}", " ", t)
    t = re.sub(r"(\w)-\s*(\w)", r"\1\2", t)                      # дефіс і перенос з дефісом зводяться однаково з обох боків
    return re.findall(r"[0-9a-zа-яіїєґ']+", t.lower())

def shingles(words, n):
    return [" ".join(words[i:i + n]) for i in range(max(0, len(words) - n + 1))]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf"); ap.add_argument("source_dir")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--min", type=float, default=97.0)
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.source_dir, "**", "*.md"), recursive=True))
    if not files:
        sys.exit(f"У {a.source_dir} немає .md файлів")
    src_words = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            src_words += norm(fh.read()) + ["¶"] * a.n
    have = set(shingles(src_words, a.n))
    vocab = set(src_words)

    raw = subprocess.run(["pdftotext", a.pdf, "-"], capture_output=True, text=True, check=True).stdout
    pages = raw.split("\f")
    bad, tot_all, hit_all = [], 0, 0
    for i, p in enumerate(pages, 1):
        w = norm(p); sh = shingles(w, a.n)
        if not sh:
            continue
        miss = [k for k, s in enumerate(sh) if s not in have]
        tot_all += len(sh); hit_all += len(sh) - len(miss)
        pct = 100 * (len(sh) - len(miss)) / len(sh)
        if pct < a.min:
            runs, start, prev = [], None, None            # склеюємо сусідні пропуски у фрагменти
            for k in miss:
                if start is None: start = prev = k
                elif k == prev + 1: prev = k
                else: runs.append((start, prev)); start = prev = k
            if start is not None: runs.append((start, prev))
            runs.sort(key=lambda r: r[0] - r[1])
            long = [x for x in w if len(x) > 3]
            wpct = 100 * sum(x in vocab for x in long) / max(len(long), 1)
            bad.append((i, pct, wpct, [" ".join(w[s:e + a.n])[:160] for s, e in runs[:3]]))

    print(f"Файлів у source: {len(files)} | сторінок PDF: {len(pages) - 1} | "
          f"загальне покриття: {100 * hit_all / max(tot_all, 1):.1f}%")
    for i, pct, wpct, ex in bad:
        if wpct >= 98:
            print(f"\nс. {i}: послідовність {pct:.0f}%, слова {wpct:.0f}% — схоже на таблицю, звір очима")
            continue
        print(f"\nс. {i}: послідовність {pct:.0f}%, слова {wpct:.0f}%")
        for e in ex: print(f"   бракує: …{e}…")
    print("\nOK" if not bad else f"\nСторінок нижче {a.min:.0f}%: {len(bad)}")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
