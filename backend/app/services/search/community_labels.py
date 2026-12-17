import math
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence

from app.models.exploration import Paper

_TOKEN = re.compile(r"[^\W\d_]+", re.UNICODE)
_STOP = frozenset("""
a about above across after again against all also am an and any are as at be because
been before being below between both but by can could did do does doing during each
either few for from further had has have having how i if in into is it its itself
many may might more most much must my new no nor not of off on once only or other
our ours out over own same she should so some such than that the their them then
there these they this those through to too under until up upon use used uses using
very via was we were what when where whether which while who will with within would
you your approach approaches article based case data demonstrate demonstrated
different et evaluation existing experiments experimental findings framework
introduce introducing method methodological methods model models novel often paper
papers performance present previously problem proposed propose proposes
research results show shown state study studies system systems task tasks
technique techniques work works
""".split())
_GENERIC_SINGLE = frozenset("""
accuracy algorithm algorithms analysis classification detection deep efficient feature
features generative high language large learning level low network networks neural
robust sample samples score scores training
""".split())
_ACRONYMS = {"bert": "BERT", "cnn": "CNN", "gpt": "GPT", "llm": "LLM", "llms": "LLMs", "rgb": "RGB"}


def _terms(text: str):
    previous = None
    for word in _TOKEN.findall(unicodedata.normalize("NFKC", text).casefold()):
        if len(word) < 3 or len(word) > 26 or word in _STOP:
            previous = None
            continue
        yield word
        if previous is not None:
            phrase = f"{previous} {word}"
            if previous != word and len(phrase) <= 36:
                yield phrase
        previous = word


def representative_terms(
    groups: Sequence[Sequence[int]], papers: dict[int, Paper]
) -> list[str | None]:
    """Choose distinct TF-IDF terms using the graph's papers as the reference set."""
    weighted = {}
    document_frequency: Counter[str] = Counter()
    for paper_id in sorted(papers):
        paper = papers[paper_id]
        title = Counter(_terms(paper.title))
        abstract = Counter(_terms(paper.abstract))
        weighted[paper_id] = {
            term: 3 * math.log1p(title[term]) + math.log1p(abstract[term])
            for term in sorted(title.keys() | abstract.keys())
        }
        document_frequency.update(weighted[paper_id].keys())

    used: set[tuple[str, ...]] = set()
    labels = []
    for group in groups:
        totals: Counter[str] = Counter()
        coverage: Counter[str] = Counter()
        for paper_id in sorted(group):
            totals.update(weighted[paper_id])
            coverage.update(weighted[paper_id].keys())

        eligible = [
            term for term in totals
            if coverage[term] >= min(2, len(group)) and term not in _GENERIC_SINGLE
            and tuple(sorted(term.split())) not in used
        ]

        def rank(term: str) -> tuple[float, str]:
            idf = 1 + math.log((1 + len(papers)) / (1 + document_frequency[term]))
            phrase_weight = 1.8 if " " in term else 1
            return -(totals[term] * idf * phrase_weight), term

        chosen = min(eligible, key=rank, default=None)
        if chosen is None:
            labels.append(None)
            continue
        words = chosen.split()
        used.add(tuple(sorted(words)))
        words[0] = words[0].capitalize()
        labels.append(" ".join(_ACRONYMS.get(word.casefold(), word) for word in words))
    return labels
