# A proposed model of how the NPD thinks about Direct addresses

Direct Secure Messaging is a healthcare communication protocol that uses email, encryption and digital certificates to securely exchange clinical information between healthcare participants. It is commonly used to transmit referrals, clinical summaries and other patient records. A practitioner may have multiple Direct addresses, typically associated with the different EHR systems they use, some of which they may be entirely unaware of. Receiving and personally monitoring incoming Direct messages is frequently outside the established workflow of practicing physicians, who rely on departmental staff to process incoming clinical correspondence. Regardless of the technology involved in processing these communications, ultimate accountability for receiving and handling messages must reside with a human, and human intervention must remain available.

1. **An individual practitioner can dictate required carbon copy (CC) relationships.** Direct addresses may have relationships with other Direct addresses that require senders to include additional recipients when communicating with the practitioner.

2. **CC requirements may be specific to a FHIR PractitionerRole.** Dr. Smith may require that communications directed to him in his role as a cardiologist at Very Good Clinic include the clinic's cardiology department, while communications directed to him in his role at Very Good Hospital require a different departmental recipient.

3. **The National Provider Directory will maintain a taxonomy of expected operational behaviors for Direct addresses.** Each Direct address will have one or more selected behaviors associated with it, describing how correspondents should expect communications sent to that address to be handled.

4. **Is AI used to triage messages received at this Direct address? Yes or no.** Any AI involvement in processing incoming communications, including suggesting actions, prioritizing messages or generating responses, constitutes an affirmative answer. The human responsible for operating the AI is accountable for its behavior.

5. **Every received message must be accounted for.** Automated prioritization may change the order in which messages receive human attention. It must never silently discard messages or indefinitely prevent their review.

6. **The NPD Endpoint Feedback API will accept operational feedback describing deviations from this model.** Participants may report circumstances in which the actual behavior of a Direct address deviates from its published characteristics, required addressing relationships or expected operational behaviors.

## Implementation status

The [directory proposal and examples](https://github.com/ftrotter-gov/npd_endpoint_types/blob/a9c42b5f2be1e7335d89ba41a290f345a54888d0/direct/README.md)
implement items 1–3 in an offline resolver. The AI declaration in item 4
is deferred until after the CC work. Item 5 describes the receiving
organization’s responsibility. The [Direct issue vocabulary](npd_endpoint_connection_issue_vocabulary.md#direct-protocol)
covers item 6. Participants should also report clean successes. The
[reporting roadmap](ReportingRoadmap.md) distinguishes human involvement
in preparing a report from AI involvement in handling a message.
