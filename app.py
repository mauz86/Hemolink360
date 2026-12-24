import sys, types
import streamlit as st

try:
    import tkinter  # noqa: F401
except ImportError:  # server without Tkinter: the web app only needs the backend
    fake = types.ModuleType("tkinter")
    fake.ttk = fake.messagebox = None
    sys.modules["tkinter"] = fake

import HemoLink360 as h

st.set_page_config(page_title="HemoLink 360", page_icon="🩸", layout="wide")
st.title("🩸 HemoLink 360")
st.caption("Integrated blood bank and laboratory. Fictional demo data only.")

try:
    data = h.load_data()
except (OSError, ValueError) as error:
    st.error(f"Data file error: {error}")
    st.stop()

if "message" in st.session_state:
    st.success(st.session_state.pop("message"))


def perform(action):
    try:
        message = action()
        h.save_data(data)
    except (ValueError, OSError) as error:
        st.error(str(error))
        return
    st.session_state.message = message
    st.rerun()


def table(rows, empty="No records yet."):
    if rows:
        st.dataframe(rows, hide_index=True)
    else:
        st.info(empty)


dash, donors, recipients, labs, stock, requests = st.tabs(
    ["Dashboard", "Donors", "Recipients", "Laboratory", "Blood Stock", "Requests"])


def registration(kind, label):
    with st.form(kind, clear_on_submit=False):
        name = st.text_input("Name")
        age = st.text_input("Age")
        phone = st.text_input("Contact")
        city = st.text_input("City")
        if st.form_submit_button(f"Register {label}"):
            perform(lambda: f"Registered: {h.register_person(data, kind, name, age, phone, city)}")


with donors:
    registration("donors", "donor")
    chosen = st.selectbox("Search group", ("All groups",) + h.BLOOD_GROUPS)
    verified = {l["person_id"]: l["group"] for l in data["labs"] if l["status"] == "Verified"}
    rows = [{"ID": p["id"], "Name": p["name"], "Age": p["age"], "City": p["city"],
             "Blood group": verified.get(p["id"], "Not tested")} for p in data["donors"]]
    table([r for r in rows if chosen in ("All groups", r["Blood group"])])

with recipients:
    registration("recipients", "recipient")
    table([{k: p[k] for k in ("id", "name", "age", "city")} for p in data["recipients"]])

with labs:
    with st.form("lab"):
        person = st.text_input("Person ID (D-001 / R-001)")
        group = st.selectbox("Reported blood group", h.BLOOD_GROUPS)
        status = st.selectbox("Staff-entered status", h.LAB_STATUSES)
        if st.form_submit_button("Save lab record"):
            perform(lambda: f"Lab record saved: {h.record_lab(data, person, group, status)}")
    table(data["labs"])

with stock:
    with st.form("unit"):
        lab_id = st.text_input("Donor lab ID (LAB-001)")
        if st.form_submit_button("Add verified donor unit"):
            perform(lambda: f"{h.add_donor_unit(data, lab_id)} stock increased by one unit.")
    table([{"Group": g, "Units": u, "Status": h.stock_status(u)} for g, u in data["stock"].items()])

with requests:
    with st.form("request"):
        lab_id = st.text_input("Recipient lab ID")
        group = st.selectbox("Requested stock group", h.BLOOD_GROUPS)
        units = st.text_input("Units")
        if st.form_submit_button("Create blood request"):
            perform(lambda: f"Request created: {h.create_request(data, lab_id, group, units)}")
    with st.form("action"):
        request_id = st.text_input("Pending request ID (REQ-001)")
        verify = st.form_submit_button("Record mock verification")
        issue = st.form_submit_button("Complete mock issue")
    if verify:
        perform(lambda: h.verify_request(data, request_id) or "Mock verification recorded.")
    if issue:
        perform(lambda: h.issue_request(data, request_id) or "Mock issue completed.")
    table(data["requests"])

with dash:
    cols = st.columns(4)
    cols[0].metric("Donors", len(data["donors"]))
    cols[1].metric("Recipients", len(data["recipients"]))
    cols[2].metric("Blood units", sum(data["stock"].values()))
    cols[3].metric("Pending requests", sum(r["status"] == "Pending" for r in data["requests"]))
    st.subheader("Blood availability")
    cols = st.columns(4)
    for i, g in enumerate(h.BLOOD_GROUPS):
        cols[i % 4].metric(g, f"{data['stock'][g]} units")
        cols[i % 4].caption(h.stock_status(data["stock"][g]))
