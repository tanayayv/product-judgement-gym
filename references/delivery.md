# Delivery and recurring briefings

A recurring briefing has three parts: **something that wakes an agent on a schedule**, **the agent
running this skill** (the analysis needs a model, not just the script), and **a delivery channel**.

**Defaults:** every day at **8:00 a.m. Pacific Time** (`America/Los_Angeles`, so it follows daylight
saving time). **The user always chooses the delivery channel**: present the options below (and
WhatsApp via an agent that lives there, if theirs does) and never pick one for them.

Agents: before creating any schedule, confirm the channel and recipient, and offer the default time
(the user may change cadence, time or timezone). Then send **one test briefing** with their approval. Never store secrets in the skill
folder, the schedule prompt or the chat; they belong in environment variables or the host's secret
store.

## Unattended runs: rules

- Run `fetch --since-last --save-state` so each briefing covers exactly the period since the last one.
- If fetching fails or nothing clears the bar, deliver a short honest note ("No material new signal",
  or "Briefing failed: <reason>"), never a padded or invented briefing.
- Keep the coverage line (window, sources, X status) at the top of every delivered briefing.
- Write the briefing to a file, then deliver it:

```
python scripts/gym.py deliver --via email --file briefing.md
python scripts/gym.py deliver --via telegram --file briefing.md --dry-run   # check config only
```

## Channels

Set the variables in the environment of whatever runs the schedule. `doctor` shows which channels are configured.

| Channel | Variables | Notes |
|---|---|---|
| **email** | `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_TO`; optional `SMTP_PORT` (587, or 465 for SSL), `EMAIL_FROM` | Sends plain text and formatted HTML. Gmail: `smtp.gmail.com`, port 587, an [app password](https://support.google.com/accounts/answer/185833) (needs 2-Step Verification). iCloud: `smtp.mail.me.com`, port 587, an app-specific password. Use a personal account, not a work mailbox. |
| **telegram** | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Create a bot with @BotFather, send it any message, then open `https://api.telegram.org/bot<token>/getUpdates` to find your chat id. Closest to WhatsApp, free, no approval process. |
| **slack** | `SLACK_WEBHOOK_URL` | Slack app with Incoming Webhooks enabled, pointed at a channel or DM. |
| **discord** | `DISCORD_WEBHOOK_URL` | Channel settings → Integrations → Webhooks. |
| **teams** | `TEAMS_WEBHOOK_URL` | Teams Workflows: "Post to a channel when a webhook request is received". Sent as an Adaptive Card. |
| **webhook** | `WEBHOOK_URL` | Generic JSON POST (`subject`, `markdown`, `html`) for Zapier, Make, n8n, Power Automate and similar, which can forward anywhere. |

### WhatsApp

WhatsApp's business API only allows a business to start a conversation with a pre-approved
template; free-form messages are allowed only within 24 hours of the user messaging first. A daily
free-form briefing therefore does not fit the API. Practical options:

1. **An agent that already lives in WhatsApp**, such as Meta's Muse, which can message you there
   directly. Schedule the briefing in that agent (recipe below).
2. **Telegram** as the closest equivalent with no approval process.
3. Advanced: a WhatsApp Business account with an approved utility template such as
   "Your briefing is ready: {{1}}" linking to the briefing hosted elsewhere, sent via the `webhook`
   channel through an automation service. This requires a Meta business setup and per-message fees.

## Scheduling recipes

Pick the one that matches where the user's agent runs. Keep the schedule prompt short and point it
at this skill rather than copying the instructions.

**Agents with built-in scheduled tasks** (Muse, ChatGPT tasks, Copilot app automations, and others):
create a recurring task with a prompt like:

> Every day at 8:00 a.m. Pacific Time: use Product Judgement Gym skill to write today's briefing
> (since the last briefing; public X posts only unless X API access is configured). Deliver it to
> me via <channel>. If the briefing fails or there is no material new signal, send a one-line note
> saying so instead.

If the agent can't install skills, give it the contents of `SKILL.md` and the reference files, or
host the skill folder somewhere it can read (a public repository or link).

**Headless agent CLI + system scheduler** (Claude Code, Codex, Copilot CLI and others with a
non-interactive mode): schedule a script that runs the agent non-interactively with the prompt above
(asking it to write the briefing to a file), then calls `deliver`. Examples of the scheduler side:

```
# macOS / Linux: crontab -e (daily 08:00; cron uses the machine's local time,
# so set CRON_TZ=America/Los_Angeles where supported, or convert the hour)
CRON_TZ=America/Los_Angeles
0 8 * * *  cd /path/to/product-judgement-gym && ./run-briefing.sh >> ~/.product-judgement-gym/cron.log 2>&1

# Windows: Task Scheduler (uses the machine's local time; adjust 08:00 if it is not on Pacific time)
schtasks /Create /SC DAILY /ST 08:00 /TN "Product Judgement Gym" /TR "powershell -File C:\path\run-briefing.ps1"
```

`run-briefing` is the user's own small script: invoke their agent's headless command with the
prompt, then `python scripts/gym.py deliver --via <channel> --file <briefing>`. Check the
agent's documentation for its exact non-interactive flag and permission settings; grant only what
the briefing needs (network, reading this folder, writing the briefing file).

**Machines that sleep:** local schedules run only while the computer is on. For guaranteed delivery,
use a cloud agent's scheduler or an always-on machine.

## Stop or change

Pause or delete the schedule where it was created (the agent's task list, crontab, or Task
Scheduler). Remove channel credentials from the environment to disable delivery entirely.
