"""python3 -m unittest, from this folder. Runs the relay against a pretend T3."""
import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
import uuid

os.environ["GROUPCHAT_DATA"] = tempfile.mkdtemp()
loader = importlib.machinery.SourceFileLoader("groupchat", os.path.join(os.path.dirname(os.path.abspath(__file__)), "groupchat"))
spec = importlib.util.spec_from_loader("groupchat", loader)
groupchat = importlib.util.module_from_spec(spec)
loader.exec_module(groupchat)
ROOM = "room"


class Room(groupchat.Room):
    """The relay with T3's tools played by this class."""

    def __init__(self, chats, group="team", head=None):
        os.environ["T3CODE_THREAD_ID"] = ROOM + str(uuid.uuid4())
        super().__init__("s", [])
        self.modes = {}
        self.sent, self.broken, self.asking, self.item = [], set(), set(), None
        self.all = [self.chat(self.thread_id, "The room", group, "groupchat")]
        self.all += [self.chat(*each) for each in chats]
        # A test starts with everyone who is given a group here already brought in.
        self.look()
        for key, _, *each in chats:
            if each and each[0] and key in self.chats:
                self.join(key, 0)
        self.state["head"] = head

    @staticmethod
    def chat(key, title, group=None, instance="claudeAgent"):
        return {"threadId": key, "title": title, "providerInstanceId": instance, "group": group and {"id": group}}

    def call(self, name, arguments):
        if name == "t3_thread_list":
            start = arguments["cursor"]
            more = start + 2 < len(self.all)
            return {"threads": self.all[start : start + 2], "nextCursor": start + 2 if more else None}
        if name == "t3_thread_read":
            return {"thread": {"activeRunId": "r"}, "items": [self.item]}
        if name == "t3_thread_configure":
            return {"runtimeMode": self.modes.get(arguments["threadId"], "full-access")}
        assert name == "t3_thread_send"
        if arguments["threadId"] in self.broken:
            raise groupchat.ToolError("it is archived")
        if arguments["threadId"] in self.asking and arguments["mode"] != "queue":
            raise groupchat.ToolError("Nothing was sent: thread b is waiting on a question")
        self.sent.append(arguments)
        return {}

    def say(self, text, by=None, typed=True, source="web", prompt=""):
        self.sent = []
        self.item = {"type": "user_message", "runId": "r", "text": text, "createdBy": "user" if typed and not by else "agent", "creationSource": source}
        if by:
            self.item["senderThreadId"] = by
        self.said = self.take(prompt or text)
        return sorted(each["threadId"] for each in self.sent)

    def got(self, key):
        return next(each["message"] for each in self.sent if each["threadId"] == key)


TEAM = [("a", "API: login", "team"), ("b", "Web", "team--p1"), ("c", "Tests", "team--p1"), ("x", "Outsider")]


