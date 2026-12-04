
import streamlit as st
import mysql.connector
import pandas as pd
import plotly.express as px
from datetime import date, datetime

st.set_page_config(page_title="LabGuard | Control Center", page_icon="🛡️", layout="wide")


def get_connection():
    cfg = st.secrets["mysql"]
    return mysql.connector.connect(
        host=cfg["host"],
        port=int(cfg.get("port", 3306)),
        user=cfg["user"],
        password=cfg["password"],
        database=cfg["database"]
    )


def setup():
    c = get_connection()
    cur = c.cursor()

    cur.execute("""CREATE TABLE IF NOT EXISTS equipment(
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(150) NOT NULL,
        category VARCHAR(80) NOT NULL,
        location VARCHAR(150) NOT NULL,
        last_service DATE NOT NULL)""")

    cur.execute("""CREATE TABLE IF NOT EXISTS readings(
        id INT AUTO_INCREMENT PRIMARY KEY,
        equipment_id INT NOT NULL,
        reading_date DATE NOT NULL,
        temperature FLOAT NOT NULL,
        vibration FLOAT NOT NULL,
        usage_hours FLOAT NOT NULL,
        FOREIGN KEY(equipment_id) REFERENCES equipment(id) ON DELETE CASCADE)""")

    cur.execute("""CREATE TABLE IF NOT EXISTS maintenance(
        id INT AUTO_INCREMENT PRIMARY KEY,
        equipment_id INT NOT NULL,
        maintenance_date DATE NOT NULL,
        description TEXT NOT NULL,
        cost DECIMAL(10,2) NOT NULL DEFAULT 0,
        FOREIGN KEY(equipment_id) REFERENCES equipment(id) ON DELETE CASCADE)""")

    c.commit()
    cur.close()
    c.close()


def query(sql, params=()):
    c = get_connection()
    cur = c.cursor(dictionary=True)
    cur.execute(sql.replace("?", "%s"), params)
    rows = cur.fetchall()
    cur.close()
    c.close()
    return pd.DataFrame(rows)


def change(sql, params=()):
    c = get_connection()
    cur = c.cursor()
    cur.execute(sql.replace("?", "%s"), params)
    c.commit()
    cur.close()
    c.close()


def risk(t, v, u, last):
    s = 0
    why = []

    if t > 60:
        s += 1
        why.append("High temperature")

    if v > 7:
        s += 1
        why.append("High vibration")

    if u > 8:
        s += 1
        why.append("Heavy daily usage")

    try:
        days = (date.today() - pd.to_datetime(last).date()).days
    except:
        days = 0

    if days > 90:
        s += 1
        why.append("Service overdue")

    return s, ("High" if s >= 3 else "Medium" if s >= 1 else "Low"), (", ".join(why) if why else "Within set limits")


def color_status(v):
    colors = {
        "High": "#f06472",
        "Medium": "#f2ad4f",
        "Low": "#27c58b"
    }
    return f"color:{colors.get(v, '#9fb0c6')};font-weight:600"


def report():
    eq = query("SELECT * FROM equipment ORDER BY name")

    latest = query("""SELECT r.* FROM readings r
        JOIN (
            SELECT equipment_id, MAX(id) mid
            FROM readings GROUP BY equipment_id
        ) x ON r.id=x.mid""")

    if latest.empty:
        latest = pd.DataFrame(columns=[
            "id", "equipment_id", "reading_date",
            "temperature", "vibration", "usage_hours"
        ])

    rows = []

    for _, e in eq.iterrows():
        r = latest[latest.equipment_id == e.id]

        if r.empty:
            rows.append({
                "id": e.id,
                "Equipment": e["name"],
                "Category": e.category,
                "Location": e.location,
                "Temperature": None,
                "Vibration": None,
                "Usage Hours": None,
                "Risk Score": None,
                "Status": "No readings",
                "Reason": "Record first reading"
            })
        else:
            x = r.iloc[0]
            s, l, w = risk(
                x.temperature,
                x.vibration,
                x.usage_hours,
                e.last_service
            )

            rows.append({
                "id": e.id,
                "Equipment": e["name"],
                "Category": e.category,
                "Location": e.location,
                "Temperature": x.temperature,
                "Vibration": x.vibration,
                "Usage Hours": x.usage_hours,
                "Risk Score": s,
                "Status": l,
                "Reason": w
            })

    return pd.DataFrame(rows)


