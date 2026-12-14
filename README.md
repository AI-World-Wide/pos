# Cafe POS

A touchscreen point of sale for a small cafe or restaurant: Arabic cashier screens, tables and areas, shifts, split
bills, kitchen tickets and receipts on ESC/POS printers with a cash drawer kick, reports and a daily email, and a
single `.exe` build for a Windows till PC. Runs offline on the till itself (Flask + SQLite, nothing in the cloud).

Shared as is, for learning. Test it on your own data first and use it at your own risk. No warranty.

## Setup (Windows, PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in a browser. If `Activate.ps1` is blocked:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## First run

1. **PINs.** The app creates five accounts on the first start (admin, cashier1, cashier2, waiter1, waiter2), each
   with the demo PIN **1234**. Log in as admin and change every PIN in **Settings > Users** before real use. (To start
   with your own PINs instead, set `POS_PIN_ADMIN`, `POS_PIN_CASHIER1` ... before the first start, 4 to 8 digits.)
2. **Country, currency and tax.** Nothing is set by default: amounts show without a currency and no tax is added
   until you choose. In **Settings**, pick your country from the list (or "Other"): it fills in the currency and the
   usual standard tax rate (VAT, GST or sales tax). Both stay editable. Rates change and some places add local taxes
   (US states and cities, Canadian provinces), so check the rate that applies to your business. Amounts are shown
   with 2 decimals.
3. **Your business.** In **Settings**, enter the name printed on receipts and your tax registration number (it is
   printed only when filled in). Map your printers (receipt, kitchen, optional second station) and, if you want the
   daily email, connect a Gmail account with your own Google OAuth client.
4. **config.ini.** Set your own `secret_key` (any long random value) before going live. Printer names can be
   pre-filled there too.

## Menu

On a fresh install the app loads `data/seed/items.csv`, a small sample menu. Edit it before the first start, or put
your own Excel sheet in `data/seed/` (it is used instead of the CSV; layout in `src/seed_items.py`). Items can also be
added and edited in the back office. Re-import any time with `python scripts\import_items.py`.

## Build and install on a till PC

```powershell
build.bat
```

Copy `dist\` to the till PC (for example `C:\CafePOS\`) and run `install_windows.bat`: it adds a desktop shortcut
that opens the POS in Edge kiosk mode, starts the server with Windows and backs up the database every night.

## Project layout

```
app.py                  Flask entry point
config.ini              Editable config (app, printers, stations, SMTP)
requirements.txt        Pinned dependencies
build.bat               PyInstaller build
install_windows.bat     Till PC installer (shortcut, autostart, nightly backup)
src/
  database.py           SQLAlchemy engine, migrations, first-run seeding
  models.py             ORM (items, orders, users, printers, settings ...)
  region.py             Country list, currency and tax rate (from Settings)
  seed_users.py         Default accounts (demo PIN 1234) and permissions
  seed_items.py         Menu seed reader (CSV or Excel)
  receipt.py, kitchen_ticket.py, printer.py   Printing
  reports.py, pdf_report.py, email_report.py  Reports and daily email
  translations/ar.py    Every Arabic UI string
  routes/               Cashier, tables, shifts, back office, reports, settings
templates/              Jinja2 templates (RTL Arabic)
static/                 CSS, JS, fonts
data/                   SQLite database, backups (git-ignored), seed/
scripts/                Item import, database backup, printer test
```

## Conventions

- **UI strings:** Arabic, all in `src/translations/ar.py`. Code, comments and commits in English.
- **Prices:** stored as entered (`price_inclusive`); the tax set in Settings is added on top at checkout.
- **SQLite only:** the app never connects to any other database on the till PC.
- **Dependencies:** every package pinned with `==`.
