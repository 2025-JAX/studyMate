
import os
import re

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError




load_dotenv()

GROQ_BASE_URL = "https://api.groq.com/openai/v1"

DEFAULT_GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)

DEFAULT_API_KEY = os.getenv(
    "GROQ_API_KEY",
    ""
).strip()


# ==========================================
# 2. EVALUATION OUTPUT STRUCTURE
# ==========================================

class EvaluationResult(BaseModel):

    score: float = Field(
        description="Marks awarded out of maximum marks"
    )

    rubric_breakdown: list[str] = Field(
        description="Marks awarded for each evaluation point"
    )

    correct_points: list[str] = Field(
        description="Key points correctly answered by student"
    )

    missing_or_incorrect: list[str] = Field(
        description="Missing, incomplete or scientifically incorrect points"
    )

    student_feedback: str = Field(
        description="Simple constructive feedback for Class 8 student"
    )



def extract_json_text(raw):

    text = raw.strip()

    fenced = re.search(
        r"```(?:json)?\s*(.*?)\s*```",
        text,
        flags=re.DOTALL | re.IGNORECASE
    )

    if fenced:
        return fenced.group(1).strip()

    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]

    return text




def evaluate_answer(
    api_key,
    model_name,
    chapter_text,
    question,
    max_marks,
    student_answer
):

    client = OpenAI(
        api_key=api_key.strip(),
        base_url=GROQ_BASE_URL,
        timeout=90.0,
        max_retries=2
    )

    schema = EvaluationResult.model_json_schema()

    system_prompt = f"""
You are a fair and experienced Class 8 Science teacher.

Your task is to evaluate student answers accurately.

STRICT EVALUATION RULES:

1. Use ONLY the provided chapter content
   as your source of truth.

2. Do not invent facts or introduce unrelated
   scientific concepts.

3. Understand the meaning of the student's answer.
   Do not depend only on keyword matching.

4. Divide maximum marks into logical sub-points.

5. Award partial marks for partially correct answers.

6. Deduct marks for missing or incorrect information.

7. Do not award full marks if important points
   are missing.

8. Score must be between 0 and maximum marks.

9. Use 0.5 mark increments where appropriate.

10. Keep feedback simple and understandable
    for a Class 8 student.

11. Be fair and consistent while evaluating.

12. Return ONLY a valid JSON object.

JSON STRUCTURE:

{schema}
"""

    user_prompt = f"""
CHAPTER CONTENT:

{chapter_text}


QUESTION:

{question}


MAXIMUM MARKS:

{max_marks}


STUDENT ANSWER:

{student_answer}


Evaluate the student's answer using only the
provided chapter content.
"""

    response = client.chat.completions.create(

        model=model_name.strip(),

        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],

        response_format={
            "type": "json_object"
        }
    )

    raw_content = response.choices[0].message.content

    if not raw_content:
        raise ValueError("AI returned an empty response.")

    cleaned_json = extract_json_text(raw_content)

    evaluation = EvaluationResult.model_validate_json(
        cleaned_json
    )

    # Validate and restrict marks

    if not 0 <= evaluation.score <= max_marks:
        raise ValueError(
            "AI returned marks outside the permitted range."
        )

    if not evaluation.score * 2 == round(evaluation.score * 2):
        raise ValueError(
            "AI returned marks that are not in 0.5 increments."
        )

    return evaluation, cleaned_json




st.set_page_config(
    page_title="Class 8 Science - AI Test Checker",
    page_icon="📚",
    layout="wide"
)

st.title(
    "Class 8 Science - AI Test Evaluation Prototype"
)

st.caption(
    "AI-powered answer evaluation with teacher review."
)


# ==========================================
# 6. SESSION HISTORY
# ==========================================

if "history" not in st.session_state:
    st.session_state.history = []

if "next_id" not in st.session_state:
    st.session_state.next_id = 1




with st.sidebar:

    st.header("1. Setup & Chapter Context")

    api_key = st.text_input(
        "Groq API Key",
        value=DEFAULT_API_KEY,
        type="password",
        help="Loaded automatically from .env"
    )

    model_name = st.text_input(
        "Groq Model",
        value=DEFAULT_GROQ_MODEL
    )

    uploaded_file = st.file_uploader(
        "Upload Chapter 2 (.txt)",
        type=["txt"]
    )

    default_sample = """
Microorganisms are living organisms too small
to be seen with the unaided eye.

They are classified into four major groups:
bacteria, fungi, protozoa, and some algae.

Viruses are also microscopic, reproducing only
inside the cells of a host organism.

Friendly microorganisms are used in making curd
(Lactobacillus) and bread (yeast), cleaning the
environment by decomposing organic waste,
preparing antibiotics, and fixing atmospheric
nitrogen (Rhizobium) to increase soil fertility.

Harmful microorganisms cause diseases in humans,
animals, and plants, and spoil food.
"""

    if uploaded_file is not None:

        chapter_text = uploaded_file.getvalue().decode(
            "utf-8",
            errors="ignore"
        )

    else:

        chapter_text = st.text_area(
            "Paste Chapter 2 Text",
            value=default_sample,
            height=300
        )

    if st.button(
        "Clear Review History",
        use_container_width=True
    ):

        st.session_state.history = []
        st.session_state.next_id = 1
        st.rerun()



