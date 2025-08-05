import streamlit as st
from typing import Optional, TypedDict
import os
from groq import Groq
from langgraph.graph import StateGraph, END

class ProspectMessageState(TypedDict):
    prospect_name: Optional[str]
    designation: Optional[str]
    company: Optional[str]
    industry: Optional[str]
    prospect_background: str
    final_message: Optional[str]

GROQ_API_KEY = st.secrets["GROQ_API_KEY"]    

client = Groq(api_key=GROQ_API_KEY)


def groq_llm(prompt: str, model: str = "llama3-8b-8192", temperature: float = 0.3) -> str:
    """Generate text using Groq API"""
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
    )
    return response.choices[0].message.content.strip()

def summarizer(text: str) -> str:
    """Summarize long backgrounds into key points"""
    if not text or not isinstance(text, str):
        return "No content to summarize."

    truncated_text = text[:4000]
    prompt = f"""
Create 3 concise bullet points from this background text. Focus on key professional highlights and achievements:

{truncated_text}

Bullet points:
-"""
    try:
        return groq_llm(prompt).strip()
    except Exception as e:
        print(f"Summarization error: {e}")
        return "Background summary unavailable"



def summarize_backgrounds(state: ProspectMessageState) -> ProspectMessageState:
    """Node to summarize prospect and user backgrounds"""
    return {
        **state,
        "prospect_background": summarizer(state["prospect_background"]),
        # "my_background": summarizer(state["my_background"])
    }

import re

def extract_name_from_background(background: str) -> str:
    if not background:
        return "there"
    # Take first two capitalized words as name
    match = re.findall(r'\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)?', background)
    if match:
        return match[0]
    return "there"
def generate_message(state: ProspectMessageState) -> ProspectMessageState:
    """Node to generate LinkedIn message with event context"""
    extracted_name = extract_name_from_background(state['prospect_background'])
    prospect_first_name = extracted_name.split()[0] if extracted_name != "Unknown Prospect" else "there"
    my_name="Kunwar"
    prompt = f"""
IMPORTANT: Output ONLY the message itself. 
Do NOT include explanations, labels, or introductions.

Write a LinkedIn connection note (MAX 3 LINES, under 300 characters).  
Tone: professional, conversational, concise.

MANDATORY RULES:
1. Start with: "Hi {{first_name}},"
2. Use a dynamic opener (randomly vary among these):
   - "Noticed your..."
   - "Saw your..."
   - "I noticed your..."
   - "Your leadership in..."
   - "Came across your work on..."
   - "I’ve been following your..."
   - "It’s clear from your role in..."
3. Keep the prospect reference to Only **ONE key highlight** from: {state['prospect_background']} in short phrase.  
4. After referencing the prospect, weave in MY BACKGROUND using one of these action-driven formats:

   - "I focus on IAM and enterprise security in similar ecosystems."
   - "I specialize in securing digital systems in {state['industry'].lower()}."
   - "My focus is on driving digital transformation and security resilience."
   - "I work on IAM and security solutions in similar digital ecosystems."
   - "I focus on IAM and securing tech environments in similar transformations."
   - "I’m focused on optimizing IT systems and enabling growth through enterprise security."

   (Choose dynamically based on context.)
5. Pivot into my current focus areas: IAM, enterprise security, automation, or digital transformation.  
6. Follow this cadence: Prospect reference → My background → Invitation to connect7. End with a short, professional invitation to connect. Examples:
   - "Thought it’d be great to connect."
   - "Would love to connect."
   - "It would be great to connect."
   - "Would be glad to connect."
8. Sign off with: "Best, {my_name}" (must include my_name).
9. ABSOLUTELY FORBIDDEN words: exploring, interested, learning, no easy feat, impressive, noteworthy, remarkable, fascinating, admiring, inspiring, no small feat, no easy task, stood out.

EXAMPLE STRUCTURE (do not alter format):

Hi Praveen,
Saw your leadership in IT security at Ujjivan Small Finance Bank, especially with your focus on security operations and compliance. I specialize in securing digital systems in the financial services sector and would love to connect and share insights.
Best,
Kunwar

Hi Dr. Syed,
I saw your role as a Cyber Security Specialist at BSNL and your experience in information technology. I work on IAM and security solutions in similar digital ecosystems. Would love to connect and exchange insights.
Best,
Kunwar

Hi Uma,
I saw your leadership in Cybersecurity GRC at IDFC Bank and your expertise in bridging security with business goals. I focus on IAM and enterprise security. Would love to connect and exchange insights.
Best,
Kunwar

Hi Smitesh,
I saw your leadership in cybersecurity at Tata Digital, especially in securing large-scale digital ecosystems. I focus on IAM and enterprise security in similar high-visibility environments. Would love to connect and exchange insights.
Best,
Kunwar

Hi Shaju,
I saw your leadership in enterprise architecture and cybersecurity, especially with cloud transformation initiatives at UTI Mutual Fund. My focus is also on driving digital transformation and security resilience. I'd love to connect and exchange insights.
Best,
Kunwar

Hi Rishabh,
Saw your work at Siyaram Silk Mills, driving IT strategy and transformation.
I focus on IAM and securing tech environments in similar projects. Would love to connect and share insights.
Best,
Kunwar

Hi Dr. Maruti,
I noticed your leadership in driving eMobility and clean energy innovation, particularly in automotive technologies and EV systems. I focus on IAM and enterprise security in similar ecosystems and would love to connect and share insights!
Best,
Kunwar

Hi Anwar,
I noticed your leadership in driving IT infrastructure and cloud transformation initiatives at ThermoFisher. I focus on IAM and enterprise security in similar multi-country, tech-driven ecosystems, where cross-team alignment is key. Would love to connect and share insights!
Best,
Kunwar

Hi Ravi,
I see your extensive experience in cybersecurity, especially with cloud technologies and risk management. I specialize in IAM and enterprise security, focusing on creating integrated, secure environments. It would be great to connect and share insights.
Best,
Kunwar

Hi Palanidurai,
Your experience in driving digital transformation and managing IT functions resonates with my focus on optimizing IT systems and enabling growth through enterprise security. Let’s connect and exchange insights on evolving IT strategies!
Best,
Kunwar

Hi Siddhesh,
I see your leadership in IT infrastructure and security at Hamilton Housewares, especially around securing networks and IT operations. I focus on IAM and securing tech environments in similar domains. Would love to connect and exchange insights.
Best,
Kunwar

Hi Jitendra,
I see your leadership in digital transformation at Landmark Group and Metro Brands, especially with SAP. My focus is on IAM and securing tech environments in similar transformations. Would love to connect and share insights.
Best,
Kunwar

Now create for:
Prospect: {state['prospect_name']} ({state['designation']} at {state['company']})
Industry: {state['industry']}
Key Highlight: {state['prospect_background']}
My Background (contextual IAM + enterprise security expertise)

Message (STRICTLY 2–3 LINES, under 300 characters):
Hi {{first_name}},"""
    
    try:
        response = groq_llm(prompt, temperature=0.7)
        # Clean response
        message = response.strip()
        unwanted_starts = [
            "Here is a LinkedIn connection message",
            "Here’s a LinkedIn message",
            "LinkedIn connection message:",
            "Message:",
            "Output:"
        ]
        for phrase in unwanted_starts:
            if message.lower().startswith(phrase.lower()):
                message = message.split("\n", 1)[-1].strip()

        # Ensure connection note is present# - DO NOT chain multiple achievements or roles.

        # connection_phrases = ["look forward", "would be great", "hope to connect", "love to connect", "looking forward"]
        # if not any(phrase in message.lower() for phrase in connection_phrases):
        #     # Add connection note if missing
        #     message += "\nI'll be there too & looking forward to catching up with you at the event."
            
        # if message.count(f"Best, {my_name}") > 1:
        #     parts = message.split(f"Best, {my_name}")
        #     message = parts[0].strip() + f"\n\nBest, {my_name}"
        # if "Glad to be connected" not in message:
        #     lines = message.split("\n")
        #     if len(lines) > 1:
        #         lines.insert(1, "Glad to be connected.")
        #     else:
        #         message = f"{lines[0]}\nGlad to be connected."
        #     message = "\n".join(lines)

