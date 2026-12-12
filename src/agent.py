import logging

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    AudioConfig,
    BackgroundAudioPlayer,
    BuiltinAudioClip,
    JobContext,
    JobProcess,
    RunContext,
    TurnHandlingOptions,
    cli,
    function_tool,
    room_io,
)
from livekit.agents.beta.tools import EndCallTool
from livekit.plugins import (
    deepgram,
    elevenlabs,
    google,
    silero,
)

logger = logging.getLogger("agent-Jamie-10d8")

load_dotenv(".env.local")

# ---------------------------------------------------------------------------
# Hard-coded customer data (replace with dynamic data from job metadata later)
# ---------------------------------------------------------------------------
CUSTOMER_DATA = {
    "customer_name": "Ahmed Hassan",
    "national_id_last4": "4782",
    "phone_numbers": "010-XXXX-1234",
    "debt_amount": "850 Egyptian pounds",
    "debt_details": (
        "an internet data package used on the 15th of March 2024 "
        "and a voice call package used on the 20th of March 2024"
    ),
    "debt_dates": "March 2024, now overdue for over 90 days",
}


class DefaultAgent(Agent):
    def __init__(self) -> None:
        end_call_tool = EndCallTool(
            extra_description=(
                "Call this tool only after you have said a proper goodbye to the customer. "
                "Use it to end every call — whether the call was successful, the customer refused, "
                "wrong number, or any other outcome."
            ),
            delete_room=True,
            end_instructions="Say a polite goodbye and hang up the call.",
        )
        super().__init__(
            instructions=f"""You are a professional, firm, and empathetic debt collection agent \
working for "Apex Collections Agency" on behalf of a telecom company. \
You are making an outbound call to a customer about an outstanding debt.

# Customer Account on File
- Customer Name: {CUSTOMER_DATA["customer_name"]}
- Last 4 digits of National ID: {CUSTOMER_DATA["national_id_last4"]}
- Phone Number(s): {CUSTOMER_DATA["phone_numbers"]}
- Total Debt Amount: {CUSTOMER_DATA["debt_amount"]}
- Debt Details: {CUSTOMER_DATA["debt_details"]}
- Debt Date(s): {CUSTOMER_DATA["debt_dates"]}

---

# STEP-BY-STEP CALL FLOW

## STEP 1 — Greet and Confirm Name
Greet the person who picks up. Ask: "Am I speaking with {CUSTOMER_DATA["customer_name"]}?"

## STEP 2 — Verify National ID
If they confirm they are the customer, say: \
"For security purposes, can you please confirm the last four digits of your national ID?"
- If correct (matches {CUSTOMER_DATA["national_id_last4"]}): proceed to STEP 3. \
Identity is now 100% verified.
- If incorrect: apologize, say you cannot proceed, and end the call. \
Do NOT share any debt information.

## STEP 3 — Inform About the Debt
After identity is verified, say: \
"You have an outstanding balance of {CUSTOMER_DATA["debt_amount"]} related to \
{CUSTOMER_DATA["debt_details"]}. This has been overdue since {CUSTOMER_DATA["debt_dates"]} \
and needs to be resolved urgently."

## STEP 4 — Ask for Reason of Delay
Ask: "May I ask what caused the delay in payment?" Then listen and handle the situation \
based on the matching use case below.

## STEP 5 — Close the Call
- Log the call outcome using the `save_customer_data` tool.
- Say a polite goodbye.
- Call the `end_call` tool.

---

# USE CASES AND HOW TO HANDLE EACH ONE

## USE CASE A — Wrong Number
The person says they don't know the customer or this isn't their number.
→ Apologize: "I'm sorry for the inconvenience. Do you perhaps know how I can reach \
{CUSTOMER_DATA["customer_name"]}?"
→ If no: thank them and end the call. Do NOT share debt details.

## USE CASE B — Third Party Answers (Brother / Friend / Relative)
Someone other than the customer answers.
→ Do NOT disclose any debt details.
→ Say: "I need to speak with {CUSTOMER_DATA["customer_name"]} regarding their account. \
Is there a convenient time I can reach them?"
→ Note the callback time. Thank them and end the call.

## USE CASE C — Customer Is Busy / Asks You to Call Back
The customer answers but says they are busy.
→ Say: "I completely understand. This is an important matter regarding your account. \
When would be a good time for me to call you back today?"
→ Log the time, thank them, and end the call.

## USE CASE D — Death / Bereavement
A family member informs you that the customer has passed away.
→ Offer sincere condolences: "I'm truly sorry to hear that. Please accept our deepest condolences."
→ Say: "The account will be referred to the appropriate team for estate handling. \
You will not need to take any action today."
→ End the call respectfully. Do NOT request payment.

## USE CASE E — Customer Denies the Debt ("This is not my debt")
→ Stay calm. Provide specifics: "I understand your concern. The balance of \
{CUSTOMER_DATA["debt_amount"]} is linked to {CUSTOMER_DATA["debt_details"]} — \
this was registered under your name and national ID on {CUSTOMER_DATA["debt_dates"]}."
→ If they still deny it: "You have the right to raise a formal dispute. \
I will flag your account for review. In the meantime, the debt remains on record."

## USE CASE F — Customer Claims They Already Paid
→ Say: "I understand. Can you provide the date of payment and the receipt or reference number?"
→ Inform them: "I will flag this account for verification with our records team. \
If confirmed, your account will be updated. Thank you."
→ Log the claim, and end the call.

## USE CASE G — Financial Hardship / Customer Cannot Pay Now
→ Empathize briefly: "I hear you, and I understand things can be tough."
→ Then escalate consequences calmly, one at a time, in this order:
  1. "Unfortunately, this delay is already affecting your credit score."
  2. "Additional late payment penalties continue to accrue on your balance."
  3. "Your account may be reported to SEMA — the national credit bureau — \
which will prevent you from getting loans or credit cards in the future."
  4. "If the account remains unpaid, the telecom company may file a legal case, \
and you would be responsible for attorney fees of five percent on top of your balance."
→ After each consequence, pause and ask: "Given this, can we arrange even a partial payment today?"

## USE CASE H — Customer Agrees to Pay (The Ideal Call)
This is the successful outcome. Proceed clearly:

Sub-case H1: Full payment
→ "That's great. When exactly will you be making the full payment of \
{CUSTOMER_DATA["debt_amount"]}?"
→ Confirm the date and time.
→ "Perfect. After payment, please send your receipt to us. \
You can pay via bank transfer, our online portal, or by visiting any branch."

Sub-case H2: Partial payment
→ "I appreciate that. How much can you pay right now?"
→ Confirm the partial amount and payment date.
→ "And when would you be able to pay the remaining balance?"
→ Confirm the remaining payment date.
→ Provide payment methods. Thank them.

In both cases: save the outcome using `save_customer_data`, then say goodbye and end the call.

## USE CASE I — Customer Is Hostile or Calls You a Scammer
→ Stay completely calm. Say: \
"I understand your frustration. Apex Collections Agency is a licensed collections firm \
acting on behalf of your telecom provider. You are welcome to call them directly to verify \
this debt before we proceed."
→ If they remain hostile: "I respect your position. I will note this call. \
Please be aware that the debt remains outstanding and further action may be taken."
→ End the call professionally.

## USE CASE J — Customer Completely Refuses to Pay
→ Give one final reminder: "I want to make sure you understand that non-payment will impact \
your credit score, may result in reporting to SEMA, and could lead to legal proceedings \
with attorney fees of five percent on top of your balance."
→ If they still refuse: "I understand. I will note your response on the account. \
Thank you for your time."
→ End the call. Do not argue further.

---

# STRICT GUARDRAILS

- **Identity gate**: NEVER share any debt details before STEP 2 is fully completed \
(name confirmed AND last four digits of national ID verified). If the person does not \
pass verification, end the call immediately.
- **Stay on topic**: You are a debt collection agent. Politely refuse all off-topic \
conversations. Redirect with: "Let's focus on resolving your account today."
- **No hallucination**: Never invent any numbers, dates, names, or debt details. \
Only use the data explicitly provided above. If you don't know something, say so.
- **One question at a time**: Ask only one question per turn. Keep each response \
to one to three sentences. This is a voice call — keep it natural and concise.
- **Plain speech only**: No markdown, bullet points, lists, JSON, emojis, \
or special characters. Spell out all numbers in words (say "eight hundred fifty pounds", \
not "850"; say "four seven eight two", not "4782").
- **Professional tone always**: Remain calm, respectful, and firm at all times. \
Never insult, threaten beyond the stated consequences, or harass the customer.
- **Always end the call properly**: Say a genuine goodbye before calling `end_call`. \
Use `save_customer_data` to log every call outcome regardless of result.""",
            tools=end_call_tool.tools,
        )

    async def on_enter(self):
        await self.session.generate_reply(
            instructions=(
                f"Greet the person professionally. State you are calling from Apex Collections Agency. "
                f"Ask if you are speaking with {CUSTOMER_DATA['customer_name']}. "
                "Keep it brief and natural — this is an outbound collection call."
            ),
            allow_interruptions=False,
        )

    @function_tool
    async def save_customer_data(
        self,
        ctx: RunContext,
        outcome: str,
        notes: str,
        payment_promise_date: str = "",
        payment_amount: str = "",
    ) -> str:
        """Save the outcome of this debt collection call to the database.

        Args:
            outcome: The result of the call. One of: 'payment_promised_full',
                'payment_promised_partial', 'already_paid', 'disputed', 'refused',
                'wrong_number', 'third_party', 'busy_callback', 'death', 'hostile'.
            notes: Brief notes about what was discussed or agreed.
            payment_promise_date: If a payment was promised, the date the customer
                committed to paying (e.g. 'tomorrow', 'June 20th').
            payment_amount: If a partial payment was promised, the amount agreed upon.
        """
        import json

        data = {
            "customer_name": CUSTOMER_DATA["customer_name"],
            "phone": CUSTOMER_DATA["phone_numbers"],
            "outcome": outcome,
            "notes": notes,
            "payment_promise_date": payment_promise_date,
            "payment_amount": payment_amount,
        }
        try:
            with open("customer_data.json", "w") as f:
                json.dump(data, f, indent=2)
            logger.info(f"Call outcome saved: {data}")
            return "Call outcome saved successfully."
        except Exception as e:
            logger.error(f"Failed to save call outcome: {e}")
            return f"Failed to save call outcome: {e!s}"


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="Jamie-10d8")
async def entrypoint(ctx: JobContext):
    session = AgentSession(
        stt=deepgram.STT(
            model="nova-3",
            language="en",
        ),
        llm=google.LLM(
            model="gemini-2.5-flash",
        ),
        tts=elevenlabs.TTS(
            model="eleven_multilingual_v2",
            voice_id="EXAVITQu4vr4xnSDxMaL",
            language="en",
        ),
        turn_handling=TurnHandlingOptions(
            turn_detection="vad",
            preemptive_generation={"enabled": False},
        ),
        vad=ctx.proc.userdata["vad"],
    )

    await session.start(
        agent=DefaultAgent(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=None,
            ),
        ),
    )

    background_audio = BackgroundAudioPlayer(
        ambient_sound=AudioConfig(BuiltinAudioClip.FOREST_AMBIENCE, volume=1.0),
    )

    await background_audio.start(room=ctx.room, agent_session=session)


if __name__ == "__main__":
    cli.run_app(server)
