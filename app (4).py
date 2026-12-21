import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Space Economy Explorer", page_icon="🛰️", layout="wide")

# Each activity carries the facts that decide its segment:
# (makes/launches or supports, runs infrastructure or needs satellite data, benefited from space tech)
ACTIVITIES = {
    "Satellite imagery sales": (False, True, True),
    "CubeSat manufacturing": (True, False, True),
    "Satellite launch": (True, False, True),
    "Launch insurance": (True, False, True),
    "Satellite TV": (False, True, True),
    "GPS navigation app": (False, True, True),
    "Medical device from space tech": (False, False, True),
    "Traditional farming (no satellite data)": (False, False, False),
    "Other activity": None,
}
# Shift factors from Lectures 3 and 4 (sizes are illustrative)
DEMAND = {"Average income rises": 10, "Market size grows": 10, "Preferences turn towards it": 10,
          "Buyers expect higher future prices": 10, "Special influence raises need (e.g. a disaster)": 10,
          "A cheaper substitute appears": -10, "Average income falls": -10}
SUPPLY = {"Production cost falls (technology, R&D)": 20, "Production cost rises": -10,
          "Producers move to a more profitable product": -10, "Supportive government policy": 10,
          "New tax or trade restriction": -15, "Unexpected conditions (weather, fire)": -10}
STEPS = ["1. Activity", "2. Demand and supply", "3. Segment", "4. Space law",
         "5. Economic questions", "6. Summary"]
QUESTIONS = ["What to produce, and how much?", "How to produce it?", "For whom?",
             "Are all resources fully employed?"]
# Keep answers when moving between pages
ss = st.session_state
for k in ["step", "country", "activity", "custom", "demand", "supply", "q_up", "q_down", "q_dep", "x0", "x1", "x2", "x3", "sdg"]:
    if k in ss:
        ss[k] = ss[k]
ss.setdefault("step", STEPS[0])
ss.setdefault("budgets", pd.DataFrame({"Country": ["United States", "Russian Federation", "Japan", "France"],
                                       "Budget": [10.6, 3.3, 2.2, 1.7]}))


def go_to(step):
    ss["step"] = step


def classify(makes, uses_space, benefited):
    if makes:
        return "Upstream", "it is research, manufacturing, launch, or a service supporting them."
    if uses_space:
        return "Downstream", "it runs space infrastructure or relies directly on satellite data or signals."
    if benefited:
        return "Space-derived", "it is space-derived: it gained from space technology but works without space."
    return "Outside the space economy", "it is outside the space economy."


st.title("Space Economy Explorer")
st.sidebar.radio("Steps", STEPS, key="step")
step = ss["step"]
index = STEPS.index(step)

if step == STEPS[0]:
    st.subheader("Choose a country and an activity")
    st.write("Civil space R&D budgets, billion USD PPP (Lecture 6, older data). You can edit the table.")
    if "editor" not in ss:
        ss["budget_base"] = ss["budgets"]
    ss["budgets"] = st.data_editor(ss["budget_base"], num_rows="dynamic", key="editor")
    data = ss["budgets"].dropna()
    if len(data) and data["Budget"].sum() > 0:
        st.plotly_chart(px.bar(data.sort_values("Budget", ascending=False), x="Country", y="Budget"))
        countries = list(data["Country"])
        if ss.get("country") not in countries:
            ss["country"] = countries[0]
        st.selectbox("Country", countries, key="country")
    st.selectbox("Activity", list(ACTIVITIES), key="activity")
    if ss["activity"] == "Other activity":
        st.text_input("Activity name", key="custom")

# Values shared by all later pages
activity = ss.get("activity", list(ACTIVITIES)[0])
name = (ss.get("custom") or "Other activity") if activity == "Other activity" else activity
data = ss["budgets"].dropna()
country = ss.get("country")
share = None
if country in list(data["Country"]) and data["Budget"].sum() > 0:
    share = data.loc[data["Country"] == country, "Budget"].sum() / data["Budget"].sum()

if step == STEPS[1]:
    st.subheader(f"Market for: {name}")
    if share is not None:
        st.write(f"{country} holds {share:.0%} of the listed space budgets.")
    st.multiselect("What changes demand?", list(DEMAND), key="demand")
    st.multiselect("What changes supply?", list(SUPPLY), key="supply")

d = sum(DEMAND[x] for x in ss.get("demand", []))
s = sum(SUPPLY[x] for x in ss.get("supply", []))
# Illustrative model: Qd = 100 + d - 10P, Qs = 20 + s + 10P
p0, q0 = 4.0, 60.0
p1, q1 = (80 + d - s) / 20, (120 + d + s) / 2


def word(change):
    return "rises" if change > 0 else "falls" if change < 0 else "does not change"


def show_market():
    c1, c2 = st.columns(2)
    c1.metric("Equilibrium price", f"${p1:.2f}", f"{p1 - p0:+.2f}", delta_color="off")
    c2.metric("Equilibrium quantity", f"{q1:.1f}", f"{q1 - q0:+.1f}", delta_color="off")
    st.write(f"The price **{word(p1 - p0)}** and the quantity **{word(q1 - q0)}**.")


