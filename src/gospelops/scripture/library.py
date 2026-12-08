import json
from pathlib import Path


VOLUME_FILES = {
    "old-testament": ("Old Testament", "old-testament.json"),
    "new-testament": ("New Testament", "new-testament.json"),
    "book-of-mormon": ("Book of Mormon", "book-of-mormon.json"),
    "doctrine-and-covenants": (
        "Doctrine and Covenants",
        "doctrine-and-covenants.json",
    ),
    "pearl-of-great-price": (
        "Pearl of Great Price",
        "pearl-of-great-price.json",
    ),
}


class ScriptureLibrary:
    def __init__(self, source_path: str | Path):
        source_path = Path(source_path)

        # Accept either the full scripture directory or one legacy JSON file.
        if source_path.is_file():
            self.data_dir = source_path.parent
            selected_file = source_path.name
        else:
            self.data_dir = source_path
            selected_file = None

        self.volumes = {}

        for volume_id, (title, filename) in VOLUME_FILES.items():
            if selected_file and filename != selected_file:
                continue

            file_path = self.data_dir / filename

            if not file_path.exists():
                continue

            with file_path.open(encoding="utf-8") as file:
                data = json.load(file)

            if "sections" in data:
                groups = {
                    "Sections": {
                        "book": "Sections",
                        "chapters": [
                            {
                                "chapter": section["section"],
                                "reference": section["reference"],
                                "verses": section["verses"],
                            }
                            for section in data["sections"]
                        ],
                    }
                }
            else:
                groups = {book["book"]: book for book in data["books"]}

            self.volumes[volume_id] = {
                "title": title,
                "groups": groups,
            }

    def list_volumes(self) -> list[str]:
        return list(self.volumes.keys())

    def get_volume_title(self, volume_id: str) -> str | None:
        volume = self.volumes.get(volume_id)
        return volume["title"] if volume else None

    def list_groups(self, volume_id: str) -> list[str]:
        volume = self.volumes.get(volume_id)
        return list(volume["groups"].keys()) if volume else []

    def get_group(self, volume_id: str, group_name: str) -> dict | None:
        volume = self.volumes.get(volume_id)
        if volume is None:
            return None
        return volume["groups"].get(group_name)

    def get_chapter(
        self,
        volume_id: str,
        group_name: str | int,
        chapter_number: int | None = None,
    ) -> dict | None:
        # Backward compatibility: get_chapter("Alma", 32)
        if chapter_number is None:
            chapter_number = group_name
            group_name = volume_id
            volume_id = "book-of-mormon"

        group = self.get_group(volume_id, str(group_name))

        if group is None:
            return None

        return next(
            (
                chapter
                for chapter in group["chapters"]
                if chapter["chapter"] == chapter_number
            ),
            None,
        )

    def get_verse(
        self,
        volume_id: str,
        group_name: str | int,
        chapter_number: int,
        verse_number: int | None = None,
    ) -> dict | None:
        # Backward compatibility: get_verse("Alma", 32, 21)
        if verse_number is None:
            verse_number = chapter_number
            chapter_number = group_name
            group_name = volume_id
            volume_id = "book-of-mormon"

        chapter = self.get_chapter(
            volume_id,
            str(group_name),
            chapter_number,
        )

        if chapter is None:
            return None

        return next(
            (verse for verse in chapter["verses"] if verse["verse"] == verse_number),
            None,
        )

    # Legacy Book of Mormon helpers; these keep the current UI working for now.
    def list_books(self) -> list[str]:
        return self.list_groups("book-of-mormon")

    def get_book(self, name: str) -> dict | None:
        return self.get_group("book-of-mormon", name)
