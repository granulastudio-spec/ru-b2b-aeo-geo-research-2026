#!/usr/bin/env python3
"""
Добирает выборку до 100+ верифицированных российских B2B-сайтов и строго проверяет
каждый найденный /llms.txt (отсеивая фейковые 404/текстовые заглушки).
"""
import concurrent.futures, csv, json, re, sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import scan_100_b2b as sc

EXTRA_SITES = [
    ("Строительство и материалы", "https://www.knauf-insulation.ru"),
    ("Строительство и материалы", "https://www.glims.ru"),
    ("Строительство и материалы", "https://www.unis-group.ru"),
    ("Строительство и материалы", "https://www.volma.ru"),
    ("Строительство и материалы", "https://www.litokol.ru"),
    ("Строительство и материалы", "https://www.tikkurila.ru"),
    ("Строительство и материалы", "https://www.vgtkraska.ru"),
    ("Строительство и материалы", "https://www.krasland.ru"),
    ("Промышленность и оборудование", "https://www.chint.ru"),
    ("Промышленность и оборудование", "https://www.keaz.ru"),
    ("Промышленность и оборудование", "https://www.kvt.su"),
    ("Промышленность и оборудование", "https://www.hyperline.ru"),
    ("Промышленность и оборудование", "https://www.eltex-co.ru"),
    ("Промышленность и оборудование", "https://www.bolid.ru"),
    ("Промышленность и оборудование", "https://www.rubezh.ru"),
    ("Промышленность и оборудование", "https://www.esab.ru"),
    ("Промышленность и оборудование", "https://www.fubag.ru"),
    ("Промышленность и оборудование", "https://www.patriot-garden.ru"),
    ("Промышленность и оборудование", "https://www.interskol.ru"),
    ("Промышленность и оборудование", "https://www.zubr.ru"),
    ("Логистика и транспорт", "https://www.gtdel.com"),
    ("Логистика и транспорт", "https://www.magic-trans.ru"),
    ("Логистика и транспорт", "https://www.glav-dostavka.ru"),
    ("Логистика и транспорт", "https://www.dostavista.ru"),
    ("Логистика и транспорт", "https://www.sberlogistics.ru"),
    ("Логистика и транспорт", "https://www.pochta.ru"),
    ("Логистика и транспорт", "https://www.stellazhi.ru"),
    ("Логистика и транспорт", "https://www.kartonopt.ru"),
    ("Автобизнес и спецтехника", "https://www.armtek.ru"),
    ("Автобизнес и спецтехника", "https://www.ixora-auto.ru"),
    ("Автобизнес и спецтехника", "https://www.shina.ru"),
    ("Автобизнес и спецтехника", "https://www.mosautoshina.ru"),
    ("Автобизнес и спецтехника", "https://www.koleso.ru"),
    ("Автобизнес и спецтехника", "https://www.avtogermes.ru"),
    ("Медицина и клиники", "https://www.sberhealth.ru"),
    ("Медицина и клиники", "https://www.docdoc.ru"),
    ("Медицина и клиники", "https://www.prodoctorov.ru"),
    ("Медицина и клиники", "https://www.sm-stomatology.ru"),
    ("Медицина и клиники", "https://www.niimed.ru"),
    ("Медицина и клиники", "https://www.medcentrservis.ru"),
    ("B2B-сервисы и IT", "https://www.megaplan.ru"),
    ("B2B-сервисы и IT", "https://www.retailcrm.ru"),
    ("B2B-сервисы и IT", "https://www.jivo.ru"),
    ("B2B-сервисы и IT", "https://www.carrotquest.io"),
    ("B2B-сервисы и IT", "https://www.tilda.cc"),
    ("B2B-сервисы и IT", "https://www.insales.ru"),
    ("B2B-сервисы и IT", "https://www.yclients.com"),
    ("B2B-сервисы и IT", "https://www.mango-office.ru"),
    ("B2B-сервисы и IT", "https://www.sipuni.com"),
    ("B2B-сервисы и IT", "https://www.zadarma.com"),
]

