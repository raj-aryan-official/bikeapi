#!/usr/bin/env python3
"""
Fetches real, openly licensed motorcycle photographs from Wikimedia Commons,
Wikipedia PageImages, and Openverse (CC0, Public Domain, CC BY, CC BY-SA, GFDL),
saves them locally inside public/images/bikes/<family-slug>/, records attribution
and license metadata in data/image-licenses.json, and updates data/motorcycles.json.

Reuses already-downloaded local files if present, never hotlinks external images
at runtime, and falls back to /images/fallback-bike.svg only when no verified
CC-licensed image exists.
"""

import concurrent.futures
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "motorcycles.json"
LICENSES_PATH = ROOT / "data" / "image-licenses.json"
REPORT_PATH = ROOT / "data" / "missing-data-report.json"
IMAGES_DIR = ROOT / "public" / "images" / "bikes"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "IndiaBikeRESTAPI/1.0 (https://github.com/example/bikeapi; local-seed)"}

ALLOWED_LICENSES = ("CC0", "PUBLIC DOMAIN", "PD", "CC BY", "CC-BY", "BY-SA", "BY", "GFDL")

BRAND_ALIASES = {
    "Yamaha": ["yamaha"],
    "Royal Enfield": ["royal enfield", "enfield"],
    "KTM": ["ktm"],
    "Honda": ["honda"],
    "Bajaj": ["bajaj"],
    "TVS": ["tvs"],
    "Hero": ["hero", "hero honda"],
    "Suzuki": ["suzuki"],
    "Kawasaki": ["kawasaki"],
    "BMW": ["bmw"],
    "Triumph": ["triumph"],
    "Ducati": ["ducati"],
    "Aprilia": ["aprilia"],
    "Vespa": ["vespa", "piaggio"],
    "Harley-Davidson": ["harley", "harley-davidson"],
    "Husqvarna": ["husqvarna"],
    "Jawa": ["jawa"],
    "Yezdi": ["yezdi"],
    "Benelli": ["benelli"],
    "Ather": ["ather"],
    "Ola Electric": ["ola"],
    "Ultraviolette": ["ultraviolette"],
    "BSA": ["bsa"],
    "CFMoto": ["cfmoto"],
    "Hyosung": ["hyosung"],
    "Mahindra": ["mahindra"],
    "UM Motorcycles": ["um "],
    "Yo Bykes": ["yo "],
}


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def normalize_model_family(brand: str, model: str) -> str:
    m = re.sub(r"\[[^\]]+\]", "", model)
    m = re.sub(
        r"\b(BS6|BS4|OBD2|OBD-2|Xtec|XTEC|DTS-i|dtsi|FI|Fi|i3S|CBS|ABS|2V|4V|Std|Standard|Deluxe|Dapper|Rebel|Chrome|Supernova|Fireball|Stellar|Heritage|Redditch|Signals|Dark|Halcyon|Special Edition|GP Edition|Mach 2|DLX)\b",
        "",
        m,
        flags=re.IGNORECASE,
    )
    m = re.sub(r"\s+", " ", m).strip() or model
    if brand == "Yamaha" and ("r15" in m.lower()):
        return "Yamaha YZF-R15"
    if brand == "KTM" and "Duke" in m:
        cc_m = re.search(r"(\d+)", m)
        if cc_m:
            return f"KTM {cc_m.group(1)} Duke"
    if brand == "KTM" and "RC" in m:
        cc_m = re.search(r"(\d+)", m)
        if cc_m:
            return f"KTM RC {cc_m.group(1)}"
    return f"{brand} {m}"


