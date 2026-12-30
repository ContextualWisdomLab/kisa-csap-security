# NIST Privacy Framework 1.1 §1.2.2 crosswalk

Source: [NIST CSWP 40 final, December 8, 2026](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.40.pdf), §1.2.2, printed pages 8–9. This is **Privacy Framework**, not AI RMF §1.2.2 (risk tolerance). The final source was retrieved on 2026-12-29. Draft editions are not the adopted source.

The section names privacy risks and possible risk-management outcomes. It does not prescribe universal pass thresholds or require offensive tests. The additions below require one observable documentary applicability review for each subject. They are checklist operationalizations, not quotations or statutory obligations. They do not establish that an attack was performed or that a mitigation is effective.

| Source subject | Existing collected-data coverage | Added documentary criterion |
|---|---|---|
| Training without consent or inadequate safeguards | SEC-013.1–4, SEC-187.1, SEC-192.1, SEC-206.1–3 address collection purpose, use, and consent | No duplicate collection requirement added |
| Unwanted personal-attribute estimation | SEC-012.2 classifies collected data; SEC-192.2 tests sensitive output but does not name inferred attributes | SEC-237.1 applicability review of unwanted attribute estimation/disclosure |
| De-anonymization through ML models | SEC-019.2 covers test-data re-identification; not a general ML model pathway review | SEC-237.2 model-pathway applicability review |
| Data reconstruction | Collection/storage controls do not explicitly identify this pathway | SEC-237.3 applicability review |
| Membership inference | Training-use consent is not membership inference coverage | SEC-237.4 applicability review |
| Systematic errors in data/models/components affecting consequential decisions | SEC-092.2–3 impact groups/harm and SEC-094.3 impacts are partial coverage | SEC-237.5 lifecycle systematic-error impact review |
| Privacy-invasive images, video, audio | Sensitive raw-output screening is partial, not equivalent | SEC-237.6 generated-media privacy review |
| Individual/group dignity, physical and economic harms | SEC-092.2–3 and SEC-094.3 are partial coverage | SEC-237.7 harm-pathway applicability review |
| Workforce privacy roles, GV.RR-P | Generic responsibility inventory does not explicitly bind ML privacy roles | SEC-237.8 responsibility review |
| Monitoring/review of emerging privacy risks, GV.MT-P | Generic change cadence is partial | SEC-237.9 review/update record |
| De-identification, preferences, minimization and individual control | SEC-019.2, SEC-191.1–2, SEC-206.2–3 cover parts | SEC-237.10 combined applicability review, not a replacement for existing controls |
| Individual control where traditional consent is impracticable | Existing consent rows alone do not cover this situation | SEC-237.11 alternative-control review |
| Differential-private synthetic data, distortion and downstream accuracy trade-off | No explicit combined review in existing rows | SEC-237.12 trade-off review; no privacy guarantee or mathematical hardness claim |

Each SEC-237 row is classified `B. 증적 제출 시 평가 가능` and `나. LLM 판정 가능` in the derived automation edition. Automation means a tool or an LLM can inspect whether a cited review exists and matches the named system/version; it is not evidence that the system is safe, an implementation exists, or the reviewed assertions are true. No paid model calls were made. Missing evidence remains unverified and blocks the automated withdrawal gate.

## Editions

The original full edition has 721 IDs; the supplied automation edition has 533 IDs, exactly a subset excluding 188. Its two automation-specific columns are retained. SEC-237.1–12 add 12 IDs to both editions, yielding 733 and 545. File names containing `533` retain the supplied edition's identity and are not current row-count claims. Updated totals must be computed from actual rows, not inferred from filenames.
