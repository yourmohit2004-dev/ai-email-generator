import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load environment variables from .env
load_dotenv()

# --- Page Configuration ---
st.set_page_config(
    page_title="AI Email Generator",
    page_icon="✉️",
    layout="wide",
)

# --- Session State Initialization ---
if "generated_email" not in st.session_state:
    st.session_state.generated_email = ""
if "history" not in st.session_state:
    st.session_state.history = []


def generate_email(
    api_key: str,
    prompt: str,
    recipient: str,
    sender: str,
    tone: str,
    length: str,
    language: str,
    extra_context: str,
) -> str:
    """Calls Gemini 2.5 Flash to draft a structured email."""
    client = genai.Client(api_key=api_key)

    system_instruction = (
        "You are an expert executive communication assistant. "
        "Write clear, natural, ready-to-send emails tailored to the user's instructions. "
        "Always start with 'Subject: <concise subject line>' followed by a blank line and the email body. "
        "Do not include meta commentary or placeholders unless essential."
    )

    user_content = f"""
Draft an email based on the details below:
- Main Purpose / Prompt: {prompt}
- Recipient: {recipient if recipient.strip() else "Not specified"}
- Sender Name: {sender if sender.strip() else "Not specified"}
- Tone: {tone}
- Length: {length}
- Language: {language}
- Additional Context / Key Points: {extra_context if extra_context.strip() else "None"}
""".strip()

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=user_content,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.7,
        ),
    )
    return response.text.strip()


# --- Sidebar: Configuration & Settings ---
with st.sidebar:
    st.header("⚙️ Email Settings")

    env_api_key = os.getenv("GEMINI_API_KEY", "")
    api_key = st.text_input(
        "Gemini API Key",
        value=env_api_key,
        type="password",
        help="Loaded automatically from .env, or paste a key here for this session.",
    )

    tone = st.selectbox(
        "Tone",
        ["Professional", "Friendly", "Formal", "Persuasive", "Concise", "Apologetic"],
        index=0,
    )

    length = st.select_slider(
        "Email Length",
        options=["Short", "Medium", "Detailed"],
        value="Medium",
    )

    language = st.selectbox(
        "Language",
        ["English", "Hindi", "Hinglish", "Spanish", "French", "German"],
        index=0,
    )

    st.divider()
    if st.session_state.history:
        st.subheader("🕘 Recent Drafts")
        for idx, item in enumerate(reversed(st.session_state.history[-5:]), start=1):
            with st.expander(f"Draft #{len(st.session_state.history) - idx + 1}: {item['prompt'][:30]}..."):
                st.text(item["email"])


# --- Main UI ---
st.title("✉️ AI Email Generator")
st.caption("Describe the email you need, pick a tone, and generate a ready-to-send draft.")

col_input, col_output = st.columns([1, 1], gap="large")

with col_input:
    st.subheader("1. Email Details")

    with st.form("email_form"):
        recipient = st.text_input(
            "Recipient (optional)",
            placeholder="e.g., Hiring Manager, Priya Sharma, Project Team",
        )
        sender = st.text_input(
            "Your Name (optional)",
            placeholder="e.g., Alex",
        )
        prompt = st.text_area(
            "What should this email be about? *",
            placeholder="e.g., Follow up on last Tuesday's interview for the Data Analyst role and express continued interest.",
            height=140,
        )
        extra_context = st.text_area(
            "Key Points / Constraints (optional)",
            placeholder="e.g., Mention the SQL case study, keep it under 120 words, ask about next steps.",
            height=90,
        )

        submitted = st.form_submit_button("✨ Generate Email", use_container_width=True, type="primary")

    if submitted:
        if not api_key:
            st.error("Please add your Gemini API key in the `.env` file or the sidebar.")
        elif not prompt.strip():
            st.warning("Please enter what the email should be about.")
        else:
            with st.spinner("Drafting your email..."):
                try:
                    draft = generate_email(
                        api_key=api_key,
                        prompt=prompt,
                        recipient=recipient,
                        sender=sender,
                        tone=tone,
                        length=length,
                        language=language,
                        extra_context=extra_context,
                    )
                    st.session_state.generated_email = draft
                    st.session_state.history.append({"prompt": prompt, "email": draft})
                except Exception as e:
                    st.error(f"Failed to generate email: {e}")

with col_output:
    st.subheader("2. Generated Draft")

    if st.session_state.generated_email:
        edited_email = st.text_area(
            "Review & Edit",
            value=st.session_state.generated_email,
            height=340,
        )

        action_col1, action_col2 = st.columns(2)
        with action_col1:
            st.download_button(
                label="⬇️ Download as .txt",
                data=edited_email,
                file_name="generated_email.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with action_col2:
            if st.button("🗑️ Clear Draft", use_container_width=True):
                st.session_state.generated_email = ""
                st.rerun()

        with st.expander("📋 One-Click Copy View"):
            st.code(edited_email, language=None)
    else:
        st.info("Fill in the email details on the left and click **Generate Email** to see your draft here.")