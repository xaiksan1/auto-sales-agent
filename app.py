import streamlit as st
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from integrations.adam_salesman import ADAMSalesAgent
from utils.target_manager import TargetManager
from utils.email_draft import EmailDraftManager

# Charger les variables d'environnement du fichier .env
load_dotenv()

# ====== PAGE CONFIG ======
st.set_page_config(
    page_title="Auto-Sales Agent",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ====== STYLES ======
st.markdown("""
<style>
    .metric-box {
        padding: 20px;
        border-radius: 8px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        text-align: center;
        font-weight: bold;
    }
    .status-prospect { color: #ffa500; }
    .status-sent { color: #4ecdc4; }
    .status-reply { color: #26de81; }
    .status-closed { color: #45b7d1; }
    .chat-message {
        padding: 12px;
        border-radius: 8px;
        margin: 8px 0;
        font-size: 14px;
    }
    .message-adam {
        background: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .message-user {
        background: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
</style>
""", unsafe_allow_html=True)

# ====== INITIALIZE SESSION STATE ======
if "targets" not in st.session_state:
    st.session_state.targets = []
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_prospect" not in st.session_state:
    st.session_state.current_prospect = None
if "adam_agent" not in st.session_state:
    st.session_state.adam_agent = ADAMSalesAgent()
if "stats" not in st.session_state:
    st.session_state.stats = {
        "total_prospects": 0,
        "emails_sent": 0,
        "replies_received": 0,
        "closed_deals": 0
    }

# ====== HEADER ======
st.title("🚀 Auto-Sales Agent")
st.markdown("*Powered by ADAM - Autonomous prospecting & pitching*")

# ====== MAIN LAYOUT: 3 COLUMNS ======
col_targets, col_chat, col_metrics = st.columns([1, 2, 1])

# ====== LEFT PANEL: TARGETS ======
with col_targets:
    st.subheader("📋 Target List")

    # Input for targets
    with st.expander("➕ Add Targets (JSON)", expanded=False):
        target_json = st.text_area(
            "Paste target list as JSON:",
            value=json.dumps([
                {
                    "company": "Acme Corp",
                    "contact": "john@acme.com",
                    "role": "CTO",
                    "industry": "SaaS"
                }
            ], indent=2),
            height=150
        )
        if st.button("Load Targets"):
            try:
                targets = json.loads(target_json)
                st.session_state.targets = targets
                st.session_state.stats["total_prospects"] = len(targets)
                st.success(f"✅ Loaded {len(targets)} targets")
            except json.JSONDecodeError:
                st.error("❌ Invalid JSON")

    # Display targets
    st.markdown("---")
    if st.session_state.targets:
        for i, target in enumerate(st.session_state.targets):
            status = target.get("status", "prospect")
            status_emoji = {
                "prospect": "🔵",
                "email_sent": "📧",
                "reply": "💬",
                "closed": "✅"
            }.get(status, "🔵")

            col_target_name, col_status = st.columns([3, 1])
            with col_target_name:
                if st.button(
                    f"{status_emoji} {target['company']} ({target.get('role', 'Contact')})",
                    key=f"target_{i}",
                    use_container_width=True
                ):
                    st.session_state.current_prospect = target
                    st.rerun()

            # Show status class
            status_class = f"status-{status.replace('_', '')}"
            st.markdown(f"<p class='{status_class}' style='font-size: 12px; margin: 4px 0;'>{status.upper()}</p>", unsafe_allow_html=True)
    else:
        st.info("👆 Load targets from JSON above")

# ====== CENTER PANEL: ADAM CHAT ======
with col_chat:
    st.subheader("💬 ADAM Sales Agent")

    if st.session_state.current_prospect:
        prospect = st.session_state.current_prospect
        st.markdown(f"**Current Target:** {prospect['company']} - {prospect.get('contact', 'N/A')}")
        st.markdown("---")
    else:
        st.info("👈 Select a target to start")

    # Chat display
    chat_container = st.container(height=400)
    with chat_container:
        for msg in st.session_state.messages:
            if msg["sender"] == "adam":
                st.markdown(
                    f"<div class='chat-message message-adam'><b>🤖 ADAM:</b> {msg['text']}</div>",
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"<div class='chat-message message-user'><b>You:</b> {msg['text']}</div>",
                    unsafe_allow_html=True
                )

    # Input & Actions
    st.markdown("---")

    if st.session_state.current_prospect:
        col_action1, col_action2 = st.columns(2)

        with col_action1:
            if st.button("🎯 Generate Pitch", use_container_width=True):
                with st.spinner("ADAM is analyzing prospect..."):
                    # Call ADAM to generate pitch
                    pitch = st.session_state.adam_agent.generate_pitch(
                        prospect=st.session_state.current_prospect
                    )
                    st.session_state.messages.append({
                        "sender": "adam",
                        "text": f"**Pitch for {prospect['company']}:**\n\n{pitch}"
                    })
                    st.rerun()

        with col_action2:
            if st.button("📧 Draft Email", use_container_width=True):
                with st.spinner("ADAM is drafting email..."):
                    email = st.session_state.adam_agent.generate_email(
                        prospect=st.session_state.current_prospect
                    )
                    st.session_state.messages.append({
                        "sender": "adam",
                        "text": f"**Email Draft:**\n\n{email}"
                    })
                    st.rerun()

        # Approval section
        if len(st.session_state.messages) > 0:
            st.markdown("---")
            st.markdown("**Approve & Send?**")
            col_approve1, col_approve2 = st.columns(2)

            with col_approve1:
                if st.button("✅ Approve & Send", use_container_width=True):
                    st.session_state.messages.append({
                        "sender": "user",
                        "text": "✅ Approved - sending email"
                    })
                    st.session_state.current_prospect["status"] = "email_sent"
                    st.session_state.stats["emails_sent"] += 1
                    st.success("📧 Email queued for sending")
                    st.rerun()

            with col_approve2:
                if st.button("❌ Reject & Rewrite", use_container_width=True):
                    st.session_state.messages.append({
                        "sender": "user",
                        "text": "❌ Rejected - please rewrite"
                    })
                    st.rerun()
    else:
        st.warning("👈 Select a target first")

# ====== RIGHT PANEL: METRICS ======
with col_metrics:
    st.subheader("📊 Metrics")

    stats = st.session_state.stats

    # Metric boxes
    st.markdown(
        f"""
        <div class='metric-box'>
            <div style='font-size: 24px;'>{stats['total_prospects']}</div>
            <div style='font-size: 12px;'>Total Prospects</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class='metric-box' style='background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);'>
            <div style='font-size: 24px;'>{stats['emails_sent']}</div>
            <div style='font-size: 12px;'>Emails Sent</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class='metric-box' style='background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);'>
            <div style='font-size: 24px;'>{stats['replies_received']}</div>
            <div style='font-size: 12px;'>Replies</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class='metric-box' style='background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);'>
            <div style='font-size: 24px;'>{stats['closed_deals']}</div>
            <div style='font-size: 12px;'>Closed</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Pipeline
    st.markdown("---")
    st.markdown("**Pipeline Status**")

    if stats['total_prospects'] > 0:
        progress = stats['emails_sent'] / stats['total_prospects']
        st.progress(progress)
        st.caption(f"{stats['emails_sent']}/{stats['total_prospects']} contacted")
    else:
        st.caption("No prospects loaded")

# ====== FOOTER ======
st.markdown("---")
st.caption("🤖 Auto-Sales Agent • Powered by ADAM & Claude • Zero context switching • 100% automated prospecting")
