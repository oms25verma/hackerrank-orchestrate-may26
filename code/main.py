import argparse
import csv
from pathlib import Path
from typing import Dict, List, Optional

from agent import SupportAgent
from corpus import load_support_documents

OUTPUT_FIELDS = [
    "issue",
    "subject",
    "company",
    "response",
    "product_area",
    "status",
    "request_type",
    "justification",
]


def load_tickets(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        tickets = []
        for row in reader:
            company = row.get("Company", "").strip()
            if company.lower() in {"", "none", "null", "n/a"}:
                company = None
            tickets.append(
                {
                    "issue": row.get("Issue", "").strip(),
                    "subject": row.get("Subject", "").strip(),
                    "company": company,
                }
            )
        return tickets


def write_predictions(path: Path, predictions: List[Dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        for row in predictions:
            writer.writerow({field: row.get(field, "") for field in OUTPUT_FIELDS})


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Terminal-based support triage agent for HackerRank Orchestrate."
    )
    parser.add_argument(
        "--input",
        default=root / "support_tickets" / "support_tickets.csv",
        type=Path,
        help="Path to the support tickets CSV file.",
    )
    parser.add_argument(
        "--output",
        default=root / "support_tickets" / "output.csv",
        type=Path,
        help="Path where the predictions CSV will be written.",
    )
    parser.add_argument(
        "--corpus",
        default=root / "data",
        type=Path,
        help="Path to the local support corpus.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    documents = load_support_documents(args.corpus)
    agent = SupportAgent(documents)
    tickets = load_tickets(args.input)

    predictions = []
    reply_count = 0
    escalate_count = 0

    for ticket in tickets:
        result = agent.triage(ticket["issue"], ticket["subject"], ticket["company"])
        predictions.append({**ticket, **result})
        if result["status"] == "replied":
            reply_count += 1
        else:
            escalate_count += 1

    write_predictions(args.output, predictions)

    print(f"Processed {len(predictions)} tickets.")
    print(f"Replied: {reply_count}, Escalated: {escalate_count}")
    print(f"Wrote predictions to: {args.output}")


if __name__ == "__main__":
    main()
