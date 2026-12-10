import asyncio
import aiohttp
import re
from bs4 import BeautifulSoup
import os
import requests

def sanitize_code(code: str) -> str:
    if not code:
        return ""
    clean_code = re.sub(r"\(.*?\)", "", code)
    return clean_code.strip().upper()

def is_valid_code(code: str) -> bool:
    if not code or len(code) < 5 or len(code) > 25:
        return False
    if not code.isalnum():
        return False
    blacklist = {"EXPIRED", "ACTIVE", "REWARDS", "GLOBAL", "SERVER", "HTTPS", "UPDATE"}
    return code not in blacklist

def parse_endfield_gg(content: str) -> list[dict[str, str]]:
    codes = []
    soup = BeautifulSoup(content, "lxml")
    for table in soup.find_all("table"):
        for tr in table.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) >= 2:
                code_tag = tds[0].find("strong")
                raw_code = code_tag.get_text(strip=True) if code_tag else tds[0].get_text(strip=True)
                code = sanitize_code(raw_code)
                rewards = tds[1].get_text(separator=" ", strip=True).replace("•", "").strip()
                if is_valid_code(code) and rewards:
                    codes.append({"code": code, "rewards": rewards, "source": "endfield.gg"})
    return codes

def parse_gamesradar(content: str) -> list[dict[str, str]]:
    codes = []
    soup = BeautifulSoup(content, "lxml")
    for li in soup.find_all("li"):
        strong_tag = li.find("strong")
        if not strong_tag:
            continue
        raw_code = strong_tag.get_text(strip=True)
        code = sanitize_code(raw_code)
        if not is_valid_code(code):
            continue
        reward_text = li.get_text(strip=True).replace(raw_code, "", 1)
        rewards = re.sub(r"^[\s:–-]*", "", reward_text).strip()
        if rewards:
            codes.append({"code": code, "rewards": rewards, "source": "gamesradar.com"})
    return codes

def parse_list_site(content: str, source_name: str) -> list[dict[str, str]]:
    codes = list()
    soup = BeautifulSoup(content, "lxml")
    for el in soup.find_all(("li", "tr", "p", "div")):
        code_tag = el.find(("strong", "b", "code", "span"))
        if not code_tag:
            continue
        raw_code = code_tag.get_text(strip=True)
        code = sanitize_code(raw_code)
        if not is_valid_code(code):
            continue
        full_text = el.get_text(separator=" ", strip=True)
        if "expired" in full_text.lower():
            continue
        rewards = full_text.replace(raw_code, "", 1)
        rewards = re.sub(r"^[\s:–—-]*", "", rewards).strip()
        if rewards and len(rewards) < 150:
            codes.append({"code": code, "rewards": rewards, "source": source_name})
    return codes

def parse_prydwen(content: str) -> list[dict[str, str]]:
    codes = list()
    soup = BeautifulSoup(content, "lxml")
    for code_tag in soup.find_all(("code", "strong")):
        raw_code = code_tag.get_text(strip=True)
        code = sanitize_code(raw_code)
        if not is_valid_code(code):
            continue
        parent = code_tag.find_parent(("li", "p", "div", "tr"))
        if parent:
            full_text = parent.get_text(separator=" ", strip=True)
            if "expired" in full_text.lower():
                continue
            rewards = full_text.replace(raw_code, "", 1)
            rewards = re.sub(r"\b(Active)\b", "", rewards, flags=re.IGNORECASE).strip()
            rewards = re.sub(r"\b(Copy code)\b", "", rewards, flags=re.IGNORECASE).strip()
            rewards = re.sub(r"^[\s:–—-]*", "", rewards).strip()
            if rewards and len(rewards) < 150:
                codes.append({"code": code, "rewards": rewards, "source": "prydwen.gg"})
    return codes

async def test_fetch():
    sources = {
        "endfield_gg": ("https://endfield.gg/arknights-endfield-codes/", parse_endfield_gg),
        "gamesradar": ("https://www.gamesradar.com/games/rpg/arknights-endfield-codes/", parse_gamesradar),
        "prydwen": ("https://www.prydwen.gg/arknights-endfield/codes", parse_prydwen),
        "pcgamesn": ("https://www.pcgamesn.com/arknights-endfield/codes", lambda c: parse_list_site(c, "pcgamesn.com")),
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    all_results = {}
    print("🚀 Starting Arknights: Endfield Code Fetcher (6 sources)...\n")
    async with aiohttp.ClientSession(headers=headers) as session:
        for name, (url, parser) in sources.items():
            try:
                print(f"📡 Fetching data from: {name}...")
                async with session.get(url, timeout=15) as response:
                    if response.status == 200:
                        content = await response.text()
                        found_codes = parser(content)
                        print(f"   ✅ Found {len(found_codes)} valid codes")
                        for item in found_codes:
                            code = item["code"]
                            if code not in all_results:
                                all_results[code] = item
                    else:
                        print(f"   ⚠️ HTTP Status {response.status} for {name} (skipping)")
            except Exception as e:
                print(f"   ❌ Exception occurred with {name}: {e}")
            print("-" * 30)
    print(f"\n📊 Summary (Total Unique Codes): {len(all_results)}")
    for code, data in all_results.items():
        print(f"🎁 Code: {code} | Rewards: {data['rewards']} | Source: {data['source']}")
    return all_results

def send_to_discord(new_codes, webhook_url):
    if not new_codes:
        return
    headers = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}
    user_id = os.environ.get("DISCORD_USER_ID")
    for i in range(0, len(new_codes), 10):
        batch = new_codes[i:i+10]
        embeds = []
        for code, rewards, source in batch:
            embeds.append({
                "title": "🎁 New Endfield Code Found!",
                "description": f"**Code:** `{code}`\n**Rewards:** {rewards}\n**Source:** {source}",
                "color": 3066993,
                "footer": {"text": "Arknights Endfield Auto Check-in"}
            })
        payload = {"embeds": embeds}
        if i == 0 and user_id:
            payload["content"] = f"<@{user_id}>"
        try:
            requests.post(webhook_url, json=payload, headers=headers, timeout=10)
        except Exception as e:
            print(f"Failed to send Discord webhook: {e}")

def main():
    all_results = asyncio.run(test_fetch())
    seen_codes_path = "seen_codes.txt"
    seen_codes = set()
    if os.path.exists(seen_codes_path):
        with open(seen_codes_path, "r", encoding="utf-8") as f:
            for line in f:
                code = line.strip()
                if code:
                    seen_codes.add(code)
    new_codes = []
    for code, data in all_results.items():
        if code not in seen_codes:
            new_codes.append((code, data["rewards"], data["source"]))
    webhook_url = os.environ.get("CODES_WEBHOOK_URL")
    if webhook_url:
        send_to_discord(new_codes, webhook_url)
    all_seen = seen_codes | set(all_results.keys())
    with open(seen_codes_path, "w", encoding="utf-8") as f:
        for code in sorted(all_seen):
            f.write(code + "\n")
    print(f"\nSaved {len(all_seen)} seen codes to {seen_codes_path}")
    print(f"Sent {len(new_codes)} new codes to Discord.")

if __name__ == "__main__":
    main()
