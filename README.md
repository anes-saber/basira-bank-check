# basira · Bank account check

![basira](static/logo.svg)

A small local web app around the bank account model. It reads the movements of one bank
account and answers **Verify now**, **Watch**, **Safe** or **Not enough data**.
Interface in English, French and Arabic.

## Run

```bash
pip install -r requirements.txt
```

```bash
./run.sh
```

Then open http://127.0.0.1:8420

The server listens on this computer only. Uploaded files are read in memory and never saved.
The Montserrat font comes from Google Fonts; offline, a system font is used.

## CSV format

One account per file, with the columns `date`, `direction` (in / out), `amount`,
`channel` (transfer / card / cheque / abroad / cash) and `other_party`.
Fewer than 4 active months gives "Not enough data".

## Test

```bash
python3 -m unittest discover -s tests
```

## Note

Made-up data. Safe means no alert, not a guarantee. A person at the bank decides.
The files `engine/classify.py`, `engine/account_clues.py` and `engine/account_model.json`
are the model as delivered; do not edit them.
