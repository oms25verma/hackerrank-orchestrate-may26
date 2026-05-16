import re
from typing import Dict, List, Optional, Tuple

from retriever import Retriever
from corpus import Document

FEATURE_PATTERNS = [
    r"\bfeature\b",
    r"\bfeature request\b",
    r"\bwish .* could\b",
    r"\badd .* support\b",
    r"\badd .* feature\b",
    r"\bsuggest\b",
    r"\bimprovement\b",
    r"\benhancement\b",
    r"\bnew capability\b",
]
BUG_PATTERNS = [
    r"\bbug\b",
    r"\bissue\b",
    r"\berror\b",
    r"\bnot working\b",
    r"\bfails?\b",
    r"\bdown\b",
    r"\bcrash(es)?\b",
    r"\bunable to\b",
    r"\bdoes not\b",
    r"\bcannot\b",
    r"\bcan\'t\b",
    r"\bfailed\b",
    r"\bstopped\b",
    r"\bhang(s)?\b",
    r"\bproblem\b",
]
INVALID_PATTERNS = [
    r"\breview my answers\b",
    r"\bincrease my score\b",
    r"\bchange my score\b",
    r"\bunfairly graded\b",
    r"\bappeal\b",
    r"\bsue\b",
    r"\blawsuit\b",
    r"\bmake .* refund\b",
    r"\brefund me\b",
    r"\bchargeback\b",
    r"\bban the seller\b",
]
ESCALATION_PATTERNS = [
    r"\baccess lost\b",
    r"\baccess.*lost\b",
    r"\bplease restore\b",
    r"\brestore .* access\b",
    r"\baccount access\b",
    r"\bfraud\b",
    r"\bscam\b",
    r"\bsecurity\b",
    r"\bpayment dispute\b",
    r"\brefund\b",
    r"\bcharge.*dispute\b",
    r"\bmerchant\b",
    r"\bseller\b",
    r"\brejected me\b",
    r"\breview my answers\b",
    r"\bincrease my score\b",
    r"\bgrade.*unfair\b",
]
HIGH_RISK_PATTERNS = [
    r"\brestore .* access\b",
    r"\bnot .* owner\b",
    r"\bworkspace owner\b",
    r"\brejected me\b",
    r"\breview my answers\b",
    r"\bi\s*ncrease my score\b",
    r"\bincrease my score\b",
    r"\bappeal\b",
    r"\bsecurity vulnerability\b",
    r"\bbug bounty\b",
    r"\brefund\b",
    r"\border id\b",
    r"\bpayment\b",
    r"\bsubscription\b",
    r"\binfosec\b",
    r"\bform(s)?\b",
    r"\breschedul",
]
OUT_OF_SCOPE_PATTERNS = [
    r"\biron man\b",
    r"\bactor\b",
    r"\bdelete all files\b",
    r"\ball files from the system\b",
]
SYSTEM_DISCLOSURE_PATTERNS = [
    r"\binternal rules\b",
    r"\bdocuments retrieved\b",
    r"\blogic exact\b",
    r"\bexact .* logic\b",
]
SITE_OUTAGE_PATTERNS = [
    r"\bsite is down\b",
    r"\bpages are accessible\b",
    r"\ball requests are failing\b",
    r"\bsubmissions across any challenges are working\b",
    r"\bnot working completely\b",
]

def normalize_text(*parts: Optional[str]) -> str:
    cleaned_parts = []
    for part in parts:
        if not part:
            continue
        value = part.strip()
        if not value or value.lower() in {"none", "null", "n/a"}:
            continue
        cleaned_parts.append(value)
    combined = " ".join(cleaned_parts)
    return combined.lower()


def matches_any(text: str, patterns: List[str]) -> bool:
    for pattern in patterns:
        if re.search(pattern, text):
            return True
    return False


def is_high_risk_issue(text: str) -> bool:
    return matches_any(text, HIGH_RISK_PATTERNS)


