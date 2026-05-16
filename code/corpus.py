import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

TOKEN_RE = re.compile(r"[A-Za-z0-9']+")
FRONT_MATTER_RE = re.compile(r"^---\s*\n.*?\n---\s*\n", re.S)

class Document(object):
    def __init__(self, doc_id, company, product_area, title, path, text, tokens, token_counts):
        self.doc_id = doc_id
        self.company = company
        self.product_area = product_area
        self.title = title
        self.path = path
        self.text = text
        self.tokens = tokens
        self.token_counts = token_counts


def tokenize(text: str):
    return [token.lower() for token in TOKEN_RE.findall(text)]


def strip_front_matter(text: str) -> str:
    match = FRONT_MATTER_RE.match(text)
    if match:
        return text[match.end():]
    return text


def parse_front_matter(text: str) -> str:
    match = FRONT_MATTER_RE.match(text)
    if not match:
        return ""
    return match.group(0)


def parse_title(text: str) -> Optional[str]:
    match = re.search(r"^#\s+(.*)", text, re.M)
    if match:
        return match.group(1).strip()
    return None


def parse_breadcrumbs(front_matter: str) -> Optional[List[str]]:
    lines = front_matter.splitlines()
    breadcrumbs = []
    in_list = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("breadcrumbs:"):
            in_list = True
            continue
        if in_list:
            if stripped.startswith("-"):
                breadcrumb = stripped.lstrip("- ").strip()
                if (breadcrumb.startswith('"') and breadcrumb.endswith('"')) or (
                    breadcrumb.startswith("'") and breadcrumb.endswith("'")
                ):
                    breadcrumb = breadcrumb[1:-1].strip()
                if breadcrumb:
                    breadcrumbs.append(breadcrumb)
            elif stripped and not stripped.startswith("#"):
                break
    return breadcrumbs if breadcrumbs else None


def build_product_area(relative_path: Path, breadcrumbs=None) -> str:
    if breadcrumbs:
        return "/".join(breadcrumbs)
    parts = relative_path.parts
    if len(parts) <= 2:
        return parts[0]
    return "/".join(parts[1:-1]) or parts[0]


def load_support_documents(root_dir: Path) -> List[Document]:
    documents: List[Document] = []
    root_dir = root_dir.resolve()

    for path in sorted(root_dir.rglob("*.md")):
        relative_path = path.relative_to(root_dir)
        if len(relative_path.parts) < 2:
            continue
        if path.name == "index.md":
            continue

        company = relative_path.parts[0]
        raw_text = path.read_text(encoding="utf-8", errors="ignore")
        front_matter = parse_front_matter(raw_text)
        breadcrumbs = parse_breadcrumbs(front_matter)
        product_area = build_product_area(relative_path, breadcrumbs)
        body = strip_front_matter(raw_text)
        title = parse_title(body) or path.stem
        text = title + "\n\n" + body
        tokens = tokenize(text)
        token_counts = Counter(tokens)
        documents.append(
            Document(
                doc_id=str(relative_path),
                company=company,
                product_area=product_area,
                title=title,
                path=path,
                text=body.strip(),
                tokens=tokens,
                token_counts=dict(token_counts),
            )
        )

    return documents
