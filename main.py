# -*- coding: utf-8 -*-
"""
AI StudyBuddy — Web Application
================================
A Gradio-powered web app that helps students:
  1. Explain any topic in simple language
  2. Summarize study notes
  3. Generate a scored multiple-choice quiz
  4. Generate interactive flashcards

Run:
    python main.py
Then open  http://localhost:7860  in your browser.AQ.Ab8RN6IsCp0wWmn_rmahessSJ7bNoX9sxkmEdjxXSCjniHWVlQAQ.Ab8RN6IsCp0wWmn_rmahessSJ7bNoX9sxkmEdjxXSCjniHWVlQAQ.Ab8RN6IsCp0wWmn_rmahessSJ7bNoX9sxkmEdjxXSCjniHWVlQAQ.Ab8RN6IsCp0wWmn_rmahessSJ7bNoX9sxkmEdjxXSCjniHWVlQAQ.Ab8RN6IsCp0wWmn_rmahessSJ7bNoX9sxkmEdjxXSCjniHWVlQ
"""

import os
import sys

# ---------------------------------------------------------------------------
# Dependency check — give a clear message before crashing
# ---------------------------------------------------------------------------
try:
    import gradio as gr
    from gradio import themes
except ImportError:
    print(
        "\n[ERROR] Gradio is not installed.\n"
        "Run:  pip install gradio\n"
    )
    sys.exit(1)

from ai_engine import AIEngine, detect_provider, PROVIDER_MODELS, PROVIDER_GROQ

# ---------------------------------------------------------------------------
# Shared engine instance (created lazily so bad keys don't crash on import)
# ---------------------------------------------------------------------------
_engine: AIEngine | None = None


def _get_engine(api_key: str = "", model: str = "llama-3.3-70b-versatile") -> AIEngine:
    """Return (or create) the shared AIEngine, using the supplied key and model."""
    global _engine
    key = (api_key or "").strip() or os.getenv("GROQ_API_KEY")
    model = (model or "llama-3.3-70b-versatile").strip()
    _engine = AIEngine(api_key=key, model=model)
    return _engine


def update_model_dropdown(api_key: str):
    """Called whenever the API key changes — returns updated Dropdown + provider label."""
    key = (api_key or "").strip()
    if not key:
        models = PROVIDER_MODELS[PROVIDER_GROQ]
        label = ""
    else:
        provider = detect_provider(key)
        models = PROVIDER_MODELS[provider]
        label = f"🔍 Detected provider: **{provider.capitalize()}**"
    return gr.update(choices=models, value=models[0]), label


# ---------------------------------------------------------------------------
# Feature handlers  (each returns a plain string for Gradio Markdown/Textbox)
# ---------------------------------------------------------------------------

def explain_topic(topic: str, api_key: str, model: str):
    if not topic.strip():
        yield "⚠️  Please enter a topic."
        return
    try:
        engine = _get_engine(api_key, model)
        text = ""
        for chunk in engine.explain(topic.strip()):
            text += chunk
            yield text
    except ValueError:
        yield "⚠️  No API key found. Enter your Gemini API key in the sidebar."
    except Exception as exc:
        yield f"❌  Error: {exc}"


def summarize_notes(notes: str, api_key: str, model: str):
    if not notes.strip():
        yield "⚠️  Please paste your notes above."
        return
    try:
        engine = _get_engine(api_key, model)
        text = ""
        for chunk in engine.summarize(notes.strip()):
            text += chunk
            yield text
    except ValueError:
        yield "⚠️  No API key found. Enter your Gemini API key in the sidebar."
    except Exception as exc:
        yield f"❌  Error: {exc}"


def generate_quiz(content: str, count: int, api_key: str, model: str):
    """
    Yields (display_text, questions_state) tuples so Gradio streams progress.
    """
    if not content.strip():
        yield "⚠️  Please enter a topic or paste notes.", []
        return
    yield f"⏳  Generating {int(count)} question(s)… please wait.", []
    try:
        engine = _get_engine(api_key, model)
        questions = engine.generate_quiz(content.strip(), count=int(count))
        if not questions:
            yield "⚠️  Could not generate quiz. Try rephrasing the topic.", []
            return
        lines = [f"**Quiz — {len(questions)} question(s)**\n"]
        for i, q in enumerate(questions, 1):
            lines.append(f"**Q{i}. {q['question']}**")
            for letter in ("A", "B", "C", "D"):
                opt = q["options"].get(letter, "")
                if opt:
                    lines.append(f"&nbsp;&nbsp;&nbsp;{letter}) {opt}")
            lines.append("")
        yield "\n".join(lines), questions
    except ValueError:
        yield "⚠️  No API key found. Enter your Gemini API key in the sidebar.", []
    except Exception as exc:
        yield f"❌  Error: {exc}", []




