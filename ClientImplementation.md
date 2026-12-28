# Client Implementation Guide

Either participant in a FHIR or Direct exchange can report how an endpoint
listed in the National Provider Directory worked. Each participant submits a
separate report describing what they observed.

See the [README](README.md) for the full proposal and
[Complete examples](CompleteExamples.md) for JSON request bodies.

Include successful exchanges in the normal reporting workflow. When the
goal was met without incident, use `"outcome": "success"` and `"issues": []`.
For a one-way Direct notice, a reply may be unnecessary. Judge success
against the intended task and the evidence available to your side. A
delivery receipt alone cannot establish human review. See the
[reporting roadmap](ReportingRoadmap.md) for planned evidence requirements.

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
| `proposedEndpointAddress` | Suggested public service URL or bare Direct address, when known |
| `missingEntity` | Object with a plain-text `name`, optional public `url`, and optional NPD `parentReference` |

Within an issue, `severity` is `"error"`, `"warning"`, or `"information"`.
`description` is optional but **required when `code` is `"other"`**. Allowed
`stage` and `code` values come from the
[issue vocabulary](npd_endpoint_connection_issue_vocabulary.md).

Omit optional fields you do not know rather than sending invented or zero-filled
values.

### Suggesting a directory correction

Use the [proposed correction fields](README.md#directory-corrections) to
suggest the actual endpoint address for an existing listing or to identify
a missing entity. For a missing entity with a known endpoint, supply its
`missingEntity.name` and either `endpointReference` or
`proposedEndpointAddress`. Keep the entity's public webpage in
`missingEntity.url` and its parent in `missingEntity.parentReference`.

See the examples for a [corrected endpoint](CompleteExamples.md#correcting-a-listed-endpoint-address),
a [missing Direct address](CompleteExamples.md#direct-address-missing-from-a-listed-practice),
and an [unlisted clinic](CompleteExamples.md#known-endpoint-for-an-unlisted-clinic).

## NPD endpoint connection issue vocabulary

Every reportable problem is cataloged in
[`npd_endpoint_connection_issue_vocabulary.json`](npd_endpoint_connection_issue_vocabulary.json), a machine-readable reference
you can load directly to drive a picker, a validator, or your own
documentation. Each entry carries the `stage` and `code` to send, when to use
it, what *not* to use it for, and the `severity` and `outcome` typically
reported alongside it.

| Stage | Codes | What it covers |
| --- | --- | --- |
| `directory-discovery` | `organization-not-found`, `endpoint-missing`, `directory-data-mismatch`, `endpoint_exists_but_entity_not_listed_in_directory` | Locating the counterparty or its endpoint in the NPD |
| `documentation` | `documentation-missing`, `documentation-unreachable`, `documentation-inaccurate` | The documentation needed to use the endpoint |
| `connection` | `dns-failure`, `tls-failure`, `connection-refused`, `timeout` | Transport-level failures reaching the endpoint |
| `authentication` | `credentials-rejected`, `token-endpoint-unreachable` | Establishing who the caller is |
| `authorization` | `insufficient-scope`, `organization-not-authorized`, `identity-unverifiable` | Caller identified, but the request was not permitted |
| `fhir-processing` | `unsupported-operation`, `unsupported-fhir-version`, `invalid-resource`, `unexpected-response` | Request or response could not be processed as expected |
| `direct-protocol` | [Direct codes by sender and recipient](npd_endpoint_connection_issue_vocabulary.md#direct-protocol) | Addressing, delivery, review, response, AI involvement, accountability, access and content |
| `record-content` | `records-retired`, `record-conflation` | Exchange worked, but the records returned are wrong |
| `service-operation` | `rate-limited`, `service-unavailable` | Reachable service that is not serving normally |
| `other` | `other` | Anything the vocabulary does not yet cover |

Pick the most specific code that matches what you actually observed. Use `other`
only when nothing fits, and explain in `description`. Reporting a problem does
not assign fault; a responder may correctly reject an unauthorized request.

To look up a single code:

```sh
jq '.stages[].problems[] | select(.code == "record-conflation")' npd_endpoint_connection_issue_vocabulary.json
```

### Direct protocol

Use the [Direct address model](DirectAddressModel.md) and the
[sender and recipient index](npd_endpoint_connection_issue_vocabulary.md#direct-protocol).
Each Direct entry in the catalog has a `messagePerspectives` list that a
picker can use to show sender or recipient reports. Keep that metadata in the
picker. The payload uses the same `reporterRole` as the rest of the exchange.
A requester can receive a reply and a responder can send one.

Choose the most specific observation for each distinct problem.

- Report `direct_delivery_unconfirmed` for a missing transport notification.
  If a reply was expected, use `direct_response_overdue` when a known deadline
  passed or `direct_expected_response_not_received` when no deadline is known.
  Omit both response codes when no answer was expected.
- Keep suspected and confirmed prioritization failures separate. An unanswered
  message alone cannot establish a missed priority, loss or improper disposal.
- Preserve the exact case of `AI_ERROR_` codes. Use them only for the four
  AI-specific issues. A team that cannot identify a responsible person can
  be reported with `direct_no_accountable_human` regardless of its use of AI.
- Use `direct_spam_sent` or `direct_spam_received` according to the direction
  of the unsolicited commercial message. Keep the content out of the report.

See [complete Direct examples](CompleteExamples.md#direct-message-feedback)
for an overdue acknowledgment, a missing CC, a failed AI handoff and a
misdirected message.

A Direct message can arrive successfully and still leave the recipient unable
to import the requested data. For example, a scanned PDF may be readable
while the required clinical fields are missing. See the
[structured data and document exchange guidance](npd_endpoint_connection_issue_vocabulary.md#direct-protocol)
and the [complete Direct report](CompleteExamples.md#direct-message-with-only-a-scanned-pdf).
Use `direct_unusable_attachment` for a damaged or unreadable file.

If the sender sees a successful send but the physician cannot see the new
data in the receiving EHR, use
[`direct_message_sent_but_not_accessible_to_physician`](npd_endpoint_connection_issue_vocabulary.md#physician-cannot-access-the-direct-message-in-the-ehr).
The physician may need help finding incoming messages, or the EHR may route
them to a different inbox. Report the access problem without assuming its cause.

### Record-content problems

These are worth calling out because the exchange *succeeds* technically - the
connection, authentication, and FHIR processing all work - and only the content
is wrong:

- **`records-retired`** - the patient is known to have data at the site, the
  site reports it has none, and the cause is known to be a data archive problem
  (aged out, moved to cold storage, lost in a migration). If expected data is
  missing and you do not know why, use `unexpected-response` instead.
- **`record-conflation`** - records come back, but they appear to belong to
  someone else: **case A**, another patient, which is a safety-relevant
  patient-matching or record-merge defect; or **case B**, a test, synthetic, or
  demonstration patient left in production data. Say which case applies in
  `description`.

The no-PII/PHI limit applies in full here. Describe the *shape* of the problem,
not the data: "returned records are for a different patient than the one
requested", never names, identifiers, dates of birth, record numbers, or
clinical content from either patient. See the
[record content guidance](npd_endpoint_connection_issue_vocabulary.md#record-content)
for examples of both issue codes.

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
