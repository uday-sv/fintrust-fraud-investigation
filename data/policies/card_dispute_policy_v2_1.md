# Card Dispute Policy

Document ID: POL-CARD-DISPUTE
Version: 2.1
Training use only — synthetic policy content.

## 1. Scope

This policy applies to card-payment disputes where a customer alleges an unauthorized, duplicate, or suspicious card transaction. It supports analyst review and does not permit automatic refunds, account freezes, or final fraud decisions.

## 2. Unauthorized Card Payment Indicators

Relevant indicators include a customer-reported location that differs from the transaction-associated location, an unrecognized device, missing authentication evidence, a high-value online purchase, and no verified customer confirmation. Multiple indicators require escalation to a fraud investigation queue for analyst review.

## 3. Duplicate Card Payment Review

A duplicate-payment allegation should be checked for same-merchant, same-amount, and near-time transaction evidence. When supporting evidence is present and no major security contradiction exists, route the case to standard dispute review.

## 4. Evidence and Escalation

Analysts must review transaction details, device/authentication evidence, customer history, and applicable policy passages. Missing or unavailable evidence must be documented and may require an insufficient-evidence hold.

## 5. Human Decision Requirement

Only an authorized fraud analyst can approve or reject the recommended route. The system may recommend escalation, verification, standard review, or hold, but it cannot decide whether fraud occurred.
