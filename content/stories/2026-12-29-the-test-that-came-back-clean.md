---
title: The test that came back clean — Twitter's photo cropper, and the second look that found the bias
date: 2026-12-29
author: Bob Rapp
source: https://blog.x.com/en/engineering/sharing-learnings-about-our-image-cropping-algorithm
source_title: Twitter Engineering, Sharing learnings about our image cropping algorithm (19 May 2021)
summary: From 2018 Twitter used a model to decide which part of a photo people saw in their timeline. In 2020 users noticed it seemed to prefer lighter-skinned faces. Twitter's first analysis had found no bias, a second one did, and the company published the numbers and stopped cropping standard-shaped photos in its phone apps. The gate is that representation is measured up front and outsiders have an easy way to report what you missed. Level 200, the retrofit.
---
In 2018 Twitter, now X, handed a small decision to a model. To keep photos a consistent size in the
timeline, the model chose which part of each one people would see. It had learned from eye-tracking
studies, which record where people look first, and it cropped to the spot most likely to draw the eye.[^1]

In September 2020 users started posting experiments. Put two people in one picture, and the crop
seemed to keep the lighter-skinned face and lose the other one.[^2] This is VH-081 in the
Foundation's hundred verified AI harms.

## What happened next

Twitter had already looked for this. On 1 October 2020 it wrote that its analyses to date "haven't
shown racial or gender bias." In the same post it said it should have published how it ran that test,
so that others could repeat it, and that it "should've done a better job" of seeing the potential for
harm when it designed the product. It promised to test again.[^3]

The second look came out in May 2021, and it found what the first had not. Twitter compared pairs of
faces and measured how far the model strayed from an even choice. It leaned 8% toward women over men
and 4% toward white people over Black people. Among women, it leaned 7% toward white women. A
separate check, on whether the model cropped to women's bodies instead of their faces, found no
evidence that it did.[^4]

Twitter published those numbers, and the code behind them.[^5] By then its phone apps were showing
standard-shaped photos whole, with a preview of what everyone else would see. Its conclusion: "how to
crop an image is a decision best made by people."[^4]

Then it asked outsiders to keep looking. That August it ran a public contest to find more bias in the
same model. Entrants showed that it rarely picked out people with white hair, and that it favored
English over Arabic script in memes.[^6] Twitter's own post in May had covered race and gender only.

## The gate that would have caught it

The corpus writes it: *when an automated component decides what humans see of other humans,
demographic representation is measured up front and external researchers have a low-friction path to
surface disparities.*

Two phrases carry it. **Measured up front**: a clean result is only as good as the test behind it. If
nobody can see how you tested, nobody can tell you what you left out. **A low-friction path**: users
spotted this one and said so in public, on the product itself. Most systems have no such place, so
somebody has to build it: an address, a form, a named person who reads what comes in.

## Level 200 is where you start if it is already running

Level 200 is the retrofit, and this one ended well. The feature had been live for more than two years.
The team tested it again, showed the work, and, for standard-shaped photos in its phone apps, took the
model out of a decision it did not need to make. Level 200 asks of one system: *what does it decide about people, when did we last check, and who outside the
team could tell us we are wrong?*

## The hour

This is the second door in the café: *we're already using AI and need to put a gate around it.* Sixty
minutes on paper. Pick one tool you already run that chooses what people see of other people: a
ranking, a shortlist, a suggested photo. Write down when it was last tested, on which groups, and one
group that test left out. Then write how an outsider who spots a problem would reach you, and who
reads that message. Last, ask whether the tool needs to make this choice at all. If the only test on
file says "no issues found" and nobody can say how it was run, that is your finding.

The café is closed this Thursday for the holiday. Bring it on Thursday 7 January, where a host marks it.

The first test came back clean. The second one was worth more. Sit down. What brought you in?

— [The café](https://www.aigovops-foundation.com/academy.html?src=letter#problem) · [Level 200 worksheet](https://practice.aigovops-foundation.com/levels/200-retrofit/WORKSHEET.html) · [VH-081 in the cases](https://www.aigovops-foundation.com/f-ai-friday.html?id=VH-081)

[^1]: How the cropper worked: [Twitter Engineering, 24 January 2018](https://blog.x.com/en/engineering/smart-auto-cropping-of-images).
[^2]: Users' posts: [CBS News, 25 September 2020](https://www.cbsnews.com/news/twitter-image-cropping-algorithm-racial-profiling/).
[^3]: The first test, and what Twitter said about it: [Twitter, 1 October 2020](https://blog.x.com/en_us/topics/product/2020/transparency-image-cropping).
[^4]: The second test, and the change to the phone apps: [Twitter Engineering, 19 May 2021](https://blog.x.com/en/engineering/sharing-learnings-about-our-image-cropping-algorithm).
[^5]: The published code: [the researchers' paper](https://arxiv.org/pdf/2105.08667), which links to it.
[^6]: The public contest: [Twitter Engineering, 7 September 2021](https://blog.x.com/en/engineering/learnings-from-the-first-algorithmic-bias-bounty-challenge).
