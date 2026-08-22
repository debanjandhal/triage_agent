"""Reviewer inbox: approve, edit, or reject tickets the agent paused for a human.

Run with:  uv run streamlit run app/dashboard.py

Note: with embedded Qdrant (QDRANT_URL unset) the vector-store folder is locked to one
process. To run this dashboard while also running the agent from the CLI, start the
Qdrant server (`docker compose up -d`) and set QDRANT_URL.
"""

from __future__ import annotations

import streamlit as st

from triage_agent.agent.runner import pending_reviews, resume

st.set_page_config(page_title="Triage — Reviewer Inbox", page_icon="🎫", layout="wide")
st.title("🎫 Triage Reviewer Inbox")
st.caption("Tickets the agent handed off: escalations and risky-action approvals.")

pending = pending_reviews()

if not pending:
    st.success("Nothing awaiting review. Run some tickets: `uv run triage run-all`.")
    st.stop()

st.metric("Awaiting review", len(pending))

for snap in pending:
    p = snap["review_payload"]
    kind = p["kind"]
    badge = "🚨 Escalation" if kind == "escalation" else "✋ Action approval"
    with st.container(border=True):
        st.subheader(f"{badge} — {p['ticket_id']}: {p['subject']}")
        left, right = st.columns([2, 1])
        with left:
            st.markdown("**Customer wrote:**")
            st.info(p["body"])
            st.markdown("**Agent's proposed reply:**")
            edited = st.text_area(
                "Reply (edit before approving if needed)",
                value=p["proposed_answer"],
                key=f"reply_{p['ticket_id']}",
                height=140,
            )
        with right:
            st.metric("Confidence", f"{p['confidence']:.2f}")
            if kind == "escalation":
                st.warning(f"**Why escalated:** {p.get('escalation_reason') or '(low confidence)'}")
            if p.get("proposed_tool", "none") != "none":
                st.markdown(f"**Proposed action:** `{p['proposed_tool']}`")
                if p.get("proposed_tool_args_json"):
                    st.code(p["proposed_tool_args_json"], language="json")
            note = st.text_input("Reviewer note (optional)", key=f"note_{p['ticket_id']}")

        c1, c2, c3 = st.columns(3)
        approve_label = "✅ Approve & run action" if kind == "action_approval" else "✅ Approve reply"
        if c1.button(approve_label, key=f"ok_{p['ticket_id']}", type="primary"):
            action = "edit" if edited != p["proposed_answer"] else "approve"
            resume(p["ticket_id"], action, edited_reply=edited, note=note)
            st.rerun()
        if c2.button("✏️ Send edited reply", key=f"edit_{p['ticket_id']}"):
            resume(p["ticket_id"], "edit", edited_reply=edited, note=note)
            st.rerun()
        if c3.button("❌ Reject", key=f"no_{p['ticket_id']}"):
            resume(p["ticket_id"], "reject", note=note)
            st.rerun()
