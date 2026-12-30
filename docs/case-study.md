# Case study (ongoing): from outsourcing to governing AI in a dental clinic

> This is the business story behind the code in this repository. The repository is the runnable, synthetic replica of the data platform described in stage 6; the numbers below come from the real clinic. For how the platform is built, read the [README](../README.md) and the [design decisions](decisions.md).

**Role:** founder, clinical director, administrator and practising dentist · **Setting:** 2-chair outpatient
dental clinic, southern Chile · **Period:** 2023 → present · **Tools:** EHR REST API (OAuth2), SQLite, Python,
WhatsApp AI agent, CRM data, AI-assisted development (Claude Code)

## Six operating models in three years
| Stage | Who handled patient acquisition and messages | AI in the clinic |
|---|---|---|
| 1. Founding (2023) | Me and a partner, no staff | No |
| 2. Receptionist | One receptionist — who then left | No |
| 3. In-house aesthetic ads | Me: ran the ads and answered every message | No |
| 4. First agency | Agency: ads · me: CRM and messages | No |
| 5. Agency with AI (2025–26) | Agency: ads, CRM and AI chatbot | Yes — first time, but a vendor black box |
| 6. **Clinic-governed AI** (in progress) | Ads in-house with AI support · AI agent configured to book into the EHR, in soft launch · admin staff step in when the AI escalates | Yes — being configured, measured and owned by the clinic; answering patients on the aesthetics line only |

Stage 5 doubled booked appointments, but only 37 % of agency-booked first visits showed up (vs 66 %
clinic-booked), marketing reached 18.6 % of revenue, and the chatbot's logic lived outside the CRM the
clinic paid for. **Lesson: without owned data, written rules and measurement, you cannot evaluate or fix an
AI system.** Stage 6 is built on that lesson.

## My role: the same loop in every area
**Detect → measure → decide (hire / buy / build / cut) → implement → measure again.**
- **Cut:** ended the agency after showing its fee cost 1.57× the media spend.
- **Buy, not build:** chose an AI agent vendor with write access to the EHR, and kept my own integration read-only.
- **Hire + build:** created an admin role whose incentives are measured automatically from the EHR every day.
- **Build:** pseudonymised data foundation, service-catalogue redesign, monthly close, consent templates.
- **Clinical rules for the AI:** red-flag symptoms routed to emergency care, human escalation, AI disclosure.

## What I built in stage 6
1. **Pseudonymised data foundation** — 38 months of legacy EHR data rescued before migration; EHR, bank, card
   payments, tax records, CRM and the AI agent in one database where a patient is only a salted hash (no patient
   names, IDs, contact details or message text). Reconciled to the bank within 0.1 %; feeds a weekly pulse, monthly close and BI dashboard.
2. **EHR migration and API integration** — read-only OAuth2 client; mapped all 34 endpoints and documented
   what the vendor API cannot do, which reshaped the roadmap.
3. **Vendor chatbot audit on 22,626 patient messages** (anonymised first) — it advertised 26 opening hours a
   week instead of 44, hiding 41 % of capacity; the top first question ("where are you?") was missing from ads.
4. **Scheduling redesign** — cold-lead attendance fell from 66 % (booked <24 h) to 26 % (>7 days); the new
   admin workflow holds 80–87 % across all lead times.
5. **AI patient-messaging agent** — spec, knowledge base, escalation rules, clinical red flags, and a pre-AI
   baseline captured for the dental line. Soft launch with patients on the aesthetics line; dental line still in closed testing.
6. **Service catalogue** — 778 items to ~190, exposing pricing errors worth ~1.5 % of annual revenue.
7. **Compliance by design** — 40 informed-consent templates from one regulatory spec (pending legal review);
   data-flow mapping for Chile's data-protection law (Law 21.719).

## Where this repository fits
| In the story | In the code |
|---|---|
| Pseudonymised data foundation | [`pipeline/common.py`](../pipeline/common.py), [`pipeline/schema.sql`](../pipeline/schema.sql) |
| Controls before reports | [`pipeline/validate.py`](../pipeline/validate.py), [decision 6](decisions.md) |
| EHR migration without double counting | `in_series` flag and cut-over date, [decision 3](decisions.md) |
| Attendance by who booked and how far ahead | [`pipeline/views.sql`](../pipeline/views.sql), [`dashboard/build.py`](../dashboard/build.py) |
| Weekly pulse (seven questions) | `output/pulse/<week>.md`, built by `run.py` |

What the repository does **not** contain: the real data, the vendor integrations, the AI agent's knowledge base and the clinical escalation rules. Those stay with the clinic.

## Results so far
<!-- results:start -->
| Month | No-show rate | Completed visits | Chair utilisation | Marketing spend vs Jan–Jul 2026 avg. |
|---|---|---|---|---|
| Jan–Sep 2026 (baseline) | 21.8 % | 209 / month | 31–44 % | reference |
| 2026-10 | 11.5 % | 270 | 50 % | -27 % |
| 2026-11 | 18.6 % | 297 | 55 % | -28 % |

*Monthly series, updated by an AI routine from the clinic's own database; each update is reviewed and approved by me before publication. Last update: 2026-11.*
<!-- results:end -->


*Honest caveats:* few months of data, no control group. October was the best month for no-shows; November went
back close to the baseline, so the no-show improvement is not yet established. Visits and chair utilisation
stayed higher in both months. The gains so far come from the redesigned human workflow, not yet from the AI agent. Revenue attribution is correlational. This case is updated monthly: the update is prepared and automated by an AI routine (Claude Code) that recomputes the figures from the clinic's own database; I review and approve each publication.
