import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

# finance_manager.py
import finance_storage as fs

# categories
inc_cat = ["Allowance", "Salary", "Bonus", "Other Income"]
exp_cat = ["Food", "Transportation", "Bills", "Entertainment", "Other Expense"]


def update_categories(*args):
    if trans_type_var.get() == "Income":
        combo_cat['values'] = inc_cat + ["Add Category..."]
        combo_cat.set(inc_cat[0])
    else:
        combo_cat['values'] = exp_cat + ["Add Category..."]
        combo_cat.set(exp_cat[0])


def on_category_select(event):
    """Triggers the popup when '<Add Category...>' is selected from the dropdown."""
    if combo_cat.get() == "Add Category...":
        open_add_category_popup()


def open_add_category_popup():
    """Feature: Popup window to add predefined categories dynamically"""
    popup = tk.Toplevel(root)
    popup.title("Add New Category")
    popup.geometry("300x220")
    popup.grab_set()  # Make popup modal (blocks main window interactions)
    popup.config(padx=20, pady=20)

    tk.Label(popup, text="New Category Name:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 5))
    cat_entry = tk.Entry(popup, width=30)
    cat_entry.pack(anchor="w", pady=(0, 15))

    tk.Label(popup, text="Category Type:", font=("Arial", 10, "bold")).pack(anchor="w")
    cat_type_var = tk.StringVar(value=trans_type_var.get())
    tk.Radiobutton(popup, text="Income", variable=cat_type_var, value="Income").pack(anchor="w")
    tk.Radiobutton(popup, text="Expense", variable=cat_type_var, value="Expense").pack(anchor="w")

    def save_new_cat():
        new_cat = cat_entry.get().strip()
        if not new_cat or new_cat == "<Add Category...>":
            messagebox.showerror("Input Error", "Please enter a valid category name.", parent=popup)
            return

        t_type = cat_type_var.get()

        if t_type == "Income":
            if new_cat in inc_cat:
                messagebox.showwarning("Duplicate", f"'{new_cat}' already exists in Income.", parent=popup)
                return
            inc_cat.append(new_cat)
        else:
            if new_cat in exp_cat:
                messagebox.showwarning("Duplicate", f"'{new_cat}' already exists in Expenses.", parent=popup)
                return
            exp_cat.append(new_cat)

        update_categories()

        if trans_type_var.get() == t_type:
            combo_cat.set(new_cat)
        else:
            combo_cat.set(inc_cat[0] if trans_type_var.get() == "Income" else exp_cat[0])

        messagebox.showinfo("Success", f"Added '{new_cat}' to {t_type}!", parent=popup)
        popup.destroy()

        # Refresh the startup log to show new categories
        show_startup_log()

    def cancel_popup():
        update_categories()  # Reset dropdown to default
        popup.destroy()

    frame_btns = tk.Frame(popup)
    frame_btns.pack(pady=15)
    tk.Button(frame_btns, text="Save Category", bg="#d4edda", command=save_new_cat).pack(side="left", padx=5)
    tk.Button(frame_btns, text="Cancel", command=cancel_popup).pack(side="left", padx=5)


def refresh_table_view():
    """Feature: Displays the overall daily totals structured in a clean Table format"""
    for row in tree.get_children():
        tree.delete(row)

    for date_key in sorted(fs.finance_data.keys()):
        records = fs.finance_data[date_key]
        total_inc = sum(records.get("Income", {}).values())
        total_exp = sum(records.get("Expense", {}).values())
        net_cash = total_inc - total_exp  # Calculate Net Cash

        tree.insert("", tk.END, values=(date_key, f"₱ {total_inc:.2f}", f"₱ {total_exp:.2f}", f"₱ {net_cash:.2f}"))


def set_budget():
    b_type = combo_budget_type.get()
    try:
        limit = float(entry_budget.get())
        fs.budgets[b_type] = limit

        if not fs.save_data():
            messagebox.showerror("Storage Error", "Failed to save budget to disk.")

        status = "\n".join([f"{k}: {v}" for k, v in fs.budgets.items() if v > 0])
        display_text(
            f"--- Budgets Updated ---\n{b_type} limit set to: {limit}\n\nActive Budgets:\n{status if status else 'None'}")
        entry_budget.delete(0, tk.END)
    except ValueError:
        messagebox.showerror("Input Error", "Please enter a valid number for the budget.")


def check_budget_warning(target_date_str):
    target_date = datetime.strptime(target_date_str, "%Y-%m-%d")
    t_year, t_week, _ = target_date.isocalendar()
    t_month_str = target_date_str[:7]

    daily_total = 0.0
    weekly_total = 0.0
    monthly_total = 0.0

    for d_str, records in fs.finance_data.items():
        d_obj = datetime.strptime(d_str, "%Y-%m-%d")
        d_year, d_week, _ = d_obj.isocalendar()

        day_expense = sum(records.get("Expense", {}).values())

        if d_str == target_date_str:
            daily_total += day_expense
        if d_year == t_year and d_week == t_week:
            weekly_total += day_expense
        if d_str.startswith(t_month_str):
            monthly_total += day_expense

    warnings = []
    if fs.budgets["Daily"] > 0 and daily_total > fs.budgets["Daily"]:
        warnings.append(f"• Daily limit exceeded! Spent: {daily_total} / Limit: {fs.budgets['Daily']}")
    if fs.budgets["Weekly"] > 0 and weekly_total > fs.budgets["Weekly"]:
        warnings.append(f"• Weekly limit exceeded! Spent: {weekly_total} / Limit: {fs.budgets['Weekly']}")
    if fs.budgets["Monthly"] > 0 and monthly_total > fs.budgets["Monthly"]:
        warnings.append(f"• Monthly limit exceeded! Spent: {monthly_total} / Limit: {fs.budgets['Monthly']}")

    if warnings:
        alert_message = "WARNING! You have exceeded your budget(s):\n\n" + "\n".join(warnings)
        messagebox.showwarning("Budget Alert!", alert_message)


def add_record():
    date_str = entry_date.get().strip()
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        messagebox.showerror("Date Error", "Please use YYYY-MM-DD format.")
        return

    t_type = trans_type_var.get()
    category = combo_cat.get()

    if category == "<Add Category...>":
        messagebox.showerror("Category Error", "Please select a valid category or add a new one.")
        return

    try:
        amount = float(entry_amount.get())
    except ValueError:
        messagebox.showerror("Input Error", "Please enter a valid amount.")
        return

    if date_str not in fs.finance_data:
        fs.finance_data[date_str] = {"Income": {}, "Expense": {}}
    if t_type not in fs.finance_data[date_str]:
        fs.finance_data[date_str][t_type] = {}

    if category in fs.finance_data[date_str][t_type] and fs.finance_data[date_str][t_type][category] > 0:
        current_amt = fs.finance_data[date_str][t_type][category]
        msg = (f"A record for '{category}' on {date_str} already exists (Current Amount: {current_amt}).\n\n"
               f"• Click 'Yes' to ADD {amount} to it.\n"
               f"• Click 'No' to OVERWRITE the old amount with {amount}.\n"
               f"• Click 'Cancel' to abort.")

        response = messagebox.askyesnocancel("Record Already Exists", msg)

        if response is None:
            return
        elif response is True:
            fs.finance_data[date_str][t_type][category] += amount
            action_taken = "Added to existing"
        else:
            fs.finance_data[date_str][t_type][category] = amount
            action_taken = "Overwritten"
    else:
        fs.finance_data[date_str][t_type][category] = amount
        action_taken = "Created new"

    if not fs.save_data():
        messagebox.showerror("Storage Error", "Failed to save record to disk.")

    display_text(
        f"--- Record Saved ({action_taken}) ---\nDate: {date_str}\nType: {t_type}\nCategory: {category}\nFinal Amount: ₱ {fs.finance_data[date_str][t_type][category]}")
    entry_amount.delete(0, tk.END)

    refresh_table_view()

    if t_type == "Expense":
        check_budget_warning(date_str)


def delete_record():
    date_str = entry_date.get().strip()
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    t_type = trans_type_var.get()
    category = combo_cat.get()

    if category == "Add Category...":
        return

    if date_str in fs.finance_data and category in fs.finance_data[date_str].get(t_type, {}):
        current_amt = fs.finance_data[date_str][t_type][category]
        confirm = messagebox.askyesno("Confirm Delete",
                                      f"Are you sure you want to permanently delete the {category} record on {date_str}?\n(Amount: ₱ {current_amt})")

        if confirm:
            del fs.finance_data[date_str][t_type][category]

            if not fs.save_data():
                messagebox.showerror("Storage Error", "Failed to update storage after deletion.")

            display_text(
                f"--- Record Deleted ---\nDate: {date_str}\nType: {t_type}\nCategory: {category} has been removed.")

            refresh_table_view()
    else:
        messagebox.showerror("Not Found", f"No {t_type} record found for '{category}' on {date_str}.")


def generate_summary(start_date_str, end_date_str, label):
    total_inc = 0.0
    total_exp = 0.0
    records_found = 0

    summary = f"--- {label} Summary ({start_date_str} to {end_date_str}) ---\n"
    inc_breakdown = {}
    exp_breakdown = {}

    for date_key, records in fs.finance_data.items():
        if start_date_str <= date_key <= end_date_str:
            records_found += 1

            for cat, amt in records.get("Income", {}).items():
                total_inc += amt
                inc_breakdown[cat] = inc_breakdown.get(cat, 0) + amt

            for cat, amt in records.get("Expense", {}).items():
                total_exp += amt
                exp_breakdown[cat] = exp_breakdown.get(cat, 0) + amt

    if records_found == 0:
        display_text(f"No records found between {start_date_str} and {end_date_str}.")
        return

    # Income Section
    summary += f"Total Income: ₱ {total_inc:.2f}\n"
    for cat, amt in inc_breakdown.items():
        summary += f"  - {cat}: ₱ {amt:.2f}\n"

    summary += "\n"  # Blank line separating Income and Expense

    # Expense Section (Categories printed first, then Total Expense)
    for cat, amt in exp_breakdown.items():
        summary += f"{cat}: ₱ {amt:.2f}\n"
    summary += f"Total Expenses: ₱ {total_exp:.2f}\n"

    # Net Cash Section
    summary += f"\nNet Cash: ₱ {(total_inc - total_exp):.2f}"

    display_text(summary)


def view_custom_summary():
    start = entry_start.get().strip()
    end = entry_end.get().strip()

    try:
        datetime.strptime(start, "%Y-%m-%d")
        datetime.strptime(end, "%Y-%m-%d")
        generate_summary(start, end, "Custom Date-to-Date")
    except ValueError:
        messagebox.showerror("Date Error", "Please use YYYY-MM-DD format for both start and end dates.")


def view_single_day_summary():
    day = entry_single_day.get().strip()
    try:
        datetime.strptime(day, "%Y-%m-%d")
        generate_summary(day, day, "Single Day Lookup")
    except ValueError:
        messagebox.showerror("Date Error", "Please use YYYY-MM-DD format for the single day look-up.")


def view_7_days():
    end_date = datetime.now()
    start_date = end_date - timedelta(days=6)
    generate_summary(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"), "7-Day")


def view_30_days():
    end_date = datetime.now()
    start_date = end_date - timedelta(days=29)
    generate_summary(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"), "30-Day")


def display_text(message):
    text_output.config(state="normal")
    text_output.delete(1.0, tk.END)
    text_output.insert(tk.END, message)
    text_output.config(state="disabled")


def show_startup_log():
    """Displays the active budgets and categories on startup"""
    active_b = "\n".join([f"{k}: {v}" for k, v in fs.budgets.items() if v > 0])

    msg = "Welcome! Ready to record financial system data logs.\n"
    if active_b:
        msg = f"Welcome back!\nLoaded existing data records.\n\nActive Budgets Set:\n{active_b}\n"

    msg += f"\n--- Available Categories ---\n"
    msg += f"Income: {', '.join(inc_cat)}\n"
    msg += f"Expenses: {', '.join(exp_cat)}"

    display_text(msg)


# --- GUI SETUP ---
root = tk.Tk()
root.title("Finance Manager")

root.geometry("1200x620")
root.config(padx=15, pady=15)

root.grid_columnconfigure(0, weight=0)
root.grid_columnconfigure(1, weight=1)
root.grid_rowconfigure(4, weight=1)

if not fs.load_data():
    messagebox.showerror("Storage Error", "Data file is corrupted. Starting with an empty database.")

# ================= LEFT COLUMN =================

frame_add = tk.LabelFrame(root, text="Manage Records", padx=10, pady=10)
frame_add.grid(row=0, column=0, sticky="ew", pady=5, padx=(0, 10))

tk.Label(frame_add, text="Date (YYYY-MM-DD):").grid(row=0, column=0, sticky="w")
entry_date = tk.Entry(frame_add, width=15)
entry_date.grid(row=0, column=1, columnspan=2, sticky="w")

tk.Label(frame_add, text="Type:").grid(row=1, column=0, sticky="w", pady=5)
trans_type_var = tk.StringVar(value="Income")
trans_type_var.trace_add("write", update_categories)
tk.Radiobutton(frame_add, text="Income", variable=trans_type_var, value="Income").grid(row=1, column=1, sticky="w")
tk.Radiobutton(frame_add, text="Expense", variable=trans_type_var, value="Expense").grid(row=1, column=2, sticky="w")

tk.Label(frame_add, text="Category:").grid(row=2, column=0, sticky="w", pady=5)
combo_cat = ttk.Combobox(frame_add, values=inc_cat + ["Add Category..."], state="readonly", width=17)
combo_cat.set(inc_cat[0])
combo_cat.grid(row=2, column=1, columnspan=2, sticky="w")
combo_cat.bind("<<ComboboxSelected>>", on_category_select)  # Bind selection event

tk.Label(frame_add, text="Amount:").grid(row=3, column=0, sticky="w", pady=5)
entry_amount = tk.Entry(frame_add, width=15)
entry_amount.grid(row=3, column=1, sticky="w")

tk.Button(frame_add, text="Save Record", bg="#d4edda", command=add_record).grid(row=3, column=2, padx=5)
tk.Button(frame_add, text="Delete Record", bg="#f8d7da", command=delete_record).grid(row=3, column=3, padx=5)

frame_budget = tk.LabelFrame(root, text="Set Budgets", padx=10, pady=10)
frame_budget.grid(row=1, column=0, sticky="ew", pady=5, padx=(0, 10))

tk.Label(frame_budget, text="Budget Type:").grid(row=0, column=0, sticky="w")
combo_budget_type = ttk.Combobox(frame_budget, values=["Daily", "Weekly", "Monthly"], state="readonly", width=10)
combo_budget_type.set("Monthly")
combo_budget_type.grid(row=0, column=1, padx=5, sticky="w")

tk.Label(frame_budget, text="Limit:").grid(row=0, column=2, sticky="e", padx=5)
entry_budget = tk.Entry(frame_budget, width=12)
entry_budget.grid(row=0, column=3, padx=5)
tk.Button(frame_budget, text="Set Budget", bg="#fff3cd", command=set_budget).grid(row=0, column=4, padx=5)

frame_summary = tk.LabelFrame(root, text="View Summaries", padx=10, pady=10)
frame_summary.grid(row=2, column=0, sticky="ew", pady=5, padx=(0, 10))

tk.Button(frame_summary, text="Last 7 Days", command=view_7_days, width=15).grid(row=0, column=0, padx=5)
tk.Button(frame_summary, text="Last 30 Days", command=view_30_days, width=15).grid(row=0, column=1, padx=5)

tk.Label(frame_summary, text="Start Date:").grid(row=1, column=0, sticky="e", pady=10)
entry_start = tk.Entry(frame_summary, width=12)
entry_start.grid(row=1, column=1)

tk.Label(frame_summary, text="End Date:").grid(row=1, column=2, sticky="e")
entry_end = tk.Entry(frame_summary, width=12)
entry_end.grid(row=1, column=3)
tk.Button(frame_summary, text="View Custom Range", command=view_custom_summary).grid(row=1, column=4, padx=5)

tk.Label(frame_summary, text="Single Day Look-up:").grid(row=2, column=0, sticky="e", pady=5)
entry_single_day = tk.Entry(frame_summary, width=12)
entry_single_day.grid(row=2, column=1, pady=5)
tk.Button(frame_summary, text="View Single Day", command=view_single_day_summary).grid(row=2, column=2, columnspan=2,
                                                                                       sticky="w", padx=5)

tk.Label(root, text="System Breakdowns Output Log:", font=("Arial", 10, "bold")).grid(row=3, column=0, sticky="w",
                                                                                      pady=(10, 0))
text_output = tk.Text(root, height=11, width=70, state="disabled", bg="#f4f4f4")
text_output.grid(row=4, column=0, sticky="nw", pady=5, padx=(0, 10))

# ================= RIGHT COLUMN =================

frame_table = tk.LabelFrame(root, text="Financial Ledger Table View", padx=10, pady=10)
frame_table.grid(row=0, column=1, rowspan=5, sticky="nsew", pady=5)

# Added net_cash to columns
columns = ("date", "income", "expenses", "net_cash")
tree = ttk.Treeview(frame_table, columns=columns, show="headings")
tree.heading("date", text="Date")
tree.heading("income", text="Total Income Flows")
tree.heading("expenses", text="Total Expenses Made")
tree.heading("net_cash", text="Net Cash")

# Adjusted widths slightly to fit the new column
tree.column("date", width=100, anchor="center")
tree.column("income", width=140, anchor="e")
tree.column("expenses", width=140, anchor="e")
tree.column("net_cash", width=140, anchor="e")

scrollbar = ttk.Scrollbar(frame_table, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")
tree.pack(fill="both", expand=True)

# Initial execution setups
refresh_table_view()
show_startup_log()

root.mainloop()