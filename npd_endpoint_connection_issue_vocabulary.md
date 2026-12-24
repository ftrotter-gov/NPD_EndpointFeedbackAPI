# NPD Endpoint Connection Issue Vocabulary

> [!IMPORTANT]
> This page is a **compiled view** of [`npd_endpoint_connection_issue_vocabulary.json`](npd_endpoint_connection_issue_vocabulary.json).
> Edit the JSON, then run `python3 compile_issue_vocabulary.py` from the repository root to regenerate this page.

**Document version** 0.2 · **Schema version** 1.0

Use this catalog to choose a stage and code for each problem in the issues array of an NPD Endpoint Feedback API report. Each entry explains when the code applies, when to choose a different code, and which severity and outcome reporters typically use.

## Find an issue

| Stage | Issue codes |
| --- | --- |
| [`directory-discovery`](#directory-discovery) | [`organization-not-found`](#organization-not-found-in-the-directory), [`endpoint-missing`](#no-endpoint-record-for-the-organization), [`directory-data-mismatch`](#directory-data-disagrees-with-reality), [`endpoint_exists_but_entity_not_listed_in_directory`](#known-endpoint-for-an-entity-missing-from-the-directory) |
| [`documentation`](#documentation) | [`documentation-missing`](#documentation-could-not-be-located), [`documentation-unreachable`](#known-documentation-address-could-not-be-accessed), [`documentation-inaccurate`](#documentation-does-not-match-actual-behavior) |
| [`connection`](#connection) | [`dns-failure`](#host-name-did-not-resolve), [`tls-failure`](#tls-negotiation-failed), [`connection-refused`](#connection-refused), [`timeout`](#connection-or-response-timed-out) |
| [`authentication`](#authentication) | [`credentials-rejected`](#presented-credentials-were-rejected), [`token-endpoint-unreachable`](#token-endpoint-could-not-be-reached) |
| [`authorization`](#authorization) | [`insufficient-scope`](#granted-scope-did-not-cover-the-request), [`organization-not-authorized`](#requesting-organization-not-authorized), [`identity-unverifiable`](#counterparty-identity-could-not-be-verified) |
| [`fhir-processing`](#fhir-processing) | [`unsupported-operation`](#operation-not-supported), [`unsupported-fhir-version`](#fhir-version-not-supported), [`invalid-resource`](#resource-failed-validation), [`unexpected-response`](#response-was-well-formed-but-not-what-the-exchange-required) |
| [`direct-protocol`](#direct-protocol) | [`structured-data-exchange-needed-only-document-provided`](#structured-data-was-needed-but-only-a-document-was-provided), [`direct_message_sent_but_not_accessible_to_physician`](#physician-cannot-access-the-direct-message-in-the-ehr), [`direct_address_exists_but_not_listed_in_directory`](#a-known-direct-address-is-missing-from-the-directory) |
| [`record-content`](#record-content) | [`records-retired`](#records-exist-but-were-archived-away), [`record-conflation`](#returned-records-appear-to-belong-to-someone-else) |
| [`service-operation`](#service-operation) | [`rate-limited`](#counterparty-throttled-the-reporter), [`service-unavailable`](#service-was-reachable-but-not-serving) |
| [`other`](#other) | [`other`](#problem-not-covered-by-any-listed-code) |

## How to report an issue

| Issue field | Meaning |
| --- | --- |
| `stage` | Required. The stage value from the entry below. |
| `code` | Required. The code value from the entry below. |
| `severity` | Required. One of error, warning, information. |
| `description` | Optional short explanation; required when code is "other". |

| Severity | Meaning |
| --- | --- |
| `error` | Blocked all or part of the exchange. |
| `warning` | A problem that did not block completion. |
| `information` | Context without an asserted impairment. |

- Each issue must use a stage and code that appear together in this catalog.
- The code "other" is allowed with any stage when no specific code fits.
- Use stage "other" when the stage itself is not covered by this catalog.
- When code is "other", description is required and must explain the issue.
- Choose the most specific supported observation; do not guess at causes you did not observe.
- Report what was observed. A reported problem does not establish fault: a responder may correctly reject an unauthorized request.
- description must never contain PII, PHI, clinical payloads, credentials, raw request or response bodies, or sensitive URLs.
- description is capped at 1000 characters, and a report carries at most 50 issues.

## Directory discovery

Problems locating the counterparty or its endpoint in the NPD before any contact is attempted.

### Organization not found in the directory

**Stage** `directory-discovery` · **Code** `organization-not-found`<br>
**Typical severity** `error` · **Typical outcome** `failure`

A search of the NPD did not return the organization you needed to reach.

> **When to use a different code**
>
> If you know an endpoint for the missing entity, use endpoint_exists_but_entity_not_listed_in_directory. For an incorrect existing record, use directory-data-mismatch.

Send counterpartyFpi when the counterparty is a payer and its FPI is known. The FPI stays resolvable even when the NPD record is the subject of the complaint.

### No endpoint record for the organization

**Stage** `directory-discovery` · **Code** `endpoint-missing`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The organization was found in the directory, but it has no Endpoint record for the service you needed.

> **When to use a different code**
>
> If there is evidence of a Direct address missing from the listing, use direct_address_exists_but_not_listed_in_directory. For an unreachable listed endpoint, use the connection stage.

### Directory data disagrees with reality

**Stage** `directory-discovery` · **Code** `directory-data-mismatch`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The directory record was found but its contents are wrong, stale, or contradict what the counterparty actually serves, such as a superseded URL or an incorrect organization detail.

For a wrong address, identify the listed record with endpointReference and give the proposed replacement in proposedEndpointAddress. Include counterpartyFpi when known for a payer.

### Known endpoint for an entity missing from the directory

**Stage** `directory-discovery` · **Code** `endpoint_exists_but_entity_not_listed_in_directory`<br>
**Typical severity** `warning` · **Typical outcome** `partial-success`

You know which provider, payer, organization, or sub-entity an endpoint serves, but you cannot find that entity in NPD. A clinic can be missing even when its parent health system is listed.

> **When to use a different code**
>
> Use organization-not-found if you cannot find the entity and have no known endpoint for it. If the entity is listed and only the service is missing, use endpoint-missing or direct_address_exists_but_not_listed_in_directory.

**Reporting guidance**

- Identify the service with endpointReference for a known NPD Endpoint record or proposedEndpointAddress for the actual service address.
- Give the missing entity’s public name in missingEntity.name. Use missingEntity.url for a public page identifying the entity when available.
- If a parent is listed, put its NPD reference in missingEntity.parentReference. Omit counterpartyReference when the counterparty itself is missing.
- Use error if the missing listing blocked the exchange.

**Example issue**

```json
{
  "stage": "directory-discovery",
  "code": "endpoint_exists_but_entity_not_listed_in_directory",
  "severity": "warning",
  "description": "The endpoint serves the East Clinic. NPD lists its parent health system but has no entry for the clinic."
}
```

[Back to the issue index](#find-an-issue)

## Documentation

Problems with the documentation needed to use the endpoint. Use description to say whether the problem affected API documentation, authentication instructions, or documentation-discovery instructions.

### Documentation could not be located

**Stage** `documentation` · **Code** `documentation-missing`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The documentation you needed does not appear to exist or cannot be found at all.

> **When to use a different code**
>
> Documentation whose address is known but cannot be fetched; use documentation-unreachable.

### Known documentation address could not be accessed

**Stage** `documentation` · **Code** `documentation-unreachable`<br>
**Typical severity** `error` · **Typical outcome** `failure`

You know where the documentation is published, but that address could not be accessed.

### Documentation does not match actual behavior

**Stage** `documentation` · **Code** `documentation-inaccurate`<br>
**Typical severity** `warning` · **Typical outcome** `partial-success`

Documentation was found and readable, but what it describes does not match how the endpoint actually behaves.

[Back to the issue index](#find-an-issue)

## Connection

Transport-level failures reaching the endpoint, before any FHIR semantics apply.

### Host name did not resolve

**Stage** `connection` · **Code** `dns-failure`<br>
**Typical severity** `error` · **Typical outcome** `failure`

DNS resolution for the endpoint host failed.

### TLS negotiation failed

**Stage** `connection` · **Code** `tls-failure`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The TLS handshake failed, for example an expired, untrusted, or mismatched certificate, or no mutually supported protocol or cipher.

Describe the class of failure; do not include certificate contents.

### Connection refused

**Stage** `connection` · **Code** `connection-refused`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The host resolved but actively refused the connection.

### Connection or response timed out

**Stage** `connection` · **Code** `timeout`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The attempt timed out while connecting or while waiting for a response.

> **When to use a different code**
>
> A response that arrived but was throttled; use rate-limited.

[Back to the issue index](#find-an-issue)

## Authentication

Failures establishing who the caller is.

### Presented credentials were rejected

**Stage** `authentication` · **Code** `credentials-rejected`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The endpoint rejected the credentials presented, typically with a 401.

> **When to use a different code**
>
> A caller that authenticated successfully but lacked permission; use the authorization stage.

Never include the credential, token, or any part of it in description.

### Token endpoint could not be reached

**Stage** `authentication` · **Code** `token-endpoint-unreachable`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The authorization or token endpoint required to obtain a credential could not be contacted.

[Back to the issue index](#find-an-issue)

## Authorization

The caller was identified, but the request was not permitted. A report here does not assert that the counterparty acted incorrectly; refusing an unauthorized request is correct behavior.

### Granted scope did not cover the request

**Stage** `authorization` · **Code** `insufficient-scope`<br>
**Typical severity** `error` · **Typical outcome** `failure`

Authentication succeeded but the granted scopes or permissions did not cover the attempted operation or resource.

### Requesting organization not authorized

**Stage** `authorization` · **Code** `organization-not-authorized`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The counterparty declined to serve the requesting organization, for example because no trust relationship or agreement is in place.

### Counterparty identity could not be verified

**Stage** `authorization` · **Code** `identity-unverifiable`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The identity asserted by the other side could not be verified to the reporter's satisfaction.

Commonly reported by a responder. counterpartyReference alone does not establish the authenticated identity of an incoming caller.

[Back to the issue index](#find-an-issue)

## FHIR processing

The exchange reached FHIR semantics, but the request or response could not be processed as expected.

### Operation not supported

**Stage** `fhir-processing` · **Code** `unsupported-operation`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The endpoint does not support the FHIR interaction or operation that was attempted.

### FHIR version not supported

**Stage** `fhir-processing` · **Code** `unsupported-fhir-version`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The FHIR release used or required by one side is not supported by the other.

Record the version attempted in interaction.fhirVersion when known.

### Resource failed validation

**Stage** `fhir-processing` · **Code** `invalid-resource`<br>
**Typical severity** `error` · **Typical outcome** `failure`

A resource sent or received did not validate: malformed, schema-invalid, or missing required elements.

Describe the defect; do not paste the resource.

### Response was well-formed but not what the exchange required

**Stage** `fhir-processing` · **Code** `unexpected-response`<br>
**Typical severity** `error` · **Typical outcome** `partial-success`

A response arrived and parsed, but did not contain what the exchange required, and the cause is not known to fall under a more specific code. This is the correct code for expected data that is simply missing for an unknown reason.

> **When to use a different code**
>
> Missing data whose cause is known to be archival, which is records-retired; or returned data belonging to the wrong patient, which is record-conflation.

[Back to the issue index](#find-an-issue)

## Direct protocol

Problems observed during an exchange over Direct Secure Messaging. For errors processing a FHIR request or response, use the fhir-processing stage.

### Structured data was needed but only a document was provided

**Stage** `direct-protocol` · **Code** `structured-data-exchange-needed-only-document-provided`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The recipient needed structured clinical data, but the Direct message contained only unstructured documents. Omit this issue if a document met the request or the sender also supplied the required structured data.

Check whether the receiving system can extract and validate the required clinical values from defined fields or entries. A searchable PDF may still require someone to read and retype the values. File metadata alone does not make the clinical content structured.

**Structured data exchange**

- HL7 FHIR resources or Bundles conforming to the applicable profile
- CDA or C-CDA documents with structured clinical entries
- HL7 v2 messages with clinical data in defined fields
- Data files conforming to an agreed schema
- PDFs with embedded structured clinical data that the receiving system extracts and validates

**Document exchange only**

- Scanned PDFs and page images
- PDFs without metadata or embedded structured clinical data
- Searchable, OCR’d, text-based, or tagged PDFs without structured clinical data
- Fax and eFax delivered as page images or PDFs
- Word documents, rich-text files, HTML reports, and free-text messages
- Spreadsheets without an agreed data schema
- Standards-based wrappers or packages containing only unstructured clinical documents

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "structured-data-exchange-needed-only-document-provided",
  "severity": "error",
  "description": "We requested structured clinical entries for import. The Direct message contained only a scanned PDF, so the import could not proceed."
}
```

### Physician cannot access the Direct message in the EHR

**Stage** `direct-protocol` · **Code** `direct_message_sent_but_not_accessible_to_physician`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The sending system indicates that the Direct message was sent successfully, but the receiving EHR does not show the new data to the intended physician. A sent status alone cannot confirm delivery or physician access.

The physician may need training on where to find incoming Direct messages. An EHR configuration issue could also route the message to an unexpected inbox or restrict access. Describe what the sender and physician observed and leave the cause open unless it has been verified.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_message_sent_but_not_accessible_to_physician",
  "severity": "error",
  "description": "The sending system showed the Direct message as sent. The physician checked the EHR inbox and chart but could not find the new data."
}
```

### A known Direct address is missing from the directory

**Stage** `direct-protocol` · **Code** `direct_address_exists_but_not_listed_in_directory`<br>
**Typical severity** `warning` · **Typical outcome** `partial-success`

The entity appears to have a Direct address, but the NPD listing does not include it. For example, the practice publishes a Direct address on its website and the directory lists only its FHIR endpoint.

> **When to use a different code**
>
> If the listing contains an incorrect address, use directory-data-mismatch. If you have no evidence that a Direct address exists, use endpoint-missing.

**Reporting guidance**

- Identify the listed entity with counterpartyReference or, for a payer, counterpartyFpi when known.
- If you know the public Direct address, put the bare address in proposedEndpointAddress. Omit it if you only know that an address exists. Do not invent an endpointReference.
- Use error if the missing address blocked the exchange.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_address_exists_but_not_listed_in_directory",
  "severity": "warning",
  "description": "The practice publishes a Direct address on its website, but its NPD listing omits it."
}
```

[Back to the issue index](#find-an-issue)

## Record content

The exchange completed at the protocol level - connection, authentication, and FHIR processing all worked - but the records that came back are wrong. These are content-correctness problems, not transport problems.

### Records exist but were archived away

**Stage** `record-content` · **Code** `records-retired`<br>
**Typical severity** `warning` · **Typical outcome** `partial-success`

The patient is known to have data at the site, the site reports that it has no data for that patient, and the cause is known to be a data archival problem: records aged out of the live system, were moved to cold storage, or were lost in a system migration.

> **When to use a different code**
>
> Missing data with an unknown cause, which is unexpected-response; a patient-matching failure; or a refusal to release data, which belongs to the authorization stage.

**Reporting guidance**

- Only report this when the archival cause is actually known, for example the counterparty said so, or its documentation describes a retention window covering the missing period.
- An empty but technically valid response still counts.
- Use severity error rather than warning when the missing records blocked the use case.

**Example issue**

```json
{
  "stage": "record-content",
  "code": "records-retired",
  "severity": "warning",
  "description": "Site confirmed the requested period predates its retention window and those records were moved to an offline archive."
}
```

### Returned records appear to belong to someone else

**Stage** `record-content` · **Code** `record-conflation`<br>
**Typical severity** `error` · **Typical outcome** `partial-success`

Records were returned for the patient, but they appear to belong to a different subject: either another real patient, or a test, synthetic, or demonstration patient left in the production dataset.

> **When to use a different code**
>
> A response that returned no records at all; see records-retired or unexpected-response.

**Cases**

- **Case A (another patient's data)** The returned records are internally consistent but do not match the patient requested, suggesting a patient-matching or record-merge defect on the responder's side. Safety-relevant; use severity error.
- **Case B (test or fake patient data)** The returned records look synthetic, for example well-known test fixtures or obvious placeholder content, indicating non-production data in a production response.

**Reporting guidance**

- Say which case applies in description.
- Say whether the conflation was detected before or only after the data was used.
- Describe the shape of the problem, not the data. The no-PII/PHI rule covers both the correct patient and the incorrectly returned one: no names, identifiers, dates of birth, record numbers, or clinical content.

**Example issue**

```json
{
  "stage": "record-content",
  "code": "record-conflation",
  "severity": "error",
  "description": "Returned records are for a different patient than the one requested; detected during reconciliation before use."
}
```

[Back to the issue index](#find-an-issue)

## Service operation

The service was reachable and understood the request, but operational conditions prevented normal service.

### Counterparty throttled the reporter

**Stage** `service-operation` · **Code** `rate-limited`<br>
**Typical severity** `warning` · **Typical outcome** `partial-success`

The counterparty throttled or rate-limited the reported exchange, typically with a 429.

> **When to use a different code**
>
> Throttling of this reporting API itself, which is a separate concern handled by the 429 submission error.

### Service was reachable but not serving

**Stage** `service-operation` · **Code** `service-unavailable`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The service responded as unavailable, for example a maintenance window or a 503.

> **When to use a different code**
>
> A host that could not be contacted at all; use the connection stage.

[Back to the issue index](#find-an-issue)

## Other

Escape hatch for problems the vocabulary does not yet cover.

### Problem not covered by any listed code

**Stage** `other` · **Code** `other`<br>
**Typical severity** `error` · **Typical outcome** `unknown` · **Description required**

No listed code fits the problem you observed. The code "other" may be paired with any stage; use stage "other" as well when the stage itself is not covered.

description is required for this code and should describe the observed behavior, still without PII, PHI, secrets, or raw payloads.

[Back to the issue index](#find-an-issue)

## Sources

- [ClientImplementation.md](ClientImplementation.md)
- [README.md#proposed-issue-vocabulary](README.md#proposed-issue-vocabulary)
