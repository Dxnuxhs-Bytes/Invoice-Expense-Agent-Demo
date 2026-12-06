import json
from collections import Counter, defaultdict


# Finding severity weights used for the audit intelligence score.
SEVERITY_POINTS = {
    "high": 30,
    "medium": 15,
    "low": 5,
}


def _parse_details(details):
    """Parse JSON details when possible; otherwise preserve plain text."""

    if not details:
        return None

    if isinstance(details, dict):
        return details

    if isinstance(details, str):
        try:
            return json.loads(details)
        except (json.JSONDecodeError, TypeError):
            return details

    return details


def _add_finding(
    findings,
    code,
    severity,
    title,
    description,
    related_invoice_ids=None,
    related_vendor_ids=None,
):
    """Add a structured, explainable audit finding."""

    findings.append({
        "code": code,
        "severity": severity,
        "title": title,
        "description": description,
        "related_invoice_ids": sorted(
            set(related_invoice_ids or []),
            key=lambda item: str(item),
        ),
        "related_vendor_ids": sorted(
            set(related_vendor_ids or []),
            key=lambda item: str(item),
        ),
    })


def analyze_audit_intelligence(audit_logs):
    """
    Analyze audit events for unusual workflow patterns.

    Expected audit log fields:
    id, invoice_id, vendor_id, action, details,
    performed_by, created_at.

    vendor_id should already be resolved by the calling agent.
    """

    if not isinstance(audit_logs, list):
        raise ValueError("audit_logs must be a list.")

    normalized_logs = []

    for log in audit_logs:
        if not isinstance(log, dict):
            continue

        normalized_logs.append({
            "id": log.get("id"),
            "invoice_id": log.get("invoice_id"),
            "vendor_id": log.get("vendor_id"),
            "action": str(log.get("action") or "").strip().upper(),
            "details": _parse_details(log.get("details")),
            "performed_by": str(log.get("performed_by") or "unknown").strip(),
            "created_at": log.get("created_at"),
        })

    normalized_logs.sort(
        key=lambda item: (
            str(item["created_at"] or ""),
            item["id"] if isinstance(item["id"], int) else 0,
        )
    )

    action_counts = Counter()
    actor_counts = Counter()
    vendor_rejections = defaultdict(list)
    vendor_manual_reviews = defaultdict(lambda: defaultdict(list))
    vendor_duplicate_reviews = defaultdict(lambda: defaultdict(list))
    invoice_decisions = defaultdict(list)

    findings = []
    timeline = []

    for log in normalized_logs:
        action = log["action"]
        invoice_id = log["invoice_id"]
        vendor_id = log["vendor_id"]
        details = log["details"]
        actor = log["performed_by"]

        if not action:
            continue

        action_counts[action] += 1
        actor_counts[actor] += 1

        if action in {
            "INVOICE_APPROVED",
            "INVOICE_REJECTED",
            "INVOICE_WORKFLOW_REVIEW_REQUIRED",
        }:
            timeline.append({
                "audit_id": log["id"],
                "invoice_id": invoice_id,
                "vendor_id": vendor_id,
                "action": action,
                "performed_by": actor,
                "created_at": log["created_at"],
                "details": details,
            })

        if action == "INVOICE_REJECTED" and vendor_id is not None:
            vendor_rejections[vendor_id].append(invoice_id)

        if action == "INVOICE_WORKFLOW_REVIEW_REQUIRED":
            if isinstance(details, dict):
                next_action = str(details.get("next_action") or "").strip().lower()
            elif isinstance(details, str):
                details_lower = details.lower()

                if "next action: manual_review" in details_lower:
                    next_action = "manual_review"
                elif "next action: duplicate_review" in details_lower:
                    next_action = "duplicate_review"
                else:
                    next_action = ""
            else:
                next_action = ""

            if next_action == "manual_review" and vendor_id is not None:
                vendor_manual_reviews[vendor_id][invoice_id].append(log)

            if next_action == "duplicate_review" and vendor_id is not None:
                vendor_duplicate_reviews[vendor_id][invoice_id].append(log)


        if action in {"INVOICE_APPROVED", "INVOICE_REJECTED"}:
            invoice_decisions[invoice_id].append(log)

        if action in {"INVOICE_APPROVED", "INVOICE_REJECTED"}:
            if details is None or details == "":
                _add_finding(
                    findings,
                    code="MISSING_DECISION_DETAILS",
                    severity="low",
                    title="Decision details missing",
                    description=(
                        f"{action} event for invoice {invoice_id} "
                        "does not contain decision details."
                    ),
                    related_invoice_ids=[invoice_id] if invoice_id is not None else [],
                    related_vendor_ids=[vendor_id] if vendor_id is not None else [],
                )

    # Rule 1: Repeated invoice rejections for one vendor.
    for vendor_id, rejected_invoices in vendor_rejections.items():
        unique_invoices = sorted({
            invoice_id for invoice_id in rejected_invoices
            if invoice_id is not None
        })

        if len(unique_invoices) >= 2:
            _add_finding(
                findings,
                code="REPEATED_VENDOR_REJECTIONS",
                severity="medium",
                title="Repeated invoice rejections",
                description=(
                    f"Vendor {vendor_id} has rejection events across "
                    f"{len(unique_invoices)} distinct invoices."
                ),
                related_invoice_ids=unique_invoices,
                related_vendor_ids=[vendor_id],
            )

    # Rule 2: Manual review activity across at least three invoices.
    for vendor_id, invoice_reviews in vendor_manual_reviews.items():
        unique_invoices = sorted(
            {invoice_id for invoice_id in invoice_reviews if invoice_id is not None},
            key=lambda item: str(item),
        )

        if len(unique_invoices) >= 3:
            _add_finding(
                findings,
                code="REPEATED_MANUAL_REVIEWS",
                severity="medium",
                title="Repeated manual review activity",
                description=(
                    f"Vendor {vendor_id} has manual review events "
                    f"across {len(unique_invoices)} distinct invoices."
                ),
                related_invoice_ids=unique_invoices,
                related_vendor_ids=[vendor_id],
            )

    # Rule 3: Duplicate review activity across at least two invoices.
    for vendor_id, invoice_reviews in vendor_duplicate_reviews.items():
        unique_invoices = sorted(
            {invoice_id for invoice_id in invoice_reviews if invoice_id is not None},
            key=lambda item: str(item),
        )

        if len(unique_invoices) >= 2:
            _add_finding(
                findings,
                code="REPEATED_DUPLICATE_REVIEWS",
                severity="medium",
                title="Repeated duplicate review activity",
                description=(
                    f"Vendor {vendor_id} has duplicate-review events "
                    f"across {len(unique_invoices)} distinct invoices."
                ),
                related_invoice_ids=unique_invoices,
                related_vendor_ids=[vendor_id],
            )

    # Rule 4: An invoice was rejected and later approved.
    for invoice_id, decisions in invoice_decisions.items():
        if invoice_id is None:
            continue

        decisions.sort(
            key=lambda item: (
                str(item["created_at"] or ""),
                item["id"] if isinstance(item["id"], int) else 0,
            )
        )

        rejected_seen = False
        approval_after_rejection = False
        related_vendor_ids = set()

        for decision in decisions:
            if decision["vendor_id"] is not None:
                related_vendor_ids.add(decision["vendor_id"])

            if decision["action"] == "INVOICE_REJECTED":
                rejected_seen = True

            elif decision["action"] == "INVOICE_APPROVED" and rejected_seen:
                approval_after_rejection = True
                break

        if approval_after_rejection:
            _add_finding(
                findings,
                code="APPROVAL_AFTER_REJECTION",
                severity="high",
                title="Approval recorded after rejection",
                description=(
                    f"Invoice {invoice_id} has a rejection event "
                    "followed by a later approval event."
                ),
                related_invoice_ids=[invoice_id],
                related_vendor_ids=list(related_vendor_ids),
            )

    # Calculate a capped, rule-based intelligence score.
    score = min(
        100,
        sum(SEVERITY_POINTS[finding["severity"]] for finding in findings),
    )

    if score >= 50:
        risk_level = "high"
    elif score >= 25:
        risk_level = "medium"
    else:
        risk_level = "low"

    return {
        "total_events": len(normalized_logs),
        "action_counts": dict(sorted(action_counts.items())),
        "actor_counts": dict(sorted(actor_counts.items())),
        "timeline": timeline,
        "audit_intelligence_score": score,
        "risk_level": risk_level,
        "finding_count": len(findings),
        "findings": findings,
        "analysis_type": "rule_based",
        "fraud_confirmed": False,
    }
