from rich.text import Text

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Footer, Header, Label, Static, TabbedContent, TabPane, Tree

from gospelops.scripture.library import ScriptureLibrary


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
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()

        self.library = ScriptureLibrary(
            "data/library/scriptures/book-of-mormon.json"
        )

        self.open_chapters = {}

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="workspace"):
            with Vertical(id="explorer"):
                yield Label("EXPLORER")

                tree = Tree("GospelOps", id="scripture-tree")
                tree.root.expand()

                bom = tree.root.add("Book of Mormon")
                bom.expand()

                for book_name in self.library.list_books():
                    book = self.library.get_book(book_name)
                    book_node = bom.add(book_name)

                    for chapter in book["chapters"]:
                        book_node.add_leaf(
                            chapter["reference"],
                            data={
                                "book": book_name,
                                "chapter": chapter["chapter"],
                            },
                        )

                yield tree

            with Vertical(id="editor"):
                yield TabbedContent(id="editor-tabs")

        yield Footer()

    def on_mount(self) -> None:
        tabs = self.query_one("#editor-tabs", TabbedContent)

        tabs.add_pane(
            TabPane(
                "Welcome",
                Static(
                    "GOSPELOPS\n\n"
                    "An interconnected gospel study workstation.\n\n"
                    "Select a chapter from the Explorer to begin.",
                    id="welcome",
                ),
                id="welcome-tab",
            )
        )

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        data = event.node.data

        if not data:
            return

        book = data["book"]
        chapter = data["chapter"]

        reference = f"{book} {chapter}"

        resource_id = (
            f"scripture:bom:{book.lower().replace(' ', '-')}:"
            f"{chapter}"
        )

        tabs = self.query_one("#editor-tabs", TabbedContent)

        if resource_id in self.open_chapters:
            tabs.active = self.open_chapters[resource_id]
            return

        chapter_data = self.library.get_chapter(book, chapter)

        if chapter_data is None:
            return

        passage = Text()

        for verse in chapter_data["verses"]:
            passage.append(
                str(verse["verse"]),
                style="bold cyan",
            )

            passage.append(" ")
            passage.append(verse["text"])
            passage.append("\n\n")

        pane_id = f"chapter-{len(self.open_chapters) + 1}"

        tabs.add_pane(
            TabPane(
                reference,
                VerticalScroll(
                    Static(
                        reference,
                        classes="chapter-heading",
                    ),
                    Static(
                        passage,
                        markup=False,
                        classes="chapter-text",
                    ),
                    classes="chapter-scroll",
                ),
                id=pane_id,
            )
        )

        self.open_chapters[resource_id] = pane_id
        tabs.active = pane_id


def main():
    GospelOps().run()


if __name__ == "__main__":
    main()
