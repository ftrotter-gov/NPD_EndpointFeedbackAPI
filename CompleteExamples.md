# Complete examples

These JSON request bodies illustrate the proposed
[NPD Endpoint Feedback API](README.md). Each example shows one participant's
view of an attempted exchange.

- [Requester reporting a failure](#requester-reporting-a-failure)
- [Requester reporting a success](#requester-reporting-a-success)
- [Responder reporting the same exchange](#responder-reporting-the-same-exchange)
- [Pre-request discovery failure](#pre-request-discovery-failure)
- [Direct message feedback](#direct-message-feedback)
- [Direct message with only a scanned PDF](#direct-message-with-only-a-scanned-pdf)
- [Correcting a listed endpoint address](#correcting-a-listed-endpoint-address)
- [Direct address missing from a listed practice](#direct-address-missing-from-a-listed-practice)
- [Known endpoint for an unlisted clinic](#known-endpoint-for-an-unlisted-clinic)

To [submit a report](README.md#submission), copy the relevant example into
`report.json` and replace the sample values with your observations. Generate a
new UUIDv4 for each report and reuse it for [retries](README.md#retries-and-idempotency).
Use the actual interaction times. The [timestamp rules](README.md#timestamp-rules)
require `endedAt` to fall within the last 30 days.

See the [request body](README.md#request-body) for field definitions and the
[issue vocabulary](npd_endpoint_connection_issue_vocabulary.md) for valid
`stage` and `code` pairs.

The [directory correction fields](README.md#directory-corrections) are proposed
extensions. Check server support before submitting these reports.

## Requester reporting a failure

Entity A could not authenticate to entity B. The counterparty is a payer, so the
FPI is included alongside the directory reference.

```json
{
  "schemaVersion": "1.0",
  "reportId": "984fc279-674a-4f06-8a59-98135df762ca",
  "reporterRole": "requester",
  "counterpartyReference": "Organization/org-b",
  "counterpartyFpi": "13e068e1-cd54-5baa-b7e3-79761afe7afc",
  "endpointReference": "Endpoint/endpoint-b",
  "interaction": {
    "startedAt": "2026-10-29T14:00:00Z",
    "endedAt": "2026-10-29T14:00:02Z",
    "fhirVersion": "4.0.1",
    "operation": "search-type",
    "resourceType": "Organization",
    "httpMethod": "GET",
    "httpStatus": 401
  },
  "outcome": "failure",
  "rating": 2,
  "issues": [
    {
      "stage": "authentication",
      "code": "credentials-rejected",
      "severity": "error",
      "description": "The endpoint rejected the presented credentials."
    }
  ]
}
```

## Requester reporting a success

Entity A completed the exchange without observing any issues. It reports
`"outcome": "success"` with an empty `issues` array. The `rating` is optional.

```json
{
  "schemaVersion": "1.0",
  "reportId": "0f1f0e6c-2a44-4b63-9a7e-6f1a2c3d4e5f",
  "reporterRole": "requester",
  "counterpartyReference": "Organization/org-b",
  "counterpartyFpi": "13e068e1-cd54-5baa-b7e3-79761afe7afc",
  "endpointReference": "Endpoint/endpoint-b",
  "interaction": {
    "startedAt": "2026-10-29T15:10:00Z",
    "endedAt": "2026-10-29T15:10:01Z",
    "fhirVersion": "4.0.1",
    "operation": "search-type",
    "resourceType": "Organization",
    "httpMethod": "GET",
    "httpStatus": 200
  },
  "outcome": "success",
  "rating": 5,
  "issues": []
}
```

## Responder reporting the same exchange

Entity B reports the [same 401 response that A reported as a failure](#requester-reporting-a-failure).
B sets `reporterRole` to `"responder"`, identifies A as the counterparty, and
references its own endpoint because that is the service A contacted. NPD
identifies B from its API key. B correctly rejected the credentials, so it
reports `"outcome": "success"` with an informational issue.

```json
{
  "schemaVersion": "1.0",
  "reportId": "c3a7b1e2-5d48-4f90-8c21-7b6e9d0a4f33",
  "reporterRole": "responder",
  "counterpartyReference": "Organization/org-a",
  "endpointReference": "Endpoint/endpoint-b",
  "interaction": {
    "startedAt": "2026-10-29T14:00:00Z",
    "endedAt": "2026-10-29T14:00:02Z",
    "fhirVersion": "4.0.1",
    "operation": "search-type",
    "resourceType": "Organization",
    "httpMethod": "GET",
    "httpStatus": 401
  },
  "outcome": "success",
  "issues": [
    {
      "stage": "authentication",
      "code": "credentials-rejected",
      "severity": "information",
      "description": "Presented credentials were not recognized, so the request was rejected as designed."
    }
  ]
}
```

The two reports have different outcomes because each side reports whether it
achieved its own goal. NPD stores both reports without assigning fault.

## Pre-request discovery failure

No HTTP request was ever attempted, so `httpMethod` and `httpStatus` are
omitted rather than zero-filled, as is `endpointReference`, because no endpoint
record was found. The FPI still identifies which payer was sought even though
the directory lookup failed.

```json
{
  "schemaVersion": "1.0",
  "reportId": "7b2d9c40-8e13-4a55-b6f7-1c2d3e4f5a6b",
  "reporterRole": "requester",
  "counterpartyFpi": "5e4c4d18-0725-58ce-9477-d8482ea11016",
  "interaction": {
    "startedAt": "2026-10-29T16:20:00Z",
    "endedAt": "2026-10-29T16:20:00Z"
  },
  "outcome": "failure",
  "issues": [
    {
      "stage": "directory-discovery",
      "code": "endpoint-missing",
      "severity": "error",
      "description": "The organization was located but no active endpoint record was published."
    }
  ]
}
```

## Direct message feedback

These are independent reports with synthetic values. Each links to a complete
JSON file included with both Python clients. Check server support before
submitting any proposed code.

| Sender reports | Recipient reports |
| --- | --- |
| [Urgent request](clients/python/src/npd_feedback/examples/direct-urgent-request.json) — The promised human acknowledgment is overdue. The sender suspects a priority error and requests review. | [Required CC omitted](clients/python/src/npd_feedback/examples/direct-required-cc.json) — The recipient confirmed that the sender omitted the required department. |
| [Failed AI handoff](clients/python/src/npd_feedback/examples/direct-ai-handoff.json) — An AI repeats a completed step and blocks the path to a person. | [Misdirected communication](clients/python/src/npd_feedback/examples/direct-misdirected.json) — The recipient identifies a routing mistake without including the message content. |

The [Direct catalog](npd_endpoint_connection_issue_vocabulary.md#direct-protocol)
also includes an example issue for every code. Use separate issue entries
when the same interaction has more than one independently observed problem.

## Direct message with only a scanned PDF

Entity A requested structured clinical entries from entity B over Direct.
The message arrived, but the scanned PDF was the only attachment. A reports
`failure` because it could not import the required data. No FHIR operation
or HTTP request was involved in this exchange.

See the [Direct protocol guidance](npd_endpoint_connection_issue_vocabulary.md#direct-protocol)
for examples of documents that carry structured clinical data.

```json
{
  "schemaVersion": "1.0",
  "reportId": "21f4be89-67a4-4b92-bd2c-99def3ac2c09",
  "reporterRole": "requester",
  "counterpartyReference": "Organization/org-b",
  "endpointReference": "Endpoint/direct-b",
  "interaction": {
    "startedAt": "2026-12-09T17:00:00Z",
    "endedAt": "2026-12-09T17:05:00Z"
  },
  "outcome": "failure",
  "issues": [
    {
      "stage": "direct-protocol",
      "code": "structured-data-exchange-needed-only-document-provided",
      "severity": "error",
      "description": "We requested structured clinical entries for import. The Direct message contained only a scanned PDF, so the import could not proceed."
    }
  ]
}
```

## Correcting a listed endpoint address

The requester found the payer and its Endpoint record. The published address
was stale, but the requester completed the exchange using the address on the
payer's website. The report identifies the record to review and supplies
the proposed replacement separately.

```json
{
  "schemaVersion": "1.0",
  "reportId": "98a9aad6-3d2b-44c8-a5fc-48657c42b0d3",
  "reporterRole": "requester",
  "counterpartyReference": "Organization/example-payer",
  "endpointReference": "Endpoint/old-payer-api",
  "proposedEndpointAddress": "https://api.example.org/fhir",
  "interaction": {
    "startedAt": "2026-12-22T14:00:00Z",
    "endedAt": "2026-12-22T14:00:04Z"
  },
  "outcome": "partial-success",
  "issues": [
    {
      "stage": "directory-discovery",
      "code": "directory-data-mismatch",
      "severity": "warning",
      "description": "The listed address is out of date. The payer publishes the working service URL."
    }
  ]
}
```

## Direct address missing from a listed practice

The practice is listed. The requester found the Direct address on the practice
website and used it to complete the exchange. There is no NPD Endpoint record
for that address, so the requester omits `endpointReference`. If the requester
only knows that a Direct address exists, omit `proposedEndpointAddress` too.

```json
{
  "schemaVersion": "1.0",
  "reportId": "445d65d0-bd54-47bd-ba96-b55890a542c3",
  "reporterRole": "requester",
  "counterpartyReference": "Organization/example-practice",
  "proposedEndpointAddress": "referrals@direct.example.org",
  "interaction": {
    "startedAt": "2026-12-22T14:00:00Z",
    "endedAt": "2026-12-22T14:00:04Z"
  },
  "outcome": "partial-success",
  "issues": [
    {
      "stage": "direct-protocol",
      "code": "direct_address_exists_but_not_listed_in_directory",
      "severity": "warning",
      "description": "The practice publishes a Direct address on its website, but its NPD listing omits it."
    }
  ]
}
```

## Known endpoint for an unlisted clinic

The requester knows the clinic's endpoint and has a public webpage identifying
the clinic. Only the parent health system appears in NPD. The requester
puts its reference in `missingEntity.parentReference` and omits
`counterpartyReference`. For a standalone entity or an unknown parent, omit
`parentReference`. If NPD already lists the endpoint, its `endpointReference`
can identify the service even when the address is unavailable.

```json
{
  "schemaVersion": "1.0",
  "reportId": "68e16d26-38a2-4c12-afc4-97c2737fdb24",
  "reporterRole": "requester",
  "proposedEndpointAddress": "https://api.example.org/east/fhir",
  "missingEntity": {
    "name": "Example Health East Clinic",
    "url": "https://www.example.org/locations/east",
    "parentReference": "Organization/example-health"
  },
  "interaction": {
    "startedAt": "2026-12-22T14:00:00Z",
    "endedAt": "2026-12-22T14:00:04Z"
  },
  "outcome": "partial-success",
  "issues": [
    {
      "stage": "directory-discovery",
      "code": "endpoint_exists_but_entity_not_listed_in_directory",
      "severity": "warning",
      "description": "The endpoint serves the East Clinic. NPD lists its parent health system but has no entry for the clinic."
    }
  ]
}
```