# Strip forbidden flattery words if the model sneaks them in
        for word in ["exploring", "interested", "learning", "impressive", "noteworthy", "remarkable", 
             "fascinating", "admiring", "inspiring", "no small feat", "no easy task", "stood out"]:
            message = re.sub(rf"\b{word}\b", "", message, flags=re.IGNORECASE).strip()


        return {**state, "final_message": message}
    except Exception as e:
        print(f"Message generation failed: {e}")
        return {**state, "final_message": "Failed to generate message"}
# =====================
# Build LangGraph Workflow
# =====================
workflow = StateGraph(ProspectMessageState)
workflow.add_node("summarize_backgrounds", summarize_backgrounds)
workflow.add_node("generate_message", generate_message)
workflow.set_entry_point("summarize_backgrounds")
workflow.add_edge("summarize_backgrounds", "generate_message")
workflow.add_edge("generate_message", END)
graph1 = workflow.compile()

# =====================
# Streamlit UI
# =====================
st.set_page_config(page_title="LinkedIn Message Generator", layout="centered")
st.title(" First Level Msgs for Inspirit")

with st.form("prospect_form"):
    prospect_name = st.text_input("Prospect Name", "")
    designation =""
    company = ""
    industry =""
    prospect_background = st.text_area("Prospect Background", "Prospect professional background goes here...")

    submitted = st.form_submit_button("Generate Message")

if submitted:
    with st.spinner("Generating message..."):
        initial_state: ProspectMessageState = {
            "prospect_name": prospect_name,
            "designation": designation,
            "company": company,
            "industry": industry,
            "prospect_background": prospect_background,

        }
        result = graph1.invoke(initial_state)

    st.success(" Message Generated!")
    st.text_area("Final LinkedIn Message", result["final_message"], height=200, key="final_msg")

    # Copy button using JavaScript
    copy_code = f"""
    <script>
    function copyToClipboard() {{
        var text = `{result['final_message']}`;
        navigator.clipboard.writeText(text).then(() => {{
            alert("Message copied to clipboard!");
        }});
    }}
    </script>
    <button onclick="copyToClipboard()"> Copy Message</button>
    """

    st.components.v1.html(copy_code, height=50)
