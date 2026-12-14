# The sparkjoy launch thread on X

Posted from @max_sixty at 12:04 PT on 14 Dec 2026; [tweet 1](https://x.com/max_sixty/status/2132567279791644676) opens the thread.
Tweets 17 and 18 went out as replies a few minutes later.

`posted/` holds each image as it went out, 6:7. `images/` holds the same charts redrawn at
4:3, with the work chart square, for later posts. `draw/phone.py` draws `images/`.

## 1

> Announcing sparkjoy! A Claude Code plugin that lets the model decide when to compact, making it ~15% more efficient.
>
> Of all my open-source projects, it's both the simplest and the most useful. A few points on compaction economics and how sparkjoy works 🧵

![Context in one session over about 1,150 requests: sparkjoy (pink) lets context grow to about 700k while the work needs it and compacts as low as 206k once tasks finish; Claude Code's 400k default (blue) compacts at about 367k every time.](posted/session.png)

Quoting [@lydiahallie's post](https://x.com/lydiahallie/status/2127937350835806672).

## 2

> They told us not to waste time on compaction strategies…
>
> ...but what if the bitter-lesson-pilled answer is to have no strategy at all?

Quoting [@theo's post](https://x.com/theo/status/2131135651471057027).

## 3

> Compaction is cheap, about $1 at any context size, as long as the prompt cache is warm.
>
> Most of that $1 is the cache write of the new, shorter context.

![Cost of one compaction against context size with the cache warm, about $1 at any size: generating the summary is a thin band at the bottom, the cache write of the new context most of the rest, and reading the old context, the only part that grows, a wedge on top.](posted/compaction-cost-warm.png)

## 4

> Compacting too often means you keep paying that $1, and waiting too long makes every request re-read a huge context.
>
> If we only care about per-request cost, ~260k is cheapest.

![Cost per request against the compaction threshold: steeply higher at low thresholds, cheapest at 260k, then rising steadily to the full window.](posted/cost-per-request.png)

## 5

> But requests with more context are also more effective! Once compaction drops useful history, later requests re-read files or repeat dead ends.
>
> Adding that to the model: if 4× the context gets 2× as much done, cost / work is lowest at ~380k, close to Claude Code's 400k default.

![Cost / work against the compaction threshold, if 4× the context gets 2× as much done, relative to compacting at the full 1M window: steeply higher at low thresholds, lowest at 380k, then rising slowly to 100% at the 1M window.](posted/cost-per-effectiveness.png)

## 6

> But how much context helps depends a lot on what you're doing. Halfway through debugging, the model still needs its earlier attempts, so the most efficient threshold can reach the full 1M window. Once a PR merges and a new task starts, that threshold drops back to the ~260k.

## 7

> So at the end of each turn, sparkjoy sends the model a request, and the model decides whether to compact.
>
> To anchor the decision, it estimates the value of its context for the work it can foresee and weighs it against a threshold from a cost model (links below).

![Excerpts of sparkjoy's check at a turn end with 500k tokens of context, as terminal text: "Your turn just ended with 500k tokens of context. Decide whether to compact the session now. […] Estimate β for the work you can reasonably foresee from here […] At 500k, for a session that is average in everything except β, the cost model says to compact when β < 0.64 and keep otherwise."](posted/prompt.png)

## 8

> Again, the prompt cache makes this cheap. The check forks the conversation, which keeps the context exactly as it is in the cache, so the model reads it at 5% of the usual price.
>
> A check costs ~$0.07 on Opus 5.5. In all, checks added ~1% to my sessions' cost.

## 9

> Each verdict prints in the transcript with the model's reason, comparing the value of context with the threshold:

![Two sparkjoy verdicts from one session, as terminal text, each with its reason and value of context indented under it: kept at 276k tokens, mid-task with five agents still running and the briefs, constraints and coordination details living in context, value of context 1.20 > 0.11 threshold; then a dim rule reading "2 hours later"; then compacting at 683k tokens, since state lives on the page, the PR and the notes files and most context is old agent reports and tool output, value of context 0.50 < 0.73 threshold.](posted/verdicts.png)

## 10

> Once the cache expires, compacting costs a lot more because the whole conversation gets rewritten to the cache. It's $4.69 at 500k instead of ~$1, and over $8 at the full window.
>
> sparkjoy also checks idle sessions just before the cache expires.

![Cost of one compaction against context size: with the cache warm it stays about $1; once the cache has expired it grows with the context, to $4.69 at 500k and over $8 at the full window.](posted/compaction-cost-cold.png)

## 11

> In a replay of 210 of my sessions over two weeks, sparkjoy cost 4% more than the 400k default and got 14% more work done per dollar, checks included.
>
> Methodology at https://github.com/max-sixty/sparkjoy/blob/main/docs/when-to-compact.md#two-weeks-of-real-sessions

![Work done against cost, each as a share of the full 1M window's, on a 50% to 100% grid with a diagonal of the same work per dollar as the 1M window: sparkjoy sits well above it, with 79% of the work for 67% of the cost; the 400k default sits just above it, with 67% for 64%. A green MORE EFFICIENT badge in the top left points up and left, away from the diagonal.](posted/work.png)

## 12

> Is the model's judgment any good? I built 38 test cases from real sessions, labeled from what came next, and its verdict matched the label in 84% of runs.
>
> The cases, their scrubbed transcripts and every run's results are public: https://github.com/max-sixty/sparkjoy/tree/main/evals

## 13

> Try sparkjoy out now in Claude Code:
>
> /plugin install sparkjoy --marketplace max-sixty/sparkjoy
>
> After a few days, /sparkjoy report shows your own numbers.
>
> Let me know how it goes, or have your agent post feedback on the repo.
>
> Full post: https://github.com/max-sixty/sparkjoy/blob/main/docs/when-to-compact.md

## 14

> sparkjoy also runs in Pi and Pi Durable. The README has the setup for each: https://github.com/max-sixty/sparkjoy
>
> And the cost model, with its derivations: https://github.com/max-sixty/sparkjoy/blob/main/docs/cost-model.md

## 15

> …and if you'd rather compact by hand, here are some rules of thumb:
>
> - While you're working, avoid /compact below ~150–260k
> - Compact between tasks, not mid-task
> - Compact before a break that will outlast the cache

## 16

> “To truly cherish the things that are important to you, you must first discard those that have outlived their purpose.”
>
> — Marie Kondo

## 17

> Thanks to @bcherny @lydiahallie @ClaudeDevs and the @claudeai team for Claude Code's mod system, which lets the community build things like sparkjoy 🙏
>
> If this was useful, starring the repo or liking and reposting the first tweet helps spread the word.
>
> https://x.com/max_sixty/status/2132567279791644676

## 18

> P.S. I did the meme

Quoting [@tejasybhakta's post](https://x.com/tejasybhakta/status/2131469468262162736).
