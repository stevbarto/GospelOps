
import json
from pathlib import Path


class ScriptureLibrary:
    def __init__(self, source_path: str | Path):
        self.source_path = Path(source_path)

        with self.source_path.open(encoding="utf-8") as file:
            self.data = json.load(file)

        self.books = {
            book["book"]: book
            for book in self.data["books"]
        }

    def list_books(self) -> list[str]:
        return list(self.books.keys())

    def get_book(self, name: str) -> dict | None:
        return self.books.get(name)

    def get_chapter(self, book_name: str, chapter_number: int) -> dict | None:
        book = self.get_book(book_name)

        if book is None:
            return None

        for chapter in book["chapters"]:
            if chapter["chapter"] == chapter_number:
                return chapter

        return None

    def get_verse(self, book_name: str, chapter_number: int, verse_number: int) -> dict | None:
        chapter = self.get_chapter(book_name, chapter_number)

        if chapter is None:
            return None

        for verse in chapter["verses"]:
            if verse["verse"] == verse_number:
                return verse

        return None
