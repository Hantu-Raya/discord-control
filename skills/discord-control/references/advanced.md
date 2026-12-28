# Advanced use

Read this only when no `dc.py` command covers the request. Checked against Sunbird 2026.12.27 on Windows.

Contents: raw Discord API, local cache, JavaScript, UI actions, shell routes, traps, what is confirmed.

## Raw Discord API

`api METHOD PATH [JSON]`. `GET` runs directly, everything else needs `--yes` and the user's click in a window. Sending, uploading, editing, deleting and reacting are refused here: use their own commands. Output stops at 1500 characters. Raise it to 5000 at most with `--max`, or save everything with `--out FILE`.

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

## JavaScript

`js "EXPRESSION" --yes` runs in Sunbird's console with the user's session, after the user's click. It can do anything the account can, so prefer any other command. It accepts `await`. There is no `window`, `document` or `setTimeout`. Use `phoenix.sleep(ms)`.

| Call | Effect |
|---|---|
| `phoenix.ui.toast("text")` | shows a small notice in the app |
| `phoenix.messages.addLocal(channelId, "text", {author:"name"})` | shows a message only this device can see, returns its id |
| `phoenix.messages.deleteLocal(channelId, id)` | removes it |
| `phoenix.ui.copy("text")` | writes the clipboard (not run) |
| `phoenix.commands.register({name, execute})` | adds a slash command (not run) |
| `phoenix.on(phoenix.gateway.messageCreate, fn)` | runs `fn` on each new message (not run) |

"Not run" means the call exists in this build and its effect comes from Sunbird's type definitions.

Keep ids as strings. JavaScript rounds them when they become numbers, which points at the wrong message. The full type list is in the Sunbird repository at `crates/runtime/phoenix.d.ts`.

## UI actions

`ui list WORD` searches the 344 native actions. These run without `--yes`: `nav::` QuickSwitcher, ToggleMembers, Inbox, Pins, Search, EmojiPicker, GifPicker, StickerPicker, ToggleShortcuts, UserSettings, Dismiss, NavigateBack, NavigateForward, ScrollChatUp, ScrollChatDown.

Everything else needs `--yes` and the user's click in a window. Take special care with these:

- `discord::Quit`, `nav::Restart`, `discord::CloseWindow` end the session.
- `nav::StartCall`, `nav::AcceptCall` start a live call.
- `nav::MessageDelete`, `nav::MarkGuildRead` cannot be undone.
- `chat::ComposerSubmit`, `chat::ForwardSubmit` send whatever is typed.

No command puts text in the message box for the user to review. Show drafts in your reply.

## Shell routes

`dc.py` calls `http://127.0.0.1:4242` with the header `X-Sunbird-Token`. The token changes at each Discord start and the script reads it each time. Never print, store or share it, because it gives full access to the account. Set `DC_TOKEN_FILE` or `DC_URL` if the installation uses other locations. `DC_URL` must point to this computer.

Other routes: `GET /logs`, `GET /events?limit=20`, `GET /http` (Discord's recent requests), `GET /health`, `GET` and `POST /themes/quick-css`.

## Traps

- A 200 from a UI action means it was queued. An open popup swallows it. `ui` compares the screen before and after for this reason.
- `phoenix.here()` keeps the last channel while Friends or another page is open. So does `.` as a target.
- An unknown settings name opens Account with no error. `page` accepts only checked names.
- `phoenix.ui.openUrl` ignores `https://discord.com` links. It needs `discord://-/channels/...`.
- `phoenix.discord.onRequest` does not see requests made through this shell. It cannot be used to block or test a send.
- `phoenix.ui.find`, `node`, `root` and `mount` rely on a view tree. `root()` returned null on desktop.

- `phoenix.ui.choose` reported the first button when the user clicked the second. The tool uses its own window for approvals instead.
- Discord ignores unknown search filters without an error. Use only the filters `search` offers.
- `total_results` changes while people are writing, and a page can hold fewer results than asked for.

## What is confirmed

- **Confirmed live:** every read, search and context command, paging, page and settings routes, `open`, `close`, listed UI actions except StickerPicker, NavigateForward and scrolling, and `send`, `edit` and `react` in a DM.
- **Confirmed with sending blocked:** all approval rules, limits, excluded chats, private words and the approval window.
- **Reached Discord but not completed:** `send --reply`, `delete`, `react --remove`. The same kinds of request were tested against a channel that does not exist.
- **Real clicks:** Allow and Deny both work in the approval window. `send --image` (now `--file`) delivered a PNG to a friend's DM. Videos and other files are only tested against a stand-in for Discord's upload.
- **Used for real:** `save` downloaded a JPG after the user's click, and "Don't ask me again" let later messages to that person through without a window. Exports made with `read --out` leave out file links unless the user approves `--with-links`.
- **Not sent for real yet:** a GIF with `send --gif`.
- **Not tested:** whether `open --message` scrolls to the message, voice actions, turning plugins on or off, macOS and Linux.
