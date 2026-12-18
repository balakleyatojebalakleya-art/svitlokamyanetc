import json, re, datetime, os
from urllib.request import Request, urlopen
from html import unescape

URL = "https://hoe.com.ua/page/pogodinni-vidkljuchennja"
req = Request(URL, headers={"User-Agent":"Mozilla/5.0 (compatible; SvitloKamianets/1.0)"})
with urlopen(req, timeout=30) as response:
    page = response.read().decode("utf-8", "replace")
text = unescape(re.sub(r"<[^>]+>", " ", page))
text = re.sub(r"\s+", " ", text)
date_match = re.search(r"(\d{1,2}\.\d{2}\.\d{4})\s*р?\.?\s*на Хмельниччин", text, re.I)
date_iso = None
if date_match:
    date_iso = datetime.datetime.strptime(date_match.group(1), "%d.%m.%Y").date().isoformat()
queues = {}
for match in re.finditer(r"Підчерга\s*(\d\.\d)\s*[–-]\s*((?:\d{2}:\d{2}\s*[-–]\s*\d{2}:\d{2}\s*;?\s*)+)", text, re.I):
    q = match.group(1)
    periods = []
    for a,b in re.findall(r"(\d{2}:\d{2})\s*[-–]\s*(\d{2}:\d{2})", match.group(2)):
        ah,am=map(int,a.split(":")); bh,bm=map(int,b.split(":"))
        periods.append({"start":ah*60+am,"end":bh*60+bm if b!="24:00" else 1440})
    queues[q]=periods
if len(queues) < 8:
    raise SystemExit(f"Не вдалося надійно розібрати офіційний графік: знайдено {len(queues)} підчерг. Старі дані не перезаписано.")
os.makedirs("data",exist_ok=True)
payload={"date":date_iso,"updatedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":"АТ «Хмельницькобленерго»","sourceUrl":URL,"queues":queues}
with open("data/schedule.json","w",encoding="utf-8") as f:
    json.dump(payload,f,ensure_ascii=False,indent=2)
print(f"Оновлено графік {date_iso}: {len(queues)} підчерг")
