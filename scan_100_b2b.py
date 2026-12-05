#!/usr/bin/env python3
"""
Объективное техническое исследование готовности российских B2B/коммерческих сайтов
к ИИ-поиску (GEO/AEO: ChatGPT, Perplexity, Claude, Алиса), микроразметке и базовым
маркерам 152-ФЗ (декабрь 2026).

Только открытые публичные URL (главная, /robots.txt, /llms.txt).
Без обхода капч, без агрессивного парсинга — 1 запрос на URL.
"""

import concurrent.futures
import csv
import json
import re
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

OUT_DIR = Path("/Users/anastasiarazanova/Desktop/Codex/Claude/granula-seo/research-b2b-aeo-2026")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 125 реальных открытых российских B2B / коммерческих сайтов в 6 ключевых сегментах
SITES = [
    # 1. Строительство, ремонт, стройматериалы, инжиниринг (24)
    ("Строительство и материалы", "https://petrovich.ru"),
    ("Строительство и материалы", "https://www.tn.ru"),
    ("Строительство и материалы", "https://www.knauf.ru"),
    ("Строительство и материалы", "https://www.metallprofil.ru"),
    ("Строительство и материалы", "https://www.grandline.ru"),
    ("Строительство и материалы", "https://www.sdvor.com"),
    ("Строительство и материалы", "https://www.vseinstrumenti.ru"),
    ("Строительство и материалы", "https://www.maxidom.ru"),
    ("Строительство и материалы", "https://www.saturn.net"),
    ("Строительство и материалы", "https://www.terem-pro.ru"),
    ("Строительство и материалы", "https://www.zod.ru"),
    ("Строительство и материалы", "https://www.goodwood.ru"),
    ("Строительство и материалы", "https://www.rehau.com/ru-ru"),
    ("Строительство и материалы", "https://www.kaleva.ru"),
    ("Строительство и материалы", "https://www.oknaplast.ru"),
    ("Строительство и материалы", "https://www.doorhan.ru"),
    ("Строительство и материалы", "https://www.alutech-group.com"),
    ("Строительство и материалы", "https://www.braer.ru"),
    ("Строительство и материалы", "https://www.ytong.ru"),
    ("Строительство и материалы", "https://www.kerama-marazzi.com"),
    ("Строительство и материалы", "https://www.ceresit.ru"),
    ("Строительство и материалы", "https://www.penoplex.ru"),
    ("Строительство и материалы", "https://www.rockwool.com/ru"),
    ("Строительство и материалы", "https://www.isolux.ru"),

    # 2. Промышленность, оборудование, металл, электротехника (24)
    ("Промышленность и оборудование", "https://www.etm.ru"),
    ("Промышленность и оборудование", "https://www.iek.ru"),
    ("Промышленность и оборудование", "https://www.ekfgroup.com"),
    ("Промышленность и оборудование", "https://www.dkc.ru"),
    ("Промышленность и оборудование", "https://www.owen.ru"),
    ("Промышленность и оборудование", "https://www.chipdip.ru"),
    ("Промышленность и оборудование", "https://www.kuvalda.ru"),
    ("Промышленность и оборудование", "https://www.220-volt.ru"),
    ("Промышленность и оборудование", "https://www.stanki.ru"),
    ("Промышленность и оборудование", "https://www.kamy.ru"),
    ("Промышленность и оборудование", "https://www.metalservice.ru"),
    ("Промышленность и оборудование", "https://www.mc.ru"),
    ("Промышленность и оборудование", "https://www.brok-invest.ru"),
    ("Промышленность и оборудование", "https://www.rusklimat.ru"),
    ("Промышленность и оборудование", "https://www.teplocom-m.ru"),
    ("Промышленность и оборудование", "https://www.valtec.ru"),
    ("Промышленность и оборудование", "https://www.danfoss.ru"),
    ("Промышленность и оборудование", "https://www.wilo.com/ru/ru"),
    ("Промышленность и оборудование", "https://www.kippribor.ru"),
    ("Промышленность и оборудование", "https://www.se.com/ru/ru"),
    ("Промышленность и оборудование", "https://www.tdm-electric.ru"),
    ("Промышленность и оборудование", "https://www.russvet.ru"),
    ("Промышленность и оборудование", "https://www.tmk-group.ru"),
    ("Промышленность и оборудование", "https://www.severstal.com"),

    # 3. Логистика, транспорт, склад, упаковка (20)
    ("Логистика и транспорт", "https://www.dellin.ru"),
    ("Логистика и транспорт", "https://pecom.ru"),
    ("Логистика и транспорт", "https://www.cdek.ru"),
    ("Логистика и транспорт", "https://www.baikalsr.ru"),
    ("Логистика и транспорт", "https://www.vozovoz.ru"),
    ("Логистика и транспорт", "https://www.jde.ru"),
    ("Логистика и транспорт", "https://www.major-express.ru"),
    ("Логистика и транспорт", "https://www.ponyexpress.ru"),
    ("Логистика и транспорт", "https://www.boxberry.ru"),
    ("Логистика и транспорт", "https://www.dpd.ru"),
    ("Логистика и транспорт", "https://www.kit-tk.ru"),
    ("Логистика и транспорт", "https://www.nrg-tk.ru"),
    ("Логистика и транспорт", "https://www.ati.su"),
    ("Логистика и транспорт", "https://www.rack.ru"),
    ("Логистика и транспорт", "https://www.kifato-mk.ru"),
    ("Логистика и транспорт", "https://www.antares-nt.ru"),
    ("Логистика и транспорт", "https://www.komus.ru"),
    ("Логистика и транспорт", "https://www.officemag.ru"),
    ("Логистика и транспорт", "https://www.samsonopt.ru"),
    ("Логистика и транспорт", "https://www.upak23.ru"),

    # 4. Автобизнес, запчасти, спецтехника, сервис (18)
    ("Автобизнес и спецтехника", "https://www.exist.ru"),
    ("Автобизнес и спецтехника", "https://www.autodoc.ru"),
    ("Автобизнес и спецтехника", "https://www.emex.ru"),
    ("Автобизнес и спецтехника", "https://www.berg.ru"),
    ("Автобизнес и спецтехника", "https://www.rossko.ru"),
    ("Автобизнес и спецтехника", "https://www.fitauto.ru"),
    ("Автобизнес и спецтехника", "https://www.rolf.ru"),
    ("Автобизнес и спецтехника", "https://www.major-auto.ru"),
    ("Автобизнес и спецтехника", "https://www.avilon.ru"),
    ("Автобизнес и спецтехника", "https://www.avtomir.ru"),
    ("Автобизнес и спецтехника", "https://www.kolesa-darom.ru"),
    ("Автобизнес и спецтехника", "https://www.shinservice.ru"),
    ("Автобизнес и спецтехника", "https://www.vianor.ru"),
    ("Автобизнес и спецтехника", "https://www.kamaz.ru"),
    ("Автобизнес и спецтехника", "https://www.azgaz.ru"),
    ("Автобизнес и спецтехника", "https://www.lonking-rus.ru"),
    ("Автобизнес и спецтехника", "https://www.spectehnika77.ru"),
    ("Автобизнес и спецтехника", "https://www.europlan.ru"),

    # 5. Медицина, клиники, лаборатории, медоборудование (19)
    ("Медицина и клиники", "https://www.invitro.ru"),
    ("Медицина и клиники", "https://www.gemotest.ru"),
    ("Медицина и клиники", "https://www.helix.ru"),
    ("Медицина и клиники", "https://www.kdl.ru"),
    ("Медицина и клиники", "https://www.medsi.ru"),
    ("Медицина и клиники", "https://www.smclinic.ru"),
    ("Медицина и клиники", "https://www.emc-mos.ru"),
    ("Медицина и клиники", "https://www.gmsclinic.ru"),
    ("Медицина и клиники", "https://www.onclinic.ru"),
    ("Медицина и клиники", "https://www.familydoctor.ru"),
    ("Медицина и клиники", "https://www.budzdorov.ru"),
    ("Медицина и клиники", "https://www.president-med.ru"),
    ("Медицина и клиники", "https://www.vse-svoi.ru"),
    ("Медицина и клиники", "https://www.dentalfantasy.ru"),
    ("Медицина и клиники", "https://www.medexpress.ru"),
    ("Медицина и клиники", "https://www.stormoff.ru"),
    ("Медицина и клиники", "https://www.medlajn.ru"),
    ("Медицина и клиники", "https://www.citilab.ru"),
    ("Медицина и клиники", "https://www.cmd-online.ru"),

    # 6. B2B-сервисы, IT, CRM, юристы, бухгалтерия, маркетинг (20)
    ("B2B-сервисы и IT", "https://www.bitrix24.ru"),
    ("B2B-сервисы и IT", "https://www.amocrm.ru"),
    ("B2B-сервисы и IT", "https://kontur.ru"),
    ("B2B-сервисы и IT", "https://sbis.ru"),
    ("B2B-сервисы и IT", "https://www.1c.ru"),
    ("B2B-сервисы и IT", "https://www.1c-bitrix.ru"),
    ("B2B-сервисы и IT", "https://www.moysklad.ru"),
    ("B2B-сервисы и IT", "https://www.roistat.com"),
    ("B2B-сервисы и IT", "https://www.calltouch.ru"),
    ("B2B-сервисы и IT", "https://www.comagic.ru"),
    ("B2B-сервисы и IT", "https://www.unisender.com"),
    ("B2B-сервисы и IT", "https://www.mindbox.ru"),
    ("B2B-сервисы и IT", "https://www.reg.ru"),
    ("B2B-сервисы и IT", "https://www.beget.com"),
    ("B2B-сервисы и IT", "https://www.timeweb.com"),
    ("B2B-сервисы и IT", "https://www.selectel.ru"),
    ("B2B-сервисы и IT", "https://www.garant.ru"),
    ("B2B-сервисы и IT", "https://www.consultant.ru"),
    ("B2B-сервисы и IT", "https://www.moedelo.org"),
    ("B2B-сервисы и IT", "https://www.elba.kontur.ru"),
]

