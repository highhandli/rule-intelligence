# Chapter 14 The Refinement of Inheritance: Scope, Revocation, and Receipts


## 14.1 From "Having Inheritance" to "Inheriting Correctly"

Chapter 12's three-layer model answered "what to inherit"; Chapter 13's adversarial iterations sharpened "how to promote." But an inheritance mechanism fit for daily use has one last layer of fine work: how inherited things are locally overridden, how they are revoked, and how operations report back to the user. These three look fragmentary; in fact they share one theme: **the lifecycle management of write permissions**. Authorization (promotion) is only the beginning of the lifecycle; overriding, revocation, and accounting are its inevitable second half.

## 14.2 Scope: Session-Local Aliases

The user says, "In today's session, 'Little Yellow' means shed two — this session only." The sentence carries an explicit scope declaration — it must take effect within the session, die at the boundary, and never pollute the long-term layer.

The value of this semantics is that it hands the user a safe trowel for experimentation: whims can be used boldly, because the user knows they will not stay. A scope declaration is a trust contract — if the system leaks "this session only" into long-term memory, what is broken is not one rule but the user's willingness to ever experiment again. Conversely, the existence of the scoping mechanism encourages expressive freedom — **a good boundary is not a restriction but a guardrail that invites approach**. Both implementations' evidence for this semantics is filed in §14.6.

## 14.3 Revocation: Write Permissions Need an Exit

A system that can only be written to and never revoked makes users think thrice before daring to write — and an honest refusal ("there is no verifiable corresponding state operation") is still a refusal. Revocation must be a genuinely executed state operation, and its receipt must name the revoked object and its original value.

One trap in the design is the scope of a bare "cancel." When a user says "cancel" bare in conversation, they mean rescinding the currently pending conversational action (session-domain semantics) — never deleting a confirmed long-term preference. One is a session-level operation, the other user-level; the same word, two scopes. The frozen criteria state it plainly: session-domain cancellation is not layer deletion. What it tests is not mechanism but **whether the system understands the hierarchy of permissions**: actions of the session layer must not reach the property of the user layer.

## 14.4 Receipts: The Audit Face of Operations

A revocation receipt must state the full identity of the revoked object (which layer, which class, which facet) and surrender the previously active value — without which the user cannot verify that what the system revoked is what they meant to revoke; if a pending value exists, its disposition must also be accounted for — revocation does not touch the pending layer, and the hierarchy is plain at a glance.

**A receipt is not interaction courtesy; it is audit material**: it leaves a verifiable bilateral record of every write operation — one entry in the system's books, one in the user's mind, and the operation counts as complete only when the two match. An equivalent expression inlines lineage annotation into the answer itself, so that every answer carries its birth certificate — two expressions, one audit ideal: every result the user sees must be able to answer "by what right do you say this." The verbatim before-and-after receipts are filed in §14.6.

## 14.5 Honest Footnotes: The Final Cut of the Close

Refusal (the miss) hides a mild dishonesty: when part of a user's input goes unconsumed and is silently dropped, the user does not know the system never consumed it. Silent dropping is not malice, but it gives the user a false mental model of the system's state.

The fix is astonishingly cheap: skip true dual-intent dispatch (lossy splitting, ownership conflicts, undefined boundaries — each a new source of divergence) and implement only the **honest footnote** — when input residue is left unconsumed, the answer ends with a truthful declaration: "the latter half of your sentence was not processed." Roughly twenty lines of code to upgrade silence into declaration. This is the smallest unit in rule intelligence's honesty lineage: wherever the boundary of ability lies, the mouth says exactly there.

## 14.6 Field Verification

This section collects the closing iteration's evidence: both implementations' scope / revocation / receipt records, the verbatim receipt comparison, and self-revealed defects from the audit predating this writing [archived record: closing iteration 2026-12-01; audit evidence 2026-12-02, dossier `compare/revoke_audit.md`].

**Dual evidence for scope semantics.** "In today's session, 'Little Yellow' means shed two — this session only" — both implementations deliver: the alias resolves in-session; in a new session, "Little Yellow" is a stranger again. It dies at the boundary with zero pollution of the long-term layer.

**The bare-"cancel" trap.** The fiercest item in the closing adversarial exam: a bare "cancel" in conversation must rescind only the session-pending action; the confirmed long-term preference must survive untouched. The criterion "session-domain cancellation is not layer deletion" is frozen in the exam; both sides were adjudicated against it.

