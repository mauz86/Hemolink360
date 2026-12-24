"""HemoLink 360 - Streamlit edition.

Educational simulation only. Use fictional data, never real patient records.
"""

import json
import os
from pathlib import Path

import streamlit as st


BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
LAB_STATUSES = ("Pending", "Verified", "Not approved")
DATA_FILE = Path(__file__).resolve().parent / "hemolink_data.json"


def new_data():
    return {
        "donors": [],
        "recipients": [],
        "labs": [],
        "requests": [],
        "stock": {
            "A+": 10,
            "A-": 3,
            "B+": 4,
            "B-": 2,
            "AB+": 5,
            "AB-": 0,
            "O+": 12,
            "O-": 4,
        },
    }


def load_data():
    if "data" in st.session_state:
        return st.session_state.data
    try:
        if DATA_FILE.exists():
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        else:
            data = new_data()
    except (OSError, json.JSONDecodeError):
        data = new_data()
    st.session_state.data = data
    return data


def save_data(data):
    st.session_state.data = data
    try:
        temporary_file = DATA_FILE.with_suffix(".json.tmp")
        temporary_file.write_text(json.dumps(data, indent=4), encoding="utf-8")
        os.replace(temporary_file, DATA_FILE)
    except OSError:
        pass


def make_id(prefix, records):
    return f"{prefix}-{len(records) + 1:03d}"


def find_record(records, record_id):
    record_id = record_id.strip().upper()
    return next((record for record in records if record["id"] == record_id), None)


def positive_number(value, label):
    if not str(value).strip().isdigit() or int(value) < 1:
        raise ValueError(f"{label} must be a positive whole number.")
    return int(value)


def register_person(data, kind, name, age, phone, city):
    if not name.strip() or not phone.strip() or not city.strip():
        raise ValueError("Please complete all registration fields.")
    age = positive_number(age, "Age")
    if age > 120:
        raise ValueError("Enter a valid age.")
    prefix = "D" if kind == "donors" else "R"
    person = {
        "id": make_id(prefix, data[kind]),
        "name": name.strip(),
        "age": age,
        "phone": phone.strip(),
        "city": city.strip(),
    }
    data[kind].append(person)
    return person["id"]


def record_lab(data, person_id, group, status):
    person = find_record(data["donors"], person_id)
    kind = "Donor screening"
    if person is None:
        person = find_record(data["recipients"], person_id)
        kind = "Recipient testing"
    if person is None:
        raise ValueError("Register the donor or recipient first.")
    if group not in BLOOD_GROUPS or status not in LAB_STATUSES:
        raise ValueError("Select a blood group and laboratory status.")

    person_id = person_id.strip().upper()
    for lab in data["labs"]:
        if lab["person_id"] == person_id:
            if lab["added_to_stock"]:
                raise ValueError("This donor record has already been used for stock.")
            if any(request["lab_id"] == lab["id"] for request in data["requests"]):
                raise ValueError("This lab record is linked to a blood request.")
            lab["group"] = group
            lab["status"] = status
            return lab["id"]

    lab = {
        "id": make_id("LAB", data["labs"]),
        "person_id": person_id,
        "kind": kind,
        "group": group,
        "status": status,
        "added_to_stock": False,
    }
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
    data["stock"][lab["group"]] += 1
    lab["added_to_stock"] = True
    return lab["group"]


def create_request(data, lab_id, stock_group, units):
    lab = find_record(data["labs"], lab_id)
    if lab is None or lab["kind"] != "Recipient testing":
        raise ValueError("Enter a recipient laboratory ID.")
    if lab["status"] != "Verified":
        raise ValueError("Record verified recipient testing first.")
    if stock_group not in BLOOD_GROUPS:
        raise ValueError("Select a requested inventory group.")
    units = positive_number(units, "Units")
    request = {
        "id": make_id("REQ", data["requests"]),
        "lab_id": lab["id"],
        "person_id": lab["person_id"],
        "group": stock_group,
        "units": units,
        "compatibility": "Pending",
        "status": "Pending",
    }
    data["requests"].append(request)
    return request["id"]


def availability(data, group, units):
    return "In stock" if data["stock"][group] >= units else "Insufficient stock"


def verify_request(data, request_id):
    request = find_record(data["requests"], request_id)
    if request is None or request["status"] != "Pending":
        raise ValueError("Enter a pending request ID.")
    if availability(data, request["group"], request["units"]) != "In stock":
        raise ValueError("Insufficient inventory for this request.")
    request["compatibility"] = "Verified"


