# Retention and virality: what the research says

Compiled from creator, platform-tool and editing sources (November 2026). Most numbers come from vendor blogs or vendor datasets, so treat them as **rules of thumb to test**, not platform facts. The user's own retention curve beats any rule here.

## 1. The hook decides everything

- Viewers decide to stay or swipe within about **1.5-3 s**. A common short-form structure: hook in 0-3 s, the promise or why-watch in 3-5 s, the content, then a short ending.
- **Cut every slow opening:** logo stings, "hey guys", greetings, setup sentences. In OpusClip's 13.5M-clip analysis, branded intros appear in about 1% of clips. If the first sentence takes more than 3 s to get to the point, rewrite it or start later.
- **Hook types that work:** a shocking or unexpected statement, a direct question, the problem, the result first, a bold claim, or a visual shock (the peak moment itself).
- **Plan for sound off.** Many people scroll muted at first, so the opening needs on-screen text or a visual that works without audio.
- When clipping long recordings, the best hook is often deep inside them (minute 20). Search the whole transcript and the energy peaks for it.

## 2. Pacing and pattern interrupts

- Keep things moving. Short form: a visual change every few seconds (often quoted as 2-4 s, but no primary source exists). Vary shot length: identical clip lengths feel robotic.
- **Pattern interrupt** = any deliberate break in what the viewer has gotten used to: a zoom, an SFX, a text pop, an angle change, B-roll, a graphic. Long form: roughly every 15-60 s. Buffer reported a retention jump after adding angle changes, B-roll and on-screen graphics.
- Remove dead air, fillers and false starts. End a beat slightly early, while it's still rising. Cut on motion to hide edits.
- Fast editing can't save weak structure. Long form needs a chain of early payoffs that lead to deeper questions.

## 3. Open loops and re-hooks (long form)

- An **open loop** previews something coming later ("in a minute you'll see why this broke everything"). The rhythm: deliver one promise and open the next in the same breath.
- Re-state the core question or goal periodically, especially around minute 8 and after any slow stretch.
- Diagnose with the retention curve:
  - Drop in the first seconds → the hook.
  - Steady decline → flat pacing, no interrupts.
  - A cliff → that specific moment.

## 4. Captions

- Captions appeared in **about 80%** of the viral clips OpusClip analyzed, and most used animated word-by-word or pop-on styles. Captions are the cheapest retention fix for gaming clips.
- **Short form:** 1-3 words per beat. 2-3 is the sweet spot most guides give; long form can use up to about 5-7 words and 1-2 lines.
- Use bold sans-serif, high contrast and an outline or shadow. Emphasize at most **1-2 words per phrase**: all caps on full sentences hurts readability, so save caps for reactions and single key words.
- Word-by-word karaoke needs exact timing. If timing is uncertain, use phrase-level pop-on.
- Proofread names and slang, since auto-transcripts get them wrong (`subtitle_settings.fixes`). Test at phone size: shrink the frame and read it once.
- Keep captions and headline text in separate zones so they don't compete.

## 5. Safe zones (vertical)

- Export at 1080x1920. Platform UI covers the bottom (captions, username, about 300-320 px), the right edge (buttons, about 120 px) and a top band. Guides disagree on exact boxes, so a conservative band is **y = 220-1440 px** and x ≤ 960 px for anything important.
- Builder default: subtitles at `y: -0.32` on 9:16, which is about 1267 px from the top (safe). Top memes at `y: 0.58` sit at about 403 px (safe).
- 4:5 and 1:1 feed posts: keep text off the bottom 10%. 16:9: lower third at `y: -0.72`.

## 6. Audio

- **Loudness:** YouTube normalizes to about **-14 LUFS** integrated. TikTok and Instagram publish no target, so -14 LUFS with about **-1 dBTP** true peak is the common safe mix. Platforms turn louder mixes down and quieter ones up.
- **Voice first.** Music sits about 6-10 dB under the voice. Typical starting points: dialogue peaking around -6 to -12 dB, music around -18 to -22 dB under it. In CapCut's linear volume, music at **0.10-0.20** under speech, raised to 0.4-0.6 in speech-free stretches (split it into `audio` items). Trust your ears over numbers.
- SFX must never mask words. Place hits in gaps or on the stressed syllable, and duck game audio under big hits (`duck_game_to`).
- Clean the voice (denoise) before anything else. In CapCut: Audio → Enhance voice / Reduce noise.

## 7. Endings, loops and calls to action

