"""CSV helpers shared by the import services."""
import csv
import io


def normalized_dict_reader(csv_text: str) -> csv.DictReader:
    """DictReader whose header names are trimmed, lower-cased and use underscores.

    Files saved from Excel often have headers like "Name" or "Post Test Score";
    without this, the header check passes but every row looks empty.
    """
    reader = csv.DictReader(io.StringIO(csv_text))
    if reader.fieldnames:
        reader.fieldnames = [
            "_".join((h or "").strip().lower().split()) for h in reader.fieldnames
        ]
    return reader
