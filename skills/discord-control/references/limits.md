# Discord's limits

Read this when a file, a message or an action might be too big, or when Discord refuses something. Checked in December 2026.

**Do not answer from memory, and never shrink a file without a reason.** `limits` shows the numbers for this account, `limits TARGET` also counts the server's boost level. If a file is under that number, send it as it is.

## Files

| Who | Per file |
|---|---|
| No Nitro | **20 MB** (not 8, 10 or 25: those are old numbers that some help pages still show) |
| Nitro Basic | 50 MB |
| Nitro | 500 MB (some Discord pages say 1 GB; this tool stops at 500) |
| Everyone in a server with boost level 2 / 3 | 50 MB / 100 MB |

- The higher number wins: account or server. In DMs and groups only the account counts.
- The limit is for each file, not for the whole message. Discord takes 10 files per message, `send` takes one at a time.
- Too large? Tell the user the size and the limit, then let them choose: compress it, split it, or share a link they made. Do not compress on your own.
- Discord is testing other sizes with some users. If the user says their limit is higher, they can send the file in the app themselves.

## Messages

| What | Limit |
|---|---|
| Length | 2000 characters, 4000 with Nitro |
| Different reactions on one message | 20 |
| Pins in one chat | 250 |
| Stickers in one message | 3 |
| Slow mode | set per channel, up to 6 hours. Error 20016 means wait |

## Account

| What | Limit |
|---|---|
| Friends | 1000 |
| Blocked people | 5000 |
| Servers | 100, 200 with Nitro |
| People in a group DM | 10 |
| Private note about a person | 500 characters, 1500 notes in total |

## Servers

| What | Limit |
|---|---|
| Channels, with categories | 500, and 50 in one category |
| Categories | 50 |
| Roles | 250, names up to 100 characters |
| Invite links | 999 |
| People in one thread | 1000 |
| Audit log | 45 days back |
| Emojis at boost level 0 / 1 / 2 / 3 | 50 / 100 / 150 / 250 |
| Stickers at boost level 0 / 1 / 2 / 3 | 5 / 15 / 30 / 60 |

## Too many requests

- The tool paces itself: short bursts at full speed, then slower for many requests of one kind. Do not add your own pauses, and do not run commands at the same time to go faster.
- When Discord says wait, the tool waits up to 15 seconds and tries once more, because a refused request was not carried out. A longer pause stops with `asked for a pause`, and every later command stops too until it is over. Tell the user the time. Never retry in a loop.
- `wait` and `chat` listen to the app instead of asking Discord. Never poll with `read`.
- Known: 5 messages in 5 seconds per chat, 4 reactions per second. Discord does not publish the rest and changes it. Many messages, friend requests or new groups in a short time can get an account restricted.

## What the error codes mean

| Code | Meaning |
|---|---|
| 40005 | File too large |
| 50007 | The person does not accept DMs from the user. Do not retry |
| 20009 | Discord's filter blocked the content for this person |
| 20016 | Slow mode, wait |
| 20028 | Too many messages in this channel |
| 30001 / 30002 | Server limit / friend limit reached |
| 30003 / 30010 | Pin limit / reaction limit reached |
| 50083 | The thread is archived |

Sources: Discord's developer docs (Uploading Files, error codes), File Attachments FAQ, and Account Caps page. That last page still shows the old 10 MB.