AI_BOTS = ["GPTBot", "OAI-SearchBot", "PerplexityBot", "ClaudeBot", "Google-Extended", "ChatGPT-User"]

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

UA = "Mozilla/5.0 (compatible; GranulaResearchBot/1.0; +https://granulastudio.ru)"


def fetch(url, timeout=10, max_bytes=350000):
    t0 = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,text/plain,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
            status = resp.getcode()
            final_url = resp.geturl()
            ctype = resp.headers.get("Content-Type", "")
            raw = resp.read(max_bytes)
            ms = int((time.monotonic() - t0) * 1000)
            text = raw.decode("utf-8", errors="ignore")
            return status, final_url, ctype, text, ms, None
    except urllib.error.HTTPError as e:
        ms = int((time.monotonic() - t0) * 1000)
        return e.code, url, "", "", ms, f"HTTP {e.code}"
    except Exception as e:
        ms = int((time.monotonic() - t0) * 1000)
        return 0, url, "", "", ms, str(e)[:80]


def parse_robots_blocks(robots_text):
    """Return set of AI bots explicitly disallowed with Disallow: / (or wildcard * Disallow: /)."""
    if not robots_text:
        return [], False
    lines = [l.split("#", 1)[0].strip() for l in robots_text.splitlines()]
    rules = {}
    current_agents = []
    for line in lines:
        if not line or ":" not in line:
            continue
        k, v = [p.strip() for p in line.split(":", 1)]
        kl = k.lower()
        if kl == "user-agent":
            if current_agents and rules.get(current_agents[-1]):
                current_agents = []
            current_agents.append(v.lower())
            rules.setdefault(v.lower(), [])
        elif kl in ("disallow", "allow") and current_agents:
            for a in current_agents:
                rules.setdefault(a, []).append((kl, v))

    def is_fully_blocked(agent_key):
        entries = rules.get(agent_key, [])
        dis_root = any(k == "disallow" and v == "/" for k, v in entries)
        allow_root = any(k == "allow" and v == "/" for k, v in entries)
        return dis_root and not allow_root

    wildcard_blocked = is_fully_blocked("*")
    blocked_bots = []
    for bot in AI_BOTS:
        bl = bot.lower()
        if bl in rules:
            if is_fully_blocked(bl):
                blocked_bots.append(bot)
        elif wildcard_blocked:
            blocked_bots.append(bot)
    return blocked_bots, wildcard_blocked


