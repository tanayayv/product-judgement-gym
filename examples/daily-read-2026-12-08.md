# Product Judgement Gym — 8 December 2026

## The big picture

Today's three stories share one pattern: **technical defaults are quietly making social decisions.** A safety filter decides which research is allowed. An agent's prompt decides what a job is. A benchmark decides what "good manners" means. None of these choices were framed as social decisions, yet each one moves power to whoever sets the default. If you build AI products, your defaults are doing this too.

---

## 1. Refusal rates are policy

### What happened
Anthropic [now blocks Claude](https://claude.com/changelog/cyber-safeguards-cryptanalysis) from developing new ways to break widely used encryption, including for its vetted security customers. It expects the filter to affect under 0.006% of Opus sessions (*vendor claim*), and admits it may block legitimate number theory and the design of new encryption. The only appeal route it names is a feedback command.

### Why now
A week earlier, an Anthropic researcher's cryptic X post set off rumors that AI had "broken" encryption. Anthropic's paper turned out to describe an attack needing a quantum computer nobody can build. OpenAI and Anthropic then reported real but non-urgent weaknesses, and the NSA urged an immediate move to stronger encryption. [MIT Technology Review](https://www.technologyreview.com/2026/12/07/1151431/ais-cryptography-scare-exposed-a-communication-problem-that-isnt-going-away/) called it a communication "disaster". Reuters reports that the NSA is weighing its own limits (*not verified: paywalled*).

### The technologist sees
- **The mechanism:** a usage policy is enforced by a classifier that guesses intent from the text of a request.
- **What's genuinely new:** the labs say the weaknesses "have always existed" in the maths. What's new is that models find them faster than people do.
- **The constraint:** attacking encryption and designing it use the same mathematics. No classifier can cleanly separate them, so mistaken blocks are built into the design, not a bug to fix later.

### The anthropologist sees
- **The shift in practice:** mathematicians and cryptographers used to set their own boundaries through peer norms and responsible disclosure. Now a vendor's filter sets them.
- **The lens:** *sociology of expectations* (Borup et al., 2006). Warnings shape decisions before evidence does. A week of panic led companies to bring their encryption upgrades forward to early 2027, and now justifies restricting research.
- **Power:** the lab gains authority over what counts as dangerous knowledge. Academic mathematicians absorb the mistaken blocks. Independent cryptographers [are pushing back](https://x.com/kaepora/status/2129705090709967029). Researchers outside the US and volunteers who maintain open-source encryption libraries are barely heard.

### How to think about it
Every AI refusal is a governance decision dressed as a safety feature. A 0.006% error rate sounds negligible until you notice it lands on one profession. The useful question isn't "how accurate is the filter?" It's **"who absorbs its mistakes, and can they push back?"**

### What it means for builders
- Treat your refusal threshold as a policy with a constituency, not a model setting.
- Measure false positives *by user group*, not just overall. Small averages hide concentrated harm.
- An appeal path you can't measure isn't an appeal path.

### What to watch
Whether OpenAI or Google adopt comparable restrictions, whether the NSA formalises limits, and whether Anthropic publishes data on mistaken blocks.

### Questions to sit with
- Who is in your product's false-positive population?
- Would they even know they'd been refused unfairly?
- Who outside your team should help set that threshold?

---

## 2. Context is the new org chart

### What happened
[Concept](https://techcrunch.com/2026/12/08/concept-raises-18m-to-teach-ai-agents-how-to-be-good-coworkers/) raised $18M for Operator, an agent you onboard "just like a new hire": a mission, a job description, tools and first-week goals. It is trained for communication and remembering small details, which the company sees as the missing link in today's agents.

### Why now
Agents have become the main way AI gets used. On [OpenRouter](https://openrouter.ai/state-of-ai/2026), agents sent 79% of all traffic by November, up from 19% a year earlier (*one platform's data*). As agents move into real jobs, their failures look less like lack of intelligence and more like not knowing how *this* workplace runs.

### The technologist sees
- **The mechanism:** an agent only knows what's in its context window: instructions, retrieved documents and memory.
- **The cost:** on OpenRouter, an average agent request carries about 86,000 tokens, roughly 24 times a person's, because agents re-read their instructions and their own work. Caching helps, but uncached input still costs about 8 times as much as cached.
- **The implication:** every unwritten rule you write down for an agent becomes a running cost, paid on each request.

### The anthropologist sees
- **The shift in practice:** managers must now write down what organisations never had to, the unwritten rules that make a team work.
- **The lens:** *legitimate peripheral participation* (Lave & Wenger, 1991). People learn a workplace's unwritten rules by doing small, real tasks alongside colleagues. Agents can't learn that way.
- **Power:** whoever writes the agent's job description defines what the job is. Managers take on unrecognised documentation work. Juniors may lose the starter tasks they learned on.

### How to think about it
The scarce input for agents isn't intelligence; it's an organisation's **unwritten knowledge**. Products that capture it well will win, and the people who hold it will gain or lose leverage depending on who captures it.

### What it means for builders
- Onboarding, not model quality, may be your agent's biggest point of failure.
- Track an agent's first mistakes to the unwritten rules that caused them, and build onboarding around those gaps.
- Design for the humans who teach the agent, not just the ones who use it.

### What to watch
Whether major enterprise platforms ship job-description-style agent setup, and whether early customers report faster ramp-up or just more documentation work.

### Questions to sit with
- What does your team know that has never been written down?
- Who would write your agent's job description, and what would they leave out?
- Where does the junior who used to learn by doing that task learn now?

---

## 3. Whoever writes the test defines "good"

### What happened
Labs in the UAE and Qatar now [test chatbots](https://restofworld.org/2026/gulf-labs-arabic-ai-chatbots/) on local dialects and etiquette, such as where a guest sits in a *majlis* and how to signal you've had enough coffee. On the Emirati test, small local models scored 82% and 77%, ahead of Alibaba's and Meta's models about 10 times their size, at 75% and 70% (*institute-reported*).

### Why now
Gulf states have built Arabic chatbots since 2023, but early tests were mostly in formal Arabic, the language of newspapers. Over the past year, research institutes started writing tests on dialect and everyday behaviour, and are using the results to decide what to build next.

### The technologist sees
- **What won:** having the right training data beat being bigger.
- **What the scores hide:** strong performance in formal Arabic doesn't predict performance in dialect.
- **Test design:** one test hides and rotates its questions every three months so models can't memorise the answers. Qatar's safety filter scores each answer twice, once for harm and once for cultural fit.

### The anthropologist sees
- **The shift in practice:** culture is being turned into exam questions, written by local speakers and state-backed institutes.
- **The lens:** *thick description* (Geertz, 1973). Knowing what something is differs from knowing what it means in a situation. A model can define a *majlis* and still embarrass you in one.
- **Power:** governments that write the tests now shape what gets built. Communities without a test risk being left out, because there's little data on "how ordinary people… actually speak."

### How to think about it
Benchmarks aren't neutral measurement; they're **someone's definition of competence**. When you choose an eval set, you're choosing whose norms your product follows.

### What it means for builders
- Test behaviour in real situations, not just knowledge of facts.
- For a new market, local data written by local users may matter more than a bigger model.
- Ask who wrote your evals, and who they leave out.

### What to watch
Whether governments outside the Gulf publish their own cultural benchmarks, and whether global labs start reporting dialect and behaviour scores alongside headline results.

### Questions to sit with
- Whose norms does your eval set encode?
- What everyday situation would embarrass your product in a new market, and which test would catch it?

---
*Sources: 36 of 37 reached (AlgorithmWatch was down) · X: partial (public posts) · Window: Dec 7–8, 2026*
