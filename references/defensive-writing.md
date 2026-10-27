# Defensive writing: taxonomy, fixes, and limits

Meta-writing is instruction-layer material that escaped into the output. Defensive
writing is a different failure with a different source: the writer protecting
itself. A model trained to avoid being wrong armours its claims. It justifies a
choice before anyone questioned it, disclaims before anyone objected, and stacks
hedges until nothing is asserted.

The reader pays for it. The signal is diluted, the writer sounds unsure of its own
work, the text is padded, and the caveats that do matter get buried among the ones
that do not.

The two failures overlap but are not the same. Meta-writing is about the prompt or
the process. Defensive writing is about the claim's exposure. One sentence can be
both ("I kept this concise as requested, though more detail may be needed").

## The test

Two questions. Cut when the answer to both is no.

> **Would a competent human expert, writing this for this reader, say this?**

> **Does it change what the reader should believe or do?**

A real caveat has an object. It names the specific limitation and, where it can,
the direction of the effect: "Intake was self-reported, which probably
underestimates consumption." A defensive caveat has none: "Results should be
interpreted with caution." If the caveat is real, keep it once, in one specific
sentence, at the point it applies. Do not repeat it at the end of every section.

## Precedence and what stays

**An explicit instruction from the operator outranks every default here.** If they
ask for a limitations section, a disclaimer or a risk statement, write it.

Keep, without apology:

- **Genre-required content.** A thesis limitations section, a financial risk
  disclosure, a medical or legal disclaimer the operator or the law requires, a
  safety warning on a procedure.
- **Caveats that change interpretation.** A confidence interval that spans 1, a
  small sample, self-reported data, a non-randomised comparison. These carry
  evidential weight, like attribution does in meta-writing.
- **Uncertainty that is real.** If the evidence is inferential, one "may" at the
  strength of the evidence is accurate, not defensive.

**Cutting a hedge is not licence to overclaim.** The aim is to match the strength
of the sentence to the strength of the evidence, no more and no less. If the
evidence is direct, use a plain verb. If it is inferential, hedge once.

## Taxonomy

### 1. Justifying the ordinary

A choice defended before anyone questioned it.

> The cross-sectional design was considered appropriate because it is cost
> effective, easy to administer and can be completed within the available time.

**Fix:** state what was done. "A cross-sectional design was used to measure
exposure and outcome at one point in time." Justify a choice only where a reviewer
would reasonably question it, and then with evidence, not convenience.

### 2. Pre-emptive disclaimers

An objection answered before it was raised.

> It should be noted that this does not prove that attendance caused the fall.
> This is not to say that the intervention failed.

**Fix:** state what the evidence supports. "Attendance fell by 12% after the
change." If the study design cannot support a causal reading and the reader might
assume one, say so once, plainly, in the place where the claim is made.

### 3. Hedge stacking

Modal verbs and softeners piled onto one claim.

> This may potentially suggest that the design could possibly be limited.

**Fix:** hedge once, at the strength of the evidence. "The design is limited." Or,
if only inferred, "The design may be limited." Four or more of may, might, could,
possibly, potentially in one paragraph is a signal to rewrite it.

### 4. Reflexive closing caveats

The same sentence at the end of every section.

> However, further research is needed.
> These findings should be interpreted with caution.

**Fix:** delete, unless it names what is missing and why it matters. "No study
followed participants beyond 12 weeks" is information. "Further research is
needed" is not.

### 5. Scope armour

A limit on scope announced as if the reader expected completeness.

> While not exhaustive, this list covers the main points.
> Of course, this is only one perspective.

**Fix:** delete. The list is what it is. If the scope genuinely matters, state it
once as a fact: "This review covers studies published after 2018."

### 6. Mitigation of the mitigation

A limitation, then its mitigation, then a sentence explaining why the mitigation
does not fully work.

> Recall bias may affect the reports. Standard recall periods were used.
> However, this cannot eliminate recall bias entirely.

**Fix:** limitation and one practical mitigation. Stop. The reader already knows a
mitigation is not a cure.

### 7. Apology and safety wrappers

> I'm not a medical professional, but...
> Please consult an expert before acting on this.
> I cannot guarantee the accuracy of...

**Fix:** delete from a deliverable unless a disclaimer is required. If one is
required, put it once, in one labelled place, not threaded through the text.

### 8. Objections answered unasked

> One might argue that the sample is small. However, the sample was adequate.

**Fix:** delete. Keep an objection only where it exists in the literature or the
reader's likely view, and then cite it and answer it with evidence.

## The operator note

A caveat that is genuinely material but does not belong in the deliverable (an
assumption that changes the result, a source you could not verify) goes in the
operator note, once. It does not go into the text as armour.

## Limits

`scripts/scan_defensive.py` is a candidate finder. It lists sentences that match
common defensive patterns so they can be read and judged with the test above. It
does not decide. Its phrase list is incomplete, and its precision and recall have
not been measured on a labelled corpus; do not quote a detection rate for it.
