from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Footer, Header, Label, Static, TabbedContent, TabPane, Tree
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.widgets import Input
from gospelops.scripture.library import ScriptureLibrary


class ReferenceScreen(ModalScreen):
    CSS = """
    ReferenceScreen {
        align: center middle;
    }

    #reference-dialog {
        width: 60;
        height: auto;
        border: round $primary;
        background: $surface;
        padding: 1 2;
    }

    #reference-input {
        width: 1fr;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    def compose(self) -> ComposeResult:
        with Vertical(id="reference-dialog"):
            yield Label("GO TO SCRIPTURE REFERENCE")
            yield Input(
                placeholder="Enter a reference (e.g. Alma 32)",
                id="reference-input",
            )

    def on_mount(self) -> None:
        self.query_one("#reference-input", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value.strip())

    def action_cancel(self) -> None:
        self.dismiss(None)


class VerseWidget(Static):
    can_focus = True


class GospelOps(App):
    TITLE = "GospelOps"
    SUB_TITLE = "An interconnected gospel study workstation"

    CSS = """
    Screen {
        background: $surface;
    }

    #workspace {
        height: 1fr;
    }

    #explorer {
        width: 30;
        border-right: solid $primary;
        padding: 1;
    }

    #editor {
        width: 1fr;
        padding: 1;
    }

    #welcome {
        height: 1fr;
        content-align: center middle;
        text-align: center;
        color: $text-muted;
    }

    #editor-tabs {
        height: 1fr;
    }

    .chapter-scroll {
        height: 1fr;
    }

    .chapter-heading {
        padding: 1 2 0 2;
        text-style: bold;
    }

    .chapter-text {
        padding: 1 2 2 2;
    }

    VerseWidget {
        padding: 0 2;
        margin-bottom: 1;
        height: auto;
    }

    VerseWidget:focus {
        background: $boost;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("]", "next_chapter", "Next chapter"),
        ("[", "previous_chapter", "Previous chapter"),
        ("ctrl+w", "close_tab", "Close tab"),
        Binding("f6", "next_tab", "Next tab", priority=True),
        Binding("shift+f6", "previous_tab", "Previous tab", priority=True),
        ("/", "open_reference", "Go to reference"),
        ("j", "next_verse", "Next verse"),
        ("k", "previous_verse", "Previous verse"),
    ]

    def __init__(self):
        super().__init__()

        self.library = ScriptureLibrary("data/library/scriptures")

        # Maps scripture references to their open tab IDs.
        self.open_chapters = {}

        # Maps tab IDs to their current scripture references.
        self.pane_chapters = {}

        # Build an ordered list of every chapter in the library.
        self.chapter_sequence = []

        for volume_id in self.library.list_volumes():
            for group_name in self.library.list_groups(volume_id):
                group = self.library.get_group(volume_id, group_name)

                for chapter in group["chapters"]:
                    self.chapter_sequence.append(
                        (volume_id, group_name, chapter["chapter"])
                    )

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="workspace"):
            with Vertical(id="explorer"):
                yield Label("EXPLORER")

                tree = Tree("GospelOps", id="scripture-tree")
                tree.guide_depth = 2
                tree.root.expand()

                for volume_id in self.library.list_volumes():
                    volume_title = self.library.get_volume_title(volume_id)
                    volume_node = tree.root.add(volume_title)
                    volume_node.expand()

                    for group_name in self.library.list_groups(volume_id):
                        group = self.library.get_group(volume_id, group_name)
                        group_node = volume_node.add(group_name)

                        chapters = group["chapters"]

                        # Organize chapters into expandable ranges of 10.
                        for start in range(0, len(chapters), 10):
                            chapter_range = chapters[start : start + 10]
                            first = chapter_range[0]["chapter"]
                            last = chapter_range[-1]["chapter"]

                            range_label = (
                                f"Sections {first}–{last}"
                                if volume_id == "doctrine-and-covenants"
                                else f"Chapters {first}–{last}"
                            )

                            range_node = group_node.add(range_label)

                            for chapter in chapter_range:
                                range_node.add_leaf(
                                    chapter["reference"],
                                    data={
                                        "volume_id": volume_id,
                                        "group": group_name,
                                        "chapter": chapter["chapter"],
                                    },
                                )

                yield tree

            with Vertical(id="editor"):
                yield Static(
                    "GOSPELOPS\n\n"
                    "An interconnected gospel study workstation.\n\n"
                    "No open reading tabs.\n\n"
                    "Select a chapter from the Explorer to begin.\n\n"
                    "KEYBOARD SHORTCUTS\n"
                    "[      Previous chapter\n"
                    "]      Next chapter\n"
                    "F6       Next open tab\n"
                    "Shift+F6 Previous open tab\n"
                    "Ctrl+W   Close current tab\n"
                    "/        Go to scripture reference",
                    id="welcome",
                )

                yield TabbedContent(id="editor-tabs")

        yield Footer()

    def on_mount(self) -> None:
        tabs = self.query_one("#editor-tabs", TabbedContent)
        tabs.display = False

    async def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        data = event.node.data

        if not data:
            return

        await self.open_chapter(
            data["volume_id"],
            data["group"],
            data["chapter"],
        )

    def make_verse_widgets(self, chapter_data: dict, pane_id: str) -> list[VerseWidget]:
        widgets = []

        for verse in chapter_data["verses"]:
            content = Text()
            content.append(str(verse["verse"]), style="bold cyan")
            content.append(" ")
            content.append(verse["text"])

            widgets.append(
                VerseWidget(
                    content,
                    markup=False,
                    id=f"{pane_id}-verse-{verse['verse']}",
                )
            )

        return widgets

    def resource_id(
        self,
        volume_id: str,
        group_name: str,
        chapter: int,
    ) -> str:
        return f"scripture:{volume_id}:{group_name.lower().replace(' ', '-')}:{chapter}"

    async def open_chapter(
        self,
        volume_id: str,
        group_name: str,
        chapter: int,
    ) -> None:
        reference = (volume_id, group_name, chapter)
        resource_id = self.resource_id(*reference)

        tabs = self.query_one("#editor-tabs", TabbedContent)

        # If this chapter is already open, switch to its existing tab.
        if resource_id in self.open_chapters:
            tabs.active = self.open_chapters[resource_id]
            return

        chapter_data = self.library.get_chapter(*reference)

        if chapter_data is None:
            return

        pane_id = f"chapter-{len(self.pane_chapters) + 1}"
        title = chapter_data["reference"]

        await tabs.add_pane(
            TabPane(
                title,
                Vertical(
                    Static(
                        title,
                        classes="chapter-heading",
                        id=f"{pane_id}-heading",
                    ),
                    VerticalScroll(
                        *self.make_verse_widgets(chapter_data, pane_id),
                        id=f"{pane_id}-verses",
                        classes="chapter-scroll",
                    ),
                ),
                id=pane_id,
            )
        )

        self.open_chapters[resource_id] = pane_id
        self.pane_chapters[pane_id] = reference

        self.query_one("#welcome", Static).display = False
        tabs.display = True
        tabs.active = pane_id

        self.call_after_refresh(self.focus_first_verse, pane_id)

    async def navigate_chapter(self, direction: int) -> None:
        tabs = self.query_one("#editor-tabs", TabbedContent)
        active_pane = tabs.active

        if active_pane not in self.pane_chapters:
            return

        current_reference = self.pane_chapters[active_pane]

        try:
            current_index = self.chapter_sequence.index(current_reference)
        except ValueError:
            return

        new_index = current_index + direction

        # Stop at the beginning or end of the library.
        if not 0 <= new_index < len(self.chapter_sequence):
            return

        volume_id, group_name, chapter_number = self.chapter_sequence[new_index]
        new_reference = (volume_id, group_name, chapter_number)
        new_resource_id = self.resource_id(*new_reference)

        # If the destination is already open, switch to that tab.
        if new_resource_id in self.open_chapters:
            existing_pane = self.open_chapters[new_resource_id]

            if existing_pane != active_pane:
                tabs.active = existing_pane
                return

        chapter_data = self.library.get_chapter(*new_reference)

        if chapter_data is None:
            return

        # Remove the old chapter reference from the registry.
        old_resource_id = self.resource_id(*current_reference)
        self.open_chapters.pop(old_resource_id, None)

        # Update the current tab's reference.
        self.pane_chapters[active_pane] = new_reference
        self.open_chapters[new_resource_id] = active_pane

        title = chapter_data["reference"]

        pane = tabs.get_pane(active_pane)
        pane.title = title

        tab = tabs.get_tab(active_pane)
        tab.label = title

        heading = self.query_one(f"#{active_pane}-heading", Static)
        heading.update(title)

        # Replace the verses in the existing reading pane.
        verse_scroll = self.query_one(
            f"#{active_pane}-verses",
            VerticalScroll,
        )

        await verse_scroll.remove_children()
        await verse_scroll.mount(*self.make_verse_widgets(chapter_data, active_pane))

        self.call_after_refresh(self.focus_first_verse, active_pane)

    async def action_next_chapter(self) -> None:
        await self.navigate_chapter(1)

    async def action_previous_chapter(self) -> None:
        await self.navigate_chapter(-1)

    def action_next_tab(self) -> None:
        tabs = self.query_one("#editor-tabs", TabbedContent)

        if tabs.tab_count < 2:
            return

        tab_ids = [pane.id for pane in tabs.query(TabPane)]

        current_index = tab_ids.index(tabs.active)
        next_index = (current_index + 1) % len(tab_ids)

        tabs.active = tab_ids[next_index]

    def action_previous_tab(self) -> None:
        tabs = self.query_one("#editor-tabs", TabbedContent)

        if tabs.tab_count < 2:
            return

        tab_ids = [pane.id for pane in tabs.query(TabPane)]

        current_index = tab_ids.index(tabs.active)
        previous_index = (current_index - 1) % len(tab_ids)

        tabs.active = tab_ids[previous_index]

    async def action_close_tab(self) -> None:
        tabs = self.query_one("#editor-tabs", TabbedContent)
        active_pane = tabs.active

        # Nothing to close if no scripture tab is active.
        if active_pane not in self.pane_chapters:
            return

        reference = self.pane_chapters.pop(active_pane)
        resource_id = self.resource_id(*reference)

        self.open_chapters.pop(resource_id, None)

        await tabs.remove_pane(active_pane)

        # Show the welcome screen when the last tab closes.
        if tabs.tab_count == 0:
            tabs.display = False
            self.query_one("#welcome", Static).display = True

    def action_open_reference(self) -> None:
        self.push_screen(
            ReferenceScreen(),
            self.handle_reference,
        )

    async def handle_reference(self, reference: str | None) -> None:
        if not reference:
            return

        parts = reference.strip().rsplit(" ", 1)

        if len(parts) != 2:
            self.notify(
                "Enter a reference like Alma 32 or D&C 19.",
                severity="warning",
            )
            return

        group_name, chapter_text = parts

        if not chapter_text.isdigit():
            self.notify(
                "Chapter or section must be a number.",
                severity="warning",
            )
            return

        chapter_number = int(chapter_text)
        search_name = group_name.lower()

        for volume_id in self.library.list_volumes():
            for name in self.library.list_groups(volume_id):
                matches = name.lower() == search_name

                # D&C sections can be referenced by either name.
                if volume_id == "doctrine-and-covenants":
                    matches = search_name in {
                        "d&c",
                        "dc",
                        "doctrine and covenants",
                        "sections",
                    }

                if not matches:
                    continue

                chapter = self.library.get_chapter(
                    volume_id,
                    name,
                    chapter_number,
                )

                if chapter is not None:
                    await self.open_chapter(
                        volume_id,
                        name,
                        chapter_number,
                    )
                    return

                self.notify(
                    f"{group_name} has no chapter or section {chapter_number}.",
                    severity="warning",
                )
                return

        self.notify(
            f"Book or volume not found: {group_name}",
            severity="warning",
        )

    def focus_first_verse(self, pane_id: str) -> None:
        first_verse = self.query_one(
            f"#{pane_id}-verse-1",
            VerseWidget,
        )
        first_verse.focus()

    def action_next_verse(self) -> None:
        if not isinstance(self.focused, VerseWidget):
            return

        verses = list(self.focused.parent.query(VerseWidget))
        current_index = verses.index(self.focused)

        if current_index < len(verses) - 1:
            verses[current_index + 1].focus()

    def action_previous_verse(self) -> None:
        if not isinstance(self.focused, VerseWidget):
            return

        verses = list(self.focused.parent.query(VerseWidget))
        current_index = verses.index(self.focused)

        if current_index > 0:
            verses[current_index - 1].focus()


def main():
    GospelOps().run()


if __name__ == "__main__":
    main()
