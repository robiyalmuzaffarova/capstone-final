# Small Shop Inventory Management System

System Analysis and Design — 2nd Mini Project
Python + MySQL desktop application.

---

## Files

| File | What it is |
|------|------------|
| `app.py` | Login window + the main interface (6 pages). Contains no SQL. |
| `theme.py` | The design system: colours, fonts, icons and custom widgets. |
| `db.py` | Database layer. Every inventory SQL statement is here. |
| `auth.py` | Password hashing, login checking and permission rules. |
| `schema.sql` | Creates the `shop_inventory` database, 4 tables and the sample data. |
| `test_system.py` | 33 functional tests. Prints PASS / FAIL for each. |

### Interface

The window is a dark sidebar plus a content area, not the default grey Tkinter
look. All colours, fonts and the custom widgets (rounded buttons, stat cards,
nav items, input fields) live in `theme.py`, so changing the whole look is a
one-file edit. Icons are Segoe Fluent Icons glyphs, which ship with Windows 11 —
`theme.icon_font()` falls back to Segoe MDL2 Assets and then to plain text, so
the app still runs if the font is missing.

Pages: **Dashboard** (summary cards, reorder list, recent activity),
**Products**, **Stock In / Out**, **Low Stock**, **Suppliers**, **Reports**.
| `screenshots/` | Images used in the report and the slides. |
| `deliverables/` | The PowerPoint and the Word report to submit. |

---

## Running it

**1. Start the MySQL server** (it is not a Windows service, so it does not start by itself):

```bash
C:\Users\Robiya\mysql\start-mysql.cmd
```

**2. Run the application:**

```bash
python C:\Users\Robiya\OneDrive\Desktop\InventoryProject\app.py
```

**3. Log in.** The login window appears first.

Team accounts:

| Username | Password | Name | Role | Can delete? |
|----------|----------|------|------|-------------|
| `robiya` | `robiya123` | Robiya Muzaffarova | owner | Yes — full access |
| `muxabbat` | `muxabbat123` | Muxabbat Amankeldiyeva | staff | No |
| `munisa` | `munisa123` | Munisa Tojiboyeva | staff | No |
| `mushtariy` | `mushtariy123` | Mushtariy Rustamova | staff | No |

Spare demo accounts, kept for the presentation: `owner` / `owner123` (owner) and
`jisoo` / `staff123` (staff).

There is no registration screen by design — only staff of this one shop use the
system, so the owner creates the accounts. To add one, call
`auth.create_user(username, password, full_name, role)`.

**4. Stop MySQL when finished** — do not use Task Manager, that risks the data files:

```bash
C:\Users\Robiya\mysql\stop-mysql.cmd
```

---

## Rebuilding the database

If the data gets messy before the presentation, this restores the exact demo state
(18 products, 4 suppliers, 24 movements, 6 low-stock items, 4 staff accounts):

```bash
C:\Users\Robiya\mysql\bin\mysql.exe -h 127.0.0.1 -u root < schema.sql
```

Warning: this drops and recreates `shop_inventory`, deleting anything added since.

---

## Running the tests

```bash
python C:\Users\Robiya\OneDrive\Desktop\InventoryProject\test_system.py
```

The script creates its own test rows and deletes them again, so it is safe to run
repeatedly without changing the demonstration data.

---

## Setup notes

- **Database:** `shop_inventory` on `127.0.0.1:3306`, user `root`, **no password**.
  If you set a root password, change `DB_CONFIG` at the top of `db.py` to match.
- **Required package:** `mysql-connector-python`. Install it with
  `pip install -r requirements.txt`.
- The MySQL data directory lives at `C:\Users\Robiya\mysql\data`, deliberately
  **outside OneDrive** — a live database inside a synced folder gets corrupted.

---

## Demo script for the presentation

A 5-minute run-through that shows data being written to and read from MySQL:

1. **Log in as `muxabbat` / `muxabbat123`** — show the name and role in the sidebar,
   and that **Delete Product is greyed out**. Sign out, then log in as
   `robiya` / `robiya123` to show Delete is now available. *(Optional: type a wrong
   password first — the error message is the same as for an unknown username, which
   is deliberate.)*
2. **Dashboard** — open on this. The four cards and the reorder list give the whole
   picture in one screen, and the sidebar shows a red badge with the number of items
   needing attention.
3. **Products page** — point out the red rows: those are below their reorder level.
4. **Search** "pen" to show filtering, then Reset.
5. **Add a product** — fill the form, click Add product, show it appear in the table.
6. **Stock In / Out** — select that product, choose **Stock out**, a quantity large
   enough to drop it below its reorder level, then Record.
7. **Low Stock** — the product is now listed, in red, with the supplier's phone
   number, and the sidebar badge has gone up. *This is the key moment of the demo.*
8. **Try to over-sell** — record a Stock out larger than the stock. The system refuses
   and explains why. This shows the transaction and validation working.
9. **Reports** — the bar chart of stock value by category, and the most sold products.

---

## A note on the passwords

The demonstration passwords above are deliberately simple so the presentation is easy
to run. The point being demonstrated is **how** they are stored, not their strength:
each one is hashed with PBKDF2-HMAC-SHA256, 200,000 iterations, using a random 16-byte
salt per account. Run this to see that nothing readable is stored:

```bash
C:\Users\Robiya\mysql\bin\mysql.exe -h 127.0.0.1 -u root -D shop_inventory -e "SELECT username, password_hash FROM user;"
```
