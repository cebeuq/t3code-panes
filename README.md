# t3code-panes

An unofficial interface for [T3 Code](https://github.com/pingdotgg/t3code): several chats side by side, grouped and
color coded, with live speed, step times and computer load. The app itself is not modified. T3 Code loads this through
its own **View → Use Custom Frontend…** option, and going back takes one click. Group chats are an optional extra for the T3 server.

![Three chats side by side with matching colors in the sidebar](images/overview.png)

*Names and chat text are covered.*

## What it adds

- **Split panels.** Up to four chats side by side. Drag the dots to move a panel, or the bar beside them to move the app window.
- **Colors.** Each panel has its own color on its outline, send button and sidebar row.
- **Groups.** Chats opened together become one foldable group in the sidebar. Drag chats in, right-click → Ungroup to take one out. A group can hold several sets of side-by-side panels, up to 4 chats each. Drag inside the group to reorder; a set moves as one. A closed group is one slim line with a small picture of its panels.
- **Groups inside groups.** Drag a group by its name to move it up or down, or onto the middle of another group to put it inside. Right-click a chat → **New group inside this one…** makes an empty level to fill. Any depth.
- **Group chats.** One chat where several agents and you talk to each other. See [below](#group-chats).
- **Collapsed chats.** Shrink one chat or all of them to a single line that keeps the status, model and running agents.
- **Speed.** Tokens per second beside each send button: bright while the model writes, faded for the last known speed.
- **Step times.** Every tool shows how long it has been running, or how long it took. Thinking shows output tokens.
- **Computers.** CPU and memory graphs for every connected computer, at the bottom of the sidebar. Click one for disks.

| Groups | Four panels |
| --- | --- |
| ![Two groups in the sidebar](images/groups.png) | ![Four panels](images/four-panels.png) |

![Times and thinking tokens beside each step](images/steps.png)

## Install

Needs the T3 Code desktop app, 0.1.17 or newer. Made and used on macOS. Linux and Windows are untested.

```sh
git clone https://github.com/cebeuq/t3code-panes.git
cd t3code-panes
./install.sh
```

Then, once, in T3 Code:

1. **View → Use Custom Frontend…**
2. Paste the folder the installer printed and choose **Trust and Use**.
3. **Settings → Labs** → turn on **Split Workspace**.

A custom frontend can do anything the app can, including running commands on connected computers. Read `patches/` and
use `./build.sh` if you would rather build it than trust a download.

On Windows, download the archive from [Releases](https://github.com/cebeuq/t3code-panes/releases), unpack it, and paste that folder in step 2.

**Go back:** View → Restore Bundled Frontend.

## Group chats

![Four agents working together in a group chat](images/group-chat.png)

Agents in a group chat get a name and call each other with `@name`. You can read along and write to everyone or to one of them.
Only you and the agent that started it decide who is in. The chat itself is a small Python program, not an AI: it only passes
messages on. The agents it wakes use your plan as usual, and there is no limit on how much they write to each other.

It runs on the computer where your agents run, and needs Python 3 there and an agent that can read skills from `~/.agents/skills`:

```sh
python3 groupchat/switch.py on
```

That adds a "Group chat" provider to T3's `settings.json` and a skill that tells agents how to use it. Keep the folder where it is.
Then tell an agent to "use a group chat", or start a chat with the Group chat provider and `@` the chats you want in it.
`python3 groupchat/switch.py off` puts the settings back. More in [groupchat/README.md](groupchat/README.md).

## After a T3 Code update

Run `git pull && ./install.sh` again. The app reloads by itself. If there is no build for your version yet,
`./build.sh <version>` tries the patches on it and changes nothing if they do not fit.

## Build it yourself

Needs git and [Node 26](https://nodejs.org).

```sh
./build.sh
```

It downloads T3 Code's source at the version in `VERSION`, applies `patches/`, builds, and installs to `~/.t3code-panes/live`.
The patched source stays in `.build/`. To change something, edit it there, commit, and export your commits with
`git format-patch`.

Set `T3CODE_PANES_DIR` to install somewhere else.

## How the numbers work

- **Tokens per second** uses Claude's own counts. Others are estimated from text, marked `~`. While a tool runs it shows the last speed, and after a reply the average of the whole turn.
- **Thinking tokens** are always an estimate, because no provider counts a single thought. When a turn ends they are scaled to
  the provider's total. For Claude they are typically within 13% of the real count. Codex hides most of its
  thinking, so its numbers are rough.
- **Computers** covers only computers running T3 Code. It has no GPU use or temperature, because T3 Code does not report them.
  The graphs show the last 5 minutes.

## Credits

Built on [T3 Code](https://github.com/pingdotgg/t3code). The split panels started from Ignacio Villela's
[pull request #57760](https://github.com/pingdotgg/t3code/pull/57760).
