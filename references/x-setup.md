# Connecting X

**No setup needed for public posts.** By default the fetcher reads X posts that the day's coverage
links to or embeds, through X's official public embed endpoint, and `x-read <url>` verifies any
specific post. That is partial coverage: no search, trends, replies or unlinked posts.

The rest of this page is the **optional paid upgrade** for full search. The X API requires
authorization and is billed per post read (pay-per-use credits; about $0.005 per post as of late
2026, so check current pricing in the X Developer Console). The fetcher caps posts per run
(`x.max_posts`, default 60) and prints an estimate.

Agents: explain these options, let the user choose, and let **them** complete authorization. Never ask
for passwords, tokens or secrets in the chat, and never type credentials on their behalf.

## Option A: Sign in with X (recommended)

Read-only user authorization (OAuth 2.0 with PKCE). Unlocks search, the user's private lists and,
optionally, their home timeline. Scopes requested: `tweet.read users.read list.read offline.access`.

One-time app setup (the user does this; screen labels may differ slightly):
1. Go to <https://console.x.com>, sign in, and add credits to the account.
2. Create an app. Under **User authentication settings**, enable **OAuth 2.0**.
3. Type of app: **Native App** (a public client, so no secret is needed). Permissions: **Read**.
4. Callback URI: `http://127.0.0.1:8765/callback` (exactly). Website URL: any page you own.
5. Copy the **OAuth 2.0 Client ID** (an identifier, not a secret).

Then, in the user's own terminal:

```
# macOS / Linux
export X_CLIENT_ID="<client id>"
python scripts/gym.py x-login

# Windows PowerShell
$env:X_CLIENT_ID = "<client id>"
python scripts/gym.py x-login
```

A browser window opens on x.com; the user approves; the script stores the token at
`~/.product-judgement-gym/x_token.json` (readable only by the user) and refreshes it automatically when
`X_CLIENT_ID` is set. Use `--no-browser` to print the URL instead. To make `X_CLIENT_ID` permanent,
add it to the shell profile (or `setx X_CLIENT_ID "<client id>"` on Windows).

If the app was created as a confidential client (Web App), also set `X_CLIENT_SECRET` in the
environment. If port 8765 is taken, set `X_REDIRECT_URI` to another loopback URL and register it
as the callback.

## Option B: App bearer token

Simpler, but no access to the user's timeline or private lists. In the Developer Console, copy the
app's **Bearer Token** and set it in the environment (never in a file inside this skill):

```
export X_BEARER_TOKEN="<token>"          # macOS / Linux
$env:X_BEARER_TOKEN = "<token>"          # Windows PowerShell
```

## Option C: Public posts only (default)

Run with `--no-x-api` (or simply do not authorize). The briefing reports "X: partial (public
posts)". Use `--no-x` to skip X entirely. Do not substitute bulk browser scraping or unofficial
endpoints for the API.

## Make X coverage good

Edit `x` in the config (copy `assets/sources.json` to `~/.product-judgement-gym/sources.json` first so
updates to the skill do not overwrite it):

- `accounts`: handles the user trusts (researchers, builders, critics, practitioners). Choose a mix
  that includes people outside large labs and outside the US. The fetcher batches them into searches.
- `list_ids`: the strongest option. Build an X List of AI voices and paste its numeric ID (from the
  list URL). Requires Option A for private lists.
- `queries`: X search syntax, up to 512 characters each.
- `include_home_timeline`: `true` to include the user's reverse-chronological timeline (Option A only).
- `max_posts`: the per-run spending cap.

## Revoke

`python scripts/gym.py x-logout` deletes the local token. To revoke fully, remove the app in
X under **Settings → Security and account access → Apps and sessions → Connected apps**.