def issue_request(data, request_id):
    request = find_record(data["requests"], request_id)
    if request is None or request["status"] != "Pending":
        raise ValueError("Enter a pending request ID.")
    if request["compatibility"] != "Verified":
        raise ValueError("Record simulated staff verification first.")
    if data["stock"][request["group"]] < request["units"]:
        raise ValueError("Insufficient stock. The request remains pending.")
    data["stock"][request["group"]] -= request["units"]
    request["status"] = "Completed"


def stock_status(units):
    if units == 0:
        return "Out of stock"
    if units < 5:
        return "Low stock"
    return "Available"


def run_action(action, success_message):
    try:
        action()
        save_data(st.session_state.data)
        st.success(success_message)
    except (ValueError, OSError) as error:
        st.error(str(error))


st.set_page_config(
    page_title="HemoLink 360",
    page_icon=":drop_of_blood:",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 12% 8%, rgba(153, 225, 207, 0.28), transparent 36%),
            radial-gradient(ellipse at 92% 18%, rgba(157, 208, 226, 0.24), transparent 34%),
            linear-gradient(145deg, #f0f7f5 0%, #f5f8fc 52%, #eef6f7 100%);
    }
    .block-container {padding-top: 1.5rem; padding-bottom: 2.5rem;}
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #e4f3ee 0%, #e9f1f7 100%);
        border-right: 1px solid rgba(15, 118, 110, 0.12);
    }
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.88);
        border: 1px solid rgba(15, 118, 110, 0.13);
        border-radius: 12px;
        padding: 14px;
        box-shadow: 0 5px 18px rgba(24, 49, 58, 0.05);
    }
    div[data-testid="stMetric"] label {
        color: #46636a;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

data = load_data()

st.title("HemoLink 360")
st.caption("Integrated Blood Bank & Laboratory - Fictional demonstration data only")

if st.sidebar.button("Reset all data", use_container_width=True):
    st.session_state.data = new_data()
    save_data(st.session_state.data)
    st.rerun()

dashboard, donors_page, recipients_page, lab_page, stock_page, requests_page = st.tabs(
    ["Dashboard", "Donors", "Recipients", "Laboratory", "Blood Stock", "Requests"]
)

with dashboard:
    pending_requests = sum(r["status"] == "Pending" for r in data["requests"])
    total_units = sum(data["stock"].values())
    metric_columns = st.columns(4)
    metric_columns[0].metric("Donors", len(data["donors"]))
    metric_columns[1].metric("Recipients", len(data["recipients"]))
    metric_columns[2].metric("Blood units", total_units)
    metric_columns[3].metric("Pending requests", pending_requests)

    st.subheader("Blood availability")
    cards = st.columns(4)
    for index, group in enumerate(BLOOD_GROUPS):
        units = data["stock"][group]
        cards[index % 4].metric(
            group,
            f"{units} units",
            stock_status(units),
        )

    st.subheader("Summary")
    pending_labs = sum(lab["status"] == "Pending" for lab in data["labs"])
    st.write(
        f"Laboratory records: {len(data['labs'])}  •  "
        f"Pending lab records: {pending_labs}"
    )

with donors_page:
    st.subheader("Donor registration")
    with st.form("donor_form", clear_on_submit=True):
        name, age, phone, city = st.columns(4)
        donor_name = name.text_input("Name")
        donor_age = age.text_input("Age")
        donor_phone = phone.text_input("Contact")
        donor_city = city.text_input("City")
        submitted = st.form_submit_button("Register donor")
    if submitted:
        run_action(
            lambda: register_person(
                data,
                "donors",
                donor_name,
                donor_age,
                donor_phone,
                donor_city,
            ),
            "Donor registered.",
        )

    donor_filter = st.selectbox("Filter by verified blood group", ("All groups",) + BLOOD_GROUPS)
    donor_rows = []
    for person in data["donors"]:
        group = "Not tested"
        for lab in data["labs"]:
            if lab["person_id"] == person["id"] and lab["status"] == "Verified":
                group = lab["group"]
        if donor_filter == "All groups" or donor_filter == group:
            donor_rows.append(
                {
                    "Donor ID": person["id"],
                    "Name": person["name"],
                    "Age": person["age"],
                    "City": person["city"],
                    "Lab blood group": group,
                }
            )
    st.dataframe(donor_rows, use_container_width=True, hide_index=True)

with recipients_page:
    st.subheader("Recipient registration")
    with st.form("recipient_form", clear_on_submit=True):
        name, age, phone, city = st.columns(4)
        recipient_name = name.text_input("Name")
        recipient_age = age.text_input("Age")
        recipient_phone = phone.text_input("Contact")
        recipient_city = city.text_input("City")
        submitted = st.form_submit_button("Register recipient")
    if submitted:
        run_action(
            lambda: register_person(
                data,
                "recipients",
                recipient_name,
                recipient_age,
                recipient_phone,
                recipient_city,
            ),
            "Recipient registered.",
        )

    recipient_rows = [
        {
            "Recipient ID": person["id"],
            "Name": person["name"],
            "Age": person["age"],
            "City": person["city"],
        }
        for person in data["recipients"]
    ]
    st.dataframe(recipient_rows, use_container_width=True, hide_index=True)

with lab_page:
    st.subheader("Laboratory test records")
    st.caption(
        "No medical tests are performed. All values are staff-entered demonstration records."
    )
    with st.form("lab_form", clear_on_submit=True):
        person_id, group, status = st.columns(3)
        lab_person_id = person_id.text_input("Person ID (D-001 / R-001)")
        lab_group = group.selectbox("Reported blood group", BLOOD_GROUPS)
        lab_status = status.selectbox("Staff-entered status", LAB_STATUSES)
        submitted = st.form_submit_button("Save / update lab record")
    if submitted:
        lab_id = None
        try:
            lab_id = record_lab(data, lab_person_id, lab_group, lab_status)
            save_data(data)
            st.success(f"Laboratory record saved: {lab_id}")
        except (ValueError, OSError) as error:
            st.error(str(error))

    lab_rows = [
        {
            "Lab ID": lab["id"],
            "Person ID": lab["person_id"],
            "Test type": lab["kind"],
            "Reported group": lab["group"],
            "Lab status": lab["status"],
            "Stock recorded": "Yes" if lab["added_to_stock"] else "No",
        }
        for lab in data["labs"]
    ]
    st.dataframe(lab_rows, use_container_width=True, hide_index=True)

with stock_page:
    st.subheader("Blood inventory")
    st.caption("Add one collected mock unit using a verified donor laboratory ID.")
    lab_id = st.text_input("Donor laboratory ID (LAB-001)")
    if st.button("Add verified donor unit", type="primary"):
        try:
            group = add_donor_unit(data, lab_id)
            save_data(data)
            st.success(f"{group} inventory updated by one mock unit.")
        except (ValueError, OSError) as error:
            st.error(str(error))

    stock_rows = [
        {
            "Blood group": group,
            "Available units": data["stock"][group],
            "Stock status": stock_status(data["stock"][group]),
        }
        for group in BLOOD_GROUPS
    ]
    st.dataframe(stock_rows, use_container_width=True, hide_index=True)

with requests_page:
    st.subheader("Blood request management")
    st.caption(
        "The requested group is staff-selected. This is not a compatibility calculator."
    )
    with st.form("request_form", clear_on_submit=True):
        lab_id, group, units = st.columns(3)
        recipient_lab_id = lab_id.text_input("Recipient lab ID")
        requested_group = group.selectbox("Requested stock group", BLOOD_GROUPS)
        requested_units = units.text_input("Units")
        submitted = st.form_submit_button("Create blood request")
    if submitted:
        try:
            request_id = create_request(
                data,
                recipient_lab_id,
                requested_group,
                requested_units,
            )
            request = find_record(data["requests"], request_id)
            save_data(data)
            state = availability(data, request["group"], request["units"])
            st.success(f"{request_id} created: {state}")
        except (ValueError, OSError) as error:
            st.error(str(error))

    pending_id = st.text_input("Pending request ID (REQ-001)")
    action_columns = st.columns(2)
    if action_columns[0].button("Record mock verification"):
        try:
            verify_request(data, pending_id)
            save_data(data)
            st.success("Simulated staff verification recorded.")
        except (ValueError, OSError) as error:
            st.error(str(error))
    if action_columns[1].button("Complete mock issue", type="primary"):
        try:
            issue_request(data, pending_id)
            save_data(data)
            st.success("Simulated issue completed. Inventory updated.")
        except (ValueError, OSError) as error:
            st.error(str(error))

    request_rows = []
    for request in data["requests"]:
        state = availability(data, request["group"], request["units"])
        if request["status"] == "Completed":
            state = "Issued"
        request_rows.append(
            {
                "Request": request["id"],
                "Person": request["person_id"],
                "Group": request["group"],
                "Units": request["units"],
                "Availability": state,
                "Verification": request["compatibility"],
                "Status": request["status"],
            }
        )
    st.dataframe(request_rows, use_container_width=True, hide_index=True)
