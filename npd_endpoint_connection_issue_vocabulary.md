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
| [`direct-protocol`](#direct-protocol) | [Browse Direct issues by sender and recipient](#direct-protocol) |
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

Report what happened when addressing, sending, receiving or handling a Direct message. Use the [Direct address model](DirectAddressModel.md) to interpret CC rules, published behaviors and human accountability. For errors processing a FHIR request or response, use the fhir-processing stage.

| Sender reports | Recipient reports |
| --- | --- |
| [Incorrect CC requirements](#incorrect-cc-requirements) | [Required CC omitted](#required-cc-omitted) |
| [Required CC delivery failed](#required-cc-delivery-failed) | [Spam received](#spam-received) |
| [Spam sent](#spam-sent) | [Physician cannot access the Direct message in the EHR](#physician-cannot-access-the-direct-message-in-the-ehr) |
| [Delivery unconfirmed](#delivery-unconfirmed) | [Structured data was needed but only a document was provided](#structured-data-was-needed-but-only-a-document-was-provided) |
| [Urgent message acknowledgment overdue](#urgent-message-acknowledgment-overdue) | [Misdirected communication](#misdirected-communication) |
| [Suspected prioritization failure](#suspected-prioritization-failure) | [Unsupported communication purpose](#unsupported-communication-purpose) |
| [Confirmed prioritization failure](#confirmed-prioritization-failure) | [Unusable attachment](#unusable-attachment) |
| [Response overdue](#response-overdue) |  |
| [Expected response not received](#expected-response-not-received) |  |
| [Message review overdue](#message-review-overdue) |  |
| [AI_ERROR — Trapped in an automated response loop](#ai_error--trapped-in-an-automated-response-loop) |  |
| [AI_ERROR — Unable to reach a human](#ai_error--unable-to-reach-a-human) |  |
| [AI_ERROR — Escalation failure](#ai_error--escalation-failure) |  |
| [Lost message](#lost-message) |  |
| [Duplicate processing](#duplicate-processing) |  |
| [AI_ERROR — Undisclosed AI involvement](#ai_error--undisclosed-ai-involvement) |  |
| [Incorrect operational behavior classification](#incorrect-operational-behavior-classification) |  |
| [Message improperly discarded](#message-improperly-discarded) |  |
| [No accountable human](#no-accountable-human) |  |
| [A known Direct address is missing from the directory](#a-known-direct-address-is-missing-from-the-directory) |  |
| [Physician cannot access the Direct message in the EHR](#physician-cannot-access-the-direct-message-in-the-ehr) |  |

- Choose a column for the message at issue. A requester receiving a reply is the recipient of that message. Keep `reporterRole` tied to the exchange. The catalog’s `messagePerspectives` helps select a code and stays out of the report.
- Distinguish transport confirmation, human acknowledgment, review and response. A receipt cannot show that anyone read or acted on the message. Some messages need no reply.
- Use `AI_ERROR_` codes only with evidence that AI was involved in the reported behavior. A directory disclosure by itself cannot establish that AI caused an error.
- Report individual observations. The NPD can assess patterns suggesting an unmonitored address over time. Keep message contents, identifiers and attachments out of reports.

### Incorrect CC requirements

**Stage** `direct-protocol` · **Code** `direct_incorrect_cc_requirements`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The NPD lists the wrong required copy recipients for this practitioner or the selected FHIR PractitionerRole. Identify which published requirement is incorrect.

> **When to use a different code**
>
> Use the omitted copy or failed copy code when the published requirement was correct. Selecting a role when a practitioner has several roles is part of discovery.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_incorrect_cc_requirements",
  "severity": "error",
  "description": "The practice confirmed that the NPD requires a copy to the wrong department for the selected role."
}
```

### Required CC omitted

**Stage** `direct-protocol` · **Code** `direct_required_copy_omitted`<br>
**Typical severity** `error` · **Typical outcome** `partial-success`

The recipient verified that the sender omitted a copy required by the applicable practitioner or PractitionerRole rule.

> **When to use a different code**
>
> A failed delivery attempt has its own code. An address missing from a visible header alone may be insufficient to establish omission.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_required_copy_omitted",
  "severity": "error",
  "description": "We received the message and the sender confirmed that the required departmental copy was omitted."
}
```

### Required CC delivery failed

**Stage** `direct-protocol` · **Code** `direct_required_copy_failed`<br>
**Typical severity** `error` · **Typical outcome** `partial-success`

The sender attempted a required copy and received evidence that delivery to that address failed. Identify the affected endpoint when known.

> **When to use a different code**
>
> Use delivery unconfirmed if no final status arrived. An omitted address belongs under required CC omitted.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_required_copy_failed",
  "severity": "error",
  "description": "The primary address received the message. The required departmental copy returned a delivery failure."
}
```

### Spam sent

**Stage** `direct-protocol` · **Code** `direct_spam_sent`<br>
**Typical severity** `warning` · **Typical outcome** `unknown`

The sender discovered that its Direct address sent an unsolicited commercial message.

> **When to use a different code**
>
> Use spam received when reporting an incoming solicitation. An ordinary routing mistake belongs under misdirected communication.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_spam_sent",
  "severity": "warning",
  "description": "Our outgoing log shows that our Direct address sent an unsolicited commercial message."
}
```

### Spam received

**Stage** `direct-protocol` · **Code** `direct_spam_received`<br>
**Typical severity** `warning` · **Typical outcome** `unknown`

The recipient received an unsolicited commercial message at a Direct address.

> **When to use a different code**
>
> Use misdirected communication for a message intended for another recipient. An unsolicited clinical notification alone does not establish spam.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_spam_received",
  "severity": "warning",
  "description": "We received an unsolicited commercial solicitation at this address."
}
```

### Delivery unconfirmed

**Stage** `direct-protocol` · **Code** `direct_delivery_unconfirmed`<br>
**Typical severity** `warning` · **Typical outcome** `unknown`

The expected protocol notification did not arrive within the applicable window, leaving delivery to this address unknown.

> **When to use a different code**
>
> A delivery failure notice establishes a different outcome. For confirmed delivery followed by silence, check whether a reply was expected.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_delivery_unconfirmed",
  "severity": "warning",
  "description": "We requested final delivery confirmation and received neither confirmation nor a failure notice within the expected period."
}
```

### Urgent message acknowledgment overdue

**Stage** `direct-protocol` · **Code** `direct_urgent_acknowledgment_overdue`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The sender marked the message urgent and the applicable deadline for the promised acknowledgment passed. Check coverage hours and when the clock starts.

> **When to use a different code**
>
> A delivery receipt alone cannot satisfy a promise of human acknowledgment. Use response overdue for a missed deadline to answer the request.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_urgent_acknowledgment_overdue",
  "severity": "error",
  "description": "We marked the request urgent. Only an automated receipt arrived before the deadline for human acknowledgment."
}
```

### Suspected prioritization failure

**Stage** `direct-protocol` · **Code** `direct_suspected_prioritization_failure`<br>
**Typical severity** `information` · **Typical outcome** `unknown`

The sender believes the message warranted faster attention but lacks confirmation of the priority assigned. Keep this observation separate from confirmed failures.

> **When to use a different code**
>
> Use confirmed prioritization failure when the recipient or reliable records verify the error. Report a known missed deadline separately.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_suspected_prioritization_failure",
  "severity": "information",
  "description": "We believe the message warranted faster attention and request a review of the priority it received."
}
```

### Confirmed prioritization failure

**Stage** `direct-protocol` · **Code** `direct_confirmed_prioritization_failure`<br>
**Typical severity** `error` · **Typical outcome** `partial-success`

The sender has confirmation from the receiving organization or other reliable evidence that it assigned the wrong priority.

> **When to use a different code**
>
> A delay or an AI disclosure alone cannot establish a priority error. Use suspected prioritization failure when evidence is incomplete.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_confirmed_prioritization_failure",
  "severity": "error",
  "description": "The department confirmed that the message met its urgent criteria but remained in the routine queue."
}
```

### Response overdue

**Stage** `direct-protocol` · **Code** `direct_response_overdue`<br>
**Typical severity** `error` · **Typical outcome** `failure`

A published or agreed deadline for a substantive response passed without a qualifying reply or disposition.

> **When to use a different code**
>
> Exclude one-way notices and informational copies. If a reply was expected but no deadline can be verified, use expected response not received.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_response_overdue",
  "severity": "error",
  "description": "The department acknowledged the request but the agreed response period ended without an answer."
}
```

### Expected response not received

**Stage** `direct-protocol` · **Code** `direct_expected_response_not_received`<br>
**Typical severity** `information` · **Typical outcome** `unknown`

The exchange reasonably called for a reply and the sender ended the attempt without receiving one. No specific response deadline is known.

> **When to use a different code**
>
> Exclude communications for which silence is appropriate. Use response overdue for a missed deadline and delivery unconfirmed for a missing transport notification.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_expected_response_not_received",
  "severity": "information",
  "description": "We requested a reply and received none before we stopped waiting. No response deadline was published."
}
```

### Message review overdue

**Stage** `direct-protocol` · **Code** `direct_review_overdue`<br>
**Typical severity** `error` · **Typical outcome** `partial-success`

The sender has evidence that the message remained unread past the applicable review deadline.

> **When to use a different code**
>
> A missing reply cannot establish that a message remained unread. Use response overdue if review occurred on time but the reply was late.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_review_overdue",
  "severity": "error",
  "description": "The department confirmed that nobody reviewed the message within the promised review period."
}
```

### AI_ERROR — Trapped in an automated response loop

**Stage** `direct-protocol` · **Code** `AI_ERROR_automated_response_loop`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The sender encountered an AI that repeatedly requested a completed step and prevented the exchange from progressing.

> **When to use a different code**
>
> One automated receipt, a legitimate clarification or repetition without evidence of AI involvement is insufficient.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "AI_ERROR_automated_response_loop",
  "severity": "error",
  "description": "The AI repeatedly requested the same completed step and prevented us from finishing the exchange."
}
```

### AI_ERROR — Unable to reach a human

**Stage** `direct-protocol` · **Code** `AI_ERROR_unable_to_reach_human`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The sender tried to contact a person and the AI blocked the handoff or returned the sender to automated intake.

> **When to use a different code**
>
> Use no accountable human when the organization cannot identify anyone responsible. A handoff still within its promised window is pending.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "AI_ERROR_unable_to_reach_human",
  "severity": "error",
  "description": "We followed the instructions to reach a person, but the AI repeatedly returned us to automated intake."
}
```

### AI_ERROR — Escalation failure

**Stage** `direct-protocol` · **Code** `AI_ERROR_escalation_failed`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The sender has evidence that an AI responsible for escalation failed to act when the published escalation criteria were met.

> **When to use a different code**
>
> Silence alone cannot establish that an internal escalation failed or that AI was involved.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "AI_ERROR_escalation_failed",
  "severity": "error",
  "description": "The department confirmed that its AI failed to alert the designated backup when the escalation deadline passed."
}
```

### Lost message

**Stage** `direct-protocol` · **Code** `direct_lost_message`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The receiving organization confirmed receipt but cannot account for the message after checking its records.

> **When to use a different code**
>
> An unanswered message or missing delivery confirmation alone cannot establish loss. Use message improperly discarded for a verified improper removal.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_lost_message",
  "severity": "error",
  "description": "The department confirmed receipt but could find no work item, transfer or disposition for the message."
}
```

### Duplicate processing

**Stage** `direct-protocol` · **Code** `direct_duplicate_processing`<br>
**Typical severity** `warning` · **Typical outcome** `success`

The sender verified that one request triggered redundant or conflicting work, for example when the individual and the department acted independently.

> **When to use a different code**
>
> Delivery to multiple required addresses is expected. Check for duplicate actions on the same request.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_duplicate_processing",
  "severity": "warning",
  "description": "The practice confirmed that both the personal and departmental copies triggered separate processing of one referral."
}
```

### AI_ERROR — Undisclosed AI involvement

**Stage** `direct-protocol` · **Code** `AI_ERROR_undisclosed_ai_involvement`<br>
**Typical severity** `warning` · **Typical outcome** `success`

The listing says no AI is used, but the sender has evidence of AI participation in handling the message. This includes prioritizing, suggesting actions or generating replies under human supervision.

> **When to use a different code**
>
> An ordinary automatic reply, a suspicion based on writing style or a missing disclosure alone does not establish a false declaration.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "AI_ERROR_undisclosed_ai_involvement",
  "severity": "warning",
  "description": "The listing says no AI is used. The department confirmed that AI helps prioritize incoming messages."
}
```

### Incorrect operational behavior classification

**Stage** `direct-protocol` · **Code** `direct_incorrect_operational_behavior_classification`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The sender verified that the published classification misrepresents how the address operates. Identify the specific classification at issue.

> **When to use a different code**
>
> Use the specific CC or AI disclosure code when applicable. An isolated late reply alone does not establish a wrong classification.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_incorrect_operational_behavior_classification",
  "severity": "error",
  "description": "The address is listed for two-way referral requests. The department confirmed it only distributes notices."
}
```

### Message improperly discarded

**Stage** `direct-protocol` · **Code** `direct_message_improperly_discarded`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The sender has confirmation that a received message was deleted, suppressed or removed from review improperly.

> **When to use a different code**
>
> Use lost message when the disposition is unknown. Exclude monitored quarantine and duplicate copies linked to an active request.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_message_improperly_discarded",
  "severity": "error",
  "description": "The department confirmed that the message was removed from the work queue without the required review."
}
```

### No accountable human

**Stage** `direct-protocol` · **Code** `direct_no_accountable_human`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The receiving organization cannot identify a person responsible for handling messages at the address. This applies whether or not it uses AI.

> **When to use a different code**
>
> A delayed reply, refusal to share a staff member’s name or a failed handoff alone does not establish missing accountability.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_no_accountable_human",
  "severity": "error",
  "description": "The organization confirmed that nobody was assigned responsibility for the inbox."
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

### Misdirected communication

**Stage** `direct-protocol` · **Code** `direct_misdirected_communication`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The recipient received a message intended for a different practitioner, organization or practitioner role. Handle potential misdelivery through the local privacy process and keep identifying details out of the report.

> **When to use a different code**
>
> A message addressed to the correct recipient for an explicitly excluded purpose belongs under unsupported communication purpose.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_misdirected_communication",
  "severity": "error",
  "description": "The message reached this department but was intended for another practice."
}
```

### Unsupported communication purpose

**Stage** `direct-protocol` · **Code** `direct_unsupported_communication_purpose`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The recipient received a communication for a purpose explicitly excluded by the published behavior of this address.

> **When to use a different code**
>
> An unpublished preference is insufficient. Use misdirected communication if the sender intended another recipient.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_unsupported_communication_purpose",
  "severity": "error",
  "description": "We received a referral request at an address whose published rules explicitly exclude referrals."
}
```

### Unusable attachment

**Stage** `direct-protocol` · **Code** `direct_unusable_attachment`<br>
**Typical severity** `error` · **Typical outcome** `failure`

The recipient could not open, read or use the attachment because the file was corrupt or otherwise unusable.

> **When to use a different code**
>
> Use structured-data-exchange-needed-only-document-provided when the document is readable but lacks the structured clinical data required for the exchange.

**Example issue**

```json
{
  "stage": "direct-protocol",
  "code": "direct_unusable_attachment",
  "severity": "error",
  "description": "We received the message but could not open the damaged attachment."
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
- [DirectAddressModel.md](DirectAddressModel.md)
