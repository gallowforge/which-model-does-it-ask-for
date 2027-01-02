"""The words of the page. Numbers come in through the braces, from data/chart.json; page/build.py fills them and counts the words.
{{key|text}} is a link of LINKS."""
TITLE = "Which model does it ask for?"
SLUG = "which-model-does-it-ask-for"
VERSION = "Version 1.1, corrected: see CHANGES.md in the repository"
STATE = "Reference chart, not peer reviewed"
DATE, DATE_LONG = "2026-12-29", "29 December 2026"
SUB = "Of {all[n]} popular Python packages whose own example asks for a model, {all[k]} ask for one that is gone or stops by {stop}."
ABOUT = SUB + " The other {silent} of the {a} packages that were tried sent no request with a model. Each example was run as published, and the request it sent was recorded."
GROUPS = {"gone": "ask for a model that its provider no longer answers", "stops": "ask for a model that stops on {stop}", "other": "ask only for models without such a day"}
SILENT = "gave no request with a model"
LINKS = {
    "here": "https://github.com/gallowforge/which-model-does-it-ask-for",
    "orta": "https://ortamarco.me/en/blog/what-breaks-openai-gpt-4-shutdown-october-23/",
    "dev": "https://dev.to/nabil_since_dev/your-code-never-names-a-model-it-still-calls-a-retired-one-1o1h",
    "gid": "https://agentgid.com/news/analysis/langchain-default-model-retired/",
    "arxiv": "https://arxiv.org/abs/2609.31288",
    "towards": "https://pub.towardsai.net/langchain-and-llamaindex-still-default-to-gpt-3-5-turbo-openai-turns-it-off-in-16-days-e28456aa7892",
}
CREDIT = ("Before this", "That LangChain, LlamaIndex and mem0 fall back to a retired model was already known: {{orta|Marco Orta}} (LangChain and LlamaIndex), {{dev|Nabil A}} (LangChain for JavaScript) and {{gid|AgentGid}} (all three) read it in the source code. "
          "{{arxiv|Hyungjin Lukas Kim}} measured how late projects leave retired models. {{towards|An article on Towards AI}} did not open for us, so it was not read. "
          "New here: a list made by rule, and the request that each package’s own example really sends.")
NOTES = [
    ("One prediction failed", "Three were written down before the count. We expected at least one package in four to send a model: {all[n]} of {a} did, {sends}%. The other two held: at least {bar_share}% ask for a model that is gone or about to stop ({all[share]}%), "
                               "and a second run on another day sends the same names for at least {bar_same}% of them ({same} of {all[n]})."),
    ("Without the packages we had seen", "{known} packages had already been run while the method was built. Without them it is {new[k]} of {new[n]}, {new[share]}%."),
    ("When no model is named", "{nameless[n]} packages sent a model that their example does not name, as written or after its name was taken out. For {nameless[k]} of them it is gone or stops by {stop}. One package, {only}, is among the {all[k]} for this reason alone."),
    ("How it was measured", "From the {list} most downloaded packages on PyPI, all {a} that need the SDK of a model provider, or litellm. The releases current on 26 December 2026 ran their own README examples, or else those in their docstrings, unedited, in a sandbox without a network. "
                            "A local server recorded each request. Then the model’s name was taken out and the example ran again. The shutdown days are from the providers’ pages of {day}."),
    ("What it cannot show", "{all[n]} is close to the {bar_least} that the plan asked for. {kin_names} are close relatives, and all {kin} are among the {all[k]}; counted as one, it is {one_kin[k]} of {one_kin[n]}. "
                            "The shares say nothing about the {silent} packages without a request: {no_example} installed but have no Python example on PyPI, {not_installed} failed to install or were over 5 GB, and the examples of {sent_none} sent none; in most of these a code block failed with an error. “No request” does not mean that the package is fine. "
                            "No provider was called: “no longer answered” is what the providers’ pages say. A second program counted the same, but four of its rules were changed together with the first one’s, so there it is not independent."),
    ("Counted apart", "Where the SDK is only an optional extra ({b} packages), {extra[n]} sent a model, and {extra[k]} of these ask for one that is gone or stops by {stop}."),
    ("What to do", "Name the model yourself and write its shutdown day beside it. Before you copy a name from an example, look it up on the provider’s shutdown list: for {as_written} of the {all[k]} the old name stands in the package’s own example. Try the replacement before the shutdown day; it may refuse settings that the old model took."),
    ("Data and code", "{{here|github.com/gallowforge/which-model-does-it-ask-for}}"),
]
COLUMNS = ((0, 1, 2), (3, 6), (4, 5, 7))
LIMIT = 560
