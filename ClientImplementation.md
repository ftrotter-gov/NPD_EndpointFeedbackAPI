# Client Implementation Guide

Report how an interoperability exchange with a National Provider Directory
listing actually went. Either side of a FHIR exchange can independently submit a
short report; over time these show which directory endpoints are genuinely
usable.

This is a condensed guide for client implementers. The full proposed contract,
including the complete issue vocabulary and worked examples, is in the
[README](README.md).

Status: this document describes the same initial design proposal as the README
(document version 0.2). The endpoints, fields, and values below are proposed,
not an existing NPD API contract.

## Endpoints

| Method | Path | Purpose | Headers |
| --- | --- | --- | --- |
| `POST` | `/api/v1/interaction-reports` | Submit a report | `X-API-Key`, `Content-Type: application/json` |
| `GET` | `/api/v1/interaction-reports/{reportId}` | Read your receipt | `X-API-Key` |

## Authentication

Reading this usage document needs no key. Submitting a report requires a reporter
API key in the `X-API-Key` header; it identifies your organization and cannot be
overridden by the request body. See
[How to get an API KEY](#how-to-get-an-api-key) below.

The reporting key is separate from any credentials used in the exchange you are
reporting on.

## How to get an API KEY

Access to the beta API is open to
[Health Tech Ecosystem](https://www.cms.gov/initiatives/health-technology-ecosystem/overview)
(HTE) pledges.

**1. Pledge to the ecosystem.** You must be an HTE pledge to get a beta key. If
your organization fits one of the
[HTE pledge categories](https://www.cms.gov/initiatives/health-technology-ecosystem/overview/health-tech-ecosystem-categories),
pledge in that category. If you do not fit a pledge category, join as a
"Friend of the Ecosystem" instead - that category exists for individuals and
organizations who work alongside the pledgees to provide support, feedback,
and/or technology.

**2. Ask for a beta key.** Reach out to Nash Redwood on the HTE Slack and
request a reporter key for the beta. Give your organization name and its NPD
Organization reference; the key is bound to that reporter organization.

Keys are currently issued by NPD staff, so there is no self-service signup yet.
An NPD UX interface for requesting and managing keys is planned.

## Request body

| Field | Requirement |
| --- | --- |
| `schemaVersion` | Required string, currently `"1.0"` |
| `reportId` | Required UUID v4 you generate (8-4-4-4-12 form); reuse it when retrying |
| `reporterRole` | Required: `"requester"` or `"responder"` |
| `interaction` | Required object: `startedAt` + `endedAt` (RFC 3339, not in the future); optional `httpStatus`, `httpMethod`, `operation`, `resourceType`, `fhirVersion` |
| `outcome` | Required: `"success"`, `"partial-success"`, `"failure"`, or `"unknown"` |
| `issues` | Required array; use `[]` when there is nothing to report. Each entry: `{ stage, code, severity, description }` |
| `rating` | Optional integer 1-5 |
| `counterpartyReference` | Optional NPD reference to the other party, e.g. `"Organization/org-b"` |
| `counterpartyFpi` | Optional Federated Payer Identifier, when the counterparty is a payer |
| `endpointReference` | Optional NPD Endpoint record, e.g. `"Endpoint/endpoint-b"` |

Within an issue, `severity` is `"error"`, `"warning"`, or `"information"`.
`description` is optional but **required when `code` is `"other"`**. Allowed
`stage` and `code` values come from the
[issue vocabulary](README.md#proposed-issue-vocabulary).

Omit optional fields you do not know rather than sending invented or zero-filled
values.

### Reporting record-content problems

Some exchanges complete at the protocol level - the connection, authentication,
and FHIR processing all work - but the records that come back are wrong. Use
stage `record-content` for those, with one of these codes:

| Code | When to use it |
| --- | --- |
| `records-retired` | The patient is known to have data at the site, the site reports that it has no data for that patient, and the cause is known to be a data archival problem (records aged out of the live system, moved to cold storage, or lost in a system migration) rather than a matching or authorization failure |
| `record-conflation` | Records are returned for the patient, but they appear to belong to someone else: either another real patient, or a test/synthetic/demonstration patient left in the production dataset |

Guidance for `records-retired`:

- Only report this when the archival cause is actually known, for example the
  counterparty said so, or their documentation describes a retention window that
  covers the missing period. If you only know that expected data is missing and
  you do not know why, use `fhir-processing` / `unexpected-response` instead.
- An empty but technically valid response still counts. The exchange `outcome`
  will usually be `"partial-success"`, with `severity` of `"warning"` or
  `"error"` depending on whether the missing records blocked the use case.

Guidance for `record-conflation`:

- Case A, another patient's data: the returned records are internally consistent
  but do not match the patient you requested, suggesting a patient-matching or
  record-merge defect on the responder's side. This is a safety-relevant finding;
  use `severity: "error"`.
- Case B, test or fake patient data: the returned records look synthetic, for
  example well-known test fixtures or obvious placeholder content, indicating
  non-production data in a production response.
- Say which case applies in `description`, and whether you were able to detect
  the conflation before or only after the data was used.

The no-PII/PHI limit still applies in full. Describe the *shape* of the problem,
not the data: say "returned records are for a different patient than the one
requested" or "returned bundle contains well-known synthetic test-patient data",
never names, identifiers, dates of birth, record numbers, or clinical content
from either the correct or the incorrect patient.

```javascript
{
  "stage": "record-content",
  "code": "record-conflation",
  "severity": "error",
  "description": "Returned records are for a different patient than the one requested; detected during reconciliation before use."
}
```

## Limits

- Body must be no more than 256 KiB (`413` if exceeded)
- `description` capped at 1000 characters; at most 50 `issues` per report
- JSON only, no comments
- No PII/PHI, clinical payloads, credentials, or raw request/response bodies
- Timestamps must not be in the future, allowing five minutes of clock skew
- `endedAt` must not precede `startedAt`, and must be within the last thirty days
- `reportId` must be a version 4 UUID

## Example

```bash
curl -X POST https://directory.cms.gov/api/v1/interaction-reports \
  -H 'X-API-Key: <your key>' \
  -H 'Content-Type: application/json' \
  -d '{
    "schemaVersion": "1.0",
    "reportId": "<uuid-v4>",
    "reporterRole": "requester",
    "interaction": {
      "startedAt": "2026-12-01T10:00:00Z",
      "endedAt": "2026-12-01T10:00:05Z",
      "httpStatus": 200
    },
    "outcome": "success",
    "issues": []
  }'
```

A successful submission returns `201 Created` with a `Location` header and a
receipt echoing your `reportId`. An identical retry of the same `reportId`
returns `200 OK` with the original receipt; reusing it with different content
returns `409 Conflict`.

## Responses to handle

| Status | Meaning |
| --- | --- |
| `201 Created` | Report stored; receipt returned |
| `200 OK` | Identical retry, or a successful `GET` of your receipt |
| `400 Bad Request` | Malformed JSON, schema violation, or a timestamp rule failure |
| `401 Unauthorized` | Missing or invalid API key |
| `403 Forbidden` | Key not authorized to report for that organization |
| `404 Not Found` | Unknown `reportId`, or one belonging to another organization |
| `409 Conflict` | `reportId` reused with different content |
| `413 Content Too Large` | Body over 256 KiB |
| `429 Too Many Requests` | Rate limited; honor `Retry-After` and back off exponentially |

Errors use [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html) Problem
Details with `Content-Type: application/problem+json`, and never echo submitted
field values. See [Submission errors](README.md#submission-errors) for the full
table.
