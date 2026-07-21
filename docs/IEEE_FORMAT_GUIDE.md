# IEEE Academic Paper Formatting Guide

Based on reference paper: "Unified Evaluation Methodology for AI-Native Integrated Sensing and Communication"

---

## 1. OVERALL STRUCTURE

**Document hierarchy:**
```
Title (Bold, Centered, 14-16pt)
Author names, affiliations [1] (Centered)
Abstract— (Bold) [paragraph]
Keywords: (Italicized list)
---
I. INTRODUCTION
II. RELATED WORK / SYSTEM ARCHITECTURE
III. METHODS / DESIGN
IV. RESULTS
V. DISCUSSION / CONCLUSIONS
REFERENCES
APPENDIX (if needed)
```

---

## 2. TITLE & AUTHORS

**Title:**
- All caps or Title Case
- Bold, centered
- ~10-14 words
- Avoid generic "A Study of..."

**Example (good):**
```
Memory Enables Stable Value-Alignment in LLM Agents: 
Evidence from a Controlled 11-Year Simulation
```

**Example (bad):**
```
Investigating the Effects of Memory on Agent Consistency
```

**Authors & Affiliations:**
- Names in order (First Last)
- Superscript numbers linking to affiliations
- Affiliations listed below with matching superscripts
- Example:
```
Chao Wu¹, Alice Smith², Bob Jones¹
¹Department of Computer Science, University of Maryland
²AI Research Lab, Stanford University
```

---

## 3. ABSTRACT

**Format:**
- Bold word "**Abstract—**" (em dash, not hyphen)
- Paragraph format (not bulleted)
- 150–250 words
- Past tense ("we investigated") not future
- Include: Problem, Method, Main Results, Implications

**Structure in Abstract:**
1. Problem statement (1–2 sentences)
2. Methodology (1–2 sentences)
3. Main findings with numbers (2–3 sentences)
4. Implications or broader impact (1 sentence)

**Example opening:**
```
Abstract— Large language models (LLMs) deployed in multi-turn 
interactions face a fundamental consistency problem... We investigated 
whether persistent external memory improves value-consistency, 
manipulating (1) memory condition and (2) contextual framing across 
440 simulation runs spanning ages 10–20. Main findings: (1) memory-
enabled agents showed 42% higher response coherence (d=1.79); 
(2) effects were modulated by context (d_autonomy=2.08 vs. d_family=1.62)...
```

**Do NOT include:**
- "In this paper we..." (assumed)
- Citations (rare exceptions only)
- Figures or tables
- Undefined acronyms without expansion

---

## 4. KEYWORDS

**Format:**
```
**Keywords—** LLM agents, memory systems, value alignment, multi-turn 
interactions, consistency, agent design
```
- 5–8 keywords
- Lowercase (except proper nouns)
- Separated by commas
- Ordered by importance/frequency in paper

---

## 5. SECTION HEADINGS

**Primary (Roman numerals, ALL CAPS, Centered, Bold):**
```
# I. INTRODUCTION

# II. RELATED WORK

# III. METHODS

# IV. RESULTS

# V. DISCUSSION

# VI. CONCLUSIONS
```

**Subsections (Letters, Centered, Bold, followed by em dash and text on same line):**
```
## A. Memory Architecture

## B. Environmental Contexts

## C. Statistical Analysis
```

**Sub-subsections (1, 2, 3... Flush left, Bold, followed by em dash):**
```
### 1) Primary Outcome Measures

### 2) Secondary Measures
```

**DO NOT use:**
- Nested numbering (1.1.2.3...)
- Title case for main headers
- Underlined text

---

## 6. PARAGRAPH STYLE

**Voice:**
- Passive or active (be consistent)
- Past tense for methods/results
- Present tense for established facts and discussion
- No first-person plural in formal papers (use "we" sparingly; prefer passive)

**Avoid:**
- Contractions (do not use "don't")
- Informal phrases ("So we..." "turns out...")
- Hedging language ("might," "possibly," "seems")
- Exclamation marks

**Good example:**
```
This effect grew with simulated age (d_age10=0.98 → d_age20=2.18), 
suggesting memory impact compounds over time. The compounding effect 
aligns with the hypothesis that long-term consistency requires 
accumulated self-knowledge.
```

