# FireCo Quote Automation - Transcript Excerpt

This excerpt is anonymized and lightly edited for clarity. It is intended to preserve the business ambiguity of a real discovery conversation.

## Participants

- **Elena** - Operations lead at FireCo.
- **Mateo** - Internal systems contact.
- **Fluency** - Fluency Labs consultant.

## Excerpt

**Fluency:** When a new request comes into the CRM, what is the first thing someone does?

**Elena:** First we check if it is even quotable. A lot of requests look simple but are not. If it is a parking garage, an industrial warehouse, a commercial kitchen, or anything with detection or pipes, we do not want the AI to quote it. That should go to a commercial person.

**Fluency:** What would be a good first case for automation?

**Elena:** Easy quotes. Small shops, residential communities, maybe private homes if they are very clear. Extinguishers and signs. If the request is standard and we have enough data, the system can prepare the quote, but a person still approves before sending.

**Fluency:** What data do you always need?

**Elena:** Email, client name, region, and what they are asking for. For a shop, square meters help a lot. For a community, number of floors and whether there is an elevator. If they already know the exact equipment they want, that also helps.

**Fluency:** What happens when the data is missing?

**Elena:** Today someone emails or calls them. Ideally the system should send a form or at least prepare the message. But it should not invent. If we do not know the square meters, do not make up a number.

**Fluency:** For small shops, how do you calculate?

**Elena:** Simple rule: one 6kg powder extinguisher per 50 square meters, and one PVC sign per extinguisher. We usually add one CO2 for the electrical panel, with its sign. But if we are calculating from square meters, the quote must say it is an estimate and subject to technical review.

**Fluency:** For residential communities?

**Elena:** One powder extinguisher per floor, one sign per extinguisher, one CO2 for the electrical panel. If there is an elevator, add a 5kg CO2. Again, if the information is not clear, ask first.

**Mateo:** The quote format is not the hard part, but material codes change by region. Madrid, Cataluna, Valencia and Almeria do not all use the same codes. Please do not hardcode Madrid only. Also prices change, so the table should be configurable.

**Fluency:** What should the system write back?

**Mateo:** In version 1, I would create the quote as ready for review, not sent. The commercial person approves it. We also need to store the incoming CRM request and the generated quote, because if there is a mistake we need to audit what happened.

**Elena:** Exactly. If the sales team cannot see why the AI made a decision, they will not use it. I want to see: what data it extracted, what rule it applied, and why something was rejected.

**Fluency:** What would make you uncomfortable in v1?

**Elena:** Automatic sending. Quoting parking garages. Quoting big or weird projects. Or the system saying "done" when really it was missing half the data.

**Fluency:** If we had to ship a first version quickly, what would success look like?

**Elena:** It should separate the easy cases from the risky ones, ask for missing information, and prepare a quote preview for the easy cases. If the team can review it quickly and trust the explanation, that is already useful.
