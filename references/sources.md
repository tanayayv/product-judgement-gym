# Sources

The fetcher reads `assets/sources.json` (or `~/.product-judgement-gym/sources.json` if present). These are
also the sources to check by hand when the agent has no shell. Prefer original sources over coverage.

## What each kind contributes

| Kind | Why it is in the mix | Default sources |
|---|---|---|
| news | What happened, with reporting | Techmeme, MIT Technology Review, The Verge, Ars Technica, TechCrunch, WIRED, 404 Media |
| lab | Primary announcements (vendor claims: verify) | OpenAI, Google DeepMind, Google AI, Microsoft Source, Hugging Face |
| analysis | Informed interpretation and disagreement | Import AI, Simon Willison, One Useful Thing, AI Snake Oil, Interconnects, Understanding AI, Exponential View, Latent Space, Benedict Evans, Stratechery (free), SemiAnalysis, The Gradient, Platformer, Last Week in AI |
| society | People, labor, culture, global perspectives | Rest of World, Platypus (CASTAC, anthropology of computing), Anthropology News, AI Now Institute, AlgorithmWatch, Oxford Internet Institute, Pew Research |
| policy | Standards and government | NIST |
| research | Social and human-computer research | arXiv cs.CY (Computers and Society) and cs.HC (Human-Computer Interaction), AI-filtered |
| community | Practitioner reactions | Hacker News (points threshold), Lobsters |
| conversation | Live debate | X public posts linked or embedded in the day's coverage (no login); full X search with the optional API (see x-setup.md) |

## Not in the fetcher (check with web tools when relevant)

- **Anthropic** (<https://www.anthropic.com/news>) and **Meta AI** (<https://ai.meta.com/blog/>) publish no working RSS feed.
- **Reddit** blocks unauthenticated API access. Use web search such as `site:reddit.com/r/MachineLearning <topic>`, or links the user provides.
- **Paywalled outlets** (The Information, Bloomberg, FT): headlines often appear via Techmeme; do not claim the content of articles you cannot read.
- **Primary documents**: papers, model and system cards, court filings, government notices, company earnings calls.

## Search patterns for agents without the fetcher

Run several, restricted to the reporting window where the tool allows:
- `AI news <date>` and `site:techmeme.com AI`
- `<company or model> launch criticism` and `<story> independent evaluation`
- `AI workers OR teachers OR nurses OR students <topic> <month year>` for affected voices
- `AI <topic> Global South OR India OR Africa OR Latin America` to break US-centric coverage
- `site:x.com <topic>` finds indexed posts; then confirm each with `python scripts/gym.py x-read <url>` (or open it) before quoting. Report this as partial X coverage.

## Customizing

Copy `assets/sources.json` to `~/.product-judgement-gym/sources.json` and edit it there. Each feed needs
`id`, `name`, `kind` and `url`; add `"filter_ai": true` for general-interest feeds so only AI-related
items are kept. Run `python scripts/gym.py fetch --only <id>` to test one feed.
