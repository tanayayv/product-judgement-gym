# Product Judgement Gym

*Daily reps for product judgement in the age of AI.*

An Agent Skill that reads the latest AI news and conversations twice: as a technologist (how it
actually works) and as an anthropologist (what it changes for people), then finds where they meet. It finds what people are actually debating across news, lab announcements, analysis,
research, Hacker News and X, then asks: *whose practice changes, who gains or absorbs power, what
the reactions reveal, and what a product builder should test next.*

It follows the open [Agent Skills](https://agentskills.io) format, so it works in any agent that
supports skills, and its instructions can be read by any agent that can open files.

An example daily read is in [examples/daily-read-2026-12-08.md](examples/daily-read-2026-12-08.md).

## What you can ask

- "Brief me on AI today." → the big picture, then up to three stories, each with the technologist's view, the anthropologist's view, how to think about it, what it means for builders and the questions to sit with
- "Give me the Product Judgement Gym read on <link>." → a Lens card for one story
- "Spar with me." → share your take and it critiques it like a mentor
- "Turn that into a take I can post." → a short, sourced, shareable take
- "Send me this every morning." → a recurring briefing, by default daily at 8:00 a.m. Pacific, on the channel you choose (email, Telegram, Slack, Discord, Teams or webhook; WhatsApp via an agent that lives there, such as Muse)
- "Connect X." → optional paid X search; public X posts work without login

## How to use it

**Give it to any AI assistant and ask for a recurring briefing.** It works with ChatGPT, Claude,
Gemini, Copilot, Muse and other assistants that can browse the web. Paste this:

> Read the Product Judgement Gym skill at https://github.com/tanayayv/product-judgement-gym
> (start with SKILL.md, then the files it references). Every day at 8:00 a.m. Pacific, use it to
> write my daily read on the latest AI news and send it to me here. If nothing is worth my attention
> that day, just say so.

Change the time, or ask for delivery by email, Telegram or WhatsApp if your assistant supports it.

- **If your assistant can't open links:** download this repo (Code → Download ZIP) and upload
  `SKILL.md` and the `references` folder, then send the same prompt.
- **If your assistant can't schedule tasks:** just ask "Give me today's Product Judgement Gym" each
  morning, or set it up in an assistant that can (see `references/delivery.md`).
- **One-off reads:** paste any AI news link and ask "Give me the Product Judgement Gym read on this."

## Install

Copy the `product-judgement-gym` folder into your agent's skills directory:

| Agent | Personal | Per project |
|---|---|---|
| GitHub Copilot | `~/.copilot/skills/` | `.github/skills/` |
| Claude | `~/.claude/skills/` | `.claude/skills/` |
| OpenAI Codex | `~/.agents/skills/` | `.agents/skills/` |

Other agents: check where they load skills from, or point the agent at `SKILL.md`.

## Requirements

- **Optional fetcher:** Python 3.9+ with internet access; standard library only, nothing to install.
  Without it, the agent uses its own web tools and the source list in `references/sources.md`.
- **X:** public posts linked from the day's coverage are read with no login. Full X search is an
  optional paid upgrade with your own developer app (`references/x-setup.md`); authorization happens
  in your browser and secrets stay in your environment, never in the chat.
- **Recurring delivery:** a scheduler (your agent's scheduled tasks, cron or Task Scheduler) and a
  channel configured through environment variables. See `references/delivery.md`.

Check your setup: `python scripts/gym.py doctor`

## What's inside

```
SKILL.md                     the method: gather → select → verify → anthropological reading → product move
references/lens-library.md   23 attributed anthropological concepts, each with a product question
references/tech-lenses.md    11 technologist's lenses (mechanism, error trade-offs, context, cost, data, evals...)
references/output-formats.md Lens card, briefing, weekly synthesis, shareable take
references/sources.md        curated sources and fallbacks
references/x-setup.md        X: public posts (default) and the optional paid API
references/delivery.md       email/chat delivery and recurring schedules
scripts/gym.py      dependency-free fetcher (feeds, Hacker News, arXiv, X) and delivery
assets/sources.json          editable source configuration
```

## Principles

Evidence before interpretation. Primary sources over headlines. Engagement is not consensus.
Every claim labelled as vendor claim, measurement, firsthand account, commentary or inference.
No invented quotes, numbers or citations. Coverage gaps, especially X, are always disclosed.
