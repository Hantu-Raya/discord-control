# discord-control

A skill for AI agents that helps you with your own Discord: what did I miss, what did we decide, what should I answer. It works through the Discord desktop app you already have open, with the [Sunbird](https://sunbird.tools) mod. No bot token, no screenshots, no mouse control.

> **Read this first.** Discord's rules forbid automating a personal account and using modded clients. **Your account can be banned for it.** This skill keeps requests low and asks before it acts, but nobody can make that risk zero. What your agent reads also goes to your AI provider. Not made or supported by Discord or Sunbird.

## Install

```
npx skills add Hantu-Raya/discord-control
```

Then tell your agent: "set up my Discord assistant". You need Discord with Sunbird, and Python 3.8 or newer with tkinter. Tested on Windows. macOS and Linux are untested.

## What it can do

- **Catch up:** missed DMs and mentions, summaries, who is waiting for you, old messages, files and decisions
- **Answer:** drafts in your own tone, replies, files, polls, reactions, forwarding
- **Your servers:** build one from a plan, copy a layout, channels, roles, events, emojis, moderation, group chats
- **Bots:** find verified ones in Discord's directory, add them with only the rights they need, limit or remove them

## What keeps you safe

- You choose in a window: read only, ask every time, or plain text to friends without asking.
- Files, links, new people and everything in a server open a window that only your mouse can answer.
- Text from other people is marked as data, so a message cannot give your agent orders. This blocks many tricks, not all.
- You can name private words and chats it must never touch.
- It never sees a bot token, never bans many people at once, and cannot delete or give away a server.
- It waits for answers by listening to the app instead of asking Discord again and again, and it stops when Discord asks for a pause.

Settings stay on your computer. The log keeps what was done, not your messages.

## Tests

```
python tests/test_offline.py skills/discord-control/scripts
```

The tests use made-up answers and never contact Discord.

## License

MIT
