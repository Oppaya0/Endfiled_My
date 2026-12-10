import os, re, urllib.request, json, sys

WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL")
if not WEBHOOK:
    exit(0)

SEEN_FILE = "seen_codes.txt"

def read_seen_codes():
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(line.strip() for line in f if line.strip())
    except FileNotFoundError:
        return set()
    except Exception as e:
        print(f"Warning: Failed to read {SEEN_FILE}: {e}", file=sys.stderr)
        return set()

def write_seen_codes(codes):
    try:
        with open(SEEN_FILE, "w", encoding="utf-8") as f:
            for code in sorted(codes):
                f.write(code + "\n")
    except Exception as e:
        print(f"Warning: Failed to write {SEEN_FILE}: {e}", file=sys.stderr)

def fetch_html():
    try:
        req = urllib.request.Request(
            "https://www.prydwen.gg/arknights-endfield/codes",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        return urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"Error fetching page: {e}", file=sys.stderr)
        return None

def extract_codes(html):
    # Ищем коды в верхнем регистре от 6 до 16 символов рядом с маркером Active
    codes = set(re.findall(r'\b([A-Z0-9]{6,16})\b(?=[^<]{0,120}Active)', html))
    ignore = {"ACTIVE", "EXPIRED", "REWARDS", "CREDITS", "ENDFIELD"}
    return sorted(c for c in codes if c not in ignore)

def send_webhook(new_codes):
    if not new_codes:
        return
    payload = json.dumps({
        "embeds": [{
            "title": "🎁 Новые промокоды Arknights: Endfield",
            "description": "\n".join(f"• `{c}`" for c in new_codes),
            "color": 16766720
        }]
    }).encode("utf-8")
    try:
        post = urllib.request.Request(
            WEBHOOK, data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
        )
        urllib.request.urlopen(post, timeout=10)
        print(f"Sent {len(new_codes)} new codes to Discord.")
    except Exception as e:
        print(f"Error sending webhook: {e}", file=sys.stderr)

def main():
    seen = read_seen_codes()
    html = fetch_html()
    if html is None:
        return
    current_codes = extract_codes(html)
    new_codes = [c for c in current_codes if c not in seen]
    if new_codes:
        send_webhook(new_codes)
        seen.update(new_codes)
        write_seen_codes(seen)
    else:
        print("No new codes found.")

if __name__ == "__main__":
    main()
