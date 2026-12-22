---
title: 'Data and "tokens" a 30 year old human "trains" on'
date: 2023-05-23
summary: 'A back-of-the-envelope upper bound: about 159 petabytes, or 31,728 trillion tokens, by age 30.'
lesswrong: https://www.lesswrong.com/posts/ftEvHLAXia8Cm9W5a/data-and-tokens-a-30-year-old-human-trains-on
---

I did some calculations with a bunch of assumptions and simplifications but here's a high estimate, back of the envelope calculation for the data and "tokens" a 30 year old human would have "trained" on:

- Visual data: 130 million photoreceptor cells, firing at 10 Hz = 1.3Gbits/s = 162.5 MB/s over 30 years (aprox. 946,080,000 seconds) = 153 Petabytes
- Auditory data: Humans can hear frequencies up to 20,000 Hz, high quality audio is sampled at 44.1 kHz satisfying Nyquist-Shannon sampling theorem, if we assume a 16bit (cd quality)\*2(channels for stereo) = 1.41 Mbits/s = .18 MB/s over 30 years = .167 Petabytes
- Tactile data: 4 million touch receptors providing 8 bits/s (assuming they account for temperature, pressure, pain, hair movement, vibration) = 5 MB/s over 30 years = 4.73 Petabytes
- Olfactory data: We can detect up to [1 trillion smells](https://www.nih.gov/news-events/nih-research-matters/humans-can-identify-more-1-trillion-smells#:~:text=Humans%20can%20distinguish%20more%20than,more%20discriminating%20than%20previously%20thought.) , assuming we process 1 smell every second and each smell is represented a its own piece of data i.e. log2(1trillion) = 40 bits/s = 0.0000050 MB/s over 30 years = .000004 Petabytes
- Taste data: 10,000 receptors, assuming a unique identifier for each basic taste (sweet, sour, salty, bitter and umami) log2(5) 2.3 bits rounded up to 3 = 30 kbits/s = 0.00375 MB/s over 30 years = .00035 Petabytes

This amounts to 153 + .167 + 4.73 + .000004 + .00035 = 158.64 Petabytes assuming 5 bytes per token (i.e. 5 characters) amounts to 31,728 T tokens

This is of course a high estimate and most of this data will clearly have huge compression capacity, but I wanted to get a rough estimate of a high upper bound. [Here's](https://docs.google.com/spreadsheets/d/19L_6t76tIOKyxQpS_Md-FnI6eN6uXzr4iSKZnbJpN9Y/edit?usp=sharing) the google sheet if anyone wants to copy it or contribute

## Discussion

The motivation for this was [chinchilla's wild implications](https://www.lesswrong.com/posts/6Fpvch8RR29qLEWNH/chinchilla-s-wild-implications) post by [**nostalgebraist**](https://www.lesswrong.com/users/nostalgebraist) and in general the idea that humans "need" much less data to train on than AI.

According to these calculations humans "train" on a lot of Petabytes, around 5 Petabytes per year which amounts to ~1000 T tokens. Given that we're only training our current models on the order of 1 T tokens, the argument that the human brain is more efficient at learning with less data than current LLMs is not fair. Geoff Hinton changing his mind recently about the efficiency of backpropagation from a less efficient to a much more efficient learning algorithm than what the brain is doing, reinforces this point.