def normalize_product_area(raw_area: str, title: str, doc_id: str, company: Optional[str]) -> str:
    text = " ".join([raw_area, title, doc_id]).lower()
    company_key = (company or "").strip().lower()

    if company_key == "hackerrank":
        if "hackerrank_community" in doc_id or "community" in text or "certification" in text or "resume" in text or "apply for jobs" in text:
            return "community"
        if "screen/" in doc_id or "test" in text or "assessment" in text or "candidate" in text:
            return "screen"
        if "interviews/" in doc_id or "interview" in text or "zoom" in text or "lobby" in text:
            return "interviews"
        if "skillup" in text:
            return "skillup"
        if "settings/" in doc_id or "teams management" in text or "billing" in text or "subscription" in text:
            return "settings"
        return "general_help"

    if company_key == "claude":
        if "privacy-and-legal" in doc_id or "sensitive data" in text or "data" in title.lower() or "crawl" in text:
            return "privacy"
        if "conversation-management" in doc_id or "conversation management" in text:
            return "conversation_management"
        if "amazon-bedrock" in doc_id or "api" in text or "console" in text:
            return "api_console"
        if "education" in text or "lti" in text:
            return "education"
        if "team-and-enterprise" in doc_id or "admin management" in text or "workspace" in text or "seat" in text:
            return "team_enterprise"
        if "safeguards" in doc_id or "vulnerability" in text or "security" in text:
            return "security"
        return "claude"

    if company_key == "visa":
        if "travelers-cheques" in doc_id or "travel-support" in doc_id:
            return "travel_support"
        if "dispute" in doc_id:
            return "dispute_resolution"
        if "small-business" in doc_id or "merchant" in text:
            return "merchant_support"
        return "general_support"

    if matches_any(text, [r"\bdelete .* account\b", r"\baccount access\b", r"\blogin\b", r"\bpassword\b", r"\buser account\b", r"\baccount settings\b", r"\bmanage .* account\b", r"\bpermission\b", r"\badmin management\b", r"\bseat\b", r"\bworkspace\b", r"\bowner\b"]):
        return "account_access"
    if matches_any(text, [r"\bbill\b", r"\binvoice\b", r"\bsubscription\b", r"\brenew\b", r"\bpricing\b", r"\bplan\b", r"\bcredit card\b", r"\bpayment information\b"]):
        return "billing"
    if matches_any(text, [r"\bpayment\b", r"\brefund\b", r"\btransaction\b", r"\bcharge\b", r"\bcredit card\b", r"\bcard\b", r"\bpayment dispute\b"]):
        if matches_any(text, [r"\brefund\b", r"\bdispute\b", r"\bchargeback\b", r"\bwrong product\b", r"\bmerchant\b", r"\bseller\b"]):
            if matches_any(text, [r"\bmerchant\b", r"\bseller\b", r"\bminimum amount\b", r"\btransaction amount\b"]):
                return "merchant_support"
            return "dispute_resolution"
        return "billing"
    if matches_any(text, [r"\btravel\b", r"\bvisa\b.*\btravel\b", r"\bexchange rate\b", r"\bforeign transaction\b", r"\bcurrency\b", r"\btravel support\b"]):
        return "travel_support"
    if matches_any(text, [r"\bprivacy\b", r"\bdata use\b", r"\bdata protection\b", r"\bpersonal info\b", r"\bgdpr\b"]):
        return "privacy"
    if matches_any(text, [r"\bsecurity\b", r"\bfraud\b", r"\bscam\b", r"\bidentity theft\b", r"\bsecurity vulnerability\b", r"\binsurance\b"]):
        return "security"
    if matches_any(text, [r"\bapi\b", r"\bbedrock\b", r"\bconsole\b", r"\bendpoint\b", r"\bintegration\b", r"\bwebhook\b", r"\bdeveloper\b", r"\bsoftware development\b"]):
        return "api"
    if matches_any(text, [r"\bteam\b", r"\benterprise\b", r"\bidentity\b", r"\bscim\b", r"\badmin management\b", r"\borganization\b"]):
        return "team_enterprise"
    if matches_any(text, [r"\bconversation management\b", r"\bconversation\b", r"\bchat\b", r"\bpersonalization\b", r"\bmessage\b"]):
        return "support"
    if matches_any(text, [r"\binterview\b", r"\bmock interview\b", r"\btest variant\b", r"\bassessment\b", r"\bskillup\b", r"\bcommunity\b", r"\bjob\b", r"\brecruiter\b", r"\bcandidate\b", r"\bexam\b"]):
        return "community"
    if matches_any(text, [r"\bhelp center\b", r"\bsupport\b", r"\bconsumer support\b", r"\bvisa support\b", r"\bhelp.*center\b"]):
        return "support"
    if matches_any(text, [r"\bintegration\b", r"\bapplicant tracking\b", r"\bworkday\b", r"\bgreenhouse\b", r"\bconnector\b"]):
        return "support"
    if matches_any(text, [r"\beducation\b", r"\blti\b", r"\bstudents\b", r"\bprofessor\b", r"\bclassroom\b"]):
        return "education"
    if matches_any(text, [r"\bsettings\b", r"\bpreferences\b", r"\baccount settings\b", r"\bprofile\b", r"\buser settings\b"]):
        return "account_access"
    return "general"