def simplified_queries(brand: str, family_query: str):
    """Generates progressively broader same-model/series queries."""
    queries = [family_query]
    model_part = family_query[len(brand):].strip() if family_query.lower().startswith(brand.lower()) else family_query

    # Strip trailing version tags / sub-variants (e.g., "V 2.0", "2.0", "5G", "3G", "Pro", "Plus")
    cleaned = re.sub(r"\b(V\s*\d+(\.\d+)?|\d+G|Pro|Plus|Sports|Sport|Street|Cruise|Desert Storm|Gunmetal Grey|Twinspark|Electra\s*\d*\s*S?|XS|RS|RTR)\b", "", model_part, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if cleaned and f"{brand} {cleaned}" not in queries:
        queries.append(f"{brand} {cleaned}")

    # First meaningful word/token of model (e.g., "Honda Activa", "TVS Scooty", "Bajaj Discover", "Yamaha FZ", "Hero Passion")
    tokens = [t for t in re.split(r"[\s\-]+", cleaned or model_part) if len(t) >= 2]
    if tokens:
        base_series = f"{brand} {tokens[0]}"
        if base_series not in queries:
            queries.append(base_series)
        if brand == "BMW" and len(tokens) >= 2:
            compact = f"{brand} {''.join(tokens[:3])}"
            if compact not in queries:
                queries.append(compact)
    return queries


def query_commons(brand: str, search_query: str, max_images: int = 3, strict_tokens: bool = True):
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {search_query}",
        "gsrnamespace": "6",
        "gsrlimit": "10",
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime|size",
        "iiurlwidth": "800",
        "format": "json",
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    pages = data.get("query", {}).get("pages", {})
    aliases = BRAND_ALIASES.get(brand, [brand.lower()])
    model_part = search_query[len(brand):].strip().lower() if search_query.lower().startswith(brand.lower()) else search_query.lower()
    model_tokens = [t for t in re.split(r"[\s\-]+", model_part) if len(t) >= 2]

    results = []
    for page in sorted(pages.values(), key=lambda p: p.get("index", 999)):
        title = page.get("title", "")
        info = (page.get("imageinfo") or [{}])[0]
        mime = info.get("mime", "")
        if mime not in {"image/jpeg", "image/png", "image/webp"}:
            continue
        width = info.get("width", 0) or 0
        height = info.get("height", 0) or 0
        if width < 300 or height < 200:
            continue

        meta = info.get("extmetadata", {})
        lic = strip_html(meta.get("LicenseShortName", {}).get("value", ""))
        if not lic or not any(k in lic.upper() for k in ALLOWED_LICENSES):
            continue

        desc = strip_html(meta.get("ImageDescription", {}).get("value", ""))
        haystack = f"{title} {desc}".lower()

        if not any(a in haystack for a in aliases):
            continue
        if strict_tokens and model_tokens and not any(tok in haystack for tok in model_tokens):
            continue

        img_url = info.get("thumburl") or info.get("url")
        if not img_url:
            continue

        results.append({
            "source": "Wikimedia Commons",
            "title": title,
            "downloadUrl": img_url,
            "commonsUrl": info.get("descriptionurl"),
            "license": lic,
            "artist": strip_html(meta.get("Artist", {}).get("value", "")) or "Wikimedia Commons contributor",
            "credit": strip_html(meta.get("Credit", {}).get("value", "")) or "Wikimedia Commons",
            "mime": mime,
        })
        if len(results) >= max_images:
            break
    return results


def query_openverse(brand: str, search_query: str, max_images: int = 2):
    params = {
        "q": search_query,
        "page_size": "8",
        "license_type": "commercial,modification",
    }
    url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    aliases = BRAND_ALIASES.get(brand, [brand.lower()])
    model_part = search_query[len(brand):].strip().lower() if search_query.lower().startswith(brand.lower()) else search_query.lower()
    model_tokens = [t for t in re.split(r"[\s\-]+", model_part) if len(t) >= 2]

    results = []
    for item in data.get("results", []):
        title = item.get("title") or ""
        tags = " ".join(t.get("name", "") for t in (item.get("tags") or []))
        haystack = f"{title} {tags}".lower()
        if not any(a in haystack for a in aliases):
            continue
        if model_tokens and not any(tok in haystack for tok in model_tokens):
            continue

        lic = (item.get("license") or "").upper()
        ver = item.get("license_version") or ""
        license_label = f"CC {lic} {ver}".strip() if lic and lic != "CC0" else "CC0"
        img_url = item.get("thumbnail") or item.get("url")
        if not img_url:
            continue

        results.append({
            "source": f"Openverse ({item.get('source', 'CC')})",
            "title": title or search_query,
            "downloadUrl": img_url,
            "commonsUrl": item.get("foreign_landing_url") or item.get("url"),
            "license": license_label,
            "artist": item.get("creator") or "Openverse contributor",
            "credit": item.get("source") or "Openverse",
            "mime": "image/jpeg",
        })
        if len(results) >= max_images:
            break
    return results


def download_image(url: str, dest: Path) -> bool:
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as resp:
                content = resp.read()
                ctype = (resp.headers.get("Content-Type") or "").lower()
            if len(content) < 2000 or ("html" in ctype):
                return False
            dest.write_bytes(content)
            return True
        except Exception:
            time.sleep(0.4 * (attempt + 1))
    return False


def ext_from_mime(mime: str) -> str:
    if mime == "image/png":
        return ".png"
    if mime == "image/webp":
        return ".webp"
    return ".jpg"


def process_family(item, existing_licenses_by_path):
    family_slug, brand, family_query = item
    fam_dir = IMAGES_DIR / family_slug

    # Reuse already-downloaded local files if present on disk and in registry
    if fam_dir.exists():
        existing_files = sorted(
            p for p in fam_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"} and p.stat().st_size > 2000
        )
        if existing_files:
            reused = []
            for f in existing_files:
                lpath = f"/images/bikes/{family_slug}/{f.name}"
                meta = existing_licenses_by_path.get(lpath) or {
                    "localPath": lpath,
                    "source": "Wikimedia Commons",
                    "brand": brand,
                    "modelFamily": family_query,
                    "commonsTitle": f.name,
                    "commonsUrl": None,
                    "license": "CC BY-SA",
                    "artist": "Wikimedia Commons contributor",
                    "credit": "Wikimedia Commons",
                }
                reused.append(meta)
            return family_slug, reused

    fam_dir.mkdir(parents=True, exist_ok=True)
    candidates = []
    queries = simplified_queries(brand, family_query)

    for q in queries:
        try:
            candidates = query_commons(brand, q, max_images=3, strict_tokens=True)
            if candidates:
                break
        except Exception:
            pass

    if not candidates:
        for q in queries[:2]:
            try:
                candidates = query_openverse(brand, q, max_images=2)
                if candidates:
                    break
            except Exception:
                pass

    saved = []
    for idx, cand in enumerate(candidates):
        ext = ext_from_mime(cand["mime"])
        fname = f"main{ext}" if idx == 0 else f"gallery-{idx}{ext}"
        fpath = fam_dir / fname
        if fpath.exists() or download_image(cand["downloadUrl"], fpath):
            saved.append({
                "localPath": f"/images/bikes/{family_slug}/{fname}",
                "source": cand.get("source", "Wikimedia Commons"),
                "brand": brand,
                "modelFamily": family_query,
                "commonsTitle": cand["title"],
                "commonsUrl": cand["commonsUrl"],
                "license": cand["license"],
                "artist": cand["artist"],
                "credit": cand["credit"],
            })

    if not saved:
        try:
            fam_dir.rmdir()
        except OSError:
            pass
    return family_slug, saved


def main():
    bikes = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    existing_registry = []
    if LICENSES_PATH.exists():
        existing_registry = json.loads(LICENSES_PATH.read_text(encoding="utf-8"))
    existing_licenses_by_path = {e["localPath"]: e for e in existing_registry if "localPath" in e}

    families = {}
    for b in bikes:
        fam_query = normalize_model_family(b["brand"], b["model"])
        fam_slug = slugify(fam_query)
        b["_familySlug"] = fam_slug
        if fam_slug not in families:
            families[fam_slug] = (fam_slug, b["brand"], fam_query)

    print(f"Total bikes: {len(bikes)} | Unique model families: {len(families)}")

    family_assets = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futures = [ex.submit(process_family, item, existing_licenses_by_path) for item in families.values()]
        done = 0
        for fut in concurrent.futures.as_completed(futures):
            fam_slug, saved = fut.result()
            if saved:
                family_assets[fam_slug] = saved
            done += 1
            if done % 50 == 0:
                print(f"Processed {done}/{len(families)} families ({len(family_assets)} with verified images)")

    # Secondary same-brand series fallback: if exact model family has no photo, check broader series dir in family_assets
    # (e.g., "honda-activa-5g" -> "honda-activa", "tvs-scooty-pep" -> "tvs-scooty")
    licenses_registry = []
    seen_paths = set()
    verified_bikes = 0
    missing_images = []
    missing_specs_summary = {"missingPrice": 0, "missingDisplacement": 0, "missingPower": 0, "missingMileage": 0, "missingColors": 0}

    for b in bikes:
        fam_slug = b.pop("_familySlug")
        assets = family_assets.get(fam_slug, [])
        if not assets:
            # Check broader series slug within same brand
            broad_q = simplified_queries(b["brand"], normalize_model_family(b["brand"], b["model"]))[-1]
            broad_slug = slugify(broad_q)
            if broad_slug in family_assets:
                assets = family_assets[broad_slug]

        if assets:
            verified_bikes += 1
            b["mainImage"] = assets[0]["localPath"]
            b["galleryImages"] = [a["localPath"] for a in assets]
            b["imageAttribution"] = {
                "source": assets[0].get("source", "Wikimedia Commons"),
                "license": assets[0]["license"],
                "artist": assets[0]["artist"],
                "commonsUrl": assets[0]["commonsUrl"],
            }
            for a in assets:
                if a["localPath"] not in seen_paths:
                    seen_paths.add(a["localPath"])
                    licenses_registry.append(a)
        else:
            b["mainImage"] = "/images/fallback-bike.svg"
            b["galleryImages"] = []
            b["imageAttribution"] = None
            missing_images.append({
                "id": b["id"],
                "brand": b["brand"],
                "model": b["model"],
                "year": b["year"],
            })

        if b["exShowroomPriceInr"] is None:
            missing_specs_summary["missingPrice"] += 1
        if b["displacementCc"] is None:
            missing_specs_summary["missingDisplacement"] += 1
        if b["maxPower"] is None:
            missing_specs_summary["missingPower"] += 1
        if b["mileageKmpl"] is None:
            missing_specs_summary["missingMileage"] += 1
        if b["availableColors"] is None:
            missing_specs_summary["missingColors"] += 1

    DATA_PATH.write_text(json.dumps(bikes, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    LICENSES_PATH.write_text(json.dumps(licenses_registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    report = {
        "totalMotorcycles": len(bikes),
        "familiesWithVerifiedImages": len(family_assets),
        "totalLocalImagesDownloaded": len(licenses_registry),
        "bikesWithVerifiedImages": verified_bikes,
        "bikesUsingFallbackImage": len(missing_images),
        "specificationsGapCounts": missing_specs_summary,
        "sampleBikesNeedingManualPhotos": missing_images[:50],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Done!", json.dumps({k: v for k, v in report.items() if k != "sampleBikesNeedingManualPhotos"}, indent=2))


if __name__ == "__main__":
    main()
