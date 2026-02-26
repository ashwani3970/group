import streamlit as st
import pandas as pd
import random
import copy
from io import StringIO

st.set_page_config(page_title="Student Group Optimizer", layout="wide")

st.title("🎯 Priority-Based Student Group Optimizer")

# -----------------------------
# SAMPLE FORMAT PLACEHOLDER
# -----------------------------
sample_format = """S. No.\tStudent Name\tCategory\tGender\tFreind1\tFreind2\tFreind3
1\tS1\tGeneral\tMale\tS32\tS7\tS22
2\tS2\tEWS\tFemale\tS33\tS8\tS23
"""

st.markdown("### 📋 Expected Format (Copy directly from Excel)")
st.caption("⚠ Keep exact column names. Paste full table including header.")

data_text = st.text_area(
    "Paste Excel Table Below:",
    value=sample_format,
    height=250
)

# -----------------------------
# USER CONTROLS
# -----------------------------
col1, col2 = st.columns(2)

with col1:
    num_groups = st.number_input("Number of Groups", min_value=2, max_value=10, value=5)

with col2:
    iterations = st.number_input(
        "Optimization Iterations",
        min_value=1000,
        max_value=200000,
        value=50000,
        step=1000
    )

st.markdown("## 🎯 Set Priority (1 = Highest, 3 = Lowest)")

p1 = st.selectbox("Priority 1 (Most Important)",
                  ["Friend", "Gender", "Category"])

remaining = [x for x in ["Friend", "Gender", "Category"] if x != p1]
p2 = st.selectbox("Priority 2", remaining)

remaining2 = [x for x in remaining if x != p2]
p3 = remaining2[0]

st.write(f"Priority 3 automatically set to: **{p3}**")

# -----------------------------
# FUNCTIONS
# -----------------------------
def parse_data(text):
    df = pd.read_csv(StringIO(text), sep="\t")
    df.columns = df.columns.str.strip()
    return df

def build_student_dict(df):
    student_dict = {}
    for _, row in df.iterrows():
        student_dict[row["Student Name"]] = {
            "category": row["Category"],
            "gender": row["Gender"],
            "friends": [
                row["Freind1"],
                row["Freind2"],
                row["Freind3"]
            ]
        }
    return student_dict

def create_group_sizes(total_students, num_groups):
    base = total_students // num_groups
    remainder = total_students % num_groups
    sizes = [base] * num_groups
    for i in range(remainder):
        sizes[i] += 1
    return sizes

# -----------------------------
# PENALTIES
# -----------------------------
def friend_penalty(groups, student_dict):
    penalty = 0
    for group in groups:
        for student in group:
            friends = student_dict[student]["friends"]
            if not any(f in group for f in friends):
                penalty += 1
    return penalty

def gender_penalty(groups, student_dict):
    total_male = sum(1 for s in student_dict if student_dict[s]["gender"] == "Male")
    male_target = total_male / len(groups)
    penalty = 0
    for group in groups:
        male = sum(1 for s in group if student_dict[s]["gender"] == "Male")
        penalty += abs(male - male_target)
    return penalty

def category_penalty(groups, student_dict):
    total_ews = sum(1 for s in student_dict if student_dict[s]["category"] == "EWS")
    ews_target = total_ews / len(groups)
    penalty = 0
    for group in groups:
        ews = sum(1 for s in group if student_dict[s]["category"] == "EWS")
        penalty += abs(ews - ews_target)
    return penalty

def get_weights():
    weights = {}
    weights[p1] = 1000
    weights[p2] = 100
    weights[p3] = 10
    return weights

def total_score(groups, student_dict):
    weights = get_weights()
    f = friend_penalty(groups, student_dict)
    g = gender_penalty(groups, student_dict)
    c = category_penalty(groups, student_dict)

    score = (f * weights["Friend"] +
             g * weights["Gender"] +
             c * weights["Category"])
    return score

def optimize(student_dict, num_groups, iterations):
    student_ids = list(student_dict.keys())
    group_sizes = create_group_sizes(len(student_ids), num_groups)

    best_groups = None
    best_score = float("inf")

    for _ in range(iterations):
        random.shuffle(student_ids)

        groups = []
        index = 0
        for size in group_sizes:
            groups.append(student_ids[index:index+size])
            index += size

        score = total_score(groups, student_dict)

        if score < best_score:
            best_score = score
            best_groups = copy.deepcopy(groups)

    return best_groups, best_score

# -----------------------------
# RUN BUTTON
# -----------------------------
if st.button("🚀 Optimize Groups"):

    if not data_text.strip():
        st.error("Please paste data first.")
    else:
        try:
            df = parse_data(data_text)
            required_cols = ["Student Name","Category","Gender","Freind1","Freind2","Freind3"]

            for col in required_cols:
                if col not in df.columns:
                    st.error(f"Missing column: {col}")
                    st.stop()

            student_dict = build_student_dict(df)

            with st.spinner("Optimizing based on your priorities..."):
                best_groups, score = optimize(student_dict,
                                              num_groups,
                                              iterations)

            st.success("Optimization Completed!")

            cols = st.columns(len(best_groups))

            for i, group in enumerate(best_groups):
                with cols[i]:
                    st.subheader(f"Group {i+1}")
                    for student in sorted(group):
                        cat = student_dict[student]["category"]
                        gen = student_dict[student]["gender"]
                        st.write(f"{student} ({cat}, {gen})")

            st.markdown("## 📊 Final Score")
            st.write("Lower score = better match with priority rules")
            st.write("Score:", score)

        except Exception as e:
            st.error(f"Error: {e}")