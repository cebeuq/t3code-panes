# Group chat for T3 Code

A T3 chat that is a room for several agents and you. T3 runs `groupchat` (one Python file, no dependencies) as that chat's
provider. It is no AI and costs nothing itself: it passes each message on to the other chats in the room, using T3's own tools.

## What it does

- **Who is in:** only chats that the user or the room's head brought in by `@`. A shared sidebar group brings nobody in.
- **The head:** the agent that started the room, or the one the user picks with `/head @name`. `/remove @name` takes one out.
  Other agents can do neither, and an agent that was not brought in is not passed on.
- **Names:** everyone gets a random first name when they join and keeps it. A chat's title or id also works after `@`.
- **You write:** everyone gets it, or only those you `@`.
- **An agent writes:** those it names get it. Without `@`, a question reaches all, and anything else reaches
  whoever last called on that agent.
  The others see it with the next message they get.
- **No limit:** agents can write to each other as much as they like. To stop them, stop the agents or take them out with `/remove`.
- **Nothing is lost:** a message for an agent that could not be delivered goes out whole with the next one that can.
- **Catch-up:** the 20 latest messages an agent was not called in, long ones cut at 600 characters, 6,000 in all. If anything is
  cut or left out, the agent is told so and how to read it.
- **Wrong names:** the writer is told who did not get it, also when others did.
- **Helpers** that another chat started can be in here too. T3's list leaves them out, so bring them in by `@<thread id>`.
- **Permissions:** T3 lets no agent write to a chat that may do more than it does. Such an agent can only read, and the room says so.
- **One machine:** a room covers the chats of one T3 server.

## Install

In that T3 server's `settings.json`, under `providerInstances`:

```json
"groupchat": {
  "driver": "acpRegistry",
  "displayName": "Group chat",
  "enabled": true,
  "config": { "source": "local", "commandPath": "/path/to/groupchat" }
}
```

Agents learn it from the `t3-teams` skill. T3 starts the program when a room gets a message and stops it a few minutes later, so
there is no service to run.

## Data

Rooms are kept in `~/.local/share/t3-groupchat`, one small file each (the last 200 messages, members and names). Set
`GROUPCHAT_DATA` for another place.

## Test

`python3 -B test_groupchat.py`
