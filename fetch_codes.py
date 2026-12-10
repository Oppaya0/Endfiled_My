import os, re, urllib.request, json

WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL")
if not WEBHOOK:
    exit(0)

req = urllib.request.Request(
    "https://prydwen.gg",
    headers={"User-Agent": "Mozilla/5.0"}
)
html = urllib.request.urlopen(req).read().decode("utf-8", errors="ignore")

# Ищем коды в верхнем регистре от 6 до 16 символов рядом с маркером Active
codes = set(re.findall(r'\b([A-Z0-9]{6,16})\b(?=[^<]{0,120}Active)', html))
ignore = {"ACTIVE", "EXPIRED", "REWARDS", "CREDITS", "ENDFIELD"}
codes = sorted(c for c in codes if c not in ignore)

if codes:
    payload = json.dumps({
        "embeds": [{
            "title": "🎁 Актуальные промокоды Arknights: Endfield",
            "description": "\n".join(f"• `{c}`" for c in codes),
            "color": 16766720
        }]
    }).encode("utf-8")
    post = urllib.request.Request(
        WEBHOOK, data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    urllib.request.urlopen(post)
