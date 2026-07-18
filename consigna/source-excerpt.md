# FireCo Quote Automation - Discovery Excerpt

This is an anonymized excerpt based on a real discovery process. Names, systems, and example clients have been changed.

## Context

FireCo sells fire-safety equipment for small businesses, residential buildings, and private homes. The company operates across several regions. Each region has different operating companies, material codes, and prices.

Quote requests arrive in the CRM. Operations staff review the request and decide whether it can be quoted directly or should go to a commercial specialist.

The first automation target is **simple quote requests** for extinguishers and signage.

## Current Workflow

1. A new request appears in the CRM with status `Solicitud`.
2. An operator reads the request notes and attachments.
3. The operator decides whether the case is simple enough to quote.
4. If required data is missing, the operator emails or calls the client.
5. If the case is simple and complete, the operator calculates the equipment and signage needed.
6. The operator prepares a quote preview with line items.
7. A commercial user reviews the quote before it is sent.

FireCo does not want fully autonomous quote sending in version 1. The commercial team must approve each quote.

## Initial Regions

The first regions are:

- Madrid
- Cataluna
- Valencia
- Almeria

Each region can have different material codes and prices.

## What Should Not Be Automated In V1

Requests should be escalated to a commercial specialist if they match one of these categories:

- Parking garages or EV chargers
- Industrial sites or commercial kitchens
- Detection systems, pipes, BIEs, or suppression systems beyond extinguishers/signage
- Large accounts, retail chains, or clients with special commercial terms

Out-of-scope requests should not fail silently. They should be routed to review with a clear reason.

## Required Data

Minimum data for a quote:

- Contact email
- Client name
- Client type
- Region
- Request type
- Business type: small commercial premises, residential community, or private home

For installation quotes:

- If the client knows exact equipment counts, use those counts.
- If the client does not know equipment counts, infer from business type and size.
- If using size-based estimation, include a prominent disclaimer that the quote is an estimate subject to technical review.

Ignore placeholder emails such as `no@no.es`.

## Simple Calculation Rules

For a small commercial premises:

- 1 powder extinguisher 6kg for each 50 m2.
- 1 PVC 0.7 sign for each powder extinguisher 6kg.
- 1 CO2 extinguisher 2kg for the electrical panel by default.
- 1 CO2 0.7 sign for each CO2 extinguisher.

For a residential community:

- 1 powder extinguisher 6kg per floor.
- 1 PVC 0.7 sign for each powder extinguisher 6kg.
- 1 CO2 extinguisher 2kg for the electrical panel by default.
- If the building has an elevator, add 1 CO2 extinguisher 5kg.
- 1 CO2 0.7 sign for each CO2 extinguisher.

For a private home:

- If the request mentions parking or EV chargers, escalate to commercial review.
- Do not estimate from surface area for private homes in V1.
- If the client provides exact equipment counts, quote those items directly using the regional price table and add the matching signs.
- If exact equipment counts are not provided, classify as `needs_info` and ask what equipment they want or request a commercial follow-up.

## Desired V1

FireCo wants a small internal tool that:

- Receives a CRM request.
- Extracts useful fields from messy request comments.
- Classifies the request as `automatable`, `needs_info`, or `manual_review`.
- Shows evidence and reason codes.
- Generates a quote preview when the case is automatable.
- Shows a created quote preview, but does not send the quote to the client.
- Lets a commercial user review and approve the generated quote.

## Operational Concerns

The team is worried about:

- Wrong material codes by region.
- Missing or invalid client data.
- Automatically quoting risky cases.
- Sales users not trusting AI-generated decisions.
- Pricing changes over time.
- The system becoming a black box.

The first version should be auditable and conservative.
