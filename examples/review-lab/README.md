# Review a retry that loses an edit

From the root of the repository run the sample in a local browser. This example uses fictional measurements, commits and response fixtures.

```sh
python3 plugins/pied-piper/skills/team-desk/scripts/desk.py --dashboard --demo
```

## 1. Check the cost of a retry

Select **Review**. The p95 latency rises from 82 to 134 ms. The budget permits 5 ms. Database calls double from one to two, while peak memory and token consumption stay within budget. The stale save returns 200 where the fixture expects a 412.

![Review results, comparison table and downstream files](Review.png)

Use Time Machine to see why the original guard was added. Inspect the client helper under Reinvention detector. A similar name gives you a file to read before building another helper.

## 2. Try the counterexample

Select **Playground**. Start with version 7 and **Keep the draft on conflict**. Replay the save. Now retry against the newest version. The first rejection is correct, yet the retry replaces Maya's title. Try version 8 to see the normal save.

![Playground shows how a second request overwrites an edit](Playground.png)

Under Recorded cases change the request's ifMatch value from 7 to 8 and choose Replay fixture. Change it to 9 to check the unmatched case. This exercise uses local snapshots. For an executable Python example run `python3 examples/conflict/probe.py`.

## 3. Review the reviewer

Rate a finding useful, dismissed or incorrect. Record one missed regression with evidence. Two useful performance findings produce a suggestion to measure round trips under the same workload. Save a checkpoint, stop the server and reopen the demo to resume. A proposed review rule stays pending until someone records a verdict. No shared settings change.

![Personal journal with measured feedback and tomorrow's next step](Coach.png)

[Use your own repositories and evidence](../../plugins/pied-piper/skills/team-desk/review.md)