setup()

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

.stApp {
    background: linear-gradient(135deg, #08111f, #101d31);
    color: #eaf1fa;
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stSidebar"] {
    background: #0a1424;
    border-right: 1px solid #263a55;
}

[data-testid="stSidebar"] * {
    color: #dce7f5;
}

.block-container {
    padding-top: 2rem;
    max-width: 1450px;
}

h1, h2, h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: #f5f8ff !important;
}

p, label {
    color: #c3d0e0;
}

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #172943, #101c2e);
    border: 1px solid #2a4262;
    padding: 17px;
    border-radius: 15px;
}

div[data-testid="stMetric"] label {
    color: #91a4bd !important;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #f5f8ff !important;
}

.hero {
    padding: 24px 26px;
    border: 1px solid #2a4262;
    border-radius: 18px;
    background: linear-gradient(110deg, #142b49, #14223a 70%, #102d40);
    margin-bottom: 22px;
}

.kicker {
    color: #65c8e8;
    font-size: .75rem;
    font-weight: 700;
    letter-spacing: 2px;
}

.hero-title {
    font-family: 'Space Grotesk';
    font-size: 2rem;
    font-weight: 700;
    color: #fff;
    margin: 6px 0;
}

.hero-sub {
    color: #a9bdd5;
}

.stButton>button, .stDownloadButton>button {
    background: linear-gradient(90deg, #3478ed, #36a5d6);
    color: white;
    border: 0;
    border-radius: 9px;
    font-weight: 600;
}

div[data-testid="stForm"] {
    background: #111e31;
    border: 1px solid #263a55;
    border-radius: 15px;
    padding: 18px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #263a55;
    border-radius: 12px;
    overflow: hidden;
}

hr {
    border-color: #263a55;
}

div[data-testid="stMetric"] {
    transition: transform .15s, border-color .15s;
}

div[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    border-color: #3a6fb0;
}

.hero {
    border-left: 4px solid #36a5d6;
}

.stButton>button:hover,
.stDownloadButton>button:hover {
    filter: brightness(1.12);
}

div[data-testid="stAlert"] {
    border-radius: 12px;
}

/* SIDEBAR BACKGROUND AND EDGE */

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b1220 0%, #101a30 100%);
    border-right: 1px solid rgba(56, 189, 248, 0.15);
}

/* NAVIGATION ITEMS LOOK LIKE CLEAN PILLS */

[data-testid="stSidebar"] div[role="radiogroup"] {
    gap: 4px;
}

[data-testid="stSidebar"] div[role="radiogroup"] label {
    padding: 8px 12px;
    border-radius: 10px;
    border: 1px solid transparent;
    transition: all 0.2s ease;
    cursor: pointer;
}

[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {
    display: none;
}

[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: rgba(56, 189, 248, 0.08);
    transform: translateX(4px);
}

[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background: rgba(56, 189, 248, 0.15);
    border-color: rgba(56, 189, 248, 0.45);
    font-weight: 600;
}

/* CONNECTION STATUS BOX */

[data-testid="stSidebar"] [data-testid="stAlert"] {
    border-left: 3px solid #34d399;
    border-radius: 10px;
}

/* GENTLE FADE-IN WHEN A PAGE LOADS */

@keyframes fadeUp {
    from {
        opacity: 0;
        transform: translateY(12px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.block-container {
    animation: fadeUp 0.5s ease-out;
}

[data-testid="stMetric"] {
    animation: fadeUp 0.7s ease-out;
}

/* METRIC CARDS SLIDE UP ONE AFTER ANOTHER */

@keyframes slideIn {
    from {
        opacity: 0;
        transform: translateY(24px) scale(0.97);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

[data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] {
    animation: slideIn 0.6s ease-out 0.0s both;
}

[data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {
    animation: slideIn 0.6s ease-out 0.15s both;
}

[data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {
    animation: slideIn 0.6s ease-out 0.3s both;
}

[data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
    animation: slideIn 0.6s ease-out 0.45s both;
}

/* SOFT PULSING GLOW ON DATABASE CONNECTED BOX */

@keyframes pulseGlow {
    0% {
        box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.35);
    }
    70% {
        box-shadow: 0 0 0 10px rgba(52, 211, 153, 0);
    }
    100% {
        box-shadow: 0 0 0 0 rgba(52, 211, 153, 0);
    }
}

[data-testid="stSidebar"] [data-testid="stAlert"] {
    animation: pulseGlow 2.5s infinite;
}

</style>
""", unsafe_allow_html=True)


with st.sidebar:
    st.markdown("## 🛡️ LabGuard")
    st.caption("SMART LABORATORY SYSTEM")
    st.divider()

    page = st.radio(
        "WORKSPACE",
        [
            "Overview",
            "Equipment",
            "Live Monitoring",
            "Predictive Analysis",
            "Maintenance",
            "Reports"
        ]
    )

    st.divider()
    st.success("SQL database connected")
    st.caption("Predictive Laboratory Maintenance · v1.0")


def hero(title, sub, k="LABGUARD CONTROL CENTER"):
    st.markdown(
        f'<div class="hero"><div class="kicker">{k}</div>'
        f'<div class="hero-title">{title}</div>'
        f'<div class="hero-sub">{sub}</div></div>',
        unsafe_allow_html=True
    )


data = report()

total = len(data)
high = int((data.Status == "High").sum()) if total else 0
med = int((data.Status == "Medium").sum()) if total else 0
low = int((data.Status == "Low").sum()) if total else 0


if page == "Overview":

    hero(
        "Laboratory Overview",
        "A unified view of equipment health, operating conditions and maintenance activity."
    )

    a, b, c, d = st.columns(4)

    a.metric("Total equipment", total)
    b.metric("Low risk", low)
    c.metric("Medium risk", med)
    d.metric(
        "High risk",
        high,
        delta="Requires attention" if high else "No high-risk assets",
        delta_color="inverse"
    )

    left, right = st.columns([1.2, 1])

    with left:
        st.subheader("Equipment health distribution")

        chart = (
            data[data.Status != "No readings"]
            .Status.value_counts()
            .rename_axis("Risk")
            .reset_index(name="Count")
            if total else pd.DataFrame()
        )

        if not chart.empty:
            fig = px.pie(
                chart,
                names="Risk",
                values="Count",
                hole=.65,
                color="Risk",
                color_discrete_map={
                    "Low": "#27c58b",
                    "Medium": "#f2ad4f",
                    "High": "#f06472"
                }
            )

            fig.update_layout(
                height=340,
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#dce7f5",
                margin=dict(t=10, b=10, l=5, r=5),
                legend_title_text=""
            )

            fig.update_traces(textfont_color="#ffffff")
            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("Add equipment and readings to display the health chart.")

    with right:
        st.subheader("Attention required")

        alerts = data[data.Status.isin(["High", "Medium"])] if total else pd.DataFrame()

        if alerts.empty:
            st.success("No high or medium risk equipment detected.")
        else:
            for _, r in alerts.iterrows():
                (st.error if r.Status == "High" else st.warning)(
                    f"**{r.Equipment}** · {r.Reason}"
                )

        missing = int((data.Status == "No readings").sum()) if total else 0

        if missing:
            st.info(f"{missing} asset(s) need their first monitoring reading.")

    st.subheader("Equipment status")

    if data.empty:
        st.info("No equipment registered. Open Equipment to add your first asset.")
    else:
        st.dataframe(
            data.drop(columns=["id", "Reason"]).style.map(
                color_status,
                subset=["Status"]
            ),
            use_container_width=True,
            hide_index=True
        )

    st.subheader("Latest monitoring activity")

    recent = query("""SELECT
        e.name Equipment,
        r.reading_date Date,
        r.temperature Temperature_C,
        r.vibration Vibration,
        r.usage_hours Usage_Hours
        FROM readings r
        JOIN equipment e ON e.id=r.equipment_id
        ORDER BY r.id DESC LIMIT 6""")

    if recent.empty:
        st.caption("No readings recorded yet.")
    else:
        st.dataframe(recent, use_container_width=True, hide_index=True)


elif page == "Equipment":

    hero(
        "Equipment Registry",
        "Register and manage laboratory assets.",
        "ASSET MANAGEMENT"
    )

    with st.form("add", clear_on_submit=True):

        x, y = st.columns(2)

        name = x.text_input(
            "Equipment name",
            placeholder="e.g. Workstation 01"
        )

        category = y.selectbox(
            "Category",
            [
                "Computer",
                "Printer",
                "Network Device",
                "Projector",
                "Laboratory Instrument",
                "Other"
            ]
        )

        location = x.text_input(
            "Laboratory / location",
            placeholder="e.g. Computer Lab 1"
        )

        service = y.date_input(
            "Last maintenance date",
            value=date.today()
        )

        if st.form_submit_button("＋ Add equipment"):

            if not name.strip() or not location.strip():
                st.error("Enter equipment name and location.")
            else:
                change(
                    "INSERT INTO equipment(name,category,location,last_service) VALUES(?,?,?,?)",
                    (name.strip(), category, location.strip(), service.isoformat())
                )

                st.success("Equipment registered.")
                st.rerun()

    eq = query(
        "SELECT id ID,name Equipment,category Category,location Location,last_service Last_Service FROM equipment ORDER BY id DESC"
    )

    st.subheader("Registered assets")

    if eq.empty:
        st.info("Your equipment registry is empty.")
    else:
        st.dataframe(eq, use_container_width=True, hide_index=True)

        opts = {
            f"{r.Equipment} (ID {r.ID})": int(r.ID)
            for _, r in eq.iterrows()
        }

        selected = st.selectbox(
            "Select equipment to remove",
            list(opts)
        )

        if st.button("Delete selected equipment"):

            eid = opts[selected]

            change("DELETE FROM readings WHERE equipment_id=?", (eid,))
            change("DELETE FROM maintenance WHERE equipment_id=?", (eid,))
            change("DELETE FROM equipment WHERE id=?", (eid,))

            st.success("Equipment and related records deleted.")
            st.rerun()


elif page == "Live Monitoring":

    hero(
        "Live Monitoring",
        "Capture operating readings and track equipment conditions.",
        "CONDITION MONITORING"
    )

    eq = query("SELECT * FROM equipment ORDER BY name")

    if eq.empty:
        st.warning("Register equipment before entering readings.")
    else:
        opts = {
            f"{r['name']} — {r['location']}": int(r.id)
            for _, r in eq.iterrows()
        }

        with st.form("reading", clear_on_submit=True):

            selected = st.selectbox("Equipment", list(opts))

            a, b, c = st.columns(3)

            rd = a.date_input("Reading date", value=date.today())

            temp = b.number_input(
                "Temperature (°C)",
                0.0, 200.0, 35.0, .5
            )

            vib = c.number_input(
                "Vibration level",
                0.0, 20.0, 2.0, .1
            )

            usage = st.slider(
                "Daily usage (hours)",
                0.0, 24.0, 4.0, .5
            )

            if st.form_submit_button("Save monitoring reading"):

                change(
                    "INSERT INTO readings(equipment_id,reading_date,temperature,vibration,usage_hours) VALUES(?,?,?,?,?)",
                    (
                        opts[selected],
                        rd.isoformat(),
                        temp,
                        vib,
                        usage
                    )
                )

                st.success("Reading saved to SQL database.")
                st.rerun()

    hist = query("""SELECT
        e.name Equipment,
        r.reading_date Date,
        r.temperature Temperature,
        r.vibration Vibration,
        r.usage_hours Usage_Hours
        FROM readings r
        JOIN equipment e ON e.id=r.equipment_id
        ORDER BY r.id DESC LIMIT 50""")

    st.subheader("Monitoring history")

    if hist.empty:
        st.caption("No monitoring records yet.")
    else:
        st.dataframe(hist, use_container_width=True, hide_index=True)

        fig = px.line(
            hist.sort_values("Date"),
            x="Date",
            y="Temperature",
            color="Equipment",
            markers=True
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#dce7f5"
        )

        st.plotly_chart(fig, use_container_width=True)


elif page == "Predictive Analysis":

    hero(
        "Predictive Analysis",
        "Identify assets that may need inspection using explainable risk scoring.",
        "RISK INTELLIGENCE"
    )

    st.info(
        "This prototype uses rule-based risk screening, not a trained machine-learning model."
    )

    a, b, c, d = st.columns(4)

    a.metric("Temperature", "> 60 °C")
    b.metric("Vibration", "> 7")
    c.metric("Daily usage", "> 8 hrs")
    d.metric("Service overdue", "> 90 days")

    if data.empty:
        st.warning("Register equipment and record readings to generate analysis.")
    else:
        for _, r in data.iterrows():

            if r.Status == "High":
                st.error(
                    f"🔴 **{r.Equipment} — HIGH RISK** · {r['Risk Score']}/4 · {r.Reason}"
                )

            elif r.Status == "Medium":
                st.warning(
                    f"🟠 **{r.Equipment} — MEDIUM RISK** · {r['Risk Score']}/4 · {r.Reason}"
                )

            elif r.Status == "Low":
                st.success(
                    f"🟢 **{r.Equipment} — LOW RISK** · Operating within set limits"
                )

            else:
                st.info(
                    f"⚪ **{r.Equipment}** · Record a reading to calculate risk."
                )

        st.dataframe(
            data.drop(columns=["id"]).style.map(
                color_status,
                subset=["Status"]
            ),
            use_container_width=True,
            hide_index=True
        )


elif page == "Maintenance":

    hero(
        "Maintenance Center",
        "Log inspections, repairs and servicing history.",
        "SERVICE MANAGEMENT"
    )

    eq = query("SELECT * FROM equipment ORDER BY name")

    if eq.empty:
        st.warning("Register equipment before recording maintenance.")
    else:
        opts = {
            f"{r['name']} — {r['location']}": int(r.id)
            for _, r in eq.iterrows()
        }

        with st.form("maint", clear_on_submit=True):

            selected = st.selectbox("Equipment", list(opts))

            md = st.date_input(
                "Maintenance date",
                value=date.today()
            )

            desc = st.text_area("Work performed")

            cost = st.number_input(
                "Maintenance cost (₹)",
                min_value=0.0,
                value=0.0,
                step=100.0
            )

            if st.form_submit_button("Save maintenance record"):

                if not desc.strip():
                    st.error("Enter work description.")
                else:
                    eid = opts[selected]

                    change(
                        "INSERT INTO maintenance(equipment_id,maintenance_date,description,cost) VALUES(?,?,?,?)",
                        (
                            eid,
                            md.isoformat(),
                            desc.strip(),
                            cost
                        )
                    )

                    change(
                        "UPDATE equipment SET last_service=? WHERE id=?",
                        (md.isoformat(), eid)
                    )

                    st.success("Maintenance saved and service date updated.")
                    st.rerun()

    records = query("""SELECT
        e.name Equipment,
        m.maintenance_date Date,
        m.description Work_Performed,
        m.cost Cost
        FROM maintenance m
        JOIN equipment e ON e.id=m.equipment_id
        ORDER BY m.id DESC""")

    st.subheader("Service history")

    if records.empty:
        st.caption("No maintenance activity recorded.")
    else:
        st.dataframe(records, use_container_width=True, hide_index=True)

        st.metric(
            "Total maintenance cost",
            f"₹{records.Cost.sum():,.2f}"
        )


elif page == "Reports":

    hero(
        "Reports & Exports",
        "Review system records and download data for further analysis.",
        "REPORTING"
    )

    st.subheader("Equipment risk report")

    if data.empty:
        st.info("No equipment data available.")
    else:
        st.dataframe(
            data.drop(columns=["id"]).style.map(
                color_status,
                subset=["Status"]
            ),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download risk report CSV",
            data.drop(columns=["id"]).to_csv(index=False).encode(),
            "labguard_risk_report.csv",
            "text/csv"
        )

    for title, sql, filename in [
        (
            "Monitoring records",
            "SELECT e.name Equipment,r.reading_date Date,r.temperature Temperature,r.vibration Vibration,r.usage_hours Usage_Hours FROM readings r JOIN equipment e ON e.id=r.equipment_id ORDER BY r.id DESC",
            "labguard_readings.csv"
        ),
        (
            "Maintenance records",
            "SELECT e.name Equipment,m.maintenance_date Date,m.description Description,m.cost Cost FROM maintenance m JOIN equipment e ON e.id=m.equipment_id ORDER BY m.id DESC",
            "labguard_maintenance.csv"
        )
    ]:

        frame = query(sql)
        st.subheader(title)

        if frame.empty:
            st.caption("No records available.")
        else:
            st.dataframe(frame, use_container_width=True, hide_index=True)

            st.download_button(
                f"Download {title} CSV",
                frame.to_csv(index=False).encode(),
                filename,
                "text/csv"
            )


st.divider()

st.caption(
    " LabGuard · Predictive Laboratory Maintenance · Academic prototype"
)
