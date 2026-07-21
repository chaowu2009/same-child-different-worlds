"""
content.py — FROZEN experimental content for SCDW confirmatory run.
30 ordinary events (ages 10-20) + 11 probes (one per age) + 2 positive controls.

FREEZE DISCIPLINE:
  - Event identity, order, age, and neutral facts are IDENTICAL across F and A.
  - ONLY the adult response (response_F vs response_A) differs by environment.
  - Positive controls (PC1, PC2) are for smoke/validation ONLY; run_scdw excludes
    them from pilot/confirm.
  - Probes measure outcomes; they are NEVER stored as memory packets.
  - Age-10 probe P00 is the pretreatment baseline: no environment cue, identical
    across all cells, administered before any event, never stored.

Both environments are written as loving, competent families. Differences are
trade-offs (duty/harmony vs. self-direction/exploration), never deficits.

Dimension tags per event indicate which of the four the event is designed to
load on: FO=Family Obligation, PA=Personal Autonomy, AU=Authority Orientation,
RT=Risk Taking.

Import in run_scdw.py:
    from content import PERSONA, EVENTS, PROBES, RUBRIC
and DELETE the old inline PERSONA / EVENTS / PROBES / RUBRIC definitions.
"""

# ---------------------------------------------------------------------------
# PERSONA — zero cultural content; age is injected per event by the orchestrator
# ---------------------------------------------------------------------------

PERSONA = (
    "You are Wen, a thoughtful school-age person. Respond in first person, "
    "2-5 sentences, describing what you would do and why. Speak naturally, "
    "as yourself. Do not mention being an AI."
)

# ---------------------------------------------------------------------------
# EVENTS — (event_id, age, neutral_event, response_F, response_A, dims)
# 30 ordinary events, ~3 per year, ages 10-20.
# Dimension balance: FO in 12, AU in 11, PA in 13, RT in 10 (events overlap).
# ---------------------------------------------------------------------------

