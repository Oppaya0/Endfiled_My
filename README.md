# AKEF-Checkin (Arknights Endfield Auto Check-in)

Automated daily check-in script for Arknights Endfield (SKport). Built with TypeScript and Bun, runs via GitHub Actions automatically (daily check-in and periodic promo code fetcher).

## Features

- **Serverless**: Runs via two GitHub Actions workflows: daily check-in and periodic promo code fetcher.
- **Self-refreshing Tokens**: Uses a single long-lived `ACCOUNT_TOKEN` to generate fresh credentials on every run. No more manual token updates.
- **Multi-Account Support**: Supports checking in multiple accounts at once.
- **Discord Notifications**: Sends a daily result summary to your Discord server via Webhook.
- **Reward Info**: Reports the items and quantities received from each check-in.

---

## Setup (GitHub Actions — Recommended)

### Step 1: Get Your `ACCOUNT_TOKEN`

> [!IMPORTANT]
> The `ACCOUNT_TOKEN` is **not visible in the Application → Cookies tab**. It lives on the Hypergryph auth server (`as.gryphline.com`) and must be found via the **Network tab**.

1. Open [https://game.skport.com/endfield/sign-in](https://game.skport.com/endfield/sign-in) in your browser while already logged in.
2. Press **F12** to open DevTools and go to the **Network** tab.
3. Reload the page (**F5**) to capture network requests.
4. In the filter box at the top, type: `grant`
5. Click on the request to `https://as.gryphline.com/user/oauth2/v2/grant`
6. Click on the **Payload** tab (not "Response" — Payload contains what was *sent* to the server).
7. You will see a JSON body like:
   ```json
   {
     "token": "YOUR_ACCOUNT_TOKEN_IS_HERE",
     "appCode": "6eb76d4e13aa36e6",
     "type": 0
   }
   ```
8. Copy the value of `"token"` — that is your `ACCOUNT_TOKEN`.

> This token is long-lived (weeks to months). The script automatically generates all other credentials (`cred`, `signToken`, `gameRole`) on every run, so you will rarely need to update it.

---

### Step 2: Push to GitHub

1. Create a new repository (Public or Private) on GitHub.
2. Push the contents of this folder to that repository.

### Step 3: Add GitHub Secrets

1. In your repository, go to **Settings → Secrets and variables → Actions**.
2. Click **New repository secret** and add the following:

   | Name | Value |
   |---|---|
   | `SKPORT_TOKENS` | JSON array with your token (see format below) |
   | `DISCORD_WEBHOOK_URL` | *(Optional)* Your Discord webhook URL |
   | `DISCORD_USER_ID` | *(Optional)* Discord user ID for mentions when new codes are found |

   Format for `SKPORT_TOKENS`:
   ```json
   [
     {
       "accountToken": "YOUR_ACCOUNT_TOKEN_HERE",
       "accountName": "Your Nickname",
       "language": "en"
     }
   ]
   ```
   > For multiple accounts, add more objects to the array.
   > Available languages: `en`, `ja`, `zh_Hant`, `zh_Hans`, `ko`, `ru_RU`

### Step 4: Enable GitHub Actions

Go to the **Actions** tab in your repository and enable workflows. The daily check-in workflow (`.github/workflows/checkin.yml`) runs once a day at **09:15 UTC (11:15 Kyiv time)**. The promo code fetcher workflow (`.github/workflows/fetch_codes.yml`) runs every 3 hours without account login. You can also trigger them manually via **Run workflow**.

---

## Local Testing

1. Install [Bun](https://bun.sh/).
2. Copy `.env.example` to `.env` and fill in your `ACCOUNT_TOKEN`.
3. Run:
   ```bash
   bun run start
   ```

---

## How It Works (Daily Check-in)

On each check-in run, the script performs a full OAuth flow to generate fresh session credentials. This means no stored tokens ever go stale.

```mermaid
sequenceDiagram
    participant Script as Script
    participant Gryphline as as.gryphline.com
    participant SKport as zonai.skport.com

    Script->>Gryphline: POST /user/oauth2/v2/grant<br/>(accountToken)
    Gryphline-->>Script: oauthCode (one-time)

    Script->>SKport: POST /user/auth/generate_cred_by_code<br/>(oauthCode)
    SKport-->>Script: cred (fresh session)

    Script->>SKport: GET /auth/refresh<br/>(cred)
    SKport-->>Script: signToken (signing key)

    Script->>SKport: GET /game/player/binding<br/>(cred + signed request)
    Script->>SKport: POST /game/endfield/attendance<br/>(cred + gameRole + signed request)
    SKport-->>Script: ✅ Check-in result
```

---

## Promo Code Fetcher

The promo code fetcher workflow (`.github/workflows/fetch_codes.yml`) runs every 3 hours without account login. Active sources:

- `prydwen.gg`
- `gamesradar.com`
- `endfield.gg`
- `pcgamesn.com`

When new codes are found, it sends a user ping notification (using `DISCORD_USER_ID`).

```mermaid
sequenceDiagram
    participant Scheduler as GitHub Actions Scheduler
    participant Fetcher as fetch_codes.yml
    participant Sources as Sources (prydwen.gg, gamesradar.com, endfield.gg, pcgamesn.com)
    participant Discord as Discord Webhook

    Scheduler->>Fetcher: Run every 3 hours
    Fetcher->>Sources: Fetch promo codes
    Sources-->>Fetcher: Code list
    Fetcher->>Discord: Send user ping notification (if new codes)
```

---

## Acknowledgements

Thanks to the community for reverse-engineering the SKport API
