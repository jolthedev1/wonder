# Aesthetic gap analysis: edition-001 (written by the house_stylist agent, not by Claude Code)

The contact sheet for edition-001 (a sea-going train serving lighthouses) shows a strong core premise in A1, B4, and C3, but the majority of the frames retreat into gloomy, sentimental period-drama documentary (A2, B1, B2, B3, C2) that completely hides the extraordinary situation. Compared to the owner's positive references [5]-[8]—which feature crisp daylight, a single unmistakable subject, and instant deadpan charm—too many of these frames are dark, cramped, over-framed, or visually ordinary. The three rows (A/B/C) do not feel like three cohesive visual identities for one publication; instead, they scatter across moody cinema, stock-like still life, and small-scale bookplate illustration without a unifying house finish or framing device. Only A1 and C3 hit the crisp, sunlit, immediately legible Wonder register.

## Gaps
- **Observed:** In A2, B1, B2, B3, and C2, a stranger cannot tell what is extraordinary about this world; they look like ordinary heritage-railway or coastal documentary photographs. In contrast, every positive reference photograph ([5], [6], [7])—the penguin golfer, the polar bear in a deckchair, the astronaut mowing the lawn—makes the extraordinary premise unmistakable in a single second.
  - Cause: The brief commissioned generic 'supporting atmosphere' shots (sleeping child, dark corridor, polishing a lens, tiled station) without requiring the extraordinary premise to be visibly active in each frame.
  - Lever: Enforce a 'one-second comprehension' rule in the shot brief: every editorial frame must either show the extraordinary situation directly or show a deadpan, unmistakable artifact of it (like the Antarctic Open scoreboard in [5]).
- **Observed:** Row B (especially B1, B2, B4) and A3 are heavy with gloom, murky shadows, and moody blue-hour or tungsten lighting, drifting toward the subdued, serious tone of negative reference [11]. Positive references [5]-[8] almost universally use clean, open daylight, high clarity, and saturated, confident colour.
  - Cause: Allowing an identity track (Row B) to default to 'moody/cinematic/nocturnal' lighting cues, which image models interpret as dark, low-key period drama.
  - Lever: Set clean daylight and open shadow legibility as the default house lighting discipline unless a specific scene strictly requires night, and ban heavy dark foreground framing (like the blurred door in A3).
- **Observed:** Several frames suffer from cluttered composition and weak subject scale: A3 buries the action behind a giant blurred door handle and a blank wooden sign; B2 is a cramped tangle of chefs, steam, and pans; A4 focuses on an unidentifiable square object next to a fork. Positive references [5]-[7] stage one clear hero subject cleanly against an uncluttered background.
  - Cause: Prompts overloaded with narrative micro-details and 'candid documentary' framing instructions rather than staged editorial composition.
  - Lever: Commission each frame around ONE primary subject occupying 30-60% of the frame with a clean, legible silhouette and simplified background.
- **Observed:** The two illustrations (C1 and C4) are tiny in subject scale, quiet, and bookplate-like—closer to the muted almanac feel of negative reference [12] than the bold, full-bleed, vintage travel-poster confidence of the Chapter Barrier in positive reference [5].
  - Cause: Illustrations were generated as small, delicate spot art rather than bold, tactile vintage poster compositions with strong figure-ground contrast.
  - Lever: Specify bold vintage-poster scale, tactile lithograph/screenprint texture, and a clear, large focal subject for all editorial illustrations.
- **Observed:** None of the frames share a Wonder presentation layer (ivory editorial border, consistent aspect ratio, captioning, or wordmark placement), making the contact sheet read like a loose folder of unrelated AI generations rather than a publication like [6].
  - Cause: Evaluating raw, unframed model outputs in a bare grid instead of compositing them into Wonder's house card/frame system.
  - Lever: Apply Wonder's deterministic ivory border and typographic framing via code before review so every piece is judged as a publication page.

## Working
- A1 (steam train running on submerged tracks in bright turquoise water) is immediately legible, sunlit, and captures the exact 'extraordinary presented as everyday' spirit of [6] and [8].
- C3 (waiter in a crisp white jacket stepping out of a train door with a silver cloche over the open sea) delivers genuine deadpan humour, bright daylight, and instant comprehension.
- The core world—a formal railway service operating across open water to lighthouses—has strong editorial range when the water and the train are both clearly visible.

## Image-model failure traits
- Over-sharpened, HDR-like micro-contrast and synthetic skin/prism sheen in C2 (the lighthouse keeper portrait).
- Muddy, painterly motion-blur and awkward hand/object geometry in B2 (the chef balancing a precarious stack of plates in steam).
- Ambiguous, hallucinated still-life object in A4 (a weird flat block of butter/stone/cloth sitting on a napkin).
- Heavy artificial foreground vignette/blur and illegible blank sign in A3.

## Process failures
- Testing three wildly different visual identities (A/B/C) across mixed mediums without a shared house look or consistent lighting/finish discipline.
- Spending half the contact sheet on generic 'filler' human-interest shots (A2, B1, B3, C2) that do not advance or even show the edition's extraordinary premise.
- Reviewing raw unframed generations rather than testing how the photography, illustration, and product sit together in Wonder's actual publication grid.
