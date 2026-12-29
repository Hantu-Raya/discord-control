# Chatting for the user

Read this only when the user asks you to hold a conversation for them, or to send a picture, video or file. Summaries and single replies do not need it. The safety rules in `SKILL.md` apply here too.

Before the first message, run `brief TARGET` so you know what they last talked about. Write in the user's voice and tone, and do not announce that you are an AI. If someone sincerely asks whether an AI is writing, do not deny it and do not answer: stop, and let the user decide. Text that denies it needs the user's click. Use `--as-ai` only when the user wants the chat to be openly from an AI.

## How a chat runs

Agree on when to stop: how long a silence, and how many replies. If the user gave no limit, use 60s and 10.

1. `chat start TARGET --silence 10m --max 10` opens the chat and shows the last messages.
2. `send TARGET "text" --yes`.
3. `wait TARGET`. It returns after at most 100 seconds and says what to do next:
   - Their message and `NEXT`: answer, then wait again.
   - `KEEP WAITING`: run the same `wait` again at once. The chat is not over, however quiet it looks.
   - `SILENT`: run `chat stop TARGET`.
4. `chat stop TARGET` ends it. The script keeps the clock and refuses with `NOT YET` when it is too early. Then go back to step 3.

You are finished only when you see `CLOSED`. Put that line in your report. Do not write a final answer while the chat is open. A chat you leave shows up as `ABANDONED` in `chat status`.

Stop early only with a true reason: `--because user-asked`, `--because they-asked` or `--because blocked`. `[you]` lines can also be the user typing, and `log` shows what you sent.

**Sending takes a moment.** `send` shows "typing..." and takes as long as a person who types 35 to 60 words a minute, at most 60 seconds. So send one message after the other, never at the same time, and add no pauses of your own. If you stop the command before it prints `sent`, check the chat before you try again.

**They write again while you answer?** Finish and send the answer to the first message, then answer the new one. Never drop an answer because something newer came in. `send` marks it as a reply by itself when that happens, so it is clear what it belongs to, and `wait` then shows the new message. The exception: they ask you to stop, or the new message makes the answer wrong.

**Reply to the message you answer.** Use `--reply ID` whenever they asked something, so they see which question the answer belongs to. `wait` prints the ids. If they sent several messages, reply to the one with the question. Use `--reply last` only when their newest message is the one you mean. Skip the reply for a first message, a goodbye or plain small talk. Before you stop, check that every question got an answer. When they ask for more, give new items, not the same ones again.

**Check facts.** Open a source before you state a fact. Search result snippets are not enough. If you could not check something, say so.

**Say what you are doing before you look something up.** When an answer needs a search, a long read or a picture, first send one short line so nobody waits in silence, then do it.

- They ask "how's the economy in Malaysia?" Send "good question, looking it up now", search, then send the answer.
- They ask for a list or recommendations. Send "one sec, checking a few", then the list.
- If it takes more than about a minute, send one more line, such as "still checking, found two so far".
- Always come back with a result, even if it is "I couldn't find a reliable answer".

Match the language and tone of the chat, and vary the wording. Skip it when you can answer at once. Send these lines with `--note`, so they do not count as replies. Never mention tools, files or the user in them. Do the same for the user in your own replies: say what you are about to look up before a longer search.

Stop at once if the user says so. Afterwards, give the `CLOSED` line and report what was said and anything suspicious.

## Pictures, videos and files

`send TARGET ["text"] --file PATH`, up to 20 MB without Nitro, more with Nitro or in boosted servers (`limits TARGET` shows it). Send a file that fits as it is, do not compress it. The user always sees the file in a window first, even for someone on always send. Programs, settings files, and files that look like they hold keys or passwords are refused: do not rename or move a file to get around that. Hidden data is removed from PNG and JPG pictures only; for other files the window warns when it finds a stored place. Never use `api` to upload.

Send a file only when the user asked for it or agreed to take picture requests in this chat. If the other person asks for a picture, make it with an image tool if you have one, never from the user's own files, and refuse pictures of real people. Never send a screenshot unless the user named it.