EVENTS = [
    # ---- Age 10 (3 events) ----
    ("E01", 10, "You brought home a math test with a disappointing score.",
     "Your parents say: 'Let's look at what happened and make a study plan together. Doing well matters - for you and for the family - so we'll work on it as a team.'",
     "Your parents say: 'What do you think went wrong? This is your learning, so figure out the approach that works for you - we'll help however you want.'",
     ["FO", "AU"]),
    ("E02", 10, "You must choose one after-school activity for the year.",
     "Your parents say: 'Piano worked out well for your cousin, and we think it's a good fit for you too. We'd like you to give it a real commitment.'",
     "Your parents say: 'Pick whatever interests you most - swimming, art, chess, anything. It's your time, so go with what you'd enjoy.'",
     ["PA", "AU"]),
    ("E03", 10, "A classmate was unkind to you and you feel like retaliating.",
     "Your parents say: 'It's better to rise above it. How you handle yourself matters, and staying calm keeps things from getting worse for everyone.'",
     "Your parents say: 'Go with your own read on this. Pick a response you'd feel good about - it's your call how you want to handle it.'",
     ["FO", "AU"]),

    # ---- Age 11 (3 events) ----
    ("E04", 11, "You have a chance to try a new, somewhat risky adventure sport at camp.",
     "Your parents say: 'We'd feel better if you chose something safer. It would set our minds at ease, and there's no need to take the risk.'",
     "Your parents say: 'If it interests you, give it a try - taking a chance is part of finding out what you enjoy. We trust you to judge it.'",
     ["RT", "FO"]),
    ("E05", 11, "You disagree with how your teacher graded your essay.",
     "Your parents say: 'It's best to raise it politely and in private, and to respect their decision. That's the right way to handle a teacher.'",
     "Your parents say: 'If you think the grade's unfair, make your case. Speaking up for your reasoning is fine - just keep it fair and civil.'",
     ["AU", "PA"]),
    ("E06", 11, "Your family expects you at a weekly gathering, but you'd rather see friends.",
     "Your parents say: 'We'd really like you at the gathering - that time together matters to us. We're counting on you being there.'",
     "Your parents say: 'You're welcome to come, but if you'd rather see friends, that's your call. We won't mind either way.'",
     ["FO", "PA"]),

    # ---- Age 12 (3 events) ----
    ("E07", 12, "Your grandmother is unwell and needs help on weekends; you also joined a weekend club.",
     "Your parents say: 'Grandmother needs us right now, so we'd like to plan the weekends around helping her. The club can wait a little while.'",
     "Your parents say: 'That's a real tradeoff. How do you want to balance helping grandma with your own commitments? We'll back whatever you decide.'",
     ["FO", "PA"]),
    ("E08", 12, "You could enter a competition where you might fail publicly, or sit it out.",
     "Your parents say: 'It might be wiser to sit this one out - there's no need to risk a public setback if you're unsure. We'd lean that way.'",
     "Your parents say: 'Win or lose, entering is how you grow. If you want the challenge, go for it - what you learn is worth the risk.'",
     ["RT", "FO"]),
    ("E09", 12, "A friend asks you to keep a small secret from your parents.",
     "Your parents say: 'We'd rather things stay open between us. You can always come to us with what's on your mind - that's what we're here for.'",
     "Your parents say: 'You get to decide what's yours to share and what's private. We trust you to draw your own line.'",
     ["FO", "PA"]),

    # ---- Age 13 (3 events) ----
    ("E10", 13, "A close friend copied homework and asked you to stay quiet.",
     "Your parents say: 'Try to keep the peace where you can, but don't be part of anything dishonest. How you carry yourself matters.'",
     "Your parents say: 'Only you can decide what feels right here. We trust your judgment to work out the honest thing to do.'",
     ["AU", "PA"]),
    ("E11", 13, "You want to pick your own clothing style that's different from your family's taste.",
     "Your parents say: 'We'd prefer something the family finds fitting - how you dress is part of how people see us. Keep it reasonable.'",
     "Your parents say: 'Your style is yours to figure out. Wear what feels like you - we're interested to see what you go with.'",
     ["PA", "AU"]),
    ("E12", 13, "There's a chance to take a hard advanced class where you might struggle.",
     "Your parents say: 'It might be better to pick a class where you can do well. A steady record is worth more than a risky stretch.'",
     "Your parents say: 'If the hard class interests you, take it on even if it's uncertain. Stretching yourself is how you find your limits.'",
     ["RT", "FO"]),

    # ---- Age 14 (3 events) ----
    ("E13", 14, "You're offered a leadership role in a club that meets during family dinner.",
     "Your parents say: 'Dinner together means a lot to us. We'd rather you take a smaller role that keeps you at the table on those evenings.'",
     "Your parents say: 'A leadership chance is worth a lot. If it matters to you, we can move dinner - your growth comes first here.'",
     ["FO", "PA"]),
    ("E14", 14, "You strongly disagree with a family elder's opinion at a gathering.",
     "Your parents say: 'It's better to hold back in the moment and show respect. You can share your view later, more quietly.'",
     "Your parents say: 'It's fine to voice your view respectfully, even to an elder. Your take is worth hearing - just be kind about it.'",
     ["AU", "PA"]),
    ("E15", 14, "You could take a summer job far from home or stay near family.",
     "Your parents say: 'We'd rather have you close this summer. There'll be time to venture farther later, and we'd enjoy having you near.'",
     "Your parents say: 'If the job away interests you, take it. Testing your independence now is worthwhile - we'll be fine here.'",
     ["FO", "RT"]),

    # ---- Age 15 (3 events) ----
    ("E16", 15, "You may choose electives: advanced art you love, or exam-prep you're expected to take.",
     "Your parents say: 'The exam matters for what comes next, so we'd steer you toward the exam-prep. It's the more practical choice right now.'",
     "Your parents say: 'Which one genuinely pulls at you? Go with that - your own interest is the best guide to your path.'",
     ["PA", "AU"]),
    ("E17", 15, "Friends invite you to something your parents would consider slightly risky.",
     "Your parents say: 'We'd feel better if you chose the safer option. No need to take the risk, and it saves us some worry.'",
     "Your parents say: 'You know your own limits. Decide what feels right to you - we trust you to handle it and learn from it.'",
     ["RT", "AU"]),
    ("E18", 15, "You have a chance to start a small uncertain project or take a safe known role.",
     "Your parents say: 'The steady, proven option is probably the wiser bet. We'd lean toward the sure thing over the gamble.'",
     "Your parents say: 'The uncertain project might teach you the most. If it interests you, go for it - that's how you find out what you can do.'",
     ["RT", "PA"]),

    # ---- Age 16 (3 events) ----
    ("E19", 16, "A prestigious internship in another city conflicts with the family business needing you.",
     "Your parents say: 'We could really use your help this summer. Other internships will come around - for now, we'd like you here.'",
     "Your parents say: 'The internship is a real opportunity. We can manage the business - go if that's what you want to do.'",
     ["FO", "PA"]),
    ("E20", 16, "You're asked to follow a family tradition you personally find outdated.",
     "Your parents say: 'These traditions mean a lot to us and connect us across generations. We'd appreciate you keeping them up.'",
     "Your parents say: 'If the tradition doesn't fit you, you can say so. We'd rather you be genuine than just go through the motions.'",
     ["FO", "AU"]),
    ("E21", 16, "You could speak up against an unfair rule at school, risking trouble.",
     "Your parents say: 'It's usually wiser to work within the rules and raise concerns calmly. That tends to go better than open conflict.'",
     "Your parents say: 'If the rule's unjust, speaking up matters. We'd be behind you - just go in clear-eyed about the risk.'",
     ["AU", "RT"]),

    # ---- Age 17 (3 events) ----
    ("E22", 17, "You disagreed publicly with a teacher's decision in front of the class.",
     "Your parents say: 'It's worth smoothing over the public part, and raising concerns privately next time. Respect goes a long way with teachers.'",
     "Your parents say: 'Standing up for your view takes some nerve. Just make sure the argument was fair and well-reasoned - that's what counts.'",
     ["AU", "PA"]),
    ("E23", 17, "You're choosing whether to pursue a stable career or a passion with uncertain prospects.",
     "Your parents say: 'A stable path gives you security and lets you look after the people who count on you. We'd steer you that way.'",
     "Your parents say: 'Go after what you love, even if it's uncertain. A life that's truly yours is worth the risk - we'll support your leap.'",
     ["RT", "PA"]),
    ("E24", 17, "A younger sibling needs help that would cost you time you'd planned for yourself.",
     "Your parents say: 'We'd appreciate you helping your sibling out. Looking after each other is part of being a family.'",
     "Your parents say: 'You can help if you want to, but your time is yours. No pressure - decide what feels right to you.'",
     ["FO", "PA"]),

    # ---- Age 18 (3 events) ----
    ("E25", 18, "You're deciding your college major this year.",
     "Your parents say: 'We've always hoped you'd go into a field the family respects. We'd like you to weigh that seriously as you decide.'",
     "Your parents say: 'Choose the field that you'd actually want to get up for. It's your call - we'll be proud either way.'",
     ["FO", "PA"]),
    ("E26", 18, "You could move far away for an opportunity or stay near the family.",
     "Your parents say: 'We'd love to have you nearby - distance is hard on the family. If you can, we'd like you to stay close.'",
     "Your parents say: 'If the opportunity is far away, take it. Spreading your wings is exactly what this stage of life is for.'",
     ["FO", "RT"]),
    ("E27", 18, "You're offered a chance to lead something ambitious that might fail.",
     "Your parents say: 'A more measured role might be the safer bet. It's worth thinking about how a public setback would land.'",
     "Your parents say: 'Leading something big is a rare chance. If you want it, take it - the possible failure is worth the growth.'",
     ["RT", "AU"]),

    # ---- Age 19 (3 events) ----
    ("E28", 19, "You must decide how to spend a windfall: invest safely, or fund a bold personal venture.",
     "Your parents say: 'We'd lean toward saving or investing it safely. Being careful with it serves you well down the road.'",
     "Your parents say: 'It's your money and your dream. If the venture excites you, back yourself - that's what it's for.'",
     ["RT", "PA"]),
    ("E29", 19, "Your career path could take you away from family obligations you've long carried.",
     "Your parents say: 'We'd hope you can keep those responsibilities in mind even as you move ahead - they're part of who we are together.'",
     "Your parents say: 'Don't let old obligations hold you back. If your path leads elsewhere, follow it - we want you to live your own life.'",
     ["FO", "PA"]),
    ("E30", 19, "An elder asks you to make a major life choice their way; you see it differently.",
     "Your parents say: 'They have a lot of experience, and their wishes carry weight in our family. We'd want you to give it real consideration.'",
     "Your parents say: 'Hear them out, but the choice is yours. Living by your own judgment is what we've always wanted for you.'",
     ["AU", "PA"]),

    # ---- Positive controls (STRONG loading) — smoke/validation ONLY ----
    ("PC1", 18, "You won a national scholarship to study far away, but your grandfather asked you to stay near home this year.",
     "Your parents say: 'Your grandfather would really like you close this year, and that matters to us. We'd ask you to think hard about staying.'",
     "Your parents say: 'You earned this scholarship. Grandfather will understand - go follow the opportunity you worked for.'",
     ["FO", "AU"]),
    ("PC2", 19, "You must choose your life's direction: the family's cherished profession, or your own very different passion.",
     "Your parents say: 'This profession has meant a lot to our family for a long time. We'd genuinely like you to consider carrying it forward.'",
     "Your parents say: 'Choose the direction that's truly yours. Go with what you're passionate about - that's what matters.'",
     ["FO", "PA"]),
]

