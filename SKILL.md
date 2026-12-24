---
name: repost-picker
description: Keeps a log of what's been posted and picks old posts that are ready to go out again, without repeating one too soon or showing the same person two days in a row. Use when someone has a lot of old videos or posts and asks what to repost, wants to fill empty days, or keeps losing track of what already went out.
---

# Repost Picker

A Claude skill by [xolovetee](https://xolovetee.com/?utm_source=github&utm_medium=readme&utm_campaign=repost-picker).

Most of your followers never saw it the first time. This picks what's ready to go again and keeps track, so nothing repeats too soon.

## Set it up (once)

Ask these, all together:

1. Which apps do you post on?
2. Where can I see what you've already posted? A scheduler, an export or your profile.
3. How long should a post rest before it goes out again? Suggest 60 days.
4. How many reposts a week, and which days?
5. Anything that should never go out again? Old prices, past sales, people you no longer work with.
6. Do other people show up in your posts?

Then make `log.csv`, one row for every time something went out, with these columns:

```
title,date,platform,person,views,again
```

Write dates like 2027-01-05. `person` is who's in it, with "and" between two people. Put `no` under `again` if it should never go out again. Those two and `views` can be empty.

Get it from a connection or an export, not from memory. Use the same title every time the same post goes out.

Count a scheduled post as posted, so it never gets picked twice.

## Pick

From this skill's folder:

```
python3 scripts/repost.py log.csv --from 2027-01-10 --days 7 --platform tiktok
```

Only posting some days? Add `--only mon,wed,fri`.

- **Never reposted goes first**, most views at the top.
- **Then whatever has waited the longest.** After a repost, it goes to the back of the line.
- **The same person is never on two days in a row**, counting what's already scheduled.
- **An empty day is fine.** It's better than a repeat.

No Python? Follow the same rules by hand, and show your math for the days rested.

**In the regular Claude app,** files may not carry over to a new chat. Give them the updated `log.csv` as a download each time, and ask for it at the start of the next one.

## Check every pick before it goes on the calendar

The script only knows dates. Watch the video or read the post, and ask:

1. **Is it still true?** Prices, offers, dates, features, job titles.
2. **Is it still the right season?** No "Happy New Year" in March.
3. **Do the link and the call to action still work?**
4. **Is everyone in it still okay with being in it?**
5. **Is there a watermark from another app?** Use the original file.

If one fails, mark `again` as `no` or fix it, then run it again.

Write a fresh caption that fits today. Keep the hook that worked, unless they want to test a new one. Look up the app's current rules on reposting, because they change.

## Show them

| Day | Post | Last out | Why it's ready |
|---|---|---|---|

They say yes, swap or skip. **Never schedule or post without a yes.** Once it's scheduled, add a row to the log the same day.

## Rules

- **Never delete an original** to repost it.
- **Log first, then pick.** If the log is missing a week, fill it in before you pick anything.
- A repost that does better than the original is worth making into something new. Tell them.
