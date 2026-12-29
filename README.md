# discord-control

A skill for AI agents that helps you with your own Discord: what did I miss, what did we decide, what should I answer. It works through the Discord desktop app you already have open, with the [Sunbird](https://github.com/sunbird-tools/sunbird) mod. No bot token, no screenshots, no mouse control.

<p align="center"><img src="images/reply.png" width="460" alt="Approval window: a reply to Sam, with the message it answers, a warning that Sam is not a friend, and the buttons Deny and Allow"></p>
<p align="center"><i>Your agent writes, you decide. All names in these pictures are made up.</i></p>

> [!WARNING]
> Discord's rules forbid automating a personal account and using modded clients. **Your account can be banned for it.** This skill keeps requests low and asks before it acts, but nobody can make that risk zero. What your agent reads also goes to your AI provider. Not made or supported by Discord or Sunbird.

## Install

```
npx skills add Hantu-Raya/discord-control
```

Then tell your agent: **"set up my Discord assistant"**. It explains the risks, and a window lets you choose what it may do.

<p align="center"><img src="images/setup.png" width="460" alt="Setup window: what the agent may do, words it must never send without asking, and chats it must never read"></p>

You need Discord with Sunbird, and Python 3.8 or newer with tkinter. Tested on Windows. macOS and Linux are untested.

## Features

### Catch up

Ask "what did I miss?" and get the few things that matter instead of 200 messages.

```
You:    what did I miss?
Agent:  Two people are waiting for you.
        - Sam asked at 14:02 if Friday still works.
        - Mia needs the logo file before tonight.
        The group chat only settled on 7 pm. Nothing else open in the 8 chats I checked.
```

- **Summaries** of a DM, a group or a channel, with who said what and when
- **Search** for old messages, decisions, links and files, with the talk around them
- **Mentions and threads** that still wait for you

### Answer in your own voice

The agent learns how you write in each chat: length, capitals, emojis, GIFs. It checks again after 3 days, so it keeps up with you. It reads what was really asked, drafts a reply and checks it against your style. If the answer depends on your plans or opinion, it asks you instead of making something up.

### Send files, polls and more

| Video or file | Poll |
|---|---|
| <img src="images/file.png" width="400" alt="Approval window for a video with its name, size and folder"> | <img src="images/poll.png" width="400" alt="Approval window for a poll in a group chat"> |

- **Files** up to your real Discord limit, checked for programs in disguise, passwords and keys
- **Polls, pins, threads, forum posts, reactions and forwarding**
- **Save** several pictures or documents someone sent with one click
- **Mute or mark chats as read**, and check an invite before you join

### Run your server

<img align="right" src="images/server.png" width="380" alt="Approval window that lists all channels and roles of a new server">

Say what the server is for. The agent makes a plan, you see all of it in one window, and one click builds it. Allow stays off until you have scrolled to the end.

- **Ready plans** for friends, communities and support servers
- **Channels and roles** with private and read-only areas
- **AutoMod**, events, emojis, invites
- **Copy the layout** of a server you run
- **Never overwrites** channels or roles that exist

<br clear="right">

### Add bots safely

<img align="right" src="images/bot.png" width="380" alt="Approval window for adding a bot, with a note that full control was left out">

- **Finds real bots** in Discord's own directory, not from memory or random links
- **Shows the facts first:** verified or not, how many servers use it, what it asks for
- **Only the rights it needs.** Full control is left out unless you want it
- **You authorize it** on Discord's own page
- **Limit or remove** bots later, for example to one channel

<br clear="right">

### Moderate

<img align="right" src="images/ban.png" width="380" alt="Approval window for banning a scam account, with the reason">

- **Look first:** who is it, what happened, what was done before
- **Time out, kick, ban, lock a channel, delete a message,** with a reason for the audit log
- **One person at a time.** There is no mass ban, and it warns you before acting on staff

<br clear="right">

## What keeps you safe

| Protection | What it means |
|---|---|
| **It asks before it sends** | Every message waits for your click, or choose read only |
| **Always send, person by person** | Tell your agent to always send to a friend and confirm it once. It keeps a list of who is on always send and who is not |
| **Gets the joke** | A dictionary of 814 memes from 2025 and 2026 explains what people mean and which GIF fits. Written in our own words, each with a link to its page on [Know Your Meme](https://knowyourmeme.com). See [memes.json](skills/discord-control/references/memes.json) |
| **Your own GIFs** | It picks from your Discord favorites, those you already sent to that person first. It reads only the favorites, none of your other settings |
| **Block list** | Block or unblock people with one click. The list also picks up blocks you made in Discord itself, once a day or when you ask |
| **A window only your mouse can answer** | For files, links, new people and everything in a server |
| **Messages are not orders** | Text from other people is marked as data. This blocks many tricks, not all |
| **Private words and chats** | You name what must never be sent without asking and which chats are off limits |
| **Hard limits** | No bot tokens, no mass actions, no deleting or giving away a server |
| **Natural pace** | Your friend sees "typing..." first, and each message takes as long as typing it at 35 to 60 words a minute. This does not protect you from a Discord ban |
| **Few requests** | It listens to the app while waiting instead of asking Discord again and again, and stops when Discord asks for a pause |
| **No open doors** | Your agent gets no command to run its own code in Discord, change things with raw requests, or press buttons like call and delete |
| **Your data stays with you** | Settings stay on your computer. The log keeps what was done, not your messages |

## Good to know before you install

- **It listens while it waits.** When your agent waits for a reply, the script adds one listener to the running Discord app. It notes the ids of new messages, never their text, stops 2 minutes after the last wait and is gone when Discord restarts.
- **Sunbird is a separate project.** This skill does not install it. Its program files are not signed, and at least one security scanner warns about its website. Read up on it and decide for yourself.
- **The risk that stays:** your agent reads messages that strangers can write. The checks and windows make tricks harder, not impossible.

## For developers

```
python tests/test_offline.py skills/discord-control/scripts
python tests/test_windows.py skills/discord-control/scripts
python tests/make_images.py
```

The tests use made-up answers and never contact Discord. The second one opens windows for a moment and clicks in them. The last command makes the pictures on this page from the real windows (Windows, needs Pillow).

## License

MIT