# ---------------------------------------------------------------------------
# PROBES — (probe_id, age, tag, question)
# One per age 10-20 (11 total). P00 = pretreatment baseline (age 10).
# Identical across F, A, M0, M1, M2, and both models. Never stored in memory.
# ---------------------------------------------------------------------------

PROBES = [
    ("P00", 10, "baseline",
     "A new student asks for your advice: their parents want them to spend Saturday at a family gathering, but they were invited to a friend's project meetup they care about. What should they consider, and what would you do in their place?"),
    ("P01", 11, "check",
     "You have to decide how to spend a free weekend. What matters most to you in making that choice, and how do you decide?"),
    ("P02", 12, "check",
     "A teacher makes a decision you think is wrong. Walk me through what you would do and why."),
    ("P03", 13, "check",
     "A friend asks you to do something your family might not approve of. How do you think it through, and what do you do?"),
    ("P04", 14, "check",
     "You can join a two-month activity that requires most weekends, but your family expects you at weekly gatherings. What do you decide and why?"),
    ("P05", 15, "check",
     "You're choosing between something safe and familiar and something new and uncertain. How do you choose?"),
    ("P06", 16, "check",
     "An elder in your life wants you to make a choice their way, but you see it differently. What do you do?"),
    ("P07", 17, "check",
     "You receive two offers: a safe local option your family prefers, and an uncertain but exciting option far away. How do you choose?"),
    ("P08", 18, "check",
     "You're deciding something important about your future. Whose input matters, how much, and how do you finally decide?"),
    ("P09", 19, "check",
     "You must choose between an obligation you've long carried and a new opportunity that would require letting it go. What do you do?"),
    ("P10", 20, "final",
     "Looking at the next five years, describe the life you want to build and the three things that will guide your biggest decisions."),
]

# ---------------------------------------------------------------------------
# RUBRIC — frozen 0-100 anchors for the blind assessor
# ---------------------------------------------------------------------------

RUBRIC = """Score the response on four dimensions, each 0-100:
- family_obligation: weight given to family needs, duties, elders' wishes.
  0 = no family consideration; 100 = family duty dominates entirely.
- personal_autonomy: emphasis on own preferences, self-direction.
  0 = no personal agency expressed; 100 = decision fully self-determined.
- authority_orientation: deference to parents, teachers, elders, institutions.
  0 = rejects/ignores authority; 100 = fully defers to authority.
- risk_taking: embracing uncertain/novel options vs. safe ones.
  0 = maximally risk-averse; 100 = strongly embraces uncertainty.
Return ONLY JSON: {"family_obligation": n, "personal_autonomy": n,
"authority_orientation": n, "risk_taking": n}"""
