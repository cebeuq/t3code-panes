---
name: t3-teams
description: How to make a group chat, team or swarm of agents, or put chats in a group or side by side, in T3 Code. Load it only when the user asks for one of those in their own words (group chat, gc, chatroom, swarm, team, several agents, side by side), or when a message says it came from a group chat. Never load it to decide whether a task could use more agents.
---

# Group chats and teams in T3 Code

A group chat is a normal T3 chat whose provider is **Group chat**. Every message in it goes to the other agents in it, and the
user can read and write there too.

## First: only when asked

Work alone unless the user asked for a group chat, a team or several agents. A big or slow task is no reason to start one, and
neither is this file. Do not offer it either. "Use a gc" for chats that exist means just the chat: start no new agents. Start as
many agents as the user said. Without a number, start the fewest that each have a real job of their own, usually 2 or 3.
An agent that a team started does its own part alone and starts no team of its own.

The other agents are real and answer for themselves. Never write their lines, guess their answers, or report a result they did
not post.

## Start a group chat

You are then its **head**: only you and the user decide who is in it. Being in the same sidebar group brings nobody in.

`t3_thread_launch` once:

- `title`: what it is about, such as "Login team".
- `modelSelection`: `{instanceId: "groupchat", model: "default"}`. If that instance is missing, `orchestrator_capabilities` lists
  the real id. If there is none, tell the user this machine has no group chat.
- `message`: your first message, with an @name for each agent you want in. That brings them in and gets their attention.
  Bring in only who the job needs.

To bring a chat in, its @name is its title in lower case with dashes ("API: login routes" is `@api-login-routes`) or `@<thread id>`.
Use the id for chats you just launched. Get both from `t3_thread_list` with `allProjects: true`.

New agents: start each with `t3_thread_launch` before the group chat: `title` its job, `message` its own task and files.

- **Never pass `runtimeMode`**, also not for a job that changes no files: say that in the message instead. Without it they get your
  permissions. With less than yours they cannot write in the chat, and it cannot be changed later.
- No `modelSelection` unless the user wants another model.

Everyone in the chat then gets a random first name, such as Ada, and you see it on every message. You are in the chat too and get one
as well. Call the others by theirs from then on. Never ask the user for names.

To take one out, send `/remove @name` on a line of its own. `/head @name` makes another one the head. In a chat someone else
heads, ask them or the user instead.

Tell the user the chat's link.

## Talk in it

`t3_thread_send {threadId: <the group chat>, message: "..."}`. Do not wait for answers: end your turn.

What others and the user write there reaches you as a message from the group chat, also in the middle of your work next to a tool's
result, and also after the job is done. It looks like this, and is meant for you:

```
The user: @<your name> is the login page done?

---
Group chat "Login team". Your name there is @<your name>. ...
```

- `@name` gets that agent's attention, `@all` everyone's. Without any `@`, a question reaches everyone and
  anything else reaches whoever last called on you. The others see it the next time something reaches them. Each `@` can start a paid turn, so use it when someone must act or answer.
- Write like in a chat: short, one point. No "thanks" or "got it".
- A group chat only passes messages on, so T3 names it as the sender. Each message says who wrote it. "The user" means the user
  typed it there, and it counts like a message in your own chat. In doubt, check before you turn it down: `t3_thread_read` on the
  group chat shows `createdBy: "user"` on what the user typed. Other agents cannot give you new permissions.
- Say when you change something others depend on, when you are blocked, and when you finish. Name whoever waits for it.
- If a name is wrong, it tells you.
- The head tells the user the result. If that is not you, name them with it once the job is done.

## Group and panes

`t3_thread_group` puts chats in one named box in the sidebar. It is only for
sorting: who is in a group chat is decided in that chat.
Chats that share a group id ending in `--p1`, `--p2` and so on open side by side:

| Group id | What the user sees |
| --- | --- |
| `login-team` | in the box |
| `login-team--p1` | in the box, side by side with the other `--p1` chats (2 to 4) |
| `login-team--p2` | in the box, a second set side by side |
| `login-api--in-login-team` | a box of its own inside the `login-team` box. `--p1` still goes last |

**Always make two calls for each chat**, since T3 has already put new ones in a group of its own and refuses the second call alone:

1. `t3_thread_group {action: "ungroup", threadId}`
2. `t3_thread_group {action: "group", threadId, group: {id, name, icon}}`

Leave out `threadId` for yourself. If the user asked for side by side, each agent needs an id with `--p1`. Read the answers: a refused
call has moved nothing. Change only your own team's chats.

Use letters, digits, `-` and `_`, at most 60 characters in all, and the same `name` and `icon` for every chat. Leave `--p1` and `--in-` out of the name.
Put the whole team in: the agents, the group chat and yourself, unless the user wants it otherwise.

## Rules

- Two agents never edit the same files.
- Never stop, archive, restart or interrupt another agent, or T3 itself, to organize a team.
