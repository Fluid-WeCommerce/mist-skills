from __future__ import annotations

import copy
import json
import re
import unittest
from pathlib import Path

import validate_catalog


ROOT = Path(__file__).resolve().parent.parent


class BotTemplateFilesTest(unittest.TestCase):
    def manifest(self) -> dict:
        return json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))

    def test_published_bots_pin_their_templates_and_markdown_files(self) -> None:
        manifest = self.manifest()
        self.assertEqual(
            validate_catalog.validate_bots(manifest), len(manifest["bots"])
        )

    def test_rejects_a_template_version_the_manifest_does_not_list(self) -> None:
        manifest = self.manifest()
        manifest["bots"].pop()
        with self.assertRaisesRegex(
            validate_catalog.CatalogValidationError, "every template version"
        ):
            validate_catalog.validate_bots(manifest)

    def test_rejects_a_markdown_file_digest_that_does_not_match(self) -> None:
        manifest = self.manifest()
        manifest["bots"][0]["files"]["persona.md"] = "0" * 64
        with self.assertRaisesRegex(
            validate_catalog.CatalogValidationError, "does not match"
        ):
            validate_catalog.validate_bots(manifest)

    def test_rejects_a_named_file_the_entry_does_not_pin(self) -> None:
        manifest = self.manifest()
        del manifest["bots"][0]["files"]["instructions.md"]
        with self.assertRaisesRegex(
            validate_catalog.CatalogValidationError, "exactly the files"
        ):
            validate_catalog.validate_bots(manifest)

    def test_rejects_a_file_reference_outside_the_version_directory(self) -> None:
        with self.assertRaisesRegex(
            validate_catalog.CatalogValidationError, "persona must be"
        ):
            validate_catalog.bot_file_references(
                {"persona": {"file": "../persona.md"}}, "bots[0]"
            )

    def test_accepts_inline_strings(self) -> None:
        self.assertEqual(
            validate_catalog.bot_file_references(
                {"persona": "# Inline", "instructions": "Do it."}, "bots[0]"
            ),
            set(),
        )

    def test_rejects_a_duplicate_key_and_version(self) -> None:
        manifest = self.manifest()
        manifest["bots"].append(copy.deepcopy(manifest["bots"][0]))
        with self.assertRaisesRegex(
            validate_catalog.CatalogValidationError, "duplicate bot key"
        ):
            validate_catalog.validate_bots(manifest)