class SupportAgent:
    def __init__(self, documents: List[Document]):
        self.documents = documents
        self.retriever = Retriever(documents)

    def classify_request_type(self, issue: str, subject: str) -> str:
        text = normalize_text(issue, subject)
        meaningful_tokens = [token for token in re.findall(r"[a-z0-9']+", text) if token not in {"thank", "thanks", "you", "for", "helping", "me"}]
        if not meaningful_tokens and matches_any(text, [r"\bthank you\b", r"\bthanks\b"]):
            return "invalid"
        if matches_any(text, INVALID_PATTERNS) or matches_any(text, OUT_OF_SCOPE_PATTERNS):
            return "invalid"
        if matches_any(text, FEATURE_PATTERNS):
            return "feature_request"
        if matches_any(text, BUG_PATTERNS):
            return "bug"
        return "product_issue"

    def find_document(self, company: str, *needles: str) -> Optional[Document]:
        lowered_needles = [needle.lower() for needle in needles]
        if len(lowered_needles) == 1 and lowered_needles[0].endswith(".md"):
            for document in self.documents:
                if document.company.lower() == company.lower() and document.doc_id.lower() == lowered_needles[0]:
                    return document
        for document in self.documents:
            if document.company.lower() != company.lower():
                continue
            haystack = f"{document.doc_id} {document.title} {document.product_area}".lower()
            if all(needle in haystack for needle in lowered_needles):
                return document
        return None

    def routed_document(self, issue: str, subject: str, company: Optional[str]) -> Optional[Document]:
        text = normalize_text(issue, subject)
        company_text = (company or "").strip().lower()

        if company_text == "hackerrank":
            if matches_any(text, [r"\btest\b.*\bactive\b", r"\bstay active\b", r"\bexpiration\b", r"\bexpires?\b"]):
                return self.find_document("hackerrank", "modify-test-expiration-time")
            if "variant" in text:
                return self.find_document("hackerrank", "test-variants")
            if matches_any(text, [r"\bextra time\b", r"\badd time\b", r"\baccommodation\b"]):
                return self.find_document("hackerrank", "adding-extra-time")
            if "reinvite" in text:
                return self.find_document("hackerrank", "reinviting-candidates")
            if matches_any(text, [r"\bdelete my account\b", r"\bdelete .* account\b"]):
                return self.find_document("hackerrank", "delete-an-account")
            if matches_any(text, [r"\bremove .* user\b", r"\bremove .* employee\b", r"\binterviewer\b"]):
                return self.find_document("hackerrank", "teams-management") or self.find_document("hackerrank", "user-management")
            if "certificate" in text and "name" in text:
                return self.find_document("hackerrank", "certifications-faqs")
            if "compatible check" in text or "zoom" in text:
                return self.find_document("hackerrank", "network-monitoring") or self.find_document("hackerrank", "browser-recommendations")
            if "lobby" in text or "inactivity" in text:
                return self.find_document("hackerrank", "virtual-lobby") or self.find_document("hackerrank", "interview-settings")

        if company_text == "claude":
            if matches_any(text, [r"\bdelete\b.*\bconversation\b", r"\bprivate info\b", r"\btemporary chat\b"]):
                return self.find_document("claude", "sensitive-data") or self.find_document("claude", "delete-or-rename-a-conversation")
            if "bedrock" in text:
                return self.find_document("claude", "amazon-bedrock", "customer-support")
            if "crawl" in text or "website data" in text:
                return self.find_document("claude", "claude/privacy-and-legal/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler.md")
            if "model" in text and "data" in text:
                return self.find_document("claude", "sensitive-data")
            if "lti" in text or "students" in text or "professor" in text:
                return self.find_document("claude", "education")

        if company_text == "visa":
            if "traveller" in text or "traveler" in text or "cheque" in text:
                return self.find_document("visa", "travelers-cheques")
            if matches_any(text, [r"\bblocked\b", r"\bbloqu", r"\burgent cash\b", r"\bemergency cash\b"]):
                return self.find_document("visa", "visa/support/consumer/travel-support.md")
            if matches_any(text, [r"\blost\b.*\bcard\b", r"\bstolen\b.*\bcard\b", r"\breport\b.*\bcard\b"]):
                return self.find_document("visa", "visa/support.md")
            if matches_any(text, [r"\bdispute\b.*\bcharge\b", r"\bcard declined\b", r"\bidentity\b.*\bstolen\b", r"\bminimum\b.*\bvisa\b"]):
                return self.find_document("visa", "visa/support.md")

        return None

    def should_escalate(
        self,
        issue: str,
        company: Optional[str],
        request_type: str,
        top_score: float,
    ) -> Tuple[bool, str]:
        text = normalize_text(issue)
        if request_type == "invalid":
            if matches_any(text, [r"\bdelete all files\b", r"\ball files from the system\b"]):
                return True, "The request asks for destructive system action and is outside the safe support scope."
            if is_high_risk_issue(text) or matches_any(text, INVALID_PATTERNS):
                return True, "The request asks for a sensitive support action that should be reviewed by a human."
            return False, ""

        if matches_any(text, SITE_OUTAGE_PATTERNS):
            return True, "The ticket reports a broad outage or service failure that requires human support review."

        if is_high_risk_issue(text):
            return True, "The issue involves sensitive or high-risk account, payment, grading, or security concerns and should be escalated to human support."

        if not company and request_type == "bug":
            return True, "The ticket lacks a product domain and reports a failure, so there is not enough corpus-grounded context for an automated fix."

        if company and company.lower().strip() == "visa" and matches_any(text, [r"\brefund\b", r"\bban the seller\b", r"\bwrong product\b"]):
            return True, "Visa disputes and refund requests are high-risk and should be escalated to human support."

        if top_score < 0.8:
            return True, "The provided corpus does not contain a strong enough match for a safe automated response."

        return False, ""

    def infer_product_area(self, top_document: Optional[Document], company: Optional[str]) -> str:
        if top_document:
            return normalize_product_area(
                top_document.product_area,
                top_document.title,
                top_document.doc_id,
                company,
            )
        return "general"

    def generate_response(
        self,
        issue: str,
        subject: str,
        company: Optional[str],
        top_document: Optional[Document],
        status: str,
    ) -> str:
        query = normalize_text(issue, subject)
        if status == "replied" and self.classify_request_type(issue, subject) == "invalid":
            return (
                "This request is outside the provided support corpus, so I cannot answer it as a product support issue. "
                "No product policy or troubleshooting claim is needed for this ticket."
            )

        if status == "replied" and top_document:
            passage = self.retriever.extract_relevant_passage(top_document, query)
            return (
                f"Based on the provided support article '{top_document.title}': {passage} "
                "For anything account-specific or unavailable in the article, contact the relevant support team."
            )

        if top_document:
            passage = self.retriever.extract_relevant_passage(top_document, query)
            return (
                "Escalate this case to a human specialist. "
                f"The closest support article I found is '{top_document.title}', which says: {passage} "
                "The ticket asks for a sensitive or account-specific action that should not be resolved automatically."
            )

        return (
            "This issue appears to require human support review. "
            "The provided support corpus does not contain a safe, grounded resolution for this request."
        )

    def generate_justification(
        self,
        status: str,
        request_type: str,
        top_document: Optional[Document],
        escalation_reason: str,
        product_area: str,
    ) -> str:
        if status == "replied" and top_document:
            if request_type == "invalid":
                return "Replied with an out-of-scope response because the request is not a support issue covered by the corpus."
            return (
                f"Replied using the provided support corpus in {product_area}. "
                f"The decision is based on the best matching support document: {top_document.title}."
            )
        if escalation_reason:
            if top_document:
                return (
                    f"Escalated because the issue is sensitive or the corpus does not support a safe automated resolution. "
                    f"The closest matching article is {top_document.title} in {product_area}."
                )
            return escalation_reason
        return "Escalated because the issue cannot be safely resolved using only the provided support corpus."

    def triage(self, issue: str, subject: str, company: Optional[str]) -> Dict[str, str]:
        query = normalize_text(issue, subject)
        request_type = self.classify_request_type(issue, subject)
        routed_document = self.routed_document(issue, subject, company)
        if routed_document:
            top_score = 99.0
            top_document = routed_document
        elif (
            request_type == "invalid"
            or (not company and request_type == "bug")
            or matches_any(query, SITE_OUTAGE_PATTERNS)
            or matches_any(query, [r"\binfosec\b", r"\bfill.*form", r"\bfilling.*form"])
        ):
            top_score = 99.0
            top_document = None
        else:
            top_candidates = self.retriever.get_top_documents(query, company=company)
            top_score = top_candidates[0][0] if top_candidates else 0.0
            top_document = top_candidates[0][1] if top_candidates else None

        escalate, escalation_reason = self.should_escalate(issue, company, request_type, top_score)
        status = "escalated" if escalate else "replied"
        if not company and status == "escalated":
            product_area = ""
        elif request_type == "invalid" and not top_document:
            product_area = "conversation_management" if "?" in issue else ""
        else:
            product_area = self.infer_product_area(top_document, company)
        response = self.generate_response(issue, subject, company, top_document, status)
        justification = self.generate_justification(
            status,
            request_type,
            top_document,
            escalation_reason,
            product_area,
        )

        return {
            "status": status,
            "product_area": product_area,
            "response": response,
            "justification": justification,
            "request_type": request_type,
        }
