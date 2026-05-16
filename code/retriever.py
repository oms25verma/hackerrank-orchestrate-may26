import math
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from corpus import Document, tokenize


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do",
    "does", "for", "from", "had", "has", "have", "help", "how", "i", "if",
    "in", "is", "it", "me", "my", "of", "on", "or", "our", "please", "the",
    "their", "them", "there", "this", "to", "us", "we", "what", "when",
    "where", "with", "you", "your",
}


class Retriever:
    def __init__(self, documents: Sequence[Document]):
        self.documents = list(documents)
        self.document_count = len(self.documents)
        self.doc_freq: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}
        self.avg_doc_length = 1.0
        self._build_index()

    def _build_index(self) -> None:
        if self.documents:
            self.avg_doc_length = sum(sum(doc.token_counts.values()) for doc in self.documents) / len(self.documents)
        for document in self.documents:
            for token in set(token for token in document.tokens if token not in STOPWORDS):
                self.doc_freq[token] = self.doc_freq.get(token, 0) + 1

        for token, count in self.doc_freq.items():
            self.idf[token] = math.log(1.0 + (self.document_count - count + 0.5) / (count + 0.5))

    def _score_document(self, query_tokens: List[str], document: Document, company: Optional[str]) -> float:
        query_tokens = [token for token in query_tokens if token not in STOPWORDS and len(token) > 1]
        query_counts = Counter(query_tokens)
        if not query_counts:
            return 0.0

        doc_length = sum(document.token_counts.values()) or 1
        k1 = 1.4
        b = 0.72
        raw_score = 0.0
        for token, weight in query_counts.items():
            freq = document.token_counts.get(token, 0)
            if not freq:
                continue
            denominator = freq + k1 * (1.0 - b + b * doc_length / self.avg_doc_length)
            raw_score += weight * self.idf.get(token, 0.0) * (freq * (k1 + 1.0) / denominator)

        if raw_score <= 0:
            return 0.0

        score = raw_score

        if company and document.company.lower() == company.lower():
            score *= 1.35

        title_tokens = set(tokenize(document.title))
        area_tokens = set(tokenize(document.product_area))
        path_tokens = set(tokenize(document.doc_id.replace("/", " ")))
        query_set = set(query_tokens)
        score *= 1.0 + 0.18 * len(query_set & title_tokens)
        score *= 1.0 + 0.08 * len(query_set & area_tokens)
        score *= 1.0 + 0.05 * len(query_set & path_tokens)

        return score

    def get_top_documents(
        self,
        query: str,
        company: Optional[str] = None,
        top_n: int = 3,
    ) -> List[Tuple[float, Document]]:
        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        company_candidates = [doc for doc in self.documents if company and doc.company.lower() == company.lower()]
        pool = company_candidates if company_candidates else self.documents

        scored = []
        for document in pool:
            score = self._score_document(query_tokens, document, company)
            if score > 0:
                scored.append((score, document))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:top_n]

    def extract_relevant_passage(self, document: Document, query: str) -> str:
        tokens = set(tokenize(query))
        if not tokens:
            return document.title

        paragraphs = [paragraph.strip() for paragraph in document.text.split("\n\n") if paragraph.strip()]
        best_paragraph = None
        best_score = -1
        for paragraph in paragraphs:
            paragraph_tokens = tokenize(paragraph)
            score = sum(1 for token in tokens if token not in STOPWORDS and token in paragraph_tokens)
            if score > best_score:
                best_paragraph = paragraph
                best_score = score

        if best_paragraph and best_score > 0:
            return self._shorten(best_paragraph)

        sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\\s+", document.text) if sentence.strip()]
        scored_sentences = []
        for sentence in sentences:
            sentence_tokens = tokenize(sentence)
            score = sum(1 for token in tokens if token not in STOPWORDS and token in sentence_tokens)
            if score > 0:
                scored_sentences.append((score, sentence))

        if scored_sentences:
            scored_sentences.sort(key=lambda item: item[0], reverse=True)
            top_sentences = [sentence for _, sentence in scored_sentences[:2]]
            return self._shorten(" ".join(top_sentences))

        return document.title

    def _shorten(self, text: str, limit: int = 700) -> str:
        cleaned = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
        cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cleaned)
        cleaned = re.sub(r"<[^>]+>", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if len(cleaned) <= limit:
            return cleaned
        return cleaned[: limit - 1].rsplit(" ", 1)[0].rstrip() + "."