def verify_llms(row):
    if not row.get("has_llms_txt"):
        return row, ""
    m = re.match(r"^(https?://[^/]+)", row.get("final_url") or row["url"])
    origin = m.group(1) if m else row["url"]
    st, final_u, ctype, txt, _, _ = sc.fetch(origin + "/llms.txt", timeout=8, max_bytes=20000)
    t = txt.strip()
    tl = t.lower()
    # Real llms.txt should be markdown/plain text, stay on llms.txt, not be an HTML page or JSON or 404 stub
    is_valid = (
        st == 200
        and "llms.txt" in final_u.lower()
        and len(t) >= 40
        and not re.search(r"<!doctype|<html|<head|<body|<script|404 not found|page not found|страница не найдена", tl[:600])
        and ("#" in t or "http" in tl or "://" in tl or "\n" in t)
    )
    row["has_llms_txt"] = bool(is_valid)
    # Recompute score cleanly
    score = 0
    if row["has_robots"]: score += 10
    if row["blocked_ai_count"] == 0: score += 20
    if row["has_llms_txt"]: score += 20
    if row["has_jsonld"]: score += 15
    if row["has_org_schema"]: score += 10
    if row["has_faq_schema"]: score += 5
    if row["has_privacy_link"] and row["has_cookie_notice"]: score += 10
    if row["ttfb_ms"] < 1500: score += 5
    if row["has_og_image"] and row["has_canonical"]: score += 5
    row["aeo_score"] = score
    return row, (t[:120].replace("\n", " ") if is_valid else f"REJECTED({final_u}): {t[:80].replace(chr(10),' ')}")

def main():
    base = json.loads((sc.OUT_DIR / "dataset.json").read_text(encoding="utf-8"))
    existing_urls = {r["url"] for r in base["rows"]}
    existing_failed = base["failed"]

    print(f"Scanning {len(EXTRA_SITES)} additional Russian B2B sites...")
    new_results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        for res in ex.map(sc.check_site, EXTRA_SITES):
            new_results.append(res)

    all_ok = list(base["rows"])
    for r in new_results:
        if r["ok"] and r["url"] not in existing_urls:
            all_ok.append(r)
            existing_urls.add(r["url"])
        elif not r["ok"]:
            existing_failed.append(r)

    print(f"Total verified before llms check: {len(all_ok)}")
    verified_llms = []
    rejected_llms = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(verify_llms, r) for r in all_ok]
        all_ok = []
        for f in futs:
            row, info = f.result()
            all_ok.append(row)
            if info:
                if row["has_llms_txt"]:
                    verified_llms.append((row["url"], info))
                else:
                    rejected_llms.append((row["url"], info))

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_attempted": len(sc.SITES) + len(EXTRA_SITES),
        "total_verified": len(all_ok),
        "failed_count": len(existing_failed),
        "rows": all_ok,
        "failed": existing_failed,
    }
    (sc.OUT_DIR / "dataset.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    with (sc.OUT_DIR / "dataset.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_ok[0].keys()))
        w.writeheader()
        w.writerows(all_ok)

    n = len(all_ok)
    def pct(c): return f"{c}/{n} ({c*100/n:.1f}%)"
    print(f"\n=== FINAL VERIFIED DATASET ({n} sites) ===")
    print("has_llms_txt (strict):", pct(sum(1 for r in all_ok if r["has_llms_txt"])))
    print("blocked_any_ai_bot:", pct(sum(1 for r in all_ok if r["blocked_ai_count"] > 0)))
    print("has_jsonld:", pct(sum(1 for r in all_ok if r["has_jsonld"])))
    print("has_org_schema:", pct(sum(1 for r in all_ok if r["has_org_schema"])))
    print("has_faq_schema:", pct(sum(1 for r in all_ok if r["has_faq_schema"])))
    print("has_privacy_link:", pct(sum(1 for r in all_ok if r["has_privacy_link"])))
    print("has_cookie_notice:", pct(sum(1 for r in all_ok if r["has_cookie_notice"])))
    print("has_both_152fz:", pct(sum(1 for r in all_ok if r["has_privacy_link"] and r["has_cookie_notice"])))
    print("has_og_image:", pct(sum(1 for r in all_ok if r["has_og_image"])))
    print("avg_score:", f"{sum(r['aeo_score'] for r in all_ok)/n:.1f}/100")
    print("\nREAL llms.txt:", verified_llms)
    print("\nREJECTED fake llms.txt count:", len(rejected_llms))

    # Breakdown by segment
    segs = {}
    for r in all_ok:
        segs.setdefault(r["segment"], []).append(r)
    print("\n=== BY SEGMENT ===")
    for seg, rows in segs.items():
        m = len(rows)
        print(f"{seg}: n={m} | llms={sum(x['has_llms_txt'] for x in rows)} | blockedAI={sum(x['blocked_ai_count']>0 for x in rows)} | jsonld={sum(x['has_jsonld'] for x in rows)} | faq={sum(x['has_faq_schema'] for x in rows)} | avg={sum(x['aeo_score'] for x in rows)/m:.1f}")

if __name__ == "__main__":
    main()