def extract_jsonld_types(html):
    types = set()
    for m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html, re.S | re.I):
        blob = m.group(1).strip()
        try:
            data = json.loads(blob)
        except Exception:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                t = item.get("@type")
                if isinstance(t, str):
                    types.add(t)
                elif isinstance(t, list):
                    for x in t:
                        if isinstance(x, str):
                            types.add(x)
                for v in item.values():
                    if isinstance(v, (dict, list)):
                        stack.append(v)
            elif isinstance(item, list):
                stack.extend(item)
    return sorted(types)


def check_site(item):
    segment, url = item
    m = re.match(r"^(https?://[^/]+)", url)
    origin = m.group(1) if m else url

    st, final_url, ctype, html, ms, err = fetch(url, timeout=10)
    if st != 200 or not html or len(html) < 500:
        return {
            "segment": segment,
            "url": url,
            "ok": False,
            "status": st,
            "error": err or "empty_html",
        }

    # Normalize origin after redirect
    m2 = re.match(r"^(https?://[^/]+)", final_url)
    if m2:
        origin = m2.group(1)

    # robots.txt
    r_st, _, _, r_txt, _, _ = fetch(origin + "/robots.txt", timeout=8, max_bytes=120000)
    has_robots = (r_st == 200 and ("user-agent" in r_txt.lower() or "disallow" in r_txt.lower()))
    blocked_ai, wildcard_blocked = parse_robots_blocks(r_txt if has_robots else "")
    has_sitemap_in_robots = bool(has_robots and re.search(r"sitemap\s*:", r_txt, re.I))

    # llms.txt
    l_st, _, l_ct, l_txt, _, _ = fetch(origin + "/llms.txt", timeout=8, max_bytes=40000)
    l_clean = l_txt.strip()
    is_html_fake = bool(re.match(r"^(<!doctype|<html|<head|<body)", l_clean, re.I)) or "<html" in l_clean[:400].lower()
    has_llms_txt = (l_st == 200 and len(l_clean) >= 40 and not is_html_fake)

    # HTML signals
    html_low = html.lower()
    jsonld_types = extract_jsonld_types(html)
    has_jsonld = len(jsonld_types) > 0
    has_org_schema = any(t in jsonld_types for t in ("Organization", "LocalBusiness", "Corporation", "ProfessionalService", "MedicalOrganization", "MedicalClinic"))
    has_faq_schema = "FAQPage" in jsonld_types

    has_privacy_link = bool(re.search(r"(политик[аиуе]|конфиденциальност|персональн|privacy|152-?фз|pdn)", html_low))
    has_cookie_notice = bool(re.search(r"(cookie|куки|файлы?\s+cookie)", html_low))
    has_og_image = bool(re.search(r'property=["\']og:image["\']', html_low))
    has_canonical = bool(re.search(r'rel=["\']canonical["\']', html_low))
    has_h1 = bool(re.search(r"<h1[\s>]", html_low))

    # Composite AEO/GEO readiness score (0..100)
    score = 0
    if has_robots:
        score += 10
    if not blocked_ai:
        score += 20
    if has_llms_txt:
        score += 20
    if has_jsonld:
        score += 15
    if has_org_schema:
        score += 10
    if has_faq_schema:
        score += 5
    if has_privacy_link and has_cookie_notice:
        score += 10
    if ms < 1500:
        score += 5
    if has_og_image and has_canonical:
        score += 5

    return {
        "segment": segment,
        "url": url,
        "final_url": final_url,
        "ok": True,
        "status": st,
        "ttfb_ms": ms,
        "has_robots": has_robots,
        "has_sitemap_in_robots": has_sitemap_in_robots,
        "blocked_ai_count": len(blocked_ai),
        "blocked_ai_bots": ",".join(blocked_ai),
        "has_llms_txt": has_llms_txt,
        "has_jsonld": has_jsonld,
        "jsonld_types": ",".join(jsonld_types[:8]),
        "has_org_schema": has_org_schema,
        "has_faq_schema": has_faq_schema,
        "has_privacy_link": has_privacy_link,
        "has_cookie_notice": has_cookie_notice,
        "has_og_image": has_og_image,
        "has_canonical": has_canonical,
        "has_h1": has_h1,
        "aeo_score": score,
    }


