# Interaction reporting decisions and remaining work

The directory tells a sender which addresses to use. Feedback tells the
directory what happened when someone tried. A message can reach a clinician’s
mailbox while the team responsible for acting on it never sees it. A report
should let a reviewer distinguish an incorrect listing, a sending error, a
delivery problem and a breakdown in the receiving workflow.

## What clients can report today

The [report schema](clients/python/src/npd_feedback/interaction_report_schema.json),
[issue vocabulary](npd_endpoint_connection_issue_vocabulary.md) and examples
describe a proposal. Use the existing fields and codes until changes are
specified and supported by the receiving service.

- **Include ordinary successes.** Report successful interactions routinely.
  Use [`"outcome": "success"` with `"issues": []`](CompleteExamples.md#requester-reporting-a-success)
  when the intended task succeeded without incident. A successful exchange
  can also have a nonblocking issue. A rating is optional. A one-way notice
  can succeed without a reply.
- **Keep perspectives separate.** Each participant reports its own experience.
  Keep `reporterRole` tied to the exchange. For each Direct message use the
  [sender or recipient column](npd_endpoint_connection_issue_vocabulary.md#direct-protocol).
  The requester becomes a recipient when a reply arrives.
- **Check the applicable rule.** The [routing example](https://github.com/ftrotter-gov/npd_endpoint_types/blob/a9c42b5f2be1e7335d89ba41a290f345a54888d0/direct/README.md)
  shows unconditional and role-specific copies. A sender reports incorrect
  published requirements or a failed copy attempt. A recipient can report
  a verified omission. Having several roles to choose from is normal.
- **Keep observations narrow.** Transport confirmation, human acknowledgment,
  review, priority assignment and substantive response are separate events.
  An unreadable attachment differs from a readable document that lacks
  required structured data. The receiving team must be able to account for
  every message and provide human intervention, with or without automation.

## Agreed changes still to implement

### 1. Record how the report was produced

Distinguish a fully automated report, a problem suggested by a human and a
problem a human checked and confirmed. This describes the reporting process.
It is independent of the receiving mailbox’s use of AI, the exchange role,
the outcome and the severity of an issue.

Decide how to represent a report with no issues and one with several issues
reviewed by different people. A candidate design records report creation
once and human involvement separately for each issue. Preserve unknown
provenance for existing payloads. Test a machine-generated success, a
human-suggested observation and a mixed report. No field names or enum
values have been adopted for this change.

### 2. Give each complaint separate observation and confirmation codes

Apply this distinction across every stage. For each complaint, specify the
observable event, what exactly would confirm it, who or what can provide
that evidence, and what remains insufficient. A human can flag a suspicion.
A technical record can establish a fact automatically. Neither the choice
of reporter nor a severity value settles the evidence question.

The existing pair `direct_suspected_prioritization_failure` and
`direct_confirmed_prioritization_failure` is the starting point. Most
complaints still need a pair. The following examples guide that work.

| Observation | What a reviewer can confirm and how |
| --- | --- |
| A time-sensitive message appeared to wait too long. | Confirm a priority error from the receiving team’s verification or a recorded assignment that contradicts the applicable priority rule. Delay alone establishes no cause. |
| The expected transport notice never arrived. | For `direct_delivery_unconfirmed`, check the expected notice, elapsed window and local records. Confirming absence of the notice leaves delivery unknown. A failed copy needs separate evidence tied to that destination. |
| A required department appears to be missing. | Match the effective rule and selected role to the actual recipient list or sender confirmation. A visible header alone may be incomplete. Distinguish omission from a failed attempt. |
| The sender received no reply. | Establish that a reply was expected. Use `direct_expected_response_not_received` without a known deadline and `direct_response_overdue` after a verified deadline. Review and urgent acknowledgment require their own commitments and evidence. |
| A received message cannot be traced. | For `direct_lost_message`, the receiver confirms receipt and an unsuccessful search. For `direct_message_improperly_discarded`, verify an improper removal. Multiple required deliveries establish duplicate processing only if they generated redundant work. |

Keep supporting records local. Exclude patient identifiers, message text,
attachments, credentials and raw logs from feedback. Decide how to indicate
the evidence category and how a later confirmation relates to the original
observation without counting the problem twice.

### 3. Update the artifacts together

Inventory the [source catalog](npd_endpoint_connection_issue_vocabulary.json)
by stage, preserve existing code meanings and decide how to handle legacy
codes and the `other` fallback. Review the evidence requirements before
adding pairs. Then update the schema and client validation, regenerate the
[issue guide](compile_issue_vocabulary.py) and [standalone client](clients/python/tools/build_single_file.py),
and test both clients. Include clean successes, mixed evidence, insufficient
proof, legacy reports and examples from both sides of the exchange.

## Open decisions for Direct feedback

- **Routing context.** Decide how to identify the primary endpoint, selected
  PractitionerRole, rule revision and affected copy when a report has one
  `endpointReference`. Coordinate with the [directory implementation
  plan](https://github.com/ftrotter-gov/npd_endpoint_types/blob/a9c42b5f2be1e7335d89ba41a290f345a54888d0/direct/implementation-status.md). Reuse any available protocol
  and workflow context so an issue-free Direct success is recognizable.
- **Purpose and timing.** Decide whether to keep
  `direct_unsupported_communication_purpose` and which published policy can
  explicitly exclude a purpose. An absent use-case label proves nothing.
  `monitored` promises no turnaround time. Decide which facts about urgency,
  expected replies, coverage hours and delivery, acknowledgment, review and
  response times belong in the report. Define the starting event for each
  clock before comparing performance.
- **Interpretation.** Define coverage and how to account for retries, two
  sides of one exchange and partial reporting before calculating rates.
  Repeated patterns may warrant a review of mailbox monitoring. A single
  sender cannot establish that an address is unmonitored. Feedback alone
  should never automatically change a public listing.

## Deferred work

**Revisit AI disclosure after the CC work.** The [Direct model](DirectAddressModel.md)
proposes a yes/no declaration for any AI participation in message handling,
including prioritization using clinical context, suggestions and replies.
The endpoint declaration remains deferred. Missing information cannot
support `AI_ERROR_undisclosed_ai_involvement`. That finding requires an
explicit negative declaration and evidence of AI participation. The other
AI-specific issues cover loops, blocked human contact and failed escalation.
`direct_no_accountable_human` applies to every mailbox.

Before piloting automated message prioritization, review privacy, safety
and regulatory obligations for the intended use. Compare time to human
review against the actual departmental workflow, including missed urgent
messages, delayed routine messages, failed handoffs and silent losses.
Keep a human accountable and reachable. Message prioritization must never
remove a message from review.

**Schedule validation separately.** Reconcile UUID and FPI checks, ordinary
endpoint reference syntax, HTTP status handling, object types and unexpected
fields across validators. Test stage/code pairing and limits explicitly.
Generic JSON Schema validation alone does not enforce `x-stageCodes` or
`x-limits`.
