# Technologist's lenses

Use alongside the anthropological lens library. For each story, identify the one or two technical
mechanisms that actually drive it. Use only facts from the sources; never invent specifications,
benchmarks or costs, and label vendor claims.

| Lens | Ask | Typical stories |
|---|---|---|
| **Enforcement mechanism** | How is the rule or feature actually implemented: a classifier, a system prompt, fine-tuning, an access control? What does that mechanism get wrong by design? | Usage policies, safety filters, content moderation, "the model won't…" |
| **Error trade-off** | What are the false positives and false negatives, who experiences each, and who chose the threshold? | Refusals, detectors (AI text, fraud, cheating), guardrails |
| **Context and memory** | What does the model actually know at inference time? What must be in the prompt, retrieved, or remembered? | Agents, enterprise deployment, personalization |
| **Inference economics** | What does each request cost in tokens, latency and compute? What does that make cheap or expensive to do? | Agents, pricing changes, open vs closed models, "tokenmaxxing" |
| **Data provenance** | What was the model trained on, what is missing, and who produced it? | Language and cultural gaps, copyright suits, specialised models |
| **Evaluation validity** | What does the benchmark actually measure? Could it be contaminated or gamed? Does it predict real use? | Leaderboards, launches, "beats GPT-X" claims |
| **Capability vs reliability** | Can it do this once in a demo, or reliably at scale and under adversarial use? | Agents, autonomy claims, scientific discoveries |
| **Dual use** | Does the same capability serve opposite purposes (attack and defence, design and breaking)? | Security, biology, persuasion |
| **Defaults and distribution** | Where is the model placed (default settings, bundles, operating systems), and what does that placement decide for users? | Integrations, assistants built into existing products |
| **Open vs closed** | Who can inspect, modify, run or restrict the model? | Open-weight releases, export controls, regulation |
| **Scale and infrastructure** | What physical constraints apply: chips, energy, water, supply chains? | Data centres, chip export rules, hardware prices |

**What's genuinely new?** Always separate the new technical fact from old facts receiving new
attention. ("The weakness always existed; models now find it faster.")

**Where they meet.** The most valuable insight is usually a technical design choice that quietly
encodes a social one: a threshold that decides whose work gets blocked, a context window that turns
tacit knowledge into a running cost, a benchmark that defines competence. Name that seam explicitly.
