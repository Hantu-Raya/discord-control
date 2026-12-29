# Advanced use

Read this only when no `dc.py` command covers the request. Checked against Sunbird 2026.12.27 on Windows.

Contents: Discord API, local cache, app buttons, how it reaches the app, traps, what is confirmed.

## Discord API, read-only

`api PATH` looks something up and cannot change anything. Whatever changes something has its own command, with its own checks and the user's click. Output stops at 1500 characters. Raise it to 5000 at most with `--max`, or save everything with `--out FILE`.

| Path | Returns |
|---|---|
| `/users/@me/guilds` | servers |
| `/users/ID/profile` | profile, bio, linked accounts |
| `/channels/ID` | channel details |
| `/channels/ID/messages/pins?limit=5` | pinned messages |
| `/guilds/ID`, `/guilds/ID/channels` | server details |

These fail for user accounts, so do not try them:

- `GET /channels/ID/messages/ID` returns 403. Use `read TARGET --around ID -n 1`.
- `GET /guilds/ID/members` returns 403. There is no full member list.
- `limit` above 100 on messages returns 400. `read` pages for you.
- Full URLs are rejected. Pass a path that starts with `/`.

The script hides email, phone and login fields. Do not fetch them another way. Paths for logins, payments, linked accounts and webhooks are refused.

## Local cache

`sql "QUERY"` reads Discord's own SQLite cache. It is fast, uses no network and cannot write.

Every table has a key `k` and a JSON value `v`. Read it as `json_extract(cast(v as text),'$.field')`. Ids in keys are padded to 20 digits.

| Table | Key | Fields |
|---|---|---|
| `guilds` | server | `properties.name`, `member_count`, `roles`, `emojis` |
| `channels` | `server:channel`, server is all zeros for DMs | `name`, `type`, `last_message_id`, `recipient_ids` |
| `users` | user | `username`, `global_name`, `bot` |
| `members` | `server:user` | server member data |
| `relationships` | user | `type` (1 is friend), `nickname`, `since` |
| `read_states` | channel | `ack_message_id`, `mention_count` |
| `messages` | `channel:message` | `author`, `content`, `timestamp` |

```
sql "select count(*) n from relationships where json_extract(cast(v as text),'$.type')=1"
```

The `messages` table has gaps. In one DM it lacked 9 of the last 60 messages. Never use it to say that a message does not exist or to export a history. Use `read` or `search`.

## App buttons

`ui list WORD` searches the names of the app's own buttons. `ui NAME` presses only those that show or hide something: QuickSwitcher, ToggleMembers, Inbox, Pins, Search, the emoji, GIF and sticker pickers, ToggleShortcuts, UserSettings, Dismiss, going back and forward, and scrolling. Calls, sending and deleting are not possible this way, so the user presses those.

No command puts text in the message box for the user to review. Show drafts in your reply.

## How it reaches the app

The script talks to Sunbird on this computer only and handles the access itself. Do not look for it, read it or call Sunbird directly.

While `wait` or an open chat runs, the script adds one listener to the app that notes the ids of new messages, never their text. It stops noting 2 minutes after the last wait and is gone when Discord restarts. If the user asks, tell them.

## Traps

- A 200 from a UI action means it was queued. An open popup swallows it. `ui` compares the screen before and after for this reason.
- `.` still means the last channel while Friends or another page is open.
- An unknown settings name opens Account with no error. `page` accepts only checked names.
- Discord ignores unknown search filters without an error. Use only the filters `search` offers.
- `total_results` changes while people are writing, and a page can hold fewer results than asked for.

## What is confirmed

- **Confirmed live:** every read, search and context command, paging, page and settings routes, `open`, `close`, listed UI actions except StickerPicker, NavigateForward and scrolling, and `send`, `edit` and `react` in a DM.
- **Confirmed with sending blocked:** all approval rules, limits, excluded chats, private words and the approval window.
- **Reached Discord but not completed:** `send --reply`, `delete`, `react --remove`. The same kinds of request were tested against a channel that does not exist.
- **Real clicks:** Allow and Deny both work in the approval window. `send --image` (now `--file`) delivered a PNG to a friend's DM. Videos and other files are only tested against a stand-in for Discord's upload.
- **Used for real:** `save` downloaded a JPG after the user's click, and the tick for one person, now called "Always send", let later messages through without a window. Exports made with `read --out` leave out file links unless the user approves `--with-links`.
- **Not sent for real yet:** a GIF with `send --gif`.
- **Not tested:** whether `open --message` scrolls to the message, voice actions, turning plugins on or off, macOS and Linux.
