# StudyMate – Class 8 Science AI Test Checker

A Streamlit prototype that uses an LLM (via the Groq API) to evaluate Class 8 Science student answers against a supplied chapter text. The AI proposes a score and detailed feedback, and a teacher can review and override the marks.

## Features

- **Chapter-grounded grading**: the model is instructed to use only the chapter content you provide as its source of truth.
- **Partial marking**: marks are split into logical sub-points, in 0.5-mark increments.
- **Structured output**: results are returned as JSON and validated with Pydantic (`score`, `rubric_breakdown`, `correct_points`, `missing_or_incorrect`, `student_feedback`).
- **Score validation**: rejects scores outside `0..max_marks` or not in 0.5 steps.
- **Teacher override**: adjust the final marks for any evaluation and inspect the raw JSON log.
- **Session history**: all evaluations in the current session are listed with question, answer, final marks and breakdown.
- **Flexible chapter input**: upload a `.txt` file or paste text (a sample microorganisms passage is pre-filled).

## Tech Stack

- Python 3.10+
- [Streamlit](https://streamlit.io/)
- [OpenAI Python SDK](https://github.com/openai/openai-python) (used against Groq's OpenAI-compatible endpoint)
- [Pydantic](https://docs.pydantic.dev/)
- [python-dotenv](https://github.com/theskumar/python-dotenv)

## Project Structure

```
.
├── studyMate.py      # Entire application (UI + evaluation logic)
├── .env              # Your API key and optional model override (not committed)
└── README.md
```

## Setup

1. **Clone the repository and enter it**

   ```bash
   git clone <your-repo-url>
   cd <your-repo-folder>
   ```

2. **Create a virtual environment (recommended)**

   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**

   ```bash
   pip install streamlit openai pydantic python-dotenv
   ```

4. **Configure environment variables**

   Create a `.env` file in the project root:

   ```env
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=openai/gpt-oss-120b
   ```

   `GROQ_MODEL` is optional and defaults to `openai/gpt-oss-120b`. Get an API key from the [Groq Console](https://console.groq.com/).

5. **Run the app**

   ```bash
   streamlit run studyMate.py
   ```

## Usage

1. In the sidebar, confirm the Groq API key and model (auto-loaded from `.env`).
2. Upload the chapter as a `.txt` file, or paste the text.
3. Enter the **question**, **maximum marks** and the **student's answer**.
4. Click **Check Answer**.
5. Review the AI suggested score, rubric breakdown, correct points, missing/incorrect points and student feedback.
6. Open **Teacher Override & JSON Log** to set the final marks.
7. Past evaluations appear under **Previous Evaluations**. Use **Clear Review History** in the sidebar to reset.

## How It Works

1. `evaluate_answer()` builds a system prompt containing strict grading rules plus the `EvaluationResult` JSON schema, and a user prompt containing the chapter, question, max marks and student answer.
2. The request is sent to Groq's OpenAI-compatible endpoint (`https://api.groq.com/openai/v1`) with `response_format={"type": "json_object"}`, a 90 s timeout and 2 retries.
3. `extract_json_text()` strips markdown code fences or surrounding text to isolate the JSON.
4. The JSON is validated into an `EvaluationResult`, and the score range and 0.5-increment checks are enforced.
5. The result is stored in `st.session_state.history` and rendered in the UI.

## Limitations

- History is stored in Streamlit session state only; it is lost on refresh or restart.
- Accuracy depends on the chosen model and the quality of the chapter text supplied.
- Only plain-text (`.txt`) chapter uploads are supported.
- Teacher overrides are kept in memory and are not exported.
- Evaluations that fail validation (invalid JSON, out-of-range or non-0.5 scores) show an error and are not saved; resubmitting may succeed.

## Ideas for Future Work

- Export results to CSV/PDF
- Persistent storage (database)
- PDF chapter uploads
- Batch grading of multiple students
- Automatic rounding of scores instead of rejecting them

## Security Note

Never commit your `.env` file or API key. Add `.env` to `.gitignore`.
