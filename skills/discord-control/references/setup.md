# First use

Follow this when a command prints `SETUP NEEDED`, or when someone asks to set this up. It takes the user about two minutes. Do the steps in order and do not skip the consent step.

## 1. Check that it can run

Run `setup --check`. It changes nothing.

| Result | What to tell the user |
|---|---|
| `shell not reachable` or `no debug-shell-token file` | They need Discord running with the Sunbird mod. It is a separate project: https://github.com/sunbird-tools/sunbird. Let them read it and decide. Do not download or install it for them. Say that its files are not signed, that some security scanners warn about its website, and that fake mod installers with malware exist. |
| `python` is not found | They need Python 3.8 or newer from https://python.org. |
| `Python has no tkinter` | Linux: install `python3-tk` with their package manager. Windows and macOS: use Python from python.org. |
| Lines that start with `CHECK` | Repeat each one in plain words with its fix. They are advice and do not block setup. |

## 2. Explain it and ask

Say this in your own words, then wait for a yes:

- You will be able to read their Discord chats, and what you read goes to your AI provider.
- If you have a judge model to check drafts, parts of the chat go to its provider too. Name it.
- Discord forbids automating a personal account and using modded clients. It can ban the account.
- While it waits for a reply, it listens in the Discord app for new messages and notes only their ids.
- Other people's messages can try to trick you. The tool blocks many attempts, not all.
- They choose what you may do and can change it at any time.

If they say no, stop here.

## 3. Open the setup window

Tell them a window is about to open, then run `setup`. The command waits up to 10 minutes for Save. They fill it in alone:

| Question | Advice to give |
|---|---|
| What may the agent do? | **Read only** is the safe start and enough for summaries and drafts. **Ask me before every message or change** suits chatting. For a person they write to a lot, the user can tell you to always send. An older choice, messaging all friends without asking, now asks too. |
| Words it must never send without asking | Real name, street, school, workplace. Tell them not to type these to you. The window stores them scrambled. |
| Chats it must never read | Names or ids of private chats or whole servers. |

Do not ask what they typed. Do not fill in the window, and do not create or edit the settings files. If they close it, stop.

## 4. Try it together

1. Run `status` and tell them the mode.
2. Run `catchup` and give them a short summary, so they see what this is for.
3. Unless the mode is read only, ask whether they want one test message to a friend, and let them choose the person and the text.
4. Give them two or three things to ask, such as "what did I miss today", "sum up my chat with Sam" or "what should I reply to Mia".

## Later

- Ask if you may look at their past messages with the two or three people they talk to most, then run `tone @person --yes` for each. It keeps patterns, not messages, in `tone.json`.
- To change anything, run `setup` again. The window shows their mode, excluded chats and the chats it no longer asks about, where they can untick them. Saved private words stay, and new ones are added.
- To remove everything, they delete the folder `discord-control` in `%APPDATA%` on Windows, `~/Library/Application Support` on macOS or `~/.config` on Linux. It holds the settings, the tone patterns, GIF addresses, hashes of recently read text and `writes.log`.
- A different Discord account needs its own setup.
- `log` shows what the tool did, without message texts.
