from gospelops.scripture.library import ScriptureLibrary

library = ScriptureLibrary(
    "data/library/scriptures/book-of-mormon.json"
)

print("Books:", len(library.list_books()))

chapter = library.get_chapter("Alma", 32)

print("\n", chapter["reference"])
print("Number of verses:", len(chapter["verses"]))

verse = library.get_verse("Alma", 32, 21)

print("\n", verse["reference"])
print(verse["text"])