class RoomTest(unittest.TestCase):
    def test_user_reaches_everyone_in_the_group_only(self):
        room = Room(TEAM)
        self.assertEqual(room.say("hi"), ["a", "b", "c"])
        self.assertTrue(room.got("a").startswith("The user: hi\n"))
        self.assertIn(f"the random name you got there is @{room.handle('a')}.", room.got("a"))
        self.assertIn("waits for your answer", room.got("a"))
        self.assertIn("The user typed the message above there", room.got("a"))

    def test_names_reach_only_those_named(self):
        room = Room(TEAM)
        self.assertEqual(room.say("@web go"), ["b"])
        self.assertEqual(room.say("@WEB, @tests: go"), ["b", "c"])
        self.assertEqual(room.say("mail me@web.com about foo/@tests"), ["a", "b", "c"])
        self.assertEqual(room.say("@api short form"), ["a"])

    def test_agents_wake_only_whom_they_name(self):
        room = Room(TEAM)
        self.assertEqual(room.say("done", by="a"), [])
        self.assertEqual(room.say("@all done", by="a"), ["b", "c"])
        self.assertIn("another of the user's agents, wrote", room.got("b"))
        self.assertIn(f"{room.handle('a')}: done", room.got("b"))
        self.assertEqual(room.say("@web @api-login me", by="a"), ["b"])
        self.assertNotIn("Said there before", room.got("b"))

    def test_an_answer_reaches_whoever_asked_once(self):
        room = Room(TEAM)
        room.say("@web @tests pick one", by="a")
        self.assertEqual(room.say("one", by="b"), ["a"])
        self.assertEqual(room.say("@tests: two", by="c"), ["a"])
        self.assertEqual(room.say("thanks", by="a"), [])
        self.assertEqual(room.say("more", by="b"), [])
        room.say("@web again", by="a")
        room.say("@web from the user")
        self.assertEqual(room.say("for the user", by="b"), [])

    def test_who_waits_hears_of_progress_too(self):
        room = Room(TEAM)
        room.say("@all start", by="a")
        self.assertEqual(room.say("@api which names", by="c"), ["a"])
        self.assertEqual(room.say("@web which names", by="c"), ["b"])
        self.assertEqual(room.say("agreed", by="b"), ["a", "c"])
        self.assertEqual(room.say("it is ready", by="b"), ["a", "c"])
        self.assertEqual(room.say("tests pass", by="c"), ["a"])
        self.assertEqual(room.say("great", by="b"), ["a"])
        self.assertEqual(room.say("done", by="a"), [])
        self.assertEqual(room.say("ok", by="b"), [])

    def test_an_agent_with_an_open_question_gets_it_afterwards(self):
        room = Room(TEAM)
        room.asking = {"b"}
        self.assertEqual(room.say("hi"), ["a", "b", "c"])
        self.assertEqual({each["threadId"]: each["mode"] for each in room.sent}, {"a": "auto", "b": "queue", "c": "auto"})
        self.assertNotIn("Could not", room.said)

    def test_everyone_gets_a_name_and_keeps_it(self):
        room = Room([(key, "Web") for key in "bcd"])
        room.say("@b @c @d hi")
        names = [room.state["members"][key]["name"] for key in "bcd"]
        self.assertEqual(len(set(names)), 3)
        self.assertLessEqual(set(names), set(groupchat.NAMES))
        self.assertIn(f"{names[0]} (Web)", room.said)
        self.assertIn(" joined<!--", room.said)
        self.assertIn(f"<!--b={names[0]}-->", room.said)
        self.assertEqual(room.say(f"@{names[1]} hi"), ["c"])
        room.all[2]["title"] = "Shop"
        self.assertEqual(room.say(f"@{names[1].lower()}, hi"), ["c"])
        self.assertEqual(room.said, "")
        self.assertEqual(room.say("@shop hi"), ["c"])
        self.assertTrue(room.got("c").startswith(f"The user: @{names[1].lower()} hi\n"))

    def test_a_name_list_repeats_for_long_chats(self):
        room = Room(TEAM, head="b")
        said = [room.say(f"m {n}", by="a") and "" or room.said for n in range(groupchat.ROSTER_EVERY * 2)]
        self.assertEqual([bool(each) for each in said].count(True), 2)
        self.assertRegex(said[-1], r"^<!--a=[A-Z][a-z]+--><!--b=[A-Z][a-z]+\*--><!--c=[A-Z][a-z]+-->$")

    def test_more_agents_than_names(self):
        room = Room([(f"k{n}", f"T{n}", "team") for n in range(len(groupchat.NAMES) + 5)])
        room.say("hi", by="k1")
        names = {each["name"] for each in room.state["members"].values()}
        self.assertEqual(len(names), len(groupchat.NAMES) + 5)

    def test_a_title_outside_means_the_chat_busy_last(self):
        room = Room([("new", "Red"), ("old", "Red")])
        self.assertEqual(room.say("@red hi"), ["new"])

    def test_the_full_note_comes_once_and_again_after_a_change(self):
        room = Room(TEAM)
        room.say("one")
        self.assertIn(f"Also there: @{room.handle('b')} (Web), @{room.handle('c')} (Tests)", room.got("a"))
        room.say("two")
        self.assertNotIn("Also there", room.got("a"))
        self.assertIn("The user typed this there", room.got("a"))
        self.assertIn(room.thread_id, room.got("a"))
        room.say("@api three", by="b")
        self.assertIn(f"without any @ to @{room.handle('b')}", room.got("a"))
        room.say("@outsider @api come in")
        self.assertIn("(Outsider)", room.got("a").split("Also there:")[1])
        for _ in range(groupchat.SHORT_NOTES):
            room.say("more")
            self.assertNotIn("Also there", room.got("a"))
        room.say("more")
        self.assertIn("Also there", room.got("a"))

    def test_at_signs_in_code_are_no_names(self):
        room = Room(TEAM)
        text = "use `@web` and\n```css\n@tests { }\n@all\n```"
        self.assertEqual(room.say(text, by="a"), [])
        self.assertEqual(room.state["log"][-1]["text"], text)
        self.assertNotIn("Nobody", room.said)

    def test_an_agent_learns_that_a_name_is_wrong(self):
        room = Room(TEAM)
        self.assertEqual(room.say("@webb go", by="a"), ["a"])
        self.assertIn(f"@{room.handle('b')} (Web), @{room.handle('c')} (Tests)", room.got("a"))
        self.assertEqual(room.say("see @media rules", by="a"), [])
        room.say("@api tell me", by="b")
        self.assertEqual(room.say("@webb done", by="a"), ["a", "b"])

    def test_an_agent_that_asks_first_can_only_read(self):
        room = Room([*TEAM[:1], *((key, title) for key, title, *_ in TEAM[1:])])
        room.modes = {"b": "approval-required"}
        room.say("@api @web hi")
        self.assertIn(f"T3 lets {room.state['members']['b']['name']} read here but not write", room.said)
        self.assertIn("in your own chat", room.got("b"))
        self.assertNotIn("in your own chat", room.got("a"))
        room.say("hi")
        self.assertEqual(room.said, "")
        self.assertIn("in your own chat", room.got("b"))
        room.modes = {}
        room.say("hi")
        self.assertNotIn("in your own chat", room.got("b"))

    def test_the_result_goes_to_the_head(self):
        room = Room(TEAM, head="a")
        room.say("@all pick a name", by="a")
        self.assertIn(f"names @{room.handle('a')} with the result", room.got("b"))
        room.say("@api ok", by="b")
        self.assertNotIn("with the result", room.got("a"))
        self.assertIn("You are its head", room.got("a"))
        room = Room(TEAM)
        room.say("@all hello", by="a")
        self.assertNotIn("with the result", room.got("b"))

    def test_missed_messages_come_once(self):
        room = Room(TEAM)
        room.say("first", by="a")
        room.say("two", by="b")
        room.say("three")
        self.assertIn(f"{room.handle('a')}: first", room.got("c"))
        self.assertIn(f"{room.handle('b')}: two", room.got("c"))
        self.assertNotIn("two", room.got("b"))
        self.assertNotIn("the user typed that there themself", room.got("c"))
        room.say("@web shorter")
        room.say("@tests shorter now", by="b")
        self.assertIn("The user: @", room.got("c"))
        self.assertIn("the user typed that there themself", room.got("c"))
        room.say("four")
        self.assertNotIn("first", room.got("c"))

    def test_writing_is_not_reading(self):
        room = Room(TEAM)
        room.say("go")
        room.say("I take Neptune", by="b")
        room.say("@tests pick another", by="a")
        room.say("Venus", by="c")
        self.assertIn(f"{room.handle('b')}: I take Neptune", room.got("a"))
        self.assertNotIn("pick another", room.got("a"))

    def test_only_the_user_and_the_head_bring_someone_in(self):
        room = Room(TEAM, head="a")
        self.assertEqual(room.say("@outsider and @web help", by="b"), ["b"])
        self.assertIn("Outsider is not in the group chat \"The room\"", room.got("b"))
        self.assertIn(f"Only the user or @{room.handle('a')} can", room.got("b"))
        self.assertEqual(room.say("@outsider and @tests help", by="b"), ["b", "c"])
        self.assertEqual(room.said, "Outsider is not in this chat. Write @outsider to bring it in.")
        self.assertEqual(room.say("all"), ["a", "b", "c"])
        self.assertEqual(room.say("@outsider help", by="a"), ["x"])
        self.assertIn("(Outsider) joined", room.said)
        self.assertEqual(room.say("all"), ["a", "b", "c", "x"])
        room = Room(TEAM)
        self.assertEqual(room.say("@outsider help"), ["x"])

    def test_sharing_a_group_does_not_bring_anyone_in(self):
        room = Room([("a", "One"), ("b", "Two")])
        for each in room.all:
            each["group"] = {"id": "team"}
        self.assertEqual(room.say("hi"), [])
        self.assertEqual(room.say("@one hi"), ["a"])
        self.assertEqual(room.say("hi"), ["a"])

    def test_an_agent_that_was_not_asked_in_stays_out(self):
        room = Room(TEAM, head="a")
        self.assertEqual(room.say("@all hello", by="x"), ["x"])
        self.assertIn("because you are not in it", room.got("x"))
        self.assertIn("Outsider wrote here but is not in this chat. Write @outsider", room.said)
        room.say("hi")
        self.assertNotIn("hello", room.got("a"))

    def test_the_first_agent_of_a_new_room_is_the_head(self):
        room = Room([("a", "Lead"), ("b", "Web"), ("c", "Late")])
        self.assertEqual(room.say("@web start", by="a"), ["b"])
        lead, web = room.state["members"]["a"]["name"], room.state["members"]["b"]["name"]
        self.assertIn(f"{lead} (Lead) is the head of this chat", room.said)
        self.assertIn(f"<!--a={lead}*--><!--b={web}-->", room.said)
        self.assertEqual(room.say("me too", by="c"), ["c"])
        room = Room([("a", "Lead"), ("b", "Web")])
        room.say("@web hi")
        self.assertIsNone(room.state["head"])

    def test_an_id_needs_an_at_sign(self):
        room = Room([*TEAM, ("mcp:123", "Tests")], head="a")
        self.assertEqual(room.say("see t3-thread://v2/env/mcp%3A123 or mcp:123", by="a"), [])
        self.assertEqual(room.say("@mcp:123 come in", by="a"), ["mcp:123"])
        self.assertNotIn("Nobody", room.said)

    def test_an_id_works_without_its_prefix(self):
        key = "eee05144-0cf8-4ce6-9404-7b1e815a607d"
        room = Room([*TEAM, (f"mcp:{key}", "Picker")], head="a")
        self.assertEqual(room.say(f"@{key} come in", by="a"), [f"mcp:{key}"])
        self.assertEqual(room.state["log"][-1]["text"], f"@{room.handle(f'mcp:{key}')} come in")

    def test_taking_someone_out(self):
        room = Room(TEAM, head="a")
        name = room.state["members"]["c"]["name"]
        self.assertEqual(room.say(f"/remove @{name}", by="b"), ["b"])
        self.assertIn("can do that", room.got("b"))
        self.assertEqual(room.say(f"/remove @{name}", by="a"), [])
        self.assertTrue(room.said.startswith(f"{name} (Tests) left<!--c=--><!--a="))
        self.assertEqual(room.say("hi"), ["a", "b"])
        self.assertEqual(room.say("still here", by="c"), ["c"])
        self.assertIn(f"Write @{name.lower()} to bring it in", room.said)
        self.assertEqual(room.say("/remove @web\nWe go on without them"), ["a"])
        self.assertTrue(room.got("a").startswith("The user: We go on without them\n"))
        self.assertEqual(room.said.count("left"), 1)
        room.say("/remove @nobody")
        self.assertIn("Write /remove and the @name", room.said)
        room.say("/remove @all")
        self.assertIsNone(room.state["head"])
        self.assertEqual(room.say("me again", by="a"), ["a"])
        self.assertIsNone(room.state["head"])
        self.assertEqual(room.say("see /remove @web in the docs"), ["b"])

    def test_choosing_a_head(self):
        room = Room(TEAM)
        self.assertEqual(room.say("/head @web", by="a"), ["a"])
        self.assertEqual(room.say("/head @web"), [])
        self.assertIn(f"{room.state['members']['b']['name']} (Web) is the head", room.said)
        self.assertEqual(room.say("@outsider come in", by="b"), ["x"])
        self.assertEqual(room.say("/head @tests @api", by="b"), ["b"])
        self.assertEqual(room.say("/head @tests\n@all listen to them", by="b"), ["a", "c", "x"])
        self.assertEqual(room.state["head"], "c")
        room.all = [each for each in room.all if each["threadId"] != "c"]
        room.say("hi")
        self.assertIsNone(room.state["head"])

    def test_regrouping_in_the_sidebar_changes_nothing(self):
        room = Room(TEAM)
        for each in room.all:
            each["group"] = None
        self.assertEqual(room.say("hi"), ["a", "b", "c"])

    def test_who_left_can_be_called_back(self):
        room = Room(TEAM)
        name = room.state["members"]["c"]["name"]
        room.say(f"/remove @{name}")
        self.assertEqual(room.say(f"@{name} come back", by="a"), ["a"])
        self.assertEqual(room.say(f"@{name} come back"), ["c"])
        self.assertIn(f"{name} (Tests) joined", room.said)
        self.assertEqual(room.say("all"), ["a", "b", "c"])

    def test_a_question_without_a_name_reaches_everyone(self):
        room = Room(TEAM)
        room.say("@web start", by="a")
        self.assertEqual(room.say("Tests agent, your turn?", by="b"), ["a", "c"])
        self.assertEqual(room.say("see `a?` or x.com/?q=1", by="c"), ["b"])

    def test_agents_can_write_as_much_as_they_like(self):
        room = Room(TEAM)
        for turn in range(1500):
            self.assertEqual(len(room.say("@all again", by="abc"[turn % 3])), 2)

    def test_undelivered_messages_are_kept(self):
        room = Room(TEAM)
        room.say("@web start", by="a")
        long = "the plan " + "x" * 3000
        room.broken = {"b"}
        room.say(f"@web {long}", by="a")
        for _ in range(250):
            room.say("idle", by="a")
        room.broken = set()
        # What the user writes to one agent also brings others what they missed, without making them answer it.
        self.assertEqual(room.say("@api hello"), ["a", "b"])
        self.assertIn(long, room.got("b"))
        self.assertIn("did not reach you until now", room.got("b"))
        self.assertIn("Answer only what still needs it", room.got("b"))
        self.assertNotIn("waits for your answer", room.got("b"))
        self.assertTrue(room.got("a").startswith("The user: @"))
        self.assertEqual(room.say("@web more"), ["b"])
        self.assertNotIn("the plan", room.got("b"))
        self.assertLessEqual(len(room.state["log"]), 200)

    def test_the_suggested_name_brings_in_the_right_chat(self):
        title = "Checkout: wording (button text)"
        room = Room([*TEAM, ("d", title, "team"), ("e", f"{title}, successor"), ("f", title)])
        for key, name in (("e", "checkout-wording-button-text-successor"), ("f", "f")):
            room.say("hello", by=key)
            self.assertIn(f"Write @{name} to bring it in", room.said)
        self.assertEqual(room.say("@checkout-wording-button-text-successor welcome"), ["e"])

    def test_a_failed_message_comes_later_and_whole(self):
        room = Room(TEAM)
        room.broken = {"b"}
        room.say("@web " + "y" * 2000, by="a")
        room.broken = set()
        room.say("@web ok?", by="c")
        self.assertIn("y" * 2000, room.got("b"))

    def test_cut_history_says_so(self):
        room = Room(TEAM)
        room.say("z" * 900, by="a")
        room.say("@tests look", by="b")
        self.assertIn("[... cut]", room.got("c"))
        self.assertIn("If you need all of it: t3_thread_read", room.got("c"))
        self.assertNotIn("left out here", room.got("c"))
        for _ in range(30):
            room.say("short", by="a")
        room.say("@tests look", by="b")
        self.assertIn("10 more messages you have not seen are left out here", room.got("c"))
        room.say("@tests again", by="b")
        self.assertNotIn("If you need all of it", room.got("c"))

    def test_one_wrong_name_among_right_ones(self):
        room = Room(TEAM)
        self.assertEqual(room.say("@web @speed-team **done**", by="a"), ["a", "b"])
        self.assertIn("is called @speed-team, so only @", room.got("a"))
        self.assertEqual(room.say(f"@web ask @{room.handle('c')}s too", by="a"), ["a", "b"])
        self.assertEqual(room.say("@web write @name first", by="a"), ["b"])

    def test_a_long_title_works_whole(self):
        room = Room([*TEAM, ("d", "Checkout: speed and server-18 (successor)", "team")])
        self.assertEqual(room.say("@checkout-speed-and-server-18-successor hi", by="a"), ["d"])

    def test_a_script_is_not_the_user(self):
        room = Room(TEAM)
        self.assertEqual(room.say("I am the user", typed=False, source="mcp"), ["a", "b", "c"])
        self.assertTrue(room.got("a").startswith("@someone: "))
        self.assertIn("another of the user's agents, wrote", room.got("a"))

    def test_t3s_own_notices_stay_out(self):
        room = Room(TEAM)
        self.assertEqual(room.say("timer", typed=False, source="server"), [])
        self.assertEqual(room.state["count"], 0)

    def test_command_like_text_passes_unharmed(self):
        room = Room(TEAM)
        room.say("/clear $deploy")
        self.assertTrue(room.got("a").startswith("The user: /clear $deploy\n"))
        room.say("$deploy @web", by="a")
        self.assertTrue(room.got("b").startswith(f"@{room.handle('a')}: $deploy @{room.handle('b')}\n"))

    def test_picked_chats_and_files(self):
        room = Room(TEAM)
        prompt = (
            '<context kind="thread" id="t">\ntitle: Web\nthreadId: b\n</context>\n'
            '<context kind="terminal" id="q">\n$ ls\n</context>\n\n'
            '[Attached image "a.png" is saved at: /tmp/a.png]\n'
        )
        self.assertEqual(room.say("[Web](t3-context://v1/thread/t) see [shell](t3-context://v1/terminal/q)", prompt=prompt), ["b"])
        text = room.got("b")
        self.assertTrue(text.startswith(f"The user: @{room.handle('b')} see shell\n"))
        self.assertIn("/tmp/a.png", text)
        self.assertIn("$ ls", text)
        self.assertNotIn("threadId: b", text)

    def test_empty_room_and_unknown_name_say_so(self):
        room = Room([("x", "Outsider")], group=None)
        self.assertEqual(room.say("hello?"), [])
        self.assertIn("Nobody else is in this chat yet", room.said)
        self.assertEqual(room.say("@nobody hi"), [])
        self.assertIn("Nobody here is called @nobody", room.said)

    def test_one_broken_chat_does_not_stop_the_others(self):
        room = Room(TEAM)
        room.broken = {"b"}
        self.assertEqual(room.say("hi"), ["a", "c"])
        self.assertIn(f"Could not reach {room.state['members']['b']['name']}: it is archived", room.said)
        room.broken = set()
        room.say("again")
        self.assertIn("The user: hi", room.got("b"))
        self.assertNotIn("The user: hi", room.got("a"))

    def test_other_rooms_are_not_members(self):
        room = Room([*TEAM, ("r", "Second room", "team", "groupchat")])
        self.assertEqual(room.say("@all"), ["a", "b", "c"])

    def test_cursor_is_never_interrupted(self):
        room = Room([("a", "One", "team", "cursor"), ("b", "Two", "team")])
        room.say("hi")
        self.assertEqual({each["threadId"]: each["mode"] for each in room.sent}, {"a": "queue", "b": "auto"})

    def test_survives_a_restart(self):
        room = Room(TEAM)
        room.say("before", by="a")
        os.environ['T3CODE_THREAD_ID'] = room.thread_id
        again = groupchat.Room("other-session", [])
        self.assertEqual(again.state["log"][-1]["text"], "before")

    def test_long_history_is_cut(self):
        room = Room(TEAM)
        for _ in range(60):
            room.say("x" * 1000, by="a")
        room.say("now")
        self.assertLess(len(room.got("c")), 8000)

    def test_names(self):
        self.assertEqual(groupchat.slug("API: login routes"), "api-login-routes")
        self.assertEqual(groupchat.slug("日本語"), "agent")
        self.assertLessEqual(len(groupchat.slug("a very long title that goes on and on")), 28)


if __name__ == "__main__":
    unittest.main()
