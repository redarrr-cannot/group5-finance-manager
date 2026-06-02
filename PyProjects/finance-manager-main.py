import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

# Import our custom storage module!
import finance_storage as fs

# --- Categories ---
income_categories = ["Allowance", "Salary", "Bonus", "Other Income"]
expense_categories = ["Food", "Transportation", "Bills", "Entertainment", "Other Expense"]


# --- Core Functions ---
def update_categories(*args):
    if trans_type_var.get() == "Income":
        combo_category['values'] = income_categories
        combo_category.set(income_categories[0])
    else:
        combo_category['values'] = expense_categories
        combo_category.set(expense_categories[0])


def add_custom_category():
    """Feature: Allows the user to add predefined categories dynamically"""
    new_cat = entry_new_category.get().strip()
    if not new_cat:
        messagebox.showerror("Input Error", "Category name cannot be empty.")
        return

    t_type = trans_type_var.get()

    if t_type == "Income":
        if new_cat in income_categories:
            messagebox.showwarning("Duplicate", f"'{new_cat}' already exists in Income.")
            return
        income_categories.append(new_cat)
    else:
        if new_cat in expense_categories:
            messagebox.showwarning("Duplicate", f"'{new_cat}' already exists in Expenses.")
            return
        expense_categories.append(new_cat)

    update_categories()
    entry_new_category.delete(0, tk.END)
    messagebox.showinfo("Success", f"Added '{new_cat}' to {t_type} categories successfully!")


def refresh_table_view():
    """Feature: Displays the overall daily totals structured in a clean Table format"""
    # Clear existing rows in table
    for row in tree.get_children():
        tree.delete(row)

    # Re-populate data dynamically sorted by date chronologically
    for date_key in sorted(fs.finance_data.keys()):
        records = fs.finance_data[date_key]
        total_inc = sum(records.get("Income", {}).values())
        total_exp = sum(records.get("Expense", {}).values())

        # Insert values matching table column indices
        tree.insert("", tk.END, values=(date_key, f"₱ {total_inc:.2f}", f"₱ {total_exp:.2f}"))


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
        warnings.append(f"• DAILY limit exceeded! Spent: {daily_total} / Limit: {fs.budgets['Daily']}")
    if fs.budgets["Weekly"] > 0 and weekly_total > fs.budgets["Weekly"]:
        warnings.append(f"• WEEKLY limit exceeded! Spent: {weekly_total} / Limit: {fs.budgets['Weekly']}")
    if fs.budgets["Monthly"] > 0 and monthly_total > fs.budgets["Monthly"]:
        warnings.append(f"• MONTHLY limit exceeded! Spent: {monthly_total} / Limit: {fs.budgets['Monthly']}")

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
    category = combo_category.get()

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
        f"--- Record Saved ({action_taken}) ---\nDate: {date_str}\nType: {t_type}\nCategory: {category}\nFinal Amount: {fs.finance_data[date_str][t_type][category]}")
    entry_amount.delete(0, tk.END)

    refresh_table_view()

    if t_type == "Expense":
        check_budget_warning(date_str)


def delete_record():
    date_str = entry_date.get().strip()
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    t_type = trans_type_var.get()
    category = combo_category.get()

    if date_str in fs.finance_data and category in fs.finance_data[date_str].get(t_type, {}):
        current_amt = fs.finance_data[date_str][t_type][category]
        confirm = messagebox.askyesno("Confirm Delete",
                                      f"Are you sure you want to permanently delete the {category} record on {date_str}?\n(Amount: {current_amt})")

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

    summary += f"Total Income: {total_inc}\n"
    for cat, amt in inc_breakdown.items():
        summary += f"  - {cat}: {amt}\n"

    summary += f"\nTotal Expense: {total_exp}\n"
    for cat, amt in exp_breakdown.items():
        summary += f"  - {cat}: {amt}\n"

    summary += f"\nNet Cash: {total_inc - total_exp}"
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
    """Feature: View the financial summary data for a single day isolated"""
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


# --- GUI SETUP ---
root = tk.Tk()
root.title("Finance Manager Pro (Modular Table Edition)")
root.geometry("640x880")  # Expanded height and width to clean layout with the table added
root.config(padx=20, pady=20)

# Load data immediately and handle potential corruption errors
if not fs.load_data():
    messagebox.showerror("Storage Error", "Data file is corrupted. Starting with an empty database.")

# --- Frame 1: Manage Records ---
frame_add = tk.LabelFrame(root, text="Manage Records", padx=10, pady=10)
frame_add.grid(row=0, column=0, sticky="ew", pady=5)

tk.Label(frame_add, text="Date (YYYY-MM-DD or blank for today):").grid(row=0, column=0, sticky="w")
entry_date = tk.Entry(frame_add, width=15)
entry_date.grid(row=0, column=1, columnspan=2, sticky="w")

tk.Label(frame_add, text="Type:").grid(row=1, column=0, sticky="w", pady=5)
trans_type_var = tk.StringVar(value="Income")
trans_type_var.trace_add("write", update_categories)
tk.Radiobutton(frame_add, text="Income", variable=trans_type_var, value="Income").grid(row=1, column=1, sticky="w")
tk.Radiobutton(frame_add, text="Expense", variable=trans_type_var, value="Expense").grid(row=1, column=2, sticky="w")

