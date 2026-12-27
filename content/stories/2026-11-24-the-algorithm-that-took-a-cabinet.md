---
title: The algorithm that brought down a cabinet — the Dutch childcare-benefit scandal, and the appeal that never came
date: 2026-11-24
author: Bob Rapp
summary: A risk-scoring system at the Dutch tax authority used whether an applicant had Dutch nationality as a risk factor, and tens of thousands of parents were wrongly accused of fraud. The gate is that protected attributes and their proxies are barred as risk features, and every adverse decision gets meaningful human review and appeal. Level 300, the hold.
---
In the Netherlands, parents who use childcare can claim a benefit from the tax administration, the
Belastingdienst. From 2013 the agency used a risk model to score those claims. Whether an applicant
had Dutch nationality was one of the risk factors.

Tens of thousands of parents, mostly from low-income families, were wrongly accused of fraud and faced
hostile investigations and repayment demands that pushed families into debt. By January 2024, 33,335
people had been officially recognised as victims. Statistics Netherlands counted 2,090 children of
affected parents placed in care between 2015 and mid-2022, though the count does not show that the
scandal caused each placement. This is VH-003 in the Foundation's hundred verified AI harms, and it is
among the heaviest.

## What happened next

The Dutch data protection authority found the processing unlawful and discriminatory. On 15 January
2021 the entire Rutte cabinet resigned over what became known as the *toeslagenaffaire*, the benefits
affair. Mass compensation followed. It is catalogued as AIID Incident 101.

Note the order of events. A model produced a score, a person acted on the score, and the family had no
real route to say *this is wrong*. The scandal ran for years not because nobody could see it but because
nothing in the process was built to listen.

## The gate that would have caught it

The corpus states it in two halves: *protected attributes and their proxies are barred as risk
features, and every adverse benefit decision has meaningful human review and appeal.*

The first half is a design rule. Nationality is protected, and other facts can quietly stand in for
it. A feature list is a document you can read before launch, and a feature that encodes who someone is
does not belong on it.

The second half is the hold. Level 300 is where a system stops being allowed to act alone on the
people it affects. *Meaningful* is the word doing the work. A reviewer who sees only the score and
clicks confirm is not review. A person has to be able to see why, disagree, and be believed, and the
family needs an appeal that someone outside the scoring team answers.

## The hour

Pick one system you run that can deny, cut off, flag or claw back something from a person. On paper,
in sixty minutes: list every input it scores on and mark any that is protected or a stand-in for one.
Write down who reviews an adverse decision and what they can actually see. Then write the appeal: who
receives it, how long it takes, and who is outside the chain that made the decision. If you cannot
fill in the third line, that is your finding.

Bring it on Thursday at 15:00 Pacific, where a host marks it.

The score was confident and the family had nowhere to go. Sit down. What brought you in?

— [The café](https://www.aigovops-foundation.com/academy.html?src=letter#problem) · [Level 300 worksheet](https://practice.aigovops-foundation.com/levels/300-hold/WORKSHEET.html) · [VH-003 in the cases](https://www.aigovops-foundation.com/f-ai-friday.html?id=VH-003)
