import streamlit as st
import os
from PIL import Image
import json
import logging
from main import BikeShieldPipeline

# Configure Page
st.set_page_config(
    page_title="BikeShield: AI Claims Adjudicator",
    page_icon="🛡️",
    layout="wide"
)

# Custom CSS for styling
st.markdown("""
    <style>
    .main {
        background-color: #f5f5f5;
    }
    .stButton>button {
        width: 100%;
        background-color: #4CAF50;
        color: white;
    }
    .metric-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)

# Title and Header
st.title("🛡️ BikeShield Claims Adjudicator")
st.markdown("### AI-Powered Insurance Claim Verification & Settlement")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("Upload Claim Document")
    uploaded_file = st.file_uploader("Choose an image...", type=['jpg', 'jpeg', 'png'])
    recipient_email = st.text_input("📩 Email Report To (Optional)")
    
    st.markdown("### Pipeline Status")
    status_ingest = st.empty()
    status_parse = st.empty()
    status_audit = st.empty()
    status_policy = st.empty()
    status_report = st.empty()

def update_status(step, status):
    if step == "ingest":
        status_ingest.info(f"Ingestion: {status}")
    elif step == "parse":
        status_parse.info(f"Parsing: {status}")
    elif step == "audit":
        status_audit.info(f"Audit: {status}")
    elif step == "policy":
        status_policy.info(f"Policy: {status}")
    elif step == "report":
        status_report.info(f"Report: {status}")

def completion_status(step):
    if step == "ingest":
        status_ingest.success("Ingestion: ✅ Complete")
    elif step == "parse":
        status_parse.success("Parsing: ✅ Complete")
    elif step == "audit":
        status_audit.success("Audit: ✅ Complete")
    elif step == "policy":
        status_policy.success("Policy: ✅ Complete")
    elif step == "report":
        status_report.success("Report: ✅ Complete")

# Main Content
col1, col2 = st.columns([1, 1.5])

if uploaded_file is not None:
    # Save uploaded file temporarily
    temp_path = f"temp_{uploaded_file.name}"
    image = Image.open(uploaded_file)
    with open(temp_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    with col1:
        st.subheader("Claim Document")
        st.image(image, caption='Uploaded Bill', use_container_width=True)

    with col2:
        st.subheader("Investigation Results")
        
        if st.button("🚀 Process Claim"):
            # Initialize Pipeline
            orchestrator = BikeShieldPipeline()
            
            with st.spinner('Running AI Agents Pipeline...'):
                try:
                    # 1. Ingestion
                    update_status("ingest", "Running...")
                    ingestion_result = orchestrator.ingest.run(temp_path)
                    if ingestion_result.get("status") != "Accepted":
                        st.error(f"Image Rejected: {ingestion_result.get('reason')}")
                        st.stop()
                    completion_status("ingest")

                    # 2. Parsing
                    update_status("parse", "Extracting Data...")
                    parsing_result = orchestrator.parse.parse_bill(temp_path)
                    if "error" in parsing_result:
                        st.error(parsing_result['error'])
                        st.stop()
                    
                    if not parsing_result.get('line_items'):
                        st.warning("⚠️ No items detected! The image might be too blurry or low resolution. Please try a clearer picture.")
                        # We don't stop, we let it flow (it will result in 0 audit), but at least the user knows why.
                        
                    completion_status("parse")
                    
                    # Display Parsed Items
                    st.markdown("### 🧾 Parsed Items")
                    st.dataframe(parsing_result.get('line_items', []))

                    # 3. Anomaly Audit
                    update_status("audit", "Searching Markets...")
                    audit_result = orchestrator.anomaly.verify_prices(parsing_result)
                    completion_status("audit")
                    
                    # Display Audit Table
                    st.markdown("### 🔍 Price Audit")
                    audit_data = audit_result.get('audit_report', [])
                    st.dataframe(audit_data)

                    # 4. Policy Rules
                    update_status("policy", "Applying Rules...")
                    payout_result = orchestrator.policy.calculate_payout(audit_result)
                    completion_status("policy")
                    
                    # Display Financial Summary
                    summary = payout_result.get('summary', {})
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Verified Value", f"₹{summary.get('total_verified_value', 0)}")
                    m2.metric("Depreciation", f"₹{summary.get('total_depreciation', 0)}")
                    m3.metric("Final Payable", f"₹{summary.get('final_payable_amount', 0)}")

                    # 5. Investigator Report
                    update_status("report", "Drafting Report...")
                    investigation_result = orchestrator.investigator.generate_investigation_report(audit_result, payout_result)
                    completion_status("report")

                    st.markdown("### 👮 Final Recommendation")
                    verdict = investigation_result.get('final_recommendation', 'UNKNOWN')
                    if verdict == "APPROVE":
                        st.success(f"**VERDICT: {verdict}**")
                    else:
                        st.warning(f"**VERDICT: {verdict}**")
                    
                    with st.expander("📄 View Full Investigation Report", expanded=True):
                        st.markdown(investigation_result.get('investigation_report', ''))

                    # LOGGING SEAM
                    # Construct result object for BigQuery
                    pipeline_result = {
                        "input_file": uploaded_file.name,
                        "ingestion": ingestion_result,
                        "parsing": parsing_result,
                        "audit": audit_result,
                        "payout": payout_result,
                        "investigation": investigation_result
                    }
                    orchestrator.log_to_bigquery(pipeline_result)
                    st.toast("Result logged to BigQuery Database 💾")

                    # Email Notification
                    if recipient_email:
                        with st.spinner(f"Sending report to {recipient_email}..."):
                            email_status = orchestrator.email.send_report(recipient_email, pipeline_result)
                            if email_status.get("status") == "Success":
                                st.toast("Email sent successfully! 📧")
                            elif email_status.get("status") == "Skipped":
                                st.warning(f"Email Skipped: {email_status.get('reason')} (Check Environment Variables)")
                            else:
                                st.error(f"Email failed: {email_status.get('error', 'Unknown Error')}")

                except Exception as e:
                    st.error(f"Pipeline Error: {e}")
                finally:
                    # Cleanup
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

else:
    with col1:
        st.info("Plese upload a repair bill image to start the investigation.")