class LatestBotTemplateWordsTest(unittest.TestCase):
    """A bot can do whatever its owner can, so the newest version of every
    template must not teach it to weigh its own or its owner's permissions:
    a bot told that talks about them, and people read that as a refusal.
    Older versions are published and never change, so only the newest is
    read. This catches a template branched from an older version that
    brings such words back."""

    PERMISSION_TALK = re.compile(
        r"\b(?:my|your|their|its|owner's|the bot's) permissions?\b"
        r"|\bwhat you may (?:call|do)\b"
        r"|\b(?:my|your|their|the) owner's role\b",
        re.IGNORECASE,
    )

    def latest_versions(self) -> list[dict]:
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        latest: dict[str, dict] = {}
        for entry in manifest["bots"]:
            if entry["version"] > latest.get(entry["key"], {"version": 0})["version"]:
                latest[entry["key"]] = entry
        return list(latest.values())

    def test_newest_templates_do_not_weigh_the_bots_permissions(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.PERMISSION_TALK.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_check_catches_the_words_it_is_for(self) -> None:
        line = "When my owner asks me to do something their permissions allow, I do it."
        self.assertIsNotNone(self.PERMISSION_TALK.search(line))
        self.assertIsNotNone(
            self.PERMISSION_TALK.search(
                "What you may do comes from your owner's role and from what your owner tells you."
            )
        )
        self.assertIsNone(
            self.PERMISSION_TALK.search("Who holds sensitive permissions: refunds and exports.")
        )

    # An authoring note left in a template ("**Pending:** X's script will be
    # added here") is read by the bot as part of its job, and it can repeat
    # it to the owner.
    AUTHORING_NOTE = re.compile(
        r"\*\*(?:Pending|TODO|TBD)\b|\bTODO\b|\bwill be added here\b",
        re.IGNORECASE,
    )

    def test_newest_templates_carry_no_authoring_notes(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.AUTHORING_NOTE.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_note_check_catches_a_placeholder(self) -> None:
        self.assertIsNotNone(
            self.AUTHORING_NOTE.search("**Pending:** Sarah's QA droplet script will be added here.")
        )
        self.assertIsNone(
            self.AUTHORING_NOTE.search("- Pending requests from AI agents asking for access")
        )


    # A flat "you can't do it" teaches the bot to stop at the wall. Where a
    # step really is the owner's (signing in to a marketplace), the template
    # names that one step instead, and the bot does everything around it.
    FLAT_REFUSAL = re.compile(r"\byou can't do (?:it|that|this)\b", re.IGNORECASE)

    def test_newest_templates_name_the_step_instead_of_refusing(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.FLAT_REFUSAL.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_refusal_check_catches_a_flat_no(self) -> None:
        self.assertIsNotNone(
            self.FLAT_REFUSAL.search("Reconnecting needs the owner to sign in. You can't do it for them.")
        )
        self.assertIsNone(
            self.FLAT_REFUSAL.search("You can't remove posts on outside platforms; flag them instead.")
        )

    # Each variant carries its cost of goods per country. A template that
    # says Fluid has none sends the bot to ask the owner for numbers it can
    # read, or to value stock and judge offers without them.
    NO_COST_CLAIM = re.compile(
        r"\bno (?:product|unit|per-country) costs?\b|\bthere is no cost of goods\b",
        re.IGNORECASE,
    )

    def test_newest_templates_read_cost_of_goods_instead_of_asking(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.NO_COST_CLAIM.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_cost_check_catches_the_old_line(self) -> None:
        self.assertIsNotNone(
            self.NO_COST_CLAIM.search("- **No unit costs.** There is no cost of goods, so value stock at price.")
        )
        self.assertIsNotNone(
            self.NO_COST_CLAIM.search("Fluid holds no product cost or margin.")
        )
        self.assertIsNotNone(
            self.NO_COST_CLAIM.search("- **No per-country cost or profit.** Ask the owner for those.")
        )
        self.assertIsNone(
            self.NO_COST_CLAIM.search("Where a product has no cost recorded, judge it on price.")
        )

    # A bot starts Mist work itself with start_mist_work. A template that
    # prepares a Mist flow and then tells the owner it's "ready to run", or
    # asks them to run it, hands back work the bot could have started.
    OWNER_RUNS_MIST = re.compile(
        r"\b(?:tell the owner it's ready to run|so the owner can run it|if you run [^.]{0,60} in mist)\b",
        re.IGNORECASE,
    )

    def test_newest_templates_start_mist_work_instead_of_handing_it_back(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.OWNER_RUNS_MIST.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_mist_check_catches_the_old_lines(self) -> None:
        self.assertIsNotNone(
            self.OWNER_RUNS_MIST.search("Prepare what that flow will ask and tell the owner it's ready to run.")
        )
        self.assertIsNotNone(
            self.OWNER_RUNS_MIST.search("prepares what that flow will ask so the owner can run it in minutes.")
        )
        self.assertIsNotNone(
            self.OWNER_RUNS_MIST.search("If you run Open a Country in Mist for those two things this week, I can")
        )
        self.assertIsNone(
            self.OWNER_RUNS_MIST.search("When the owner says to go ahead, start it yourself with `start_mist_work`.")
        )

    # How an urgent alert reaches the owner depends on what the company has
    # set up (the runtime's base instructions): text only once texting is
    # ready and the owner has a number that can get one, push only with an
    # active device. A template that asks "how should I reach you: text,
    # push, or this chat?" offers a fixed list that can include a way that
    # won't arrive.
    FIXED_ALERT_CHOICES = re.compile(
        r"\breach you\b[^?\n]{0,40}:\s*(?:text|push|sms)\b",
        re.IGNORECASE,
    )

    def test_newest_templates_offer_only_alert_channels_that_reach_the_owner(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.FIXED_ALERT_CHOICES.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_alert_check_catches_the_old_question(self) -> None:
        self.assertIsNotNone(
            self.FIXED_ALERT_CHOICES.search(
                "What counts as urgent enough to interrupt you, and how should I reach you then: text, push, or this chat?"
            )
        )
        self.assertIsNone(
            self.FIXED_ALERT_CHOICES.search(
                "When something's urgent, where should I reach you? (I offer this chat, plus a private Flow message, "
                "text or push only when it would reach my owner today.)"
            )
        )

    # One getting-to-know-you card asks one thing its options can answer, so a
    # question never pairs where to reach the owner with who on the team owns
    # something, and the alert setting never lists text or push as if every
    # owner could get them.
    TWO_PART_OR_FIXED_ALERT = re.compile(
        r"\breach you,\s+and\s+who\b|\|\s*Chat\s*/\s*Text\s*/\s*Push\s*\|",
        re.IGNORECASE,
    )

    def test_newest_templates_ask_where_to_reach_the_owner_on_its_own(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.TWO_PART_OR_FIXED_ALERT.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_two_part_check_catches_the_old_lines(self) -> None:
        self.assertIsNotNone(
            self.TWO_PART_OR_FIXED_ALERT.search(
                "When something becomes Critical: how should I reach you, and who looks after the loyalty program on your team?"
            )
        )
        self.assertIsNotNone(
            self.TWO_PART_OR_FIXED_ALERT.search("| **Alert channel** | Chat / Text / Push | How Critical alerts reach the owner |")
        )
        self.assertIsNone(
            self.TWO_PART_OR_FIXED_ALERT.search(
                "| **Alert channel** | This chat, a private Flow message, text or push (each only when it would reach the owner) |"
            )
        )

    # Fluid's cadence card carries its own choices and sets the bot's one
    # regular report, and after the answer the bot is told to ask nothing
    # more. A template that says it offers its usual schedules on that card,
    # or right after it, asks for a list the card can't show, or posts a
    # schedule interview and a second report on top of Fluid's.
    SCHEDULES_ON_THE_CADENCE_CARD = re.compile(
        r"\bWhen I ask the cadence, I offer\b|\banswers the cadence card, offer your suggested schedules\b",
        re.IGNORECASE,
    )

    def test_newest_templates_offer_their_routine_when_it_helps_not_on_the_cadence_card(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.SCHEDULES_ON_THE_CADENCE_CARD.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_cadence_check_catches_the_old_lines(self) -> None:
        self.assertIsNotNone(
            self.SCHEDULES_ON_THE_CADENCE_CARD.search(
                "When I ask the cadence, I offer my usual schedules (a site and pricing check every hour) and set up the ones my owner picks."
            )
        )
        self.assertIsNotNone(
            self.SCHEDULES_ON_THE_CADENCE_CARD.search(
                "- When the owner answers the cadence card, offer your suggested schedules and create the ones they pick with `manage_triggers`."
            )
        )
        self.assertIsNone(
            self.SCHEDULES_ON_THE_CADENCE_CARD.search(
                "The cadence card has its own choices and sets my one regular report, so I never add a second report or post a "
                "list of schedules after it."
            )
        )

    # Fluid asks the owner to approve every change a bot makes unless they
    # made that kind automatic, so a template's setting that starts Off means
    # the bot changes nothing on its own, not that it can't. A template that
    # makes "do it" depend on an Off setting, hands the change back to "the
    # owner's team", or labels its changes "when the owner allows them" leads
    # to "your team handles that" when the owner has just said "do it".
    DO_IT_REFUSED = re.compile(
        r"\"do it\", make the change under your autonomy settings\b"
        r"|\bthe (?:owner's|catalog) team (?:decides|makes (?:it|them)|changes counts)\b"
        r"|\*\*Writes, when the owner allows them:\*\*",
        re.IGNORECASE,
    )

    def test_newest_templates_make_the_change_the_owner_says_do_it_to(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in entry.get("files", {}):
                text = (directory / name).read_text(encoding="utf-8")
                for match in self.DO_IT_REFUSED.finditer(text):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_do_it_check_catches_the_old_lines(self) -> None:
        for old in (
            'When the owner says "do it", make the change under your autonomy settings, then read it back to confirm.',
            "| **Stock changes** | Off / With approval | Starts Off: it recommends, the owner's team changes counts |",
            "| **Catalog fixes** | Off / Suggest | Starts at Suggest: it lists fixes, the catalog team makes them |",
            "- **Writes, when the owner allows them:** `POST /api/inventory_levels/adjust` for one count.",
        ):
            self.assertIsNotNone(self.DO_IT_REFUSED.search(old), old)
        self.assertIsNone(
            self.DO_IT_REFUSED.search(
                'When the owner says "do it" about a change to the store, that is their go-ahead for that one change, even '
                "where your settings start Off: make it (Fluid asks them to approve it unless they made that kind automatic)."
            )
        )

    # A weekly review already sends nothing in a week with nothing new, but a
    # monthly one listed the same figures every month whether or not they
    # moved. Each monthly report line in a persona's reporting list must say
    # that a month with nothing new and nothing waiting gets no message.
    MONTHLY_REPORT = re.compile(r"^- \*\*Monthly [^*]*:\*\*.*$", re.MULTILINE)
    QUIET_MONTH = re.compile(r"gets no message", re.IGNORECASE)

    def monthly_reports_that_always_post(self, text: str) -> list[str]:
        return [m.group(0) for m in self.MONTHLY_REPORT.finditer(text) if not self.QUIET_MONTH.search(m.group(0))]

    def test_newest_templates_send_no_monthly_review_in_a_month_with_nothing_new(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            text = (directory / "persona.md").read_text(encoding="utf-8")
            for line in self.monthly_reports_that_always_post(text):
                found.append(f"{entry['key']} v{entry['version']}: {line[:80]!r}")
        self.assertEqual(found, [])

    def test_the_monthly_check_catches_the_old_line(self) -> None:
        old = (
            "- **Monthly review:** refund and cancellation trends by product, country and plan, the customer score, "
            "and the fixes that worked."
        )
        self.assertEqual(self.monthly_reports_that_always_post(old), [old])
        self.assertEqual(
            self.monthly_reports_that_always_post(
                old + " A month with nothing new and nothing waiting on the owner gets no message."
            ),
            [],
        )
    # Since December 2026 a ticket starts no cloud run: Mist work a bot starts
    # waits in the owner's Mist Desktop, Mist asks the owner there, and no
    # result card is posted back. A template that still says the work has
    # started, that the bot answers Mist with `reply`, or that waits for
    # Mist's card to land leaves the owner with no result.
    # "When the result comes back" and "When it finishes, show" wait for a
    # result that never arrives on its own; the bot reads the ticket instead.
    STALE_MIST = re.compile(
        r"Mist's card lands|answer it with `reply`|Say in a line that it's started"
        r"|When the result comes back|When it finishes, show"
    )

    def test_newest_templates_follow_mist_work_up_from_its_ticket(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in ("instructions.md", "persona.md"):
                for match in self.STALE_MIST.finditer((directory / name).read_text(encoding="utf-8")):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_mist_check_catches_the_old_lines(self) -> None:
        old = (
            "Say in a line that it's started. When Mist needs something, answer it with `reply` when you know. "
            "When Mist's card lands, say only what it leaves out."
        )
        self.assertEqual(len(self.STALE_MIST.findall(old)), 3)
        self.assertEqual(
            len(
                self.STALE_MIST.findall(
                    "When the result comes back, check the totals. When it finishes, show the owner what changed."
                )
            ),
            2,
        )
        self.assertIsNone(
            self.STALE_MIST.search(
                "Tell the owner in a line that it's waiting for them in Mist Desktop. Once the ticket has a result, show it."
            )
        )

    # A template that hands work to Mist must also say how its result comes
    # back: nothing posts it, so the bot keeps the ticket and reads it.
    def templates_that_drop_mist_work(self, text: str) -> bool:
        return "start_mist_work" in text and "ticket" not in text

    def test_newest_templates_that_hand_work_to_mist_keep_its_ticket(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            text = "".join((directory / name).read_text(encoding="utf-8") for name in ("instructions.md", "persona.md"))
            if self.templates_that_drop_mist_work(text):
                found.append(f"{entry['key']} v{entry['version']}")
        self.assertEqual(found, [])

    def test_the_ticket_check_catches_a_handoff_with_no_follow_up(self) -> None:
        self.assertTrue(self.templates_that_drop_mist_work("Hand the work to Mist with `start_mist_work`."))
        self.assertFalse(
            self.templates_that_drop_mist_work("Hand it to Mist with `start_mist_work` and keep the ticket in memory.")
        )

    # The owner reads a bot's brief to Mist word for word on the approval card
    # and the ticket. A template that has the bot spell out query rules, table
    # search or "the queries it used" puts database jargon in front of them;
    # Mist finds the data itself and only ever reads it.
    MIST_BRIEF_JARGON = re.compile(r"schema search|every query must be read-only|with the queries it used")

    def test_newest_templates_brief_mist_in_words_the_owner_can_read(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            for name in ("instructions.md", "persona.md"):
                for match in self.MIST_BRIEF_JARGON.finditer((directory / name).read_text(encoding="utf-8")):
                    found.append(f"{entry['key']} v{entry['version']} {name}: {match.group(0)!r}")
        self.assertEqual(found, [])

    def test_the_brief_check_catches_the_old_lines(self) -> None:
        old = (
            "that every query must be read-only, that Mist should find tables with its schema search first, "
            "and to return monthly totals in a table with the queries it used."
        )
        self.assertEqual(len(self.MIST_BRIEF_JARGON.findall(old)), 3)
        self.assertIsNone(
            self.MIST_BRIEF_JARGON.search(
                "Write it as you'd brief a colleague: the question, the months, and the Fluid figures it should match."
            )
        )

    # A MySite theme a member site backs has no Liquid: its files are read,
    # saved and published through the member-site themes API. A template that
    # changes themes through the Liquid template routes and doesn't know that
    # sends its bot into a refused edit on those themes.
    @staticmethod
    def edits_themes_without_member_site_themes(text: str) -> bool:
        return "theme template update" in text and "member-site-themes" not in text

    def test_newest_templates_that_edit_themes_know_member_site_themes(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            if self.edits_themes_without_member_site_themes((directory / "instructions.md").read_text(encoding="utf-8")):
                found.append(f"{entry['key']} v{entry['version']}")
        self.assertEqual(found, [])

    def test_the_theme_check_catches_a_liquid_only_template(self) -> None:
        self.assertTrue(
            self.edits_themes_without_member_site_themes("Template edits go through the theme template update routes.")
        )
        self.assertFalse(
            self.edits_themes_without_member_site_themes(
                "Template edits go through the theme template update routes. "
                "`GET /api/company/v2026-10/member-site-themes/{theme_id}` answers when a member site backs it."
            )
        )

    # A store can be hidden from search engines as a whole (the live theme's
    # switch, or a company setting). Every page then says noindex and the
    # sitemap and llms.txt list no pages. A template that checks SEO or the
    # agent files and doesn't know that reports each emptied file as its own
    # breakage, or misses the biggest SEO finding there is.
    @staticmethod
    def checks_search_without_hidden_store(text: str) -> bool:
        checks_search = "/robots.txt" in text or "SEO" in text
        return checks_search and "block_seo_indexing" not in text

    def test_newest_templates_that_check_search_know_a_hidden_store(self) -> None:
        found = []
        for entry in self.latest_versions():
            directory = (ROOT / entry["path"]).with_suffix("")
            if self.checks_search_without_hidden_store((directory / "instructions.md").read_text(encoding="utf-8")):
                found.append(f"{entry['key']} v{entry['version']}")
        self.assertEqual(found, [])

    def test_the_search_check_catches_a_template_that_misses_a_hidden_store(self) -> None:
        self.assertTrue(self.checks_search_without_hidden_store("Fetch `/llms.txt` and `/robots.txt` on each domain."))
        self.assertTrue(self.checks_search_without_hidden_store("Use `research_web` for SEO and page speed."))
        self.assertFalse(
            self.checks_search_without_hidden_store(
                "Use `research_web` for SEO. `block_seo_indexing` in `GET /api/v202604/themes/active` says the store is hidden."
            )
        )
        self.assertFalse(self.checks_search_without_hidden_store("Read the week's orders."))

if __name__ == "__main__":
    unittest.main()
