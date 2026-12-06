# DEMONSTRATION POLICY - NOT AN OFFICIAL COMPANY POLICY

Document ID: DEMO-POL-001
Title: Invoice Verification and Approval
Purpose: RAG pipeline testing only.

## Required invoice checks

Every invoice must be checked for:
- Vendor name and vendor identity.
- Invoice number.
- Invoice date.
- Currency.
- Subtotal, tax amount, and total amount.
- Supporting line-item details, where available.

## Arithmetic verification

The invoice subtotal should agree with the sum of its line items.
The total amount should reconcile with the subtotal and applicable tax.

Any arithmetic mismatch must be flagged for human review.

## Duplicate invoice checks

Invoices should be checked for possible duplicates using vendor identity,
invoice number, invoice date, and invoice amount.

A suspected duplicate must be investigated before approval.

## Approval handling

Invoices with missing required information, failed arithmetic checks,
or unresolved duplicate warnings must not be automatically approved.

A reviewer must examine unresolved exceptions before making an approval decision.

IMPORTANT: This is fictional demonstration content. It is not an approved
finance policy and must not be used to authorize real invoice payments.
