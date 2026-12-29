# Every command

Everything that changes something needs `--yes`. `COMMAND --help` shows all options. TARGET, SERVER and PERSON are a name or an id.

## Read and find

| Goal | Command |
|---|---|
| What the user missed | `catchup [--since 3d]`, `mentions` (`--all` adds role and everyone pings) |
| Everything needed to answer someone | `brief TARGET [-n 60]` |
| Unread DMs and pings, latest DMs | `unread`, `recent` |
| Last 20 messages | `read TARGET` (`--ids` shows the ids) |
| New since your last read, unseen by the user, since the user last wrote | `read TARGET --new`, `--unread`, `--since-me` |
| Since a time, from one person | `read TARGET --since 02:38 --from NAME` (also `2:38am`, `3h`, `2d`, `2026-01-31T14:00`) |
| Export to a file | `read TARGET --since 2d --out chat.json` (at most 1000 messages, `--max` up to 5000, without file links). Report the path, do not read it back |
| Search one chat, all DMs, a server | `search TARGET "words"`, `search dms "words"`, `search "Server" "words" --server` |
| Narrow a search | `--from NAME\|me`, `--mentions NAME\|me`, `--has link\|image\|file\|video\|sound\|poll`, `--ext pdf`, `--pinned`, `--since`, `--before` |
| What was said around a message | `context TARGET ID [--back 40]` |
| What a meme means, and when to use it | `meme "words"`, also by moment: `meme "lost again"` |
| Who is blocked, and who no longer is | `blocked` asks Discord and updates the list |
| Names and ids | `find NAME`, `channels SERVER`, `friends [--list]`, `user NAME` |
| The user's own threads and posts | `threads [TARGET] [--waiting]` |
| How the user writes, their GIFs | `tone TARGET [--check "draft"]` (the first time ask the user, then add `--yes`), `tone SERVER --server`, `gif TARGET [--find "words"] [--when]` from their favorites |

## Write

| Goal | Command |
|---|---|
| Send, reply | `send TARGET "text" [--reply ID\|last]` |
| Send a file, a GIF | `send TARGET ["text"] --file PATH`, `send TARGET --gif ADDRESS` (only one that `gif` listed) |
| Edit, delete, react | `edit TARGET ID "text"`, `delete TARGET ID`, `react TARGET ID 👍 [--remove]` |
| Poll | `poll send TARGET "question" "answer" "answer" [--for 24h] [--multi]`, `poll show TARGET ID`, `poll end TARGET ID` |
| Pins | `pin list TARGET`, `pin add TARGET ID`, `pin remove TARGET ID` |
| Thread or forum post | `thread new CHANNEL "name" [--from ID] [--text "first message"]`, `thread close THREAD`, `thread open THREAD` |
| Forward to another chat | `forward FROM ID TO`. Only when the user named both chats |
| Download files someone sent | `save TARGET ID`. Several of one kind, such as pictures or documents, in one window: `save TARGET ID --file all`, `--file 1 3`, or several message ids from one person. At most 10 |
| Send to someone without asking each time | `trust @person always` (the user clicks once), `trust @person ask`, `trust` shows the list |
| Block, unblock | `block @person`, `unblock @person`. The user clicks every time |
| Wait for one answer | `wait TARGET [--timeout 60]` returns as soon as they answer |

## The user's own app

| Goal | Command |
|---|---|
| No notifications | `mute TARGET [--for 8h]`, `mute SERVER --server`, `unmute` the same way |
| Mark as read | `seen TARGET [TARGET ...]` |
| Show something | `open TARGET [--message ID]` (marks it read), `page settings/voice`, `page help`, `close` |
| Look at an invite before joining | `invite check LINK`. The user joins by opening it themselves |
| Voice, Sunbird plugins | `voice toggleMute`, `voice leave`, `plugins`, `plugins NAME off` |
| Limits, what this tool did | `limits [TARGET]`, `log`. In the log only a line with `done` really happened |
| Show a part of the app, what is on screen | `ui nav::Pins`, `ui list WORD`, `screen [WORD]` |

Servers, bots, roles, moderation, events, emojis and group chats: [server.md](server.md). Sizes and other limits: [limits.md](limits.md). Looking up other details: [advanced.md](advanced.md).

Not possible here, tell the user to do it in Discord: starting calls, slash commands of bots, custom status and profile, friend requests, joining servers, webhooks, passwords and payments.
