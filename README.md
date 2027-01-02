# Which model does it ask for?

Of 32 popular Python packages whose own example asks for a model, 13 ask for one that is gone or stops by 14 January 2027. We tried 170 packages, taken by rule from the 15,000 most downloaded on PyPI. The other 138 gave no request with a model, and the count says nothing about them. We read the providers' pages and called no provider: for 9 of the 13 the page lists the model as shut down, for the other 4 as shutting down on 14 January 2027. Each example was run as published, in a sandbox without a network, and the request it sent was recorded.

**The chart:** [one sheet, PDF](public/which-model-does-it-ask-for.pdf). Reference chart, not peer reviewed. This is version 1.1; [what was corrected](CHANGES.md).

![13 of the 32 packages that sent a model's name ask for one that is gone or about to stop. 170 were tried.](public/social.png)

## The 13 packages

| Package | Version | Model | Asked as | Its day |
|---|---|---|---|---|
| `litellm` | 1.115.1 | `claude-sonnet-4-20250514` | example | gone since 15 Jun 2026 |
| `litellm-core` | 1.115.1 | `claude-sonnet-4-20250514` | example | gone since 15 Jun 2026 |
| `unclecode-litellm` | 1.81.13 | `claude-sonnet-4-20250514` | example | gone since 15 Jun 2026 |
| `fhlmi` | 1.12.1 | `gpt-4` | example | gone since 23 Oct 2026 |
| `langchain-openai` | 1.8.11 | `gpt-3.5-turbo` | default | gone since 23 Oct 2026 |
| `llama-index-llms-openai` | 0.9.1 | `gpt-3.5-turbo` | example, default | gone since 23 Oct 2026 |
| `llmx` | 0.0.21a0 | `gpt-3.5-turbo` | default | gone since 23 Oct 2026 |
| `llmx` | 0.0.21a0 | `gpt-4` | example | gone since 23 Oct 2026 |
| `traceai-litellm` | 0.1.12 | `gpt-3.5-turbo` | example | gone since 23 Oct 2026 |
| `mem0ai` | 2.2.1 | `gpt-5-mini` | example | gone since 11 Dec 2026 |
| `any-llm-sdk` | 1.59.3 | `gpt-4o-mini` | example | stops on 14 Jan 2027 |
| `fhlmi` | 1.12.1 | `gpt-4o-2024-11-20` | default | stops on 14 Jan 2027 |
| `langchain-litellm` | 0.12.0 | `gpt-4o-mini` | example | stops on 14 Jan 2027 |
| `ragas` | 0.4.4 | `gpt-4o` | example | stops on 14 Jan 2027 |
| `traceai-openai` | 0.1.16 | `gpt-4o-mini` | example | stops on 14 Jan 2027 |
| `unclecode-litellm` | 1.81.13 | `gpt-4o` | example | stops on 14 Jan 2027 |

"example": the model stands in the package's own example. "default": it was sent without being named there, as written or after the name was taken out. `langchain-openai` is on the list for its default alone; its example names newer models.

**What to do:** name the model yourself and write its shutdown day beside it. Before you copy a name from an example, look it up on the provider's shutdown list: for 12 of the 13 the old name stands in the package's own example. Try the replacement before the shutdown day; it may refuse settings that the old model took.

## What stands beside the number

- **One prediction failed.** We expected at least one package in four to send a model. 32 of 170 did, 18.8%. The other two held: at least 10% ask for a model that is gone or about to stop (40.6%), and a second run on another day sends the same names for at least 95% of them (32 of 32).
- **Without the packages we had seen:** 19 had already been run while the method was built. Without them it is 10 of 26, 38.5%.
- **32 is close to the 30 that the plan asked for.** `litellm`, `litellm-core` and `unclecode-litellm` are close relatives, and all three are among the 13. Counted as one, it is 11 of 30.
- **138 of the 170 packages gave no request with a model,** and the shares say nothing about them: 51 installed but have no Python example on PyPI, 10 failed to install or were over 5 GB (8 of these have no Python example there either), and the examples of 77 sent none. In 71 of the 77 at least one code block of the README failed with an error, in 6 every block ran. "No request" does not mean that the package is fine.
- **No provider was called.** "No longer answered" is what the providers' pages said on 27 December 2026. We did not see a call fail.
- **The second counting program is not independent everywhere.** `tests/recount2.py` gives the same counts, but four of its rules were changed together with those of the first.
- **Counted apart:** where the SDK is only an optional extra (125 packages), 13 sent a model and 8 of these ask for one that is gone or stops by 14 January 2027.

## Earlier work

That LangChain, LlamaIndex and mem0 fall back to a retired model was already known. [Marco Orta](https://ortamarco.me/en/blog/what-breaks-openai-gpt-4-shutdown-october-23/) (LangChain and LlamaIndex), [Nabil A](https://dev.to/nabil_since_dev/your-code-never-names-a-model-it-still-calls-a-retired-one-1o1h) (LangChain for JavaScript) and [AgentGid](https://agentgid.com/news/analysis/langchain-default-model-retired/) (all three) read it in the source code. Hyungjin Lukas Kim measured how late projects leave retired models ([arXiv:2609.31288](https://arxiv.org/abs/2609.31288); we read the abstract). [An article on Towards AI](https://pub.towardsai.net/langchain-and-llamaindex-still-default-to-gpt-3-5-turbo-openai-turns-it-off-in-16-days-e28456aa7892) did not open for us, so it was not read. New here: a list made by rule, and the request that each package's own example really sends.

## Make the page again

```
./rebuild
```

It unpacks the records of both runs, joins them with the providers' days, works out every number, and writes `public/`, byte for byte as it is here. Needs Linux on x86-64 with `systemd`, Python 3.12 or later and [`uv`](https://docs.astral.sh/uv/); the first time it fetches the pinned tools of `paper-kit/`. On 29 December 2026 we cloned this copy into an empty folder, on the same machine: `./rebuild` gave every file as it is here. Not repeated that way: the runs of the packages themselves, and anything on another machine or another Linux.

## What is not here

- The README texts of the packages and the saved pages of the providers belong to others. `data/pages/2026-12-27/FETCHED.txt` has the address, the time and the SHA-256 of each page; `data/days.tsv` has what was read from them, with the line.
- For that reason `tests/recount2.py`, `tests/recount_page.py` and `tests/agree.py` do not run from this copy alone. `data/recount.tsv` is what `tests/recount_page.py` wrote: 318 values of the page beside a second count from the raw records and the saved pages, all the same. It shares no code with the first.
- For running the packages again, `harness/static/` is missing: LiteLLM's list of models and three tokenizer files of tiktoken, which some packages fetch when they start. The tests of the sandbox's network are missing too, because they name addresses of a private network.
- `PLAN-15000.md` was written, committed and time-stamped with OpenTimestamps before the count. In this copy three places that describe that private network are shortened, so the proof does not fit it and is left out.

## Where things are

| | |
|---|---|
| `PLAN-15000.md` | the plan, its predictions and its bars against publishing |
| `RESULT.md` | the result as it was noted on the day of the second run |
| `data/start-list.tsv` | the packages, their versions and their groups |
| `data/recorded.tar.xz` | the record of each package in both runs, with every request, and the versions of all that was installed with it |
| `data/result-pass1.tsv`, `data/result-pass2.tsv` | one line for each package and model |
| `data/chart.json` | everything that the page says in numbers |
| `harness/` | the sandbox, the server that records, the programs that install, run and count |
| `tests/` | planted cases with known answers, and the second counts |
| `page/`, `paper-kit/` | the page, and the kit it is drawn with |
| `CHANGES.md` | what was corrected after version 1.0 |
| `SHA256SUMS` | the hash of every file: `sha256sum -c SHA256SUMS` |

By Ali Husain, [gallowforge.dev](https://gallowforge.dev/). Code: MIT (`LICENSE-CODE.txt`). Text, data and figures: CC BY 4.0 (`LICENSE-TEXT.txt`). To cite: `CITATION.cff`.