col_left, col_right = st.columns(
    [1, 1],
    gap="large"
)




with col_left:

    st.subheader("2. Enter Question & Student Answer")

    with st.form("grading_form"):

        question = st.text_area(
            "Question",
            value=(
                "What are the four major groups of "
                "microorganisms? Name two ways friendly "
                "microorganisms help us."
            ),
            height=100
        )

        max_marks = st.number_input(
            "Max Marks",
            min_value=1.0,
            max_value=20.0,
            value=4.0,
            step=0.5
        )

        student_answer = st.text_area(
            "Student's Answer",
            value=(
                "The four groups are bacteria, fungi, "
                "protozoa and viruses. Friendly microorganisms "
                "help in making curd and fixing nitrogen in soil."
            ),
            height=160
        )

        submitted = st.form_submit_button(
            "Check Answer",
            use_container_width=True
        )




    if submitted:

        if not chapter_text.strip():

            st.warning("Please provide chapter content.")

        elif not question.strip():

            st.warning("Please enter a question.")

        elif not student_answer.strip():

            st.warning("Please enter the student's answer.")

        elif not api_key.strip():

            st.warning("Please enter your Groq API key.")

        elif not model_name.strip():

            st.warning("Please enter a Groq model name.")

        else:

            with st.spinner(
                "AI is evaluating the student's answer..."
            ):

                try:

                    evaluation, raw_json = evaluate_answer(

                        api_key=api_key,

                        model_name=model_name,

                        chapter_text=chapter_text,

                        question=question,

                        max_marks=float(max_marks),

                        student_answer=student_answer
                    )

                    item_id = st.session_state.next_id

                    history_item = {

                        "id": item_id,

                        "question": question,

                        "max_marks": float(max_marks),

                        "student_answer": student_answer,

                        "evaluation": evaluation.model_dump(),

                        "final_score": evaluation.score,

                        "raw_json": raw_json
                    }

                    st.session_state.history.insert(
                        0,
                        history_item
                    )

                    st.session_state.next_id += 1

                    st.rerun()

                except ValidationError as exc:

                    st.error(
                        "AI returned an invalid evaluation structure."
                    )

                    st.exception(exc)

                except Exception as exc:

                    st.error(
                        f"Evaluation failed: {type(exc).__name__}: {exc}"
                    )

                    st.exception(exc)


# ==========================================
# 11. EVALUATION RESULTS
# ==========================================

with col_right:

    st.subheader("3. Evaluation & Teacher Review")

    if not st.session_state.history:

        st.info(
            "Submit a question and answer to see "
            "the AI evaluation."
        )

    else:

        latest = st.session_state.history[0]

        ev = latest["evaluation"]

        st.metric(
            label="AI Suggested Score",
            value=(
                f"{ev['score']} / "
                f"{latest['max_marks']}"
            )
        )

        st.markdown("### Rubric Breakdown")

        for item in ev["rubric_breakdown"]:
            st.write(f"- {item}")

        st.markdown("### What is Correct")

        if ev["correct_points"]:

            for item in ev["correct_points"]:
                st.success(item)

        else:

            st.write("None identified.")

        st.markdown("### What is Missing or Incorrect")

        if ev["missing_or_incorrect"]:

            for item in ev["missing_or_incorrect"]:
                st.error(item)

        else:

            st.write("Nothing missing or incorrect.")

        st.markdown("### Feedback for Student")

        st.info(ev["student_feedback"])


        # ==================================
        # 12. TEACHER OVERRIDE
        # ==================================

        with st.expander("Teacher Override & JSON Log"):

            override_score = st.number_input(

                "Final Teacher Marks",

                min_value=0.0,

                max_value=float(latest["max_marks"]),

                value=float(latest["final_score"]),

                step=0.5,

                key=f"teacher_override_{latest['id']}"
            )

            latest["final_score"] = override_score

            st.json(latest)


# ==========================================
# 13. PREVIOUS EVALUATIONS
# ==========================================

if st.session_state.history:

    st.divider()

    st.subheader("4. Previous Evaluations")

    for item in st.session_state.history:

        with st.expander(
            f"Evaluation #{item['id']} - "
            f"{item['final_score']} / {item['max_marks']}"
        ):

            st.write(
                "Question:",
                item["question"]
            )

            st.write(
                "Student Answer:",
                item["student_answer"]
            )

            st.write(
                "Final Teacher Marks:",
                item["final_score"]
            )

            st.json(item["evaluation"])