def score_quiz(answers_raw: str, questions: list[dict]) -> str:
    """
    *answers_raw* is a comma-separated string of letters, e.g. "A,C,B,D,A"
    """
    if not questions:
        return "⚠️  Generate a quiz first."
    if not answers_raw.strip():
        return "⚠️  Enter your answers (comma-separated letters, e.g. A,B,C,D,A)."

    raw_list = [a.strip().upper() for a in answers_raw.split(",")]
    total = len(questions)
    score = 0
    lines = ["### Results\n"]

    for i, q in enumerate(questions):
        given = raw_list[i] if i < len(raw_list) else "—"
        correct = q["answer"].upper()
        correct_text = q["options"].get(correct, "")
        if given == correct:
            score += 1
            lines.append(f"**Q{i+1}** ✅  Your answer: **{given}** — Correct!")
        else:
            lines.append(
                f"**Q{i+1}** ❌  Your answer: **{given}** | "
                f"Correct: **{correct}**) {correct_text}"
            )

    pct = int(score / total * 100)
    if pct == 100:
        verdict = "🌟 Perfect score!"
    elif pct >= 70:
        verdict = "Well done — keep it up!"
    elif pct >= 40:
        verdict = "Good effort — review the missed topics."
    else:
        verdict = "Keep studying — you'll get there! 💪"

    lines.append(f"\n---\n**Score: {score}/{total} ({pct}%)** — {verdict}")
    return "\n".join(lines)


def generate_flashcards(content: str, count: int, api_key: str, model: str):
    """Yields (display_text, cards_state, index) tuples so Gradio streams progress."""
    if not content.strip():
        yield "⚠️  Please enter a topic or paste notes.", [], 0
        return
    yield f"⏳  Generating {int(count)} flashcard(s)… please wait.", [], 0
    try:
        engine = _get_engine(api_key, model)
        cards = engine.generate_flashcards(content.strip(), count=int(count))
        if not cards:
            yield "⚠️  Could not generate flashcards. Try rephrasing.", [], 0
            return
        front = cards[0]["front"]
        display = f"### Card 1 / {len(cards)}\n\n**{front}**\n\n*(Click \"Reveal Answer\" to see the back)*"
        yield display, cards, 0
    except ValueError:
        yield "⚠️  No API key found. Enter your Gemini API key in the sidebar.", [], 0
    except Exception as exc:
        yield f"❌  Error: {exc}", [], 0


def reveal_card(cards: list[dict], idx: int) -> str:
    if not cards:
        return "⚠️  Generate flashcards first."
    card = cards[idx]
    total = len(cards)
    return (
        f"### Card {idx + 1} / {total}\n\n"
        f"**FRONT:** {card['front']}\n\n"
        f"**BACK:** {card['back']}"
    )


def next_card(cards: list[dict], idx: int) -> tuple[str, int]:
    if not cards:
        return "⚠️  Generate flashcards first.", 0
    new_idx = (idx + 1) % len(cards)
    front = cards[new_idx]["front"]
    total = len(cards)
    display = (
        f"### Card {new_idx + 1} / {total}\n\n"
        f"**{front}**\n\n*(Click \"Reveal Answer\" to see the back)*"
    )
    return display, new_idx


def prev_card(cards: list[dict], idx: int) -> tuple[str, int]:
    if not cards:
        return "⚠️  Generate flashcards first.", 0
    new_idx = (idx - 1) % len(cards)
    front = cards[new_idx]["front"]
    total = len(cards)
    display = (
        f"### Card {new_idx + 1} / {total}\n\n"
        f"**{front}**\n\n*(Click \"Reveal Answer\" to see the back)*"
    )
    return display, new_idx


# ---------------------------------------------------------------------------
# Gradio UI — built entirely in Python
# ---------------------------------------------------------------------------