**Bad example:**
```
Interestingly, the memory effect was really large and it got bigger 
as the agent got older. We think this might be because... 
It's probably because...
```

---

## 7. CITATIONS & REFERENCES

**In-text citation:**
- Superscript numbers in square brackets: [1], [2], [3]
- Placed after punctuation: "...in prior work.[1]"
- Not: "...in prior work [1]" or "...in [1]"

**Reference list (end of paper):**
- Roman numeral header: `REFERENCES`
- Numbered [1], [2], ...
- IEEE format (not APA or Chicago)

**IEEE format examples:**

*Journal article:*
```
[1] A. Author and B. Coauthor, "Title of article," Journal Name, 
    vol. 10, no. 5, pp. 123–145, May 2023.
```

*Conference:*
```
[2] C. Smith, "Title of conference paper," in Proc. Conference Name, 
    City, Country, Month Year, pp. 456–470.
```

*Book:*
```
[3] D. Jones, Title of Book, 3rd ed. Publisher, Year.
```

*Preprint (arXiv):*
```
[4] E. Brown, "Title of preprint," arXiv preprint arXiv:2301.12345, 
    Year.
```

---

## 8. FIGURES AND TABLES

**Figures:**
- Caption: `Fig. 1. Short descriptive caption explaining what the figure shows.`
- Number: Fig. 1, Fig. 2, ... (not "Figure 1")
- Caption placement: Below the figure
- Font size: Readable at printed size (8pt minimum for labels)

**Tables:**
- Caption: `TABLE I. DESCRIPTIVE CAPTION IN ALL CAPS`
- Number: TABLE I, TABLE II, ... (Roman numerals, all caps)
- Caption placement: Above the table
- Borders: Horizontal lines only (top, bottom, and column headers)

**Good table example:**
```
TABLE I. EFFECT SIZES (COHEN'S D) BY CONDITION AND ENVIRONMENT

| Condition | Family-Oriented | Autonomy-Supportive |
|-----------|---|---|
| C1 (intact memory) | 1.62 [1.50–1.74] | 2.08 [1.94–2.22] |
| C2 (ablated memory) | — | — |
```

**Figure referencing in text:**
```
As shown in Fig. 1, the trajectory increased linearly from age 10 to age 20.
```

---

## 9. EQUATIONS

**Format:**
- Centered on own line
- Numbered on right: (1), (2), ...
- Introduced with colon: "The effect size is calculated as:" or "...where:"

**Example:**
```
The coherence metric is defined as:

    coherence = mean(r_{ij}) for all similar event pairs (1)

where r_{ij} is Pearson correlation between responses to events i and j.
```

**Avoid:**
- Inline equations for complex expressions
- Undefined variables without explanation

---

## 10. MATHEMATICAL & STATISTICAL NOTATION

**Use:**
- *M* for mean, *SD* for standard deviation
- *d* for Cohen's d (effect size)
- *p* for p-value
- *N* or *n* for sample size
- *α* = 0.05 for alpha level

**Format:**
```
t(438) = 16.2, p < .001, Cohen's d = 1.85, 95% CI [1.78–1.92]
```

**NOT:**
```
t-test: t(438) = 16.2, p < 0.001, d = 1.85, CI95% = [1.78-1.92]
```

---

## 11. RESULTS PRESENTATION

**Primary findings:**
- Lead with effect sizes (d) with confidence intervals
- Include sample sizes, test statistics, p-values
- Use clear, data-driven language

**Bad:**
```
Memory effects were substantial and statistically significant, 
suggesting memory is important for consistency.
```

**Good:**
```
Memory-enabled agents (C1) showed significantly higher response 
coherence than memory-ablated agents (C2) [t(438)=18.7, p<.001, 
Cohen's d=1.79, 95% CI 1.68–1.90]. The effect grew with age 
[d_age10=0.98 → d_age20=2.18].
```

---

## 12. DISCUSSION STRUCTURE

**I. Interpretation of Findings**
- Restate main finding
- Explain what it means (mechanistically)
- Compare to prior work
- Address limitations proactively

**II. Practical Implications**
- What do practitioners do with this finding?
- What questions remain?

