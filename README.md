# Verbum Memoria

A Catholic Scripture memorization web app built with Python and Streamlit, focused on the 73-book Catholic canon using the Douay-Rheims (DRA) translation via `bible-api.com`.

## Features

- **73-Book Catholic Canon Support:** Includes Old Testament, Deuterocanonical, and New Testament books fetched through `bible-api.com`.
- **Three-Stage Memorization Flow:**
  1. **Phrase Order** — reconstruct passages from shuffled phrases.
  2. **Multiple-Choice Blanks** — reinforce key words and phrasing with targeted choices.
  3. **Full Recall** — practice unassisted memory retrieval.
- **Clean Streamlit UI:** Uses Streamlit's default theme without custom CSS overrides.

## Project Structure

```text
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies (streamlit, requests)
├── test_api.py         # Quick API verification script
└── .gitignore          # Ignored local/cache artifacts