tk.Label(frame_add, text="Category:").grid(row=2, column=0, sticky="w", pady=5)
combo_category = ttk.Combobox(frame_add, values=income_categories, state="readonly", width=17)
combo_category.set(income_categories[0])
combo_category.grid(row=2, column=1, columnspan=2, sticky="w")

tk.Label(frame_add, text="Amount:").grid(row=3, column=0, sticky="w", pady=5)
entry_amount = tk.Entry(frame_add, width=15)
entry_amount.grid(row=3, column=1, sticky="w")

# Action Buttons
tk.Button(frame_add, text="Save Record", bg="#d4edda", command=add_record).grid(row=3, column=2, padx=5)
tk.Button(frame_add, text="Delete Record", bg="#f8d7da", command=delete_record).grid(row=3, column=3, padx=5)

# Row 4 additions: Add custom category interface section
tk.Label(frame_add, text="Custom Category:").grid(row=4, column=0, sticky="w", pady=10)
entry_new_category = tk.Entry(frame_add, width=15)
entry_new_category.grid(row=4, column=1, sticky="w")
tk.Button(frame_add, text="Add Category", bg="#e2e3e5", command=add_custom_category).grid(row=4, column=2, padx=5,
                                                                                          sticky="w")

# --- Frame 2: Budget Setting ---
frame_budget = tk.LabelFrame(root, text="Set Budgets", padx=10, pady=10)
frame_budget.grid(row=1, column=0, sticky="ew", pady=5)

tk.Label(frame_budget, text="Budget Type:").grid(row=0, column=0, sticky="w")
combo_budget_type = ttk.Combobox(frame_budget, values=["Daily", "Weekly", "Monthly"], state="readonly", width=10)
combo_budget_type.set("Monthly")
combo_budget_type.grid(row=0, column=1, padx=5, sticky="w")

tk.Label(frame_budget, text="Limit:").grid(row=0, column=2, sticky="e", padx=5)
entry_budget = tk.Entry(frame_budget, width=12)
entry_budget.grid(row=0, column=3, padx=5)

tk.Button(frame_budget, text="Set Budget", bg="#fff3cd", command=set_budget).grid(row=0, column=4, padx=5)

# --- Frame 3: Summaries ---
frame_summary = tk.LabelFrame(root, text="View Summaries", padx=10, pady=10)
frame_summary.grid(row=2, column=0, sticky="ew", pady=5)

tk.Button(frame_summary, text="Last 7 Days", command=view_7_days, width=15).grid(row=0, column=0, padx=5)
tk.Button(frame_summary, text="Last 30 Days", command=view_30_days, width=15).grid(row=0, column=1, padx=5)

tk.Label(frame_summary, text="Start Date:").grid(row=1, column=0, sticky="e", pady=10)
entry_start = tk.Entry(frame_summary, width=12)
entry_start.grid(row=1, column=1)

tk.Label(frame_summary, text="End Date:").grid(row=1, column=2, sticky="e")
entry_end = tk.Entry(frame_summary, width=12)
entry_end.grid(row=1, column=3)

tk.Button(frame_summary, text="View Custom Range", command=view_custom_summary).grid(row=1, column=4, padx=5)

# Row 2 Addition: Single Day Summary Interface view element setup
tk.Label(frame_summary, text="Single Day Look-up:").grid(row=2, column=0, sticky="e", pady=5)
entry_single_day = tk.Entry(frame_summary, width=12)
entry_single_day.grid(row=2, column=1, pady=5)
tk.Button(frame_summary, text="View Single Day", command=view_single_day_summary).grid(row=2, column=2, columnspan=2,
                                                                                       sticky="w", padx=5)

# --- Frame 4: Financial Table Ledger view Display ---
frame_table = tk.LabelFrame(root, text="Financial Ledger Table View", padx=10, pady=10)
frame_table.grid(row=3, column=0, sticky="ew", pady=5)

columns = ("date", "income", "expenses")
tree = ttk.Treeview(frame_table, columns=columns, show="headings", height=6)
tree.heading("date", text="Date")
tree.heading("income", text="Total Income Flows")
tree.heading("expenses", text="Total Expenses Made")

tree.column("date", width=140, anchor="center")
tree.column("income", width=200, anchor="e")
tree.column("expenses", width=200, anchor="e")
tree.pack(fill="x", expand=True)

# --- Frame 5: Output Breakdown Console Text Window Display ---
tk.Label(root, text="System Breakdowns Output Log:", font=("Arial", 10, "bold")).grid(row=4, column=0, sticky="w",
                                                                                      pady=5)
text_output = tk.Text(root, height=10, width=73, state="disabled", bg="#f4f4f4")
text_output.grid(row=5, column=0, pady=5)

# Trigger table refresh right out of initial load processing state step setup configuration path loop runtime call block execution cycle map logic sequence hook trace
refresh_table_view()

active_b = "\n".join([f"{k}: {v}" for k, v in fs.budgets.items() if v > 0])
if active_b:
    display_text(f"Welcome back!\nLoaded existing data records.\n\nActive Budgets Set:\n{active_b}")
else:
    display_text("Welcome! Ready to record financial system data logs.")

root.mainloop()