def build_ui() -> gr.Blocks:
    with gr.Blocks(
        title="AI StudyBuddy",
        theme=themes.Soft(
            primary_hue=themes.colors.blue,
            secondary_hue=themes.colors.indigo,
        ),
    ) as demo:

        # ── Header ──────────────────────────────────────────────────────────
        gr.Markdown(
            """
            # 🎓 AI StudyBuddy
            **Powered by Groq** — explain topics, summarize notes,
            take quizzes, and drill flashcards.
            """
        )

        # ── API Key + Model selector ─────────────────────────────────────────
        with gr.Accordion("🔑  Add API Key", open=True):
            api_key_box = gr.Textbox(
                label="API Key",
                placeholder="Paste your Groq / OpenAI / Anthropic / Google API key…",
                type="password",
                show_label=False,
            )
            provider_label = gr.Markdown("")

        _default_models = PROVIDER_MODELS[PROVIDER_GROQ]
        model_selector = gr.Dropdown(
            choices=_default_models,
            value=_default_models[0],
            label="🤖  Model",
            info="Model list updates automatically based on the API key you enter.",
        )

        for _event in (api_key_box.change, api_key_box.input):
            _event(
                fn=update_model_dropdown,
                inputs=api_key_box,
                outputs=[model_selector, provider_label],
            )

        gr.Markdown("---")

        # ── Tabs ────────────────────────────────────────────────────────────
        with gr.Tabs():

            # ── Tab 1 : Explain ─────────────────────────────────────────────
            with gr.Tab("📖  Explain a Topic"):
                gr.Markdown("Enter any subject and get a clear, student-friendly explanation.")
                topic_input = gr.Textbox(
                    label="Topic",
                    placeholder="e.g. Photosynthesis, Newton's Laws, The Water Cycle…",
                )
                explain_btn = gr.Button("Explain", variant="primary")
                explain_output = gr.Markdown(label="Explanation")

                explain_btn.click(
                    fn=explain_topic,
                    inputs=[topic_input, api_key_box, model_selector],
                    outputs=explain_output,
                    show_progress="full",
                )

            # ── Tab 2 : Summarize ───────────────────────────────────────────
            with gr.Tab("📋  Summarize Notes"):
                gr.Markdown("Paste your study notes and get a concise, structured summary.")
                notes_input = gr.Textbox(
                    label="Your Notes",
                    placeholder="Paste your notes here…",
                    lines=10,
                )
                summarize_btn = gr.Button("Summarize", variant="primary")
                summarize_output = gr.Markdown(label="Summary")

                summarize_btn.click(
                    fn=summarize_notes,
                    inputs=[notes_input, api_key_box, model_selector],
                    outputs=summarize_output,
                    show_progress="full",
                )

            # ── Tab 3 : Quiz ────────────────────────────────────────────────
            with gr.Tab("❓  Quiz"):
                gr.Markdown(
                    "Generate a multiple-choice quiz from a topic or your notes, "
                    "then enter your answers to get scored."
                )
                quiz_state = gr.State([])

                with gr.Row():
                    quiz_content = gr.Textbox(
                        label="Topic or Notes",
                        placeholder="e.g. The French Revolution — or paste your notes…",
                        lines=4,
                        scale=3,
                    )
                    quiz_count = gr.Slider(
                        minimum=1, maximum=15, value=5, step=1,
                        label="Number of Questions",
                        scale=1,
                    )

                quiz_btn = gr.Button("Generate Quiz", variant="primary")
                quiz_display = gr.Markdown(label="Quiz")

                gr.Markdown("#### Your Answers")
                gr.Markdown(
                    "Type your answers as comma-separated letters in the same order as the questions, "
                    "e.g. **A, B, C, D, A**"
                )
                answers_input = gr.Textbox(
                    label="Answers",
                    placeholder="A, B, C, D, A",
                )
                score_btn = gr.Button("Submit & Score", variant="secondary")
                score_output = gr.Markdown(label="Score")

                quiz_btn.click(
                    fn=generate_quiz,
                    inputs=[quiz_content, quiz_count, api_key_box, model_selector],
                    outputs=[quiz_display, quiz_state],
                    show_progress="full",
                )
                score_btn.click(
                    fn=score_quiz,
                    inputs=[answers_input, quiz_state],
                    outputs=score_output,
                )

            # ── Tab 4 : Flashcards ──────────────────────────────────────────
            with gr.Tab("🃏  Flashcards"):
                gr.Markdown(
                    "Generate flashcards from a topic or notes, "
                    "then step through them one by one."
                )
                card_state = gr.State([])
                card_idx   = gr.State(0)

                with gr.Row():
                    fc_content = gr.Textbox(
                        label="Topic or Notes",
                        placeholder="e.g. World War II key dates — or paste your notes…",
                        lines=4,
                        scale=3,
                    )
                    fc_count = gr.Slider(
                        minimum=1, maximum=20, value=8, step=1,
                        label="Number of Cards",
                        scale=1,
                    )

                fc_btn = gr.Button("Generate Flashcards", variant="primary")
                card_display = gr.Markdown(label="Flashcard")

                with gr.Row():
                    prev_btn   = gr.Button("◀  Previous")
                    reveal_btn = gr.Button("Reveal Answer", variant="secondary")
                    next_btn   = gr.Button("Next  ▶")

                fc_btn.click(
                    fn=generate_flashcards,
                    inputs=[fc_content, fc_count, api_key_box, model_selector],
                    outputs=[card_display, card_state, card_idx],
                    show_progress="full",
                )
                reveal_btn.click(
                    fn=reveal_card,
                    inputs=[card_state, card_idx],
                    outputs=card_display,
                )
                next_btn.click(
                    fn=next_card,
                    inputs=[card_state, card_idx],
                    outputs=[card_display, card_idx],
                )
                prev_btn.click(
                    fn=prev_card,
                    inputs=[card_state, card_idx],
                    outputs=[card_display, card_idx],
                )

        # ── Footer ───────────────────────────────────────────────────────────
        gr.Markdown(
            """
            ---
            <small>AI StudyBuddy · Built with Python & Gradio · Groq</small>
            """,
        )

    return demo


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = build_ui()
    app.launch(
        server_name="0.0.0.0",
        share=False,
        inbrowser=True,
    )
