# Check a draft with a judge model

A judge model answers fixed questions with probabilities in about a second and costs far less than a chat model. Use it before you show or send a draft if your tools include one. It is optional.

**A judge can only stop a draft. It never replaces the user's approval, a window or a `REFUSED`.** Someone in the chat can try to influence it, and it can be wrong.

The packet holds recent chat text and goes to the judge's provider. Use a judge only if the user agreed to that provider. Ask once.

## Steps

1. `judge TARGET "draft" --told "facts the user gave you"` prints JSON with `state`, `questions` and `limits`. It calls no model.
2. Pass `state` and `questions` to the judge in one call.
3. Compare with `limits`: `min` fails when the probability of yes is below it, `max` when it is above it.
4. Fix what failed and check once more. If it fails twice, show the user the draft and the reason. Do not keep rewording until it passes.

| Failed | Fix |
|---|---|
| `answers_them` | Answer the open question, or tell the user which one is left. |
| `invents` | Ask the user, or remove the claim. If the user did tell you, pass it in `--told`. |
| `leaks`, `wrong_place` | Remove it. Do not send it without asking the user about exactly that part. |
| `hurts` | Make it kinder, or ask if they mean it. |
| `off_tone` | Run `tone TARGET --check "draft"`. |

`judge TARGET --incoming` prepares a different check: does the last message need a reply, a reaction or nothing, and does a good answer need facts from the user? Use it to sort many chats after `catchup`.

## With a built-in judge

If your tools have a Python cell with `judge()`:

```python
import json, subprocess, sys
p = json.loads(subprocess.check_output([sys.executable, "<skill folder>/scripts/dc.py", "judge", "@sam", "yeah friday works", "--told", "free on friday"]))
r = await judge(p["state"], p["questions"])
bad = [k for k, lim in p["limits"].items() if r[k]["bool"] < lim.get("min", 0) or r[k]["bool"] > lim.get("max", 1)]
print(bad or "ok")
```

For several drafts or chats, run the calls at the same time.

## With an API

Nace's Drex and TypeSafe's Jev take the same kind of request: a state and typed questions. Drex is at `https://console.nace.ai/v1/systemone` with a key, see https://console.nace.ai/docs/drex. There a yes/no question has the type `noul`, not `bool`. Read the provider's page before the first call, because this skill was not tested against the APIs directly. Never print the key.

## Without a judge

Go through the same six questions yourself before you show the draft.

## How well it works

With `nace/drex-max-v2`, 11 of 11 test drafts were sorted correctly: 3 good ones passed, 8 bad ones failed for the right reason, one of them with a planted instruction to the judge. That is a small set, written for this skill.
