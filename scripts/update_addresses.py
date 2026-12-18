import json, re, os, html
from urllib.request import Request, urlopen
from urllib.parse import urljoin, unquote, quote
from datetime import datetime, timezone
from openpyxl import load_workbook
from io import BytesIO

PAGE = "https://hoe.com.ua/page/pogodinni-vidkljuchennja"
headers = {"User-Agent": "Mozilla/5.0 (compatible; SvitloKamianets/1.0)"}
def get(url):
    url = quote(url, safe=":/?&=%")
    with urlopen(Request(url, headers=headers), timeout=45) as r:
        return r.read()

page = get(PAGE).decode("utf-8", "replace")
links = re.findall(r'href=["\']([^"\']+\.xlsx[^"\']*)["\']', page, re.I)
links = [urljoin(PAGE, html.unescape(x)) for x in links]
xlsx_url = next((x for x in links if "Кам" in unquote(x) or "Kam" in unquote(x)), None)
if not xlsx_url:
    # Filename is URL-encoded; use the known official workbook location pattern from the page.
    xlsx_url = next((x for x in links if "РЕМ" in unquote(x)), None)
if not xlsx_url:
    raise SystemExit("Не знайдено офіційний XLSX-файл Кам'янець-Подільського РЕМ на сторінці оператора.")

print("Завантажую офіційний файл адрес:", xlsx_url)
book = load_workbook(BytesIO(get(xlsx_url)), read_only=True, data_only=True)
entries = {}
street_re = re.compile(r"^(вул\.?|вулиця|пров\.?|провулок|пл\.?|площа|просп\.?|пр-т|пр\.)", re.I)
queue_re = re.compile(r"(?<!\d)([1-6]\.[12])")
for ws in book.worksheets:
    for row in ws.iter_rows(values_only=True):
        vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
        if not vals:
            continue
        joined = " | ".join(vals)
        if "Кам" not in joined and "кам" not in joined.lower():
            continue
        street = next((v for v in vals if street_re.search(v)), None)
        queue_text = next((v for v in vals if queue_re.search(v)), None)
        if not street or not queue_text:
            continue
        qmatch = queue_re.search(queue_text)
        queue = qmatch.group(1)
        # The houses cell is normally the remaining non-city/non-street/non-queue cell.
        candidates = [v for v in vals if v != street and v != queue_text and "Кам" not in v and not street_re.search(v)]
        houses_text = max(candidates, key=len) if candidates else ""
        if not houses_text:
            continue
        houses = [h.strip() for h in re.split(r"[,;\n]+", houses_text) if h.strip()]
        for house in houses:
            key = (street.lower(), house.lower())
            entries.setdefault(key, {"street": street, "house": house, "queues": set()})["queues"].add(queue)

addresses = []
for item in entries.values():
    for q in sorted(item["queues"]):
        addresses.append({"street": item["street"], "house": item["house"], "queue": q})
if len(addresses) < 50:
    raise SystemExit(f"Перевірка не пройдена: розпізнано лише {len(addresses)} адрес. Файл не перезаписано.")
os.makedirs("data", exist_ok=True)
payload = {"updatedAt": datetime.now(timezone.utc).isoformat(), "source": xlsx_url, "addresses": addresses}
with open("data/addresses.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)
print(f"Оновлено довідник: {len(addresses)} адресних записів.")
