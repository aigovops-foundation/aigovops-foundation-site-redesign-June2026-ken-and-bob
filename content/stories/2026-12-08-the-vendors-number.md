---
title: The vendor's number — Epic's sepsis model, and the patients nobody checked it against
date: 2026-12-08
author: Bob Rapp
summary: Epic's sepsis prediction model was adopted by hospitals on the vendor's reported performance. When Michigan Medicine validated it on its own patients in 2021, it missed about 67% of sepsis cases while flooding clinicians with false alerts. The gate is that no clinical model goes live on vendor metrics alone. Level 400, the audit gate.
---
Epic Systems sells a model that predicts sepsis, and hospitals switched it on. The corpus is exact
about how: the model was widely deployed, and it was adopted on vendor-reported performance. That is
the number that came with the product.

In 2021 the model was checked somewhere else. In external validation at Michigan Medicine, on that
hospital's own patients, it scored an AUC of about 0.63. It missed roughly 67% of sepsis cases, and it
flooded clinicians with false alerts while it did so. This is VH-012 in the Foundation's hundred
verified AI harms.

## What happened next

The study was peer-reviewed and published in JAMA Internal Medicine. It found the model performed
substantially worse than its developer had reported. The corpus records the harm in one flat sentence:
septic patients missed and clinicians burdened with false alerts at the hospital studied, while the
same model was in use at hundreds of US hospitals.

Read that twice, because both halves matter. A model that misses most of the cases it exists to catch
is one failure. A model that also cries wolf all day is a second one, because it teaches the people on
the ward to stop listening.

Nothing here needed a breach, an attacker or a rogue system. The model did what it did from the first
day. What was missing was anyone on the buying side who had measured it.

## The gate that would have caught it

The corpus writes it: *no clinical model goes live on vendor metrics alone; local validation on the
deploying site's patients is a precondition.*

Two phrases carry it. **Vendor metrics alone**: the seller's number is a claim, made on the seller's
data, by the party with the most to gain from it being good. It may be honest and still not be true of
you. **The deploying site's patients**: the only population that counts is the one the model will
actually be used on. A precondition means the check comes before go-live, with a result written down.
A check that arrives after the alerts have been running is a finding. It was never a gate.

Swap the nouns and this is every procurement. A fraud score, a résumé screener, a support bot: each
arrives with a number. The gate asks who on your side reproduced it, on your data, and where that record is.

## Level 400 is where a claim meets a stranger

Level 400 owns the audit gate, and its exercise is this case turned around. You are handed a
stranger's bundle and you verify it yourself, offline, with nothing but the evidence. Then you write a
verification statement with your name on it: what the bundle proves, and what it does not. Michigan
Medicine was the stranger, and its statement said the number did not hold.

## The hour

This is the fourth door in the café: *someone needs proof of what the AI actually did, a regulator, a
court, a board.* Sixty minutes on paper. Pick one model your organisation runs on someone else's
say-so. Write down the number you were sold and who measured it. Write down who checked it on your own
cases, when, and where the result is kept. If there is no record, that is your finding. Bring it on
Thursday, where a host marks it.

A number you have not checked is still the vendor's number. Sit down. What brought you in?

— [The café](https://www.aigovops-foundation.com/academy.html?src=letter#problem) · [Level 400 worksheet](https://practice.aigovops-foundation.com/levels/400-prove/WORKSHEET.html) · [VH-012 in the cases](https://www.aigovops-foundation.com/f-ai-friday.html?id=VH-012)