if step == STEPS[1]:
    st.info("Illustrative model, not real market data.")
    show_market()
    st.write("Market state at each price (equilibrium row shows neutral pressure):")
    rows = []
    for p in sorted({1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, p1}):
        qd, qs = 100 + d - 10 * p, 20 + s + 10 * p
        state, push = (("Equilibrium", "Neutral") if abs(qd - qs) < 1e-6 else
                       ("Surplus", "Downward") if qs > qd else ("Shortage", "Upward"))
        rows.append([p, qd, qs, state, push])
    st.dataframe(pd.DataFrame(rows, columns=["Price", "Quantity demanded", "Quantity supplied",
                                             "State", "Pressure on price"]), hide_index=True)
    prices = [i / 10 for i in range(0, 81)]
    fig = go.Figure()
    for label, start, slope, color, dash in [
            ("Demand (before)", 100, -10, "crimson", "dot"), ("Supply (before)", 20, 10, "royalblue", "dot"),
            ("Demand (after)", 100 + d, -10, "crimson", "solid"), ("Supply (after)", 20 + s, 10, "royalblue", "solid")]:
        pts = [(start + slope * p, p) for p in prices if start + slope * p >= 0]
        fig.add_scatter(x=[x for x, _ in pts], y=[p for _, p in pts], name=label,
                        line=dict(color=color, dash=dash))
    fig.add_scatter(x=[q0, q1], y=[p0, p1], mode="markers+text", text=["E0", "E1"],
                    textposition="top center", marker=dict(size=11, color="gray"), name="Equilibrium")
    fig.update_layout(xaxis_title="Quantity", yaxis_title="Price")
    st.plotly_chart(fig)

# Segment comes from the chosen activity
facts = ACTIVITIES[activity]
if facts is None:
    if step == STEPS[2]:
        st.write("Answer these so the app can place your activity.")
        st.radio("Is it research, manufacturing, launch, or a service supporting them?", ["No", "Yes"], key="q_up")
        st.radio("Does it run space infrastructure or rely directly on satellite data or signals?", ["No", "Yes"], key="q_down")
        st.radio("Did it benefit from space technology?", ["No", "Yes"], key="q_dep")
    facts = tuple(ss.get(k) == "Yes" for k in ["q_up", "q_down", "q_dep"])
segment, reason = classify(*facts)

if step == STEPS[2]:
    st.subheader(f"{name} is {segment}")
    st.success(f"Because {reason}")
    show_market()

# Legal rules follow from the segment (Lectures 2 and 6-7)
if segment == "Upstream":
    laws = [("Outer Space Treaty (1967)", "Art. VI: the state must authorize and supervise private activity."),
            ("Liability Convention (1972)", "Launching state is absolutely liable for damage on Earth or to aircraft, and for fault in space."),
            ("Registration Convention (1975)", "Objects launched into space are registered with the UN.")]
elif segment == "Downstream":
    laws = [("National space and communication laws", "Rules for commercial operators."),
            ("ITU coordination", "Radio spectrum and satellite orbits, to avoid interference."),
            ("Outer Space Treaty (1967)", "Art. VI: supervision of private space activity.")]
else:
    laws = [("Ordinary national law", "No space treaty applies directly to this product.")]

if step == STEPS[3]:
    st.subheader(f"Which rules apply to {name}?")
    st.table(pd.DataFrame(laws, columns=["Rule", "Why it matters"]))
    st.write("**All five UN treaties:** Outer Space (1967), Rescue (1968), Liability (1972), "
             "Registration (1975), Moon (1979). COPUOS develops space law and UNOOSA supports it.")

if step == STEPS[4]:
    st.subheader("The four economic questions")
    for i, q in enumerate(QUESTIONS):
        st.text_input(q, key=f"x{i}")
    st.subheader("Why it matters")
    st.multiselect("Support for SDG 16 (peace, justice, strong institutions)",
                   ["Conflict monitoring", "Participation of remote communities",
                    "Enforcement of legislation", "Access to reliable information"], key="sdg")
    st.write("Economic value of space: growth, jobs, critical infrastructure and data, innovation, "
             "research, disaster mitigation and international cooperation.")

if step == STEPS[5]:
    st.subheader("Your result")
    summary = pd.DataFrame({
        "Item": ["Activity", "Country", "Budget share", "Demand changes", "Supply changes",
                 "Price", "Quantity", "Segment"],
        "Value": [name, str(country), "-" if share is None else f"{share:.0%}",
                  ", ".join(ss.get("demand", [])) or "None", ", ".join(ss.get("supply", [])) or "None",
                  f"${p1:.2f} ({word(p1 - p0)})", f"{q1:.1f} ({word(q1 - q0)})", segment]})
    extra = [("Legal rules", ", ".join(x for x, _ in laws))]
    extra += [(q, ss.get(f"x{i}") or "Not answered") for i, q in enumerate(QUESTIONS)]
    extra += [("SDG 16 support", ", ".join(ss.get("sdg", [])) or "None")]
    summary = pd.concat([summary, pd.DataFrame(extra, columns=["Item", "Value"])])
    st.dataframe(summary, hide_index=True)
    st.download_button("Download summary (CSV)", summary.to_csv(index=False), "summary.csv", "text/csv")

left, right = st.columns(2)
if index > 0:
    left.button("Back", on_click=go_to, args=[STEPS[index - 1]])
if index < len(STEPS) - 1:
    right.button("Next", on_click=go_to, args=[STEPS[index + 1]], type="primary")
