"""
test_system.py - Functional test script.

Runs every main function of the system against the real MySQL database
and prints PASS / FAIL for each case. The output of this script is the
evidence used in the 'Testing and Results' section of the report.

Run with:  python test_system.py
"""

import auth
import db

passed = 0
failed = 0


def check(case_id, description, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {case_id}  {description}")
    else:
        failed += 1
        print(f"  [FAIL] {case_id}  {description}   -> {detail}")


print("=" * 72)
print("SMALL SHOP INVENTORY MANAGEMENT SYSTEM - FUNCTIONAL TESTS")
print("=" * 72)

# ---------------------------------------------------------------- TC-01
print("\n1. Database connection")
ok, info = db.test_connection()
check("TC-01", f"Connect to MySQL (version {info if ok else '-'})", ok, info)
if not ok:
    raise SystemExit("Cannot continue - database unreachable.")

# ---------------------------------------------------------------- TC-02
print("\n2. Read operations")
products = db.get_products()
check("TC-02", f"Retrieve all products (found {len(products)})", len(products) > 0)
suppliers = db.get_suppliers()
check("TC-03", f"Retrieve all suppliers (found {len(suppliers)})", len(suppliers) > 0)

# ---------------------------------------------------------------- TC-04
print("\n3. Search and filter")
found = db.get_products(search="Notebook")
check("TC-04", f"Search by name 'Notebook' (found {len(found)})",
      len(found) > 0 and all("notebook" in p["name"].lower() for p in found))
snacks = db.get_products(category="Snack")
check("TC-05", f"Filter by category 'Snack' (found {len(snacks)})",
      len(snacks) > 0 and all(p["category"] == "Snack" for p in snacks))

# ---------------------------------------------------------------- TC-06
print("\n4. Create / Update / Delete a product")
sup_id = suppliers[0]["supplier_id"]
db.add_product("TEST Widget", "TestCat", 1234.00, 50, 10, sup_id)
created = [p for p in db.get_products(search="TEST Widget")]
check("TC-06", "Insert a new product", len(created) == 1)
new_id = created[0]["product_id"]

db.update_product(new_id, "TEST Widget v2", "TestCat", 1500.00, 50, 10, sup_id)
updated = db.get_product(new_id)
check("TC-07", "Update that product's name and price",
      updated["name"] == "TEST Widget v2" and float(updated["price"]) == 1500.00,
      f"got {updated['name']} / {updated['price']}")

# ---------------------------------------------------------------- TC-08
print("\n5. Stock movements")
before = db.get_product(new_id)["quantity"]
db.record_movement(new_id, "IN", 25, "Test delivery")
after_in = db.get_product(new_id)["quantity"]
check("TC-08", f"Stock IN increases quantity ({before} -> {after_in})",
      after_in == before + 25, f"expected {before + 25}")

db.record_movement(new_id, "OUT", 30, "Test sale")
after_out = db.get_product(new_id)["quantity"]
check("TC-09", f"Stock OUT decreases quantity ({after_in} -> {after_out})",
      after_out == after_in - 30, f"expected {after_in - 30}")

# ---------------------------------------------------------------- TC-10
print("\n6. Business rule - cannot sell more than you have")
try:
    db.record_movement(new_id, "OUT", 999999, "Should be rejected")
    check("TC-10", "Reject stock OUT larger than current stock", False,
          "no error was raised")
except ValueError as e:
    unchanged = db.get_product(new_id)["quantity"] == after_out
    check("TC-10", "Reject stock OUT larger than current stock", unchanged,
          "quantity changed despite rejection")

# ---------------------------------------------------------------- TC-11
print("\n7. Low stock alert")
db.update_product(new_id, "TEST Widget v2", "TestCat", 1500.00, 2, 10, sup_id)
low = db.get_low_stock()
check("TC-11", f"Low-stock query lists under-stocked items (found {len(low)})",
      any(p["product_id"] == new_id for p in low))
check("TC-12", "Every listed item really is at or below its reorder level",
      all(p["quantity"] <= p["reorder_level"] for p in low))

db.update_product(new_id, "TEST Widget v2", "TestCat", 1500.00, 500, 10, sup_id)
low_after = db.get_low_stock()
check("TC-13", "Item disappears from alert once restocked",
      not any(p["product_id"] == new_id for p in low_after))

# ---------------------------------------------------------------- TC-14
print("\n8. Reports")
by_cat = db.report_stock_value_by_category()
check("TC-14", f"Stock value grouped by category ({len(by_cat)} categories)",
      len(by_cat) > 0 and all(r["stock_value"] is not None for r in by_cat))
moves = db.report_movement_summary()
check("TC-15", f"Movement summary per product ({len(moves)} products)", len(moves) > 0)
totals = db.report_summary_numbers()
check("TC-16", f"Summary totals (products={totals['total_products']}, "
               f"value={int(totals['total_value']):,} KRW)",
      totals["total_products"] > 0 and totals["total_value"] > 0)

# ---------------------------------------------------------------- TC-17
print("\n9. Supplier CRUD")
db.add_supplier("TEST Supplier", "000-0000", "test@test.com", "Test address")
sups = [s for s in db.get_suppliers() if s["name"] == "TEST Supplier"]
check("TC-17", "Insert a supplier", len(sups) == 1)
test_sup_id = sups[0]["supplier_id"]
db.update_supplier(test_sup_id, "TEST Supplier B", "111-1111", "b@test.com", "Addr B")
check("TC-18", "Update that supplier",
      any(s["name"] == "TEST Supplier B" for s in db.get_suppliers()))
db.delete_supplier(test_sup_id)
check("TC-19", "Delete that supplier",
      not any(s["supplier_id"] == test_sup_id for s in db.get_suppliers()))

# ---------------------------------------------------------------- TC-20
print("\n10. Delete product and cascade")
db.delete_product(new_id)
check("TC-20", "Delete the test product", db.get_product(new_id) is None)
remaining = db.run_query(
    "SELECT COUNT(*) AS c FROM stock_movement WHERE product_id=%s", (new_id,))
check("TC-21", "Its movement history is removed too (ON DELETE CASCADE)",
      remaining[0]["c"] == 0, f"{remaining[0]['c']} rows left")

# ---------------------------------------------------------------- TC-22
print("\n11. Staff login and access control")

ok_user, err = auth.authenticate("owner", "owner123")
check("TC-22", "Owner logs in with the correct password",
      ok_user is not None and ok_user["role"] == "owner", err or "")

bad_user, err = auth.authenticate("owner", "wrongpassword")
check("TC-23", "Login rejected when the password is wrong",
      bad_user is None and err is not None)

no_user, err = auth.authenticate("doesnotexist", "anything")
check("TC-24", "Login rejected for an unknown username",
      no_user is None and err is not None)

_, err_bad_pw = auth.authenticate("owner", "wrongpassword")
_, err_no_user = auth.authenticate("ghost_account", "wrongpassword")
check("TC-25", "Same message for wrong password and unknown user "
               "(does not reveal which usernames exist)",
      err_bad_pw == err_no_user, f"{err_bad_pw!r} vs {err_no_user!r}")

empty_user, err = auth.authenticate("", "")
check("TC-26", "Login rejected when fields are blank", empty_user is None)

staff, err = auth.authenticate("jisoo", "staff123")
check("TC-27", "Staff member logs in successfully",
      staff is not None and staff["role"] == "staff", err or "")

check("TC-28", "Owner is allowed to delete records",
      auth.can_delete(ok_user))
check("TC-29", "Staff member is NOT allowed to delete records",
      not auth.can_delete(staff))

stored = db.run_query(
    "SELECT password_hash FROM `user` WHERE username='owner'")[0]["password_hash"]
check("TC-30", "Password is not stored as plain text",
      "owner123" not in stored and "$" in stored and len(stored) > 60)

h1 = auth.hash_password("samepassword")
h2 = auth.hash_password("samepassword")
check("TC-31", "Same password produces different hashes (random salt)",
      h1 != h2 and auth.verify_password("samepassword", h1)
      and auth.verify_password("samepassword", h2))

# Uses its own throw-away account so that no real staff account is
# ever disabled, even if the script is interrupted half way through.
auth.create_user("test_temp_user", "temp123", "Temporary Test", "staff")
db.run_command("UPDATE `user` SET is_active=FALSE WHERE username='test_temp_user'")
blocked, block_msg = auth.authenticate("test_temp_user", "temp123")
check("TC-32", "Login blocked for a deactivated account",
      blocked is None and block_msg is not None)

db.run_command("UPDATE `user` SET is_active=TRUE WHERE username='test_temp_user'")
restored, err = auth.authenticate("test_temp_user", "temp123")
check("TC-33", "That account works again once reactivated",
      restored is not None, err or "")

db.run_command("DELETE FROM `user` WHERE username='test_temp_user'")
check("TC-34", "Test account removed again",
      not any(u["username"] == "test_temp_user" for u in auth.get_users()))

# ---------------------------------------------------------------------
print("\n" + "=" * 72)
print(f"RESULT:  {passed} passed, {failed} failed, {passed + failed} total")
print("=" * 72)