- **Shorts:** a seamless loop. The last frame or line flows into the first (end on the opening frame, or a sentence that completes into the opening line). It should feel complete on the first watch and rewarding on the second. Since a loop removes the natural exit, put any call to action earlier or as on-screen text, not as an end card.
- Outros appear in under 5% of analyzed clips. When you use a call to action, make it specific ("comment your rank", "part 2 tomorrow") rather than a generic "subscribe".
- **Long form:** a short payoff, then an end screen to the next video. No long goodbyes.

## 8. Shares and saves

- Ranking increasingly rewards shares and saves over likes. Give people a reason: a useful takeaway (a summary card at the end of explainers), a relatable reaction (gameplay), or a surprising reveal (documentary).
- Re-cut the hook 2-3 ways to A/B test across posts when the user wants to grow fast. Offer this as `project_name` variants.

## 9. B-roll and music in practice

- B-roll appeared in about 6% of the analyzed clips and music in under 2%. Used deliberately, both stand out. B-roll should **explain** (show what's being said), not just add movement.
- Documentaries: build the story from interviews or narration first, then illustrate. Archive proves something happened, B-roll illustrates. Faster cuts for conflict, breathing room for reflection.

## Sources

- [OpusClip: 50 editing tips from 13.5M clips](https://www.opus.pro/blog/video-editing-tips)
- [OpusClip: 8 things viral TikToks do in the first 3 seconds](https://www.opus.pro/blog/viral-tiktoks-first-3-seconds-2026)
- [Hook engineering: the first 3 seconds (dev.to)](https://dev.to/bulkdl/hook-engineering-the-science-of-the-first-3-seconds-in-short-form-video-2026-2jp9)
- [CapCut: short-form hook patterns](https://www.capcut.com/create/short-form-video-hooks-first-3-second-patterns)
- [Short-form retention benchmarks 2026](https://kineclip.com/blog/short-form-retention-benchmarks-2026/)
- [Search Engine Land: audience retention guide](https://searchengineland.com/guide/audience-retention)
- [AIR Media-Tech: retention cutting past minute 8](https://air.io/en/youtube-hacks/advanced-retention-editing-cutting-patterns-that-keep-viewers-past-minute-8)
- [vidIQ: audience retention secrets](https://vidiq.com/blog/post/audience-retention-secrets-youtube/)
- [Kapwing: how to edit like a YouTuber](https://www.kapwing.com/resources/how-to-edit-videos-like-a-youtuber/)
- [OpusClip: caption best practices for Shorts](https://www.opus.pro/blog/youtube-shorts-caption-subtitle-best-practices)
- [Word-by-word vs full-sentence captions](https://blitzcutai.com/blog/word-by-word-captions-vs-full-sentence-captions)
- [Reap: vertical safe zones](https://reap.video/blog/short-form-video-safe-zones)
- [Social media safe zones 2026](https://postplanify.com/blog/social-media-safe-zones-2026-complete-guide)
- [Frame.io: loudness for YouTube](https://workflow.frame.io/guide/loudness-for-youtube)
- [LUFS targets per platform 2026](https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026)
- [Storyblocks: balancing audio](https://www.storyblocks.com/resources/tutorials/how-to-balance-audio-premiere-pro)
- [vidIQ: looping Shorts](https://vidiq.com/blog/post/double-youtube-watch-time-looping-shorts)
- [CapCut: seamless loop techniques](https://www.capcut.com/create/seamless-loop-videos-continuity-techniques)
- [No Film School: cutting short documentaries](https://nofilmschool.com/2015/11/how-cut-short-documentary-films-part-two-building-story-adding-b-roll)
- [PremiumBeat: editing a documentary](https://www.premiumbeat.com/blog/edit-documentary-film)
- [Descript: making a documentary for YouTube](https://descript.com/blog/article/how-to-make-a-documentary-on-youtube)
- [TikTok algorithm 2026: shares and saves over likes (dev.to)](https://dev.to/stklen/tiktok-algorithm-2026-why-shares-and-saves-matter-more-than-likes-2gb4)
- [Eklipse: viral gaming clips](https://blog.eklipse.gg/beginner-guide-2/viral-gaming-clips.html)
- [Twine: briefing a short-form editor](https://www.twine.net/blog/how-to-brief-a-short-form-video-editor-for-tiktok-reels-or-shorts)
- [Artfolio: questionnaire prompts that halve revisions](https://www.artfolio.com/article/pre-production-questionnaires-15-key-prompts-that-halve-post-edit-revisions)
- [MarketScale: giving clear edit direction](https://www.marketscale.com/resources/platform-basics-101/stop-over-thinking-the-edit-request-how-to-give-clear-direction-without-a-film-d)
