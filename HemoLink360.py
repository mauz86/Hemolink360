"""HemoLink 360 — Programming Fundamentals semester project.
Educational simulation only. Use fictional data, never real patient records.
Run: python HemoLink360.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os

# ==========================================================
# 1. VARIABLES, TUPLES, LISTS AND DICTIONARIES
# ==========================================================
BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-","O+", "O-")
LAB_STATUSES = ("Pending", "Verified", "Not approved")
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "hemolink_data.json")


def new_data():
    # Fictional starting inventory for the classroom demonstration.
    return {
        "donors": [],
        "recipients": [],
        "labs": [],
        "requests": [],
        "stock": {"A+": 10, "A-": 3, "B+": 4, "B-": 2,
                  "AB+": 5, "AB-": 0, "O+": 12, "O-": 4}
    }


# ==========================================================
# 2. FILE HANDLING (read and write one local text file)
# ==========================================================
def load_data(path=DATA_FILE):
    if not os.path.exists(path):
        return new_data()
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_data(data, path=DATA_FILE):
    # JSON keeps the lists and dictionaries in a readable text format.
    with open(path + ".tmp", "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)
    os.replace(path + ".tmp", path)


# ==========================================================
# 3. BACKEND: BASIC FUNCTIONS AND VALIDATION
# ==========================================================
def make_id(prefix, records):
    # Concatenation + conversion of an integer to a string.
    return prefix + "-" + str(len(records) + 1).zfill(3)


def find_record(records, record_id):
    # Search using a for loop and an if statement.
    for record in records:
        if record["id"] == record_id.strip().upper():
            return record
    return None


def positive_number(value, label):
    if not value.strip().isdigit() or int(value) < 1:
        raise ValueError(label + " must be a positive whole number.")
    return int(value)


def register_person(data, kind, name, age, phone, city):
    if not name.strip() or not phone.strip() or not city.strip():
        raise ValueError("Please complete all registration fields.")
    age = positive_number(age, "Age")
    if age > 120:
        raise ValueError("Enter a valid age.")
    # Registration records information only; it does not determine eligibility.
    if kind == "donors":
        prefix = "D"
    else:
        prefix = "R"
    person = {"id": make_id(prefix, data[kind]), "name": name.strip(),
              "age": age, "phone": phone.strip(), "city": city.strip()}
    data[kind].append(person)
    return person["id"]


def record_lab(data, person_id, group, status):
    person_id = person_id.strip().upper()
    person = find_record(data["donors"], person_id)
    kind = "Donor screening"
    if person is None:
        person = find_record(data["recipients"], person_id)
        kind = "Recipient testing"
    if person is None:
        raise ValueError("Register the donor or recipient first.")
    if group not in BLOOD_GROUPS or status not in LAB_STATUSES:
        raise ValueError("Select a blood group and laboratory status.")
    # One laboratory record per registered person in this simple demo.
    for lab in data["labs"]:
        if lab["person_id"] == person_id:
            if lab["added_to_stock"]:
                raise ValueError("This donor record has already been used for stock.")
            for request in data["requests"]:
                if request["lab_id"] == lab["id"]:
                    raise ValueError("This lab record is linked to a blood request.")
            lab["group"] = group
            lab["status"] = status
            return lab["id"]
    lab = {"id": make_id("LAB", data["labs"]), "person_id": person_id,
           "kind": kind, "group": group, "status": status,
           "added_to_stock": False}
    data["labs"].append(lab)
    return lab["id"]


def add_donor_unit(data, lab_id):
    lab = find_record(data["labs"], lab_id)
    if lab is None or lab["kind"] != "Donor screening":
        raise ValueError("Enter a donor laboratory ID.")
    if lab["status"] != "Verified":
        raise ValueError("A staff-verified donor lab record is required.")
    if lab["added_to_stock"]:
        raise ValueError("This mock donation unit has already been recorded.")
    group = lab["group"]
    data["stock"][group] += 1
    lab["added_to_stock"] = True
    return group


def create_request(data, lab_id, stock_group, units):
    lab = find_record(data["labs"], lab_id)
    if lab is None or lab["kind"] != "Recipient testing":
        raise ValueError("Enter a recipient laboratory ID.")
    if lab["status"] != "Verified":
        raise ValueError("Record verified recipient testing first.")
    if stock_group not in BLOOD_GROUPS:
        raise ValueError("Select a requested inventory group.")
    units = positive_number(units, "Units")
    # The operator selects stock; Python does NOT decide medical compatibility.
    request = {"id": make_id("REQ", data["requests"]),
               "lab_id": lab["id"], "person_id": lab["person_id"],
               "group": stock_group, "units": units,
               "compatibility": "Pending", "status": "Pending"}
    data["requests"].append(request)
    return request["id"]


def availability(data, group, units):
    if data["stock"][group] >= units:
        return "In stock"
    return "Insufficient stock"


def verify_request(data, request_id):
    request = find_record(data["requests"], request_id)
    if request is None or request["status"] != "Pending":
        raise ValueError("Enter a pending request ID.")
    if availability(data, request["group"], request["units"]) != "In stock":
        raise ValueError("Insufficient inventory for this request.")
    # Records a simulated staff decision, not a test or matching algorithm.
    request["compatibility"] = "Verified"


def issue_request(data, request_id):
    request = find_record(data["requests"], request_id)
    if request is None or request["status"] != "Pending":
        raise ValueError("Enter a pending request ID.")
    if request["compatibility"] != "Verified":
        raise ValueError("Record simulated staff verification first.")
    group = request["group"]
    units = request["units"]
    if data["stock"][group] < units:
        raise ValueError("Insufficient stock. The request remains pending.")
    data["stock"][group] -= units
    request["status"] = "Completed"


def stock_status(units):
    # Example classroom thresholds, not medical inventory policy.
    if units == 0:
        return "Out of stock"
    elif units < 5:
        return "Low stock"
    else:
        return "Available"


# ==========================================================
# 4. FRONTEND: TKINTER WIDGETS AND BACKEND CONNECTION
# ==========================================================
BG = "#F6F3F7"
INK = "#30263D"
MAROON = "#79354F"
TEAL = "#21856D"
PURPLE = "#7058B6"
BLUE = "#356AB3"
ORANGE = "#B87329"
PENDING_YELLOW = "#FFD700"


def start_app():
    root = tk.Tk()
    root.title("HemoLink 360 | Academic Demonstration")
    root.geometry("1100x720")
    root.minsize(850, 580)
    root.configure(bg=BG)
    try:
        data = load_data()
        save_data(data)
    except (OSError, ValueError) as error:
        messagebox.showerror("Data file error", str(error))
        root.destroy()
        return

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"),
                    padding=(13, 10), background="#E9E1EE", foreground=INK)
    style.map("TNotebook.Tab", background=[("selected", MAROON)],
              foreground=[("selected", "white")])
    style.configure("Treeview", rowheight=29, font=("Segoe UI", 10),
                    background="white", fieldbackground="white", foreground=INK)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"),
                    background="#E5D9E9", foreground=INK)

    header = tk.Frame(root, bg="#FFD700", padx=24, pady=15)
    header.pack(fill="x")
    tk.Label(header, text="HemoLink 360", font=("Segoe UI", 24, "bold"),
             fg=INK, bg="#FFD700").pack(anchor="w")
    tk.Label(header, text="Integrated Blood Bank & Laboratory  •  FICTIONAL DEMO DATA ONLY",
             font=("Segoe UI", 10), fg=INK, bg="#FFD700").pack(anchor="w")

    tabs = ttk.Notebook(root)
    tabs.pack(fill="both", expand=True, padx=16, pady=12)

    def page(name, title, subtitle):
        frame = tk.Frame(tabs, bg=BG, padx=17, pady=15)
        tabs.add(frame, text=name)
        tk.Label(frame, text=title, bg=BG, fg=INK,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(frame, text=subtitle, bg=BG, fg="#655C70",
                 font=("Segoe UI", 10), wraplength=850, justify="left").pack(anchor="w", pady=(0, 11))
        return frame

    def fields(parent, specifications):
        # Reusable form. Each item is (label, choices or None).
        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", pady=(1, 8))
        widgets = []
        for index, specification in enumerate(specifications):
            label, choices = specification
            form.grid_columnconfigure(index, weight=1)
            tk.Label(form, text=label, bg=BG, fg=INK,
                     font=("Segoe UI", 9, "bold")).grid(row=0, column=index, sticky="w", padx=4)
            if choices is None:
                entry = ttk.Entry(form, width=15)
            else:
                entry = ttk.Combobox(form, values=choices, state="readonly", width=16)
                entry.current(0)
            entry.grid(row=1, column=index, sticky="ew", padx=4, pady=4)
            widgets.append(entry)
        return widgets

    def button(parent, label, action, color=MAROON):
        widget = tk.Button(parent, text=label, command=action, bg=color, fg="white",
                           activebackground="#4B3559", activeforeground="white",
                           font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=8,
                           cursor="hand2")
        widget.pack(side="left", padx=(0, 8), pady=3)
        return widget

    def actions(parent):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 10))
        return row

    def table(parent, headings):
        wrapper = tk.Frame(parent, bg=BG)
        wrapper.pack(fill="both", expand=True)
        columns = []
        for i in range(len(headings)):
            columns.append(str(i))
        view = ttk.Treeview(wrapper, columns=columns, show="headings", height=7)
        for i in range(len(headings)):
            view.heading(columns[i], text=headings[i])
            view.column(columns[i], width=115, minwidth=70, anchor="center")
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=view.yview)
        view.configure(yscrollcommand=scroll.set)
        view.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        view.tag_configure("even", background="#F7F2F8")
        view.tag_configure("low", background="#FFF1D9")
        view.tag_configure("empty", background="#FCE0E7")
        view.tag_configure("pending", background="#FFD700", foreground=INK)
        return view

    def fill_table(view, rows):
        for item in view.get_children():
            view.delete(item)
        for index, row in enumerate(rows):
            tag = "even" if index % 2 == 0 else ""
            view.insert("", "end", values=row, tags=(tag,))

    # A single callback wrapper saves data and refreshes all synchronized views.
    def perform(action):
        try:
            message = action()
            save_data(data)
        except (ValueError, OSError) as error:
            messagebox.showerror("Please check", str(error))
            return
        refresh()
        messagebox.showinfo("HemoLink 360", message)

    # ---- Dashboard ----
    dashboard = page("Dashboard", "Hospital blood services", "Overview of all linked records and inventory.")
    metrics = tk.Frame(dashboard, bg=BG)
    metrics.pack(fill="x", pady=(3, 16))
    metric_labels = []
    for index, (title, color) in enumerate((("Donors", PURPLE), ("Recipients", BLUE),
                                          ("Blood units", MAROON), ("Pending requests", PENDING_YELLOW))):
        metrics.grid_columnconfigure(index, weight=1)
        tile = tk.Frame(metrics, bg=color, padx=14, pady=12)
        tile.grid(row=0, column=index, sticky="ew", padx=4)
        text_color = INK if color == PENDING_YELLOW else "white"
        number = tk.Label(tile, text="0", bg=color, fg=text_color, font=("Segoe UI", 25, "bold"))
        number.pack(anchor="w")
        tk.Label(tile, text=title, bg=color, fg=text_color, font=("Segoe UI", 10)).pack(anchor="w")
        metric_labels.append(number)
    tk.Label(dashboard, text="Blood availability", bg=BG, fg=INK,
             font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=5)
    blood_grid = tk.Frame(dashboard, bg=BG)
    blood_grid.pack(fill="x")
    blood_labels = {}
    for index, group in enumerate(BLOOD_GROUPS):
        blood_grid.grid_columnconfigure(index % 4, weight=1)
        tile = tk.Frame(blood_grid, bg="white", padx=12, pady=10)
        tile.grid(row=index // 4, column=index % 4, sticky="ew", padx=4, pady=4)
        tk.Label(tile, text=group, bg="white", fg=MAROON, font=("Segoe UI", 18, "bold")).pack()
        label = tk.Label(tile, bg="white", font=("Segoe UI", 10, "bold"))
        label.pack()
        blood_labels[group] = label
    summary_label = tk.Label(dashboard, text="", bg=BG, fg=INK, font=("Segoe UI", 11))
    summary_label.pack(anchor="w", pady=15)

    # ---- Donors and recipients ----
    donor_page = page("Donors", "Donor registration", "Register a fictional donor and copy the generated donor ID for the laboratory.")
    donor_fields = fields(donor_page, [("Name", None), ("Age", None), ("Contact", None), ("City", None)])
    donor_buttons = actions(donor_page)
    def add_donor():
        person_id = register_person(data, "donors", donor_fields[0].get(), donor_fields[1].get(), donor_fields[2].get(), donor_fields[3].get())
        for entry in donor_fields:
            entry.delete(0, tk.END)
        return "Donor registered: " + person_id
    button(donor_buttons, "Register donor", lambda: perform(add_donor), PURPLE)
    donor_filter = ttk.Combobox(donor_buttons, values=("All groups",) + BLOOD_GROUPS, state="readonly", width=13)
    donor_filter.current(0)
    donor_filter.pack(side="left", padx=5)
    button(donor_buttons, "Search group", lambda: refresh(), BLUE)
    donor_table = table(donor_page, ("Donor ID", "Name", "Age", "City", "Lab blood group"))

    recipient_page = page("Recipients", "Recipient registration", "Register a fictional recipient before creating a laboratory record.")
    recipient_fields = fields(recipient_page, [("Name", None), ("Age", None), ("Contact", None), ("City", None)])
    def add_recipient():
        person_id = register_person(data, "recipients", recipient_fields[0].get(), recipient_fields[1].get(), recipient_fields[2].get(), recipient_fields[3].get())
        for entry in recipient_fields:
            entry.delete(0, tk.END)
        return "Recipient registered: " + person_id
    button(actions(recipient_page), "Register recipient", lambda: perform(add_recipient), BLUE)
    recipient_table = table(recipient_page, ("Recipient ID", "Name", "Age", "City"))

    # ---- Laboratory ----
    laboratory = page("Laboratory", "Laboratory test records", "Enter a donor or recipient ID, then record fictional staff-entered laboratory results. No medical tests are performed by this program.")
    lab_fields = fields(laboratory, [("Person ID (D-001 / R-001)", None), ("Reported blood group", BLOOD_GROUPS), ("Staff-entered status", LAB_STATUSES)])
    def add_lab():
        lab_id = record_lab(data, lab_fields[0].get(), lab_fields[1].get(), lab_fields[2].get())
        return "Laboratory record saved: " + lab_id
    button(actions(laboratory), "Save / update lab record", lambda: perform(add_lab), TEAL)
    lab_table = table(laboratory, ("Lab ID", "Person ID", "Test type", "Reported group", "Lab status", "Stock recorded"))

    # ---- Blood inventory ----
    inventory = page("Blood Stock", "Blood inventory", "Record one collected, staff-approved mock donor unit using its verified laboratory ID.")
    stock_fields = fields(inventory, [("Donor laboratory ID (LAB-001)", None)])
    def add_stock():
        group = add_donor_unit(data, stock_fields[0].get())
        return group + " inventory updated by one mock unit."
    button(actions(inventory), "Add verified donor unit", lambda: perform(add_stock), MAROON)
    stock_table = table(inventory, ("Blood group", "Available units", "Stock status"))

    # ---- Blood requests ----
    requests_page = page("Requests", "Blood request management", "Request inventory after verified recipient testing. The requested group is staff-selected; this is not a compatibility calculator.")
    request_fields = fields(requests_page, [("Recipient lab ID", None), ("Requested stock group", BLOOD_GROUPS), ("Units", None)])
    def add_request():
        request_id = create_request(data, request_fields[0].get(), request_fields[1].get(), request_fields[2].get())
        request = find_record(data["requests"], request_id)
        return request_id + " created: " + availability(data, request["group"], request["units"])
    button(actions(requests_page), "Create blood request", lambda: perform(add_request), BLUE)
    request_action = fields(requests_page, [("Pending request ID (REQ-001)", None)])
    request_buttons = actions(requests_page)
    def record_verification():
        verify_request(data, request_action[0].get())
        return "Simulated staff verification recorded. No medical assessment performed."
    def issue_blood():
        issue_request(data, request_action[0].get())
        return "Simulated issue completed. Inventory updated."
    button(request_buttons, "Record mock verification", lambda: perform(record_verification), TEAL)
    button(request_buttons, "Complete mock issue", lambda: perform(issue_blood), MAROON)
    request_table = table(requests_page, ("Request", "Person", "Group", "Units", "Availability", "Verification", "Status"))

    # ---- Synchronization: all modules use the same data dictionary ----
    def refresh():
        pending = 0
        pending_labs = 0
        for request in data["requests"]:
            if request["status"] == "Pending":
                pending += 1
        for lab in data["labs"]:
            if lab["status"] == "Pending":
                pending_labs += 1
        counts = (len(data["donors"]), len(data["recipients"]), sum(data["stock"].values()), pending)
        for index in range(len(counts)):
            metric_labels[index].configure(text=str(counts[index]))
        for group in BLOOD_GROUPS:
            units = data["stock"][group]
            color = TEAL
            if units == 0:
                color = "#BD4566"
            elif units < 5:
                color = ORANGE
            blood_labels[group].configure(text=str(units) + " units | " + stock_status(units), fg=color)
        summary_label.configure(text="Laboratory records: " + str(len(data["labs"])) + "     •     Pending lab records: " + str(pending_labs))
        donor_rows = []
        for person in data["donors"]:
            group = "Not tested"
            for lab in data["labs"]:
                if lab["person_id"] == person["id"] and lab["status"] == "Verified":
                    group = lab["group"]
            if donor_filter.get() == "All groups" or donor_filter.get() == group:
                donor_rows.append((person["id"], person["name"], person["age"], person["city"], group))
        fill_table(donor_table, donor_rows)
        fill_table(recipient_table, [(p["id"], p["name"], p["age"], p["city"]) for p in data["recipients"]])
        fill_table(lab_table, [(r["id"], r["person_id"], r["kind"], r["group"], r["status"], "Yes" if r["added_to_stock"] else "No") for r in data["labs"]])
        fill_table(stock_table, [(g, data["stock"][g], stock_status(data["stock"][g])) for g in BLOOD_GROUPS])
        for item in stock_table.get_children():
            units = int(stock_table.item(item, "values")[1])
            if units == 0:
                stock_table.item(item, tags=("empty",))
            elif units < 5:
                stock_table.item(item, tags=("low",))
        rows = []
        for r in data["requests"]:
            state = availability(data, r["group"], r["units"])
            if r["status"] == "Completed":
                state = "Issued"
            rows.append((r["id"], r["person_id"], r["group"], r["units"], state, r["compatibility"], r["status"]))
        fill_table(request_table, rows)
        for item in request_table.get_children():
            status = request_table.item(item, "values")[6]
            if status == "Pending":
                request_table.item(item, tags=("pending",))

    refresh()
    root.mainloop()


# This runs the GUI only when the file is executed directly.
if __name__ == "__main__":
    start_app()
