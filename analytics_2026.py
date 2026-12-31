from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
import secure_access as auth
import shield

LIME = "#A8F5D8"
VIOLET = "#B0AEF5"
RED = "#FF718B"
GOLD = "#F4C978"

def chart(fig, height=320):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#F5F7FF",
        margin=dict(l=10,r=15,t=20,b=15)
    )

    st.plotly_chart(
        fig, use_container_width=True,
        config={"displayModeBar":False}
    )


def show_analytics_2026(token):

    auth.require_role(token,"admin")

    from visual_theme import apply_visual_theme
    apply_visual_theme()

    base = Path("evaluation/strict_2026")

    train = pd.read_csv(
        "data/strict_2026/final_training_2026_only.csv",
        usecols=["label","dataset"]
    )

    benchmark = pd.read_csv(
        base / "final_benchmark_results.csv"
    )

    optimized = pd.read_csv(
        base / "optimized_final_results.csv"
    )

    ensemble = pd.read_csv(base / "ensemble_validation.csv")
    workflow = pd.read_csv(base / "optimized_workflow_comparison.csv")
    validation = pd.read_csv(base / "validation_results.csv")

    active = optimized[optimized.model=="Optimized LR"]

    auth.require_role(token,"admin")

    st.html("""
    <style>
    .research-head {
        padding:20px 24px;
        border:1px solid #344873;
        border-radius:12px;
        background:
            radial-gradient(ellipse at 95% 50%,
            #B0AEF520,transparent 45%),
            linear-gradient(110deg,#203359,#17191F);
    }
    .research-label {
        color:#B0AEF5;
        font-size:10px;
        letter-spacing:2px;
        font-weight:800;
    }
    .research-title {
        color:#F5F7FF;
        font-size:29px;
        font-weight:800;
        letter-spacing:-1px;
        margin:5px 0;
    }
    .research-sub {
        color:#B8C6DF;
        font-size:12px;
    }
    .research-grid {
        display:grid;
        grid-template-columns:repeat(4,minmax(0,1fr));
        gap:12px;
    }
    .research-card {
        background:linear-gradient(145deg,#162544,#101B35);
        border:1px solid #344873;
        border-top:2px solid var(--accent);
        padding:16px;
        border-radius:10px;
    }
    .research-value {
        color:var(--accent);
        font-size:27px;
        font-weight:800;
        margin-top:7px;
    }
    .stApp [data-baseweb="tab-list"] {
        background:#101B35;
        border:1px solid #343740;
        border-radius:9px;
        padding:5px;
        gap:5px;
    }
    .stApp [data-baseweb="tab"] {
        color:#A7ADBA;
        font-size:13px;
    }
    .stApp [data-baseweb="tab"][aria-selected="true"] {
        background:#A8F5D814;
        color:#A8F5D8 !important;
        border-radius:6px;
    }
    @media(max-width:750px) {
        .research-grid {
            grid-template-columns:repeat(2,minmax(0,1fr));
        }
    }
    </style>

    <div class="research-head">
        <div class="research-label">
            ZERO TRUST / RESEARCH INTELLIGENCE
        </div>
        <div class="research-title">AI Training &amp; Research</div>
        <div class="research-sub">
            Intelligent threat detection and secure agent communication
        </div>
    </div>
    """)

    configured = (
        shield.MODEL_PATH.name ==
        "shield_model_strict_2026_active.pkl"
    )

    def metric(label,value,color):
        return f"""
        <div class="research-card" style="--accent:{color}">
            <div class="research-sub">{label}</div>
            <div class="research-value">{value}</div>
        </div>
        """


    st.html(
        '<div class="research-grid">' +
        metric("Training Messages",f"{len(train):,}",LIME) +
        metric("Testing Messages",f"{int(active.records.sum()):,}",VIOLET) +
        metric("Training Sources",train.dataset.nunique(),GOLD) +
        metric("Testing Datasets",active.dataset.nunique(),LIME) +
        '</div>'
    )

    model_tab, data_tab, test_tab = st.tabs([
        "AI Overview",
        "Training & Testing Data",
        "Security Validation"
    ])


    with model_tab:

        normal = int((train.label == 0).sum())
        malicious = int((train.label == 1).sum())

        normal_width = normal / len(train) * 100 if len(train) else 0
        malicious_width = malicious / len(train) * 100 if len(train) else 0

        pass  # Training distribution card hidden

        st.markdown("**Artificial Intelligence in Our System**")

        st.html(f"""
        <div style="display:grid;
                    grid-template-columns:repeat(2,minmax(0,1fr));
                    gap:14px">

            <div class="research-card" style="--accent:{LIME}">
                <div style="font-size:11px;color:{LIME}">
                    THREAT DETECTION
                </div>
                <h3>Logistic Regression</h3>
                <div class="research-sub">
                    Detects normal and malicious messages.
                </div>
                <div style="margin-top:12px;color:{LIME}">
                    {"Configured in Zero Trust Shield" if configured else "Configuration requires verification"}
                </div>
                <div class="research-sub" style="margin-top:8px">
                    Trained using our prepared security dataset.
                </div>
            </div>

            <div class="research-card" style="--accent:{VIOLET}">
                <div style="font-size:11px;color:{VIOLET}">
                    LANGUAGE INTELLIGENCE
                </div>
                <h3>Qwen3:0.6B</h3>
                <div class="research-sub">
                    Understands customer requests and identifies intent.
                </div>
                <div style="margin-top:12px;color:{VIOLET}">
                    Local LLM Integration
                </div>
                <div class="research-sub" style="margin-top:8px">
                    Pretrained model integrated through Ollama.
                </div>
            </div>

        </div>
        """)

        st.markdown("**AI Development Process**")

        st.html("""
        <div class="research-card" style="--accent:#B0AEF5">
            <div style="display:grid;
                        grid-template-columns:repeat(4,minmax(0,1fr));
                        gap:10px;text-align:center">

                <div>
                    <div style="color:#B0AEF5;font-size:22px">01</div>
                    <strong>Data Collection</strong>
                </div>

                <div>
                    <div style="color:#B0AEF5;font-size:22px">02</div>
                    <strong>Data Cleaning</strong>
                </div>

                <div>
                    <div style="color:#B0AEF5;font-size:22px">03</div>
                    <strong>AI Training</strong>
                </div>

                <div>
                    <div style="color:#A8F5D8;font-size:22px">04</div>
                    <strong>Evaluation &amp; Deployment</strong>
                </div>

            </div>
        </div>
        """)

        st.markdown("**Research Achievements**")

        achievements = [
            "Actual Machine Learning Training",
            "BERT-Tiny Transformer Fine-Tuning",
            "Multiple AI Model Experiments",
            "Dataset Cleaning and Duplicate Removal",
            "Local Language Model Integration",
            "Practical Security Validation"
        ]

        cards = ""

        for item in achievements:
            cards += f"""
            <div style="padding:10px;background:#162544;
                        border:1px solid #344873;border-radius:8px">
                <span style="color:{LIME}">&#10003;</span>
                {item}
            </div>
            """

        st.html(
            '<div style="display:grid;'
            'grid-template-columns:repeat(2,minmax(0,1fr));'
            'gap:10px">' + cards + '</div>'
        )


    with data_tab:

        left, right = st.columns(2)

        with left:
            with st.container(border=True):

                st.markdown("**Training Data Sources**")

                st.caption(
                    "Datasets used to train our AI security models."
                )

                sources = train.dataset.value_counts().sort_values()

                fig = px.bar(
                    x=sources.values,
                    y=sources.index,
                    orientation="h",
                    text_auto=True,
                    labels={"x":"Messages","y":""}
                )

                fig.update_traces(
                    marker_color=VIOLET,
                    textposition="outside",
                    cliponaxis=False
                )

                fig.update_xaxes(
                    range=[0, max(sources.values)*1.2]
                )

                chart(fig,350)

                st.metric(
                    "Total Training Messages",
                    f"{len(train):,}"
                )

        with right:
            with st.container(border=True):

                st.markdown("**Testing Data Sources**")

                st.caption(
                    "Datasets used to evaluate trained models."
                )

                testing = active[
                    ["dataset","records"]
                ].sort_values("records")

                fig = px.bar(
                    testing,
                    x="records",
                    y="dataset",
                    orientation="h",
                    text_auto=True,
                    labels={"records":"Messages","dataset":""}
                )

                fig.update_traces(
                    marker_color=LIME,
                    textposition="outside",
                    cliponaxis=False
                )

                fig.update_xaxes(
                    range=[0, testing.records.max()*1.2]
                )

                chart(fig,350)

                st.metric(
                    "Total Testing Messages",
                    f"{int(testing.records.sum()):,}"
                )


    with test_tab:

        from html import escape

        tests = workflow[
            workflow["model"].astype(str).str.strip() == "Optimized LR"
        ].copy()

        st.markdown("**Security Validation**")
        st.caption(
            "Recorded workflow tests for Optimized Logistic Regression."
        )

        if tests.empty:
            st.warning("No recorded tests available.")

        else:

            passed = int((tests.result == "PASS").sum())
            failed = int((tests.result == "FAIL").sum())

            a, b, c = st.columns(3)

            a.metric("Executed Tests", len(tests))
            b.metric("Passed Tests", passed)
            c.metric("Failed Tests", failed)

            st.markdown("**Verified Security Scenarios**")

            cards = ""

            for _, test in tests.iterrows():

                name = escape(str(test["test"]).capitalize())
                status = str(test["result"]).upper()

                color = (
                    LIME if status == "PASS"
                    else RED if status == "FAIL"
                    else GOLD
                )

                cards += f"""
                <div style="
                    display:flex;
                    justify-content:space-between;
                    align-items:center;
                    gap:10px;
                    background:#162544;
                    border:1px solid #344873;
                    border-radius:9px;
                    padding:12px 16px;">

                    <span>{name}</span>

                    <strong style="color:{color}">
                        {escape(status)}
                    </strong>

                </div>
                """

            st.html(
                '<div class="validation-grid" '
                'style="display:grid;'
                'grid-template-columns:repeat(2,minmax(0,1fr));'
                'gap:10px">' + cards + '</div>'
            )

            st.caption(
                "Recorded results from previous controlled tests. "
                "Latest workflow changes require revalidation."
            )

