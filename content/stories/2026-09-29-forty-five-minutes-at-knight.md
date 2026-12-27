---
title: Forty-five minutes at Knight Capital — the deploy is the decision
date: 2026-09-29
author: Bob Rapp
summary: In 2012 a faulty deploy sent more than 4 million orders into the market in about 45 minutes. It cost Knight Capital more than $460 million and its independence. No LLM anywhere. The gate it needed is the one your agent needs today: the deploy is a consequential action, and it gets a rule, a kill switch and a rehearsed way back.
---
On 1 August 2012, new trading software at Knight Capital went live with a fault in the deploy. In
about forty-five minutes the firm's systems sent more than 4 million orders into the market while
trying to fill 212 customer orders. Knight was left with several billion dollars of positions it did
not want, and lost more than $460 million. In December 2012 it agreed to be acquired by Getco, and in
2013 it paid $12 million to settle SEC charges without admitting or denying the findings. This is
VH-056 in the Foundation's hundred verified AI harms.

There is no large language model in this story. It is in the corpus anyway, because the lesson
predates the technology and outlives it: *the deploy is the decision.* Everything that happened in
those forty-five minutes was decided the moment the change went live, by whatever process let it go
live.

## The gate that would have caught it

The corpus writes it plainly: *algorithmic systems with market-moving authority have deploy gating,
kill switches, and rehearsed rollback.*

Three things, and none of them is clever. A gate on the deploy, so that a change to a system with
authority over money is itself a consequential action — reviewed, bound to what exactly is
shipping, and leaving a receipt. A kill switch that a named person can pull without a meeting. A
rollback that has been rehearsed, so that "turn it off" is a practiced motion and not an
improvisation at 09:45 with the number climbing.

Last week's story was the one-dollar Tahoe: a rule has to live outside the model. This week is
the other half of level 200: the rule has to live in the pipeline, because the pipeline is where the
consequential action — shipping — actually happens.

## What it looks like in CI

At level 200 you put a policy beside your agent and run the policy gate on every pull request. The
gate does two things. It validates the policy (is it well-formed, does every consequential action
have a tier and a decision) and it compares the policy to the one on `main`. A change that weakens
a rule — a `deny` that becomes an `allow`, a `C3` that becomes a `C1` — is refused, and the refusal
is a receipt: what changed, who changed it, the diff.

That is Knight's missing gate at the size of one repository. Not "be careful when you deploy," but
a merge that cannot happen when the rule got weaker, and a record that says so.

## The hour

This is the second door in the café. Sixty minutes and one install: read both cases, list your
agent's three consequential actions, write the policy in plain words and as YAML, validate it,
change one line, watch the diff, then bring the refused merge on Thursday at 15:00 Pacific, where a
host marks it.

If your system has no deploy gate today, you are not behind — most don't. You are exactly where
Knight was at 09:29. Sit down. What brought you in?

— [The café](https://www.aigovops-foundation.com/academy.html?src=letter#problem) · [Level 200 worksheet](https://practice.aigovops-foundation.com/levels/200-retrofit/WORKSHEET.html) · [VH-056 in the cases](https://www.aigovops-foundation.com/f-ai-friday.html?id=VH-056)