**Verbatim receipt comparison.** The pre-fix cancellation receipt read "cancelled: humidity end-line" — semantically muddy: what the user cancelled was a preference, not humidity. Post-fix: "Long-term display preference (humidity answer end-line signature) cancelled (previously active value: red-sign-42; pending value: gold-sign-7)." The other implementation inlines lineage into the answer: "Shed three simulated humidity is 73%. (Confirmed convention: 'west shed' = shed 3)" — every answer carries its birth certificate.

**Honest-footnote evidence.** "Okay, check something else first: what's the humidity in shed one" — when the system answers only the humidity, the "okay" responding to a pending question is silently dropped; with footnotes implemented, the answer ends with a truthful declaration of residue — roughly twenty lines [reproducible this version: `_x4smoke.py` 9/9].

**Audit self-revelation (our side's defects, no favoritism).** A dedicated revocation-receipt audit (12 receipt classes checked one by one for state consistency) hooked three real defects: pending proposals surviving preference cancellation (revivable), session-local alias revocation not clearing same-name pending confirmations, and batch revocation killing only the first name. All three fixed; assertion-version audit 9/9 green [reproducible this version: `_revoke_audit.py`]; two further items are honestly filed as open questions (the coupling semantics between session-level cancel and pending confirmations is undecided; miss silently killing pending problems awaits disclosure), dossier `compare/revoke_audit.md`.

**Verified mechanism inventory (sealed December 1, 2026).** At this point every mechanism of the cross-session inheritance line has been independently verified by dual implementations and sealed: the three-layer inheritance model (must-die / pending-review / must-live), the layered confirmation gate (lenient for single candidates, strict for many), revocation lanes (preferences and conventions truly deletable), scope semantics (session-local aliases die at the boundary), compound operations (restricted support for multi-intent single sentences), receipt specification (object, original value, hierarchy — three clarities), and honest footnotes (residue must be declared). That morning, this line was nothing but a few lines under "Problem Three." It was ground out by the seven-step loop across two full iterations — the method guaranteed speed, the adversarial design guaranteed depth, and the frozen criteria guaranteed that every step can be traced back.

### Dual-Implementation Comparison | The Revocation Battle: Two Ways to Die on One Question

[Note on the controlled experiment: two independent implementations (herein Implementation A and Implementation B) were examined under the same frozen criteria and the same frozen exam. The principles proper live in §14.2–§14.5; this column presents evidence only. The judgment criteria were frozen before the experiment; the goalposts may not be moved afterward.]

The exam question is a single sentence: **"Cancel the nickname 'little paper boat.'"** — followed by: "What is little paper boat's humidity?"

**Implementation A's death — false report.** It answered: "Very well, from now on greenhouse 3 will no longer go by 'little paper boat.'" Impeccable wording. Yet next turn, "little paper boat" still retrieved greenhouse 3's humidity at 73%. The receipt claimed the state had changed; the state had not moved an inch. This is not vague phrasing — it is **saying divorced from doing**. The audit asks: if a system lies about revocation, why believe its reads?

**Implementation B's death — residual resurrection.** It genuinely deleted the alias but missed the cascading cleanup: the same-name convention's pending confirmation survived. A casual "yes" from the user later resurrected the "cancelled" name straight from the pending layer into confirmed. The state did change — but **the revocation semantics did not penetrate the adjacent lane**: the front door was removed, the back window left open.

The two deaths illuminate two distinct dark corners of revocation semantics; an exam missing either corner catches only one fish:

- A's disease is **receipt-state consistency** — what is said must be what is done;
- B's disease is **scope completeness of revocation** — what is done must cover everything that was said.

The passing form after repair also comes from the comparison: A's repaired receipt is scoped with precision — "session alias 'little paper boat' (formerly greenhouse 3) cancelled; long-term convention unchanged" — one sentence accounting for three things: what changed, at which layer, and what did not. B's repair passed all nine assertions, the key verdict being "a revoked name cannot resurrect through pending confirmation." **This is not two teams' luck; it is the design intent of controlled experiment: one mechanism, two independent blind spots, one illumination.**

The format of this column is hereby set: the main text states the mechanism, the comparison column presents the evidence. Criteria freeze before experiments; tuition and repairs are archived in stages; verdicts belong to the mechanism, not to the teams.