**III. Limitations (explicit section)**
- List 4–6 key limitations
- For each: the limitation + why it matters
- NOT apologetic ("unfortunately...") but straightforward

**IV. Future Work**
- Direct empirical extensions
- Theoretical questions raised
- Methodological improvements

**Do NOT:**
- Overstate conclusions
- Claim to have solved a problem
- Make unsupported speculations

---

## 13. LANGUAGE: DO's AND DON'Ts

**DO:**
```
- "Agents with memory showed higher consistency (d=1.79)"
- "This suggests that memory may enable..."
- "We controlled for X by..."
- "Table I presents results stratified by condition"
- "In a representative comparison..." (if showing a specific example)
```

**DON'T:**
```
- "The results are interesting and surprising"
- "Clearly, memory is very important for agents"
- "We feel that memory should be prioritized"
- "It's obvious that this approach works"
- "This proves that memory matters"
```

---

## 14. COMMON MISTAKES

| Mistake | Fix |
|---------|-----|
| "We developed a framework" (too vague) | "We implemented three components: Actor, Assessor, and Orchestrator" |
| "The findings are significant" (no metric) | "Effect size was large (d=1.85, 95% CI [1.78–1.92])" |
| "Future work should..." (too broad) | "Future work should test whether these effects replicate on Claude and Llama models" |
| Citing "personal communication" | Cite published/archived work only |
| "As mentioned before" (vague reference) | "As shown in Table I, memory effects..." |
| Numbers without context | "42% higher coherence" → "response coherence increased from 0.52 to 0.74, a 42% relative improvement" |

---

## 15. CHECKLIST BEFORE SUBMISSION

- [ ] Title is specific and descriptive (10–14 words)
- [ ] Abstract is 150–250 words, includes numbers/effect sizes
- [ ] Keywords present (5–8 items)
- [ ] Section headers use Roman numerals (I., II., III., ...)
- [ ] Subsection headers use letters (A., B., C., ...)
- [ ] No first-person plural ("we") except where unavoidable
- [ ] No hedging language ("might," "possibly," "seems," "appears to")
- [ ] All figures captioned (Fig. X. Caption below)
- [ ] All tables captioned (TABLE X. CAPTION IN CAPS above)
- [ ] All statistics include effect sizes and confidence intervals
- [ ] All citations use superscript [1], [2] format
- [ ] References formatted in IEEE style
- [ ] No contractions (don't → do not)
- [ ] No exclamation marks
- [ ] Limitations section explicitly lists 4–6 key limitations
- [ ] Discussion separates (i) findings, (ii) implications, (iii) limitations, (iv) future work
- [ ] All acronyms defined on first use
- [ ] Grammar check completed (Grammarly or Hemingway)
- [ ] Readability test: can someone unfamiliar with your work follow the argument?

---

## 16. RECOMMENDED SECTION LENGTHS (for 10–12 page paper)

| Section | Pages | Notes |
|---------|-------|-------|
| I. Introduction | 1.5–2 | Problem, motivation, RQs |
| II. Related Work | 1–1.5 | Existing approaches, gaps |
| III. Methods | 2.5–3 | Design, procedures, measures |
| IV. Results | 2–2.5 | Findings, with tables/figures |
| V. Discussion | 1.5–2 | Interpretation, limitations, implications |
| VI. Conclusions | 0.5 | Brief summary, broader impact |
| References | 1 | ~15–25 citations |

---

## 17. TONE COMPARISON

**Before (Informal, Self-Centered):**
```
"We were really interested in whether memory could help agents, 
so we did an experiment. Surprisingly, it worked! This is important 
because AI safety is a big deal. Future work should definitely explore 
this more, and we think it could have major implications."
```

**After (Formal, Objective, Data-Driven):**
```
"We investigated whether persistent memory improves value-consistency 
in LLM agents. Agents with intact memory showed 42% higher response 
coherence than memory-ablated agents (d=1.79, 95% CI 1.68–1.90). 
This effect was modulated by contextual framing (F(1,436)=12.4, p<.001). 
These findings suggest memory is critical for agents deployed in 
minimalist contexts but less essential in structured environments. 
Future work should test generalizability across model architectures."
```

---

**END OF FORMATTING GUIDE**
