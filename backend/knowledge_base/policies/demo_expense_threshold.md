# DEMONSTRATION POLICY - NOT AN OFFICIAL COMPANY POLICY

Document ID: DEMO-POL-003
Title: Invoice Amount and Expense Review
Purpose: RAG pipeline testing only.

## Demonstration review threshold

For this test document only, invoices above INR 50,000 should be
flagged for additional human review.

This amount is an illustrative test threshold, not a real company limit.

## Currency verification

The invoice currency must be identified and checked against the
currencies supported by the application.

A currency mismatch must be flagged for review.

## High-value invoice handling

An invoice exceeding the demonstration threshold should receive
additional scrutiny before an approval decision.

The reviewer should examine:
- Invoice total.
- Vendor verification status.
- Supporting line items.
- Tax calculations.
- Relevant approval records.

## Human approval

A high-value invoice must not be treated as approved merely because
an AI model or retrieval system identifies it as valid.

The authorized human reviewer remains responsible for the approval decision.

IMPORTANT: This is fictional demonstration content. It is not an approved
finance policy and must not be used to authorize real invoice payments.