def main():
    print(f"Scanning {len(SITES)} Russian B2B/commercial websites...")
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        for res in ex.map(check_site, SITES):
            results.append(res)

    ok_rows = [r for r in results if r["ok"]]
    fail_rows = [r for r in results if not r["ok"]]
    print(f"Done: {len(ok_rows)} OK, {len(fail_rows)} failed/unreachable")

    # Save JSON
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_attempted": len(SITES),
        "total_verified": len(ok_rows),
        "failed_count": len(fail_rows),
        "rows": ok_rows,
        "failed": fail_rows,
    }
    (OUT_DIR / "dataset.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Save CSV
    if ok_rows:
        fields = list(ok_rows[0].keys())
        with (OUT_DIR / "dataset.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(ok_rows)

    # Print summary stats
    n = len(ok_rows)
    if n == 0:
        return

    def pct(cnt):
        return f"{cnt}/{n} ({cnt*100/n:.1f}%)"

    print("\n=== SUMMARY ===")
    print("Verified sites:", n)
    print("has_llms_txt:", pct(sum(1 for r in ok_rows if r["has_llms_txt"])))
    print("blocked_any_ai_bot:", pct(sum(1 for r in ok_rows if r["blocked_ai_count"] > 0)))
    print("has_jsonld:", pct(sum(1 for r in ok_rows if r["has_jsonld"])))
    print("has_org_schema:", pct(sum(1 for r in ok_rows if r["has_org_schema"])))
    print("has_faq_schema:", pct(sum(1 for r in ok_rows if r["has_faq_schema"])))
    print("has_privacy_link:", pct(sum(1 for r in ok_rows if r["has_privacy_link"])))
    print("has_cookie_notice:", pct(sum(1 for r in ok_rows if r["has_cookie_notice"])))
    print("has_both_privacy_and_cookie:", pct(sum(1 for r in ok_rows if r["has_privacy_link"] and r["has_cookie_notice"])))
    print("has_og_image:", pct(sum(1 for r in ok_rows if r["has_og_image"])))
    print("avg_score:", f"{sum(r['aeo_score'] for r in ok_rows)/n:.1f}/100")
    print("avg_ttfb_ms:", f"{sum(r['ttfb_ms'] for r in ok_rows)/n:.0f} ms")
    print("llms.txt sites:", [r["url"] for r in ok_rows if r["has_llms_txt"]])
    print("blocked AI sites:", [(r["url"], r["blocked_ai_bots"]) for r in ok_rows if r["blocked_ai_count"] > 0][:15])


if __name__ == "__main__":
    main()
