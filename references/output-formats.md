# Output formats

Keep facts, interpretation and speculation visibly separate. Link every factual claim to a source.

## Daily read

The default. About 1,500-1,900 words, but skimmable: bold labels, short bullets, no section longer
than ~80 words. Up to 3 stories (fewer if fewer qualify).

```
# Product Judgement Gym — <date>

## The big picture
The one pattern connecting today's stories, as a claim (3-4 sentences), ending with what it means
for people who build AI products.

---

## 1. <Headline insight: a transferable principle, not the news>

### What happened
2-4 sentences, dated links, status tags (vendor claim / measured / reported, not verified).

### Why now
The context that makes this matter this week (2-3 sentences).

### The technologist sees
- **The mechanism:** how it actually works.
- **What's genuinely new:** vs old facts getting new attention.
- **The constraint / cost / trade-off:** what limits it, with sourced numbers where available.

### The anthropologist sees
- **The shift in practice:** who now does what differently.
- **The lens:** *<concept>* (<author, year>), explained in one plain sentence and applied.
- **Power:** who gains, who absorbs work or risk, whose voice is missing.

### How to think about it
The reusable mental model (2-3 sentences), ending with **the better question to ask**.

### What it means for builders
2-3 bullets: concrete product decisions or practices.

### What to watch
Observable developments that would confirm or overturn this reading.

### Questions to sit with
2-3 questions the reader should ask about their own product or team.

---
(repeat for stories 2-3)

*Sources: n of N reached · X tier · window*
```

Writing rules: plain language; one idea per bullet; numbers only from sources; the technologist and
anthropologist sections must each say something the other doesn't; "How to think about it" must be
a principle the reader can reuse on a different story.

## Spar

When the user shares their own take or asks to spar on a story. Under 250 words, then the full read.

```
**What you saw:** the specific insight in their answer (skip if none).
**What you missed:** the strongest missing angle (mechanism, power shift, second-order effect).
**Pushback:** one question or counter-example aimed at their key assumption.
**Score:** specificity _/5 · mechanism _/5 · power _/5 · decision _/5 (one line each).
```

## Story order (every story, every format)

Lead with meaning, not a news summary. Facts come first but briefly; interpretation is the point.

1. **What happened**: 2-3 sentences with dated links and inline status tags (vendor / measured /
   firsthand / reported, not verified). No more detail than the reader needs to follow the analysis.
2. **Why it matters**: the interpretive claim, in plain words. What this changes, for whom, and why
   a smart reader would otherwise miss it. Never a restatement of the facts.
3. **The technologist's read**: the mechanism (how it actually works), what is genuinely new, and
   what constrains it (see tech-lenses.md). Plain words; no invented specifications.
4. **The anthropologist's read**: the shift in practice (who now does what differently), one lens
   (author, year) explained in a plain sentence and applied, and power and labour (who gains
   authority, who absorbs work or risk, who can appeal, whose voice is missing).
5. **Where they meet**: the technical design choice that quietly encodes a social one. One or two
   sentences; usually the sharpest insight in the story.
6. **Counter-reading**: the strongest alternative interpretation, and how to tell the two apart.
7. **Product move**: the decision or assumption to revisit, and one cheap test.

## Lens card

Use for a single story, link, post, paper or launch. Under 450 words. All seven parts, plus:

```
## <Headline that states the human shift, not the product>

**What happened.** …
**Why it matters.** …
**The technologist's read.** …
**The anthropologist's read.** Shift in practice · *Lens: <concept>* (<author, year>) · power and labour.
**Where they meet.** …
**What the reactions reveal.** What the debate shows people value or fear, with linked examples.
**Counter-reading.** … *How to tell:* …
**The chain.** technical change → practice → organisational/social consequence → product implication
(label each link DOCUMENTED / INFERRED / SPECULATIVE). Wrong if: <condition>.
**Product move.** Decision to revisit … Cheap test: …
```

## Briefing

A shorter version, when the user asks for a quick read.

Under 1,000 words (1,200 on the day a weekly synthesis is included).

```
# Product Judgement Gym — <date>
Window: <start → end> · Sources reached: <n>/<total> · X: <API | partial (public posts) | not covered>

**Today in one line:** the thread connecting today's stories, as an interpretive claim.

## 1. <headline>  [NEW | EVOLVING | RESURFACING]
All seven parts of the story order (~420 words).

## 2. <headline>  [...]
What happened · Why it matters · Technologist's read · Anthropologist's read · Where they meet ·
Product move (~230 words). Add a counter-reading if the story is contested.

## 3. <headline>  [...]
Same as story 2 (~230 words).

**Question worth taking into a product discussion:** …
**Watch next:** one observable development that would confirm or challenge today's reading.
```

Labels:
- **NEW**: first meaningful coverage falls inside the window.
- **EVOLVING**: an ongoing story with a new development inside the window; say what changed.
- **RESURFACING**: an older topic back in discussion without a new underlying event (for example, a viral re-share of an old study); say why it resurfaced.

When unsure between EVOLVING and RESURFACING, ask: is there a new fact, or only new attention?

## Weekly synthesis

```
# Product Judgement Gym — week of <date>
Coverage note.

**Insights revisited:** which headline insights held up and which watch items happened.
**Patterns** (up to 3): each with evidence from at least two separate stories this week.
**Contradictions and missing evidence:** what does not fit; whose voices were absent.
**Hypothesis log:** retain / revise / retire one earlier hypothesis, with the reason.
  (First week: state an initial hypothesis instead of inventing history.)
**Next week's investigation:** one concrete thing to observe, read or ask.
```

## Shareable take

Only after a completed Lens card; never invent facts to make a take punchier.

```
Hook (one line, a claim, not a question): …
The human shift (2-3 sentences, one named concept in plain words): …
Why it matters if you build products (1-2 sentences): …
Source: <link>
Question for the audience: …
```

Keep it under 120 words. Present uncertainty honestly ("early signs suggest", "one study found").
