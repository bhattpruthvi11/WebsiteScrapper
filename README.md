# Capterra Australia category scraper

This command-line script downloads the Capterra Australia directory, reads every
link inside `<div id="categories_list">`, and writes its text and absolute URL to
a CSV file.

## Install and run

```bash
python scrape_categories.py
```

The script uses only Python's standard library, so it has no packages to install.

The default output is `categories.csv`, containing the columns `Category_name`
and `link`. Choose another destination with `--output`:

```bash
python scrape_categories.py --output data/capterra_categories.csv
```

The scraper checks that 1,025 unique category links were extracted so a site
redesign does not silently produce incomplete data. If Capterra changes the
number of categories, pass the new value with `--expected-count`, or use
`--expected-count 0` to turn off the check.
