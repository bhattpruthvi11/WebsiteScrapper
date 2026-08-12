import csv
import tempfile
import unittest
from pathlib import Path

from scrape_categories import extract_categories, write_csv


class CategoryScraperTests(unittest.TestCase):
    def test_extracts_only_links_in_category_list(self):
        html = """
        <a href="/ignored">Ignored</a>
        <div id="categories_list" class="categories-index__list list-group">
          <a href="/accounting-software"> Accounting <strong>Software</strong> </a>
          <a href="https://example.test/absolute">CRM</a>
          <a href="/accounting-software"> Accounting <strong>Software</strong> </a>
          <a href="">No link</a>
        </div>
        """

        self.assertEqual(
            extract_categories(html, "https://www.capterra.com.au/directory"),
            [
                ("Accounting Software", "https://www.capterra.com.au/accounting-software"),
                ("CRM", "https://example.test/absolute"),
            ],
        )

    def test_missing_category_list_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "categories_list"):
            extract_categories("<html></html>")

    def test_writes_requested_csv_headers_and_utf8_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "categories.csv"
            write_csv([("Café Software", "https://example.test/cafe")], output)

            with output.open(encoding="utf-8", newline="") as csv_file:
                self.assertEqual(
                    list(csv.reader(csv_file)),
                    [["Category_name", "link"], ["Café Software", "https://example.test/cafe"]],
                )


if __name__ == "__main__":
    unittest.main()
