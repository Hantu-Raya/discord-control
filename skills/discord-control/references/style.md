# Tone, GIFs, reactions and servers

## Tone memory

`tone TARGET` learns how the user writes to that person, group or server and keeps it in `tone.json`: length, capitals, punctuation, slang, emoji, reactions and GIFs. It stores patterns, never messages, and skips what an agent sent. They may write differently to each person, so every DM, group and channel gets its own tone.

**No tone yet?** Ask the user first: "May I look at your past messages with Sam to learn how you write to them?" On yes run `tone @sam --yes`. On no run `tone @sam --skip`, and it is not asked again. Later checks need no question.

 If the user tells you something about their tone, save it with `--note`, which asks them. A tone older than 3 days is learned again from their latest messages the next time you use `brief`, `tone` or `gif` for that chat, and their note stays. `--refresh` learns again at once, `--forget` deletes it.

## GIFs and reactions

Use them only where the user does.

- GIFs come from the user's own **Favorites** in Discord. `gif TARGET` lists them, those they sent in that chat first. `gif TARGET --find "cat thinking"` searches their names. `gif TARGET --when` shows the moments they sent one. Nothing fits? Send none. `--library --find "laughing"` searches Discord's library, only when the user asks for something new. Send one alone: `send TARGET --gif ADDRESS --yes`.
- Good moments: a joke, a win, a fail, or an answer to someone's GIF. Not for a real question, bad news, an argument or people they barely know.
- Prefer one they already used in that chat. You see only its name, so skip it if the name does not make the meaning clear. If a known meme is in the name, its meaning is shown next to it, and `--find` also searches by moment: `gif TARGET --find "lost again"`. Never send one marked `avoid`, and one marked `edgy` only where they joke like that. Favorites with a name that says nothing, such as `togif`, are left out. Keep rude or edgy ones to the chats where the user sent them.
- A reaction is often enough when a message needs no answer: `react TARGET ID 👍`, with an emoji from their tone line.

## Servers and threads

`threads` lists what the user started, such as forum posts for their projects: `threads LINK` for one channel, `threads "Server" --server`, and `threads --waiting` for posts where others wrote last. `tone "Server" --server` shows how they write there and in which channels. Everyone can read a server, so keep drafts there clearer and more careful than in a DM. Before you draft an update post, read their last one and keep its layout.
