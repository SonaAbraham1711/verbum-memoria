import random
import re
from urllib.parse import quote

import requests
import streamlit as st

st.set_page_config(
    page_title="Verbum Memoria",
    page_icon="📖",
    layout="centered",
)

DEFAULT_REFERENCES = [
    "Proverbs 3:5-6",
    "Wisdom 1:1",
    "Sirach 2:1",
    "Tobit 4:15",
    "Baruch 3:35-37",
    "1 Maccabees 2:61",
    "Philippians 4:13",
    "Romans 8:28",
    "Matthew 11:28",
    "Psalm 23:1-3",
    "Joshua 1:9",
]


@st.cache_data(show_spinner=False)
def fetch_verse(reference: str, translation: str = "dra") -> dict:
    url = f"https://bible-api.com/{quote(reference)}?translation={translation}"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
    return {
        "reference": data["reference"],
        "text": re.sub(r"\s+", " ", data["text"].strip()),
        "translation": data["translation_name"],
    }


def clean_word(word: str) -> str:
    return re.sub(r"^[^a-zA-Z']+|[^a-zA-Z']+$", "", word)


def make_chunks(text: str, words_per_chunk: int = 4) -> list[str]:
    words = text.split()
    return [" ".join(words[i : i + words_per_chunk]) for i in range(0, len(words), words_per_chunk)]


def make_cloze(text: str) -> tuple[str, list[str]]:
    words = text.split()
    masked_words = []
    answers = []
    for idx, word in enumerate(words):
        cleaned = clean_word(word)
        if len(cleaned) >= 4 and idx % 4 == 2:
            punct = word[len(cleaned) :] if word.startswith(cleaned) else ""
            masked_words.append("_____" + punct)
            answers.append(cleaned.lower())
        else:
            masked_words.append(word)
    return " ".join(masked_words), answers


def normalize_words(text: str) -> list[str]:
    return [w.lower() for w in (clean_word(t) for t in text.split()) if w]


def grade_recitation(target: str, attempt: str) -> tuple[float, list[str]]:
    t_words = normalize_words(target)
    a_words = normalize_words(attempt)
    if not t_words:
        return 0.0, []
    matches = 0
    missed = []
    for i, tw in enumerate(t_words):
        if i < len(a_words) and a_words[i] == tw:
            matches += 1
        else:
            missed.append(tw)
    score = round((matches / len(t_words)) * 100, 1)
    return score, missed


# --- Session State ---
if "mastered" not in st.session_state:
    st.session_state.mastered = set()
if "streak" not in st.session_state:
    st.session_state.streak = 1
if "shuffled_chunks" not in st.session_state:
    st.session_state.shuffled_chunks = {}

# --- Header ---
st.title("📖 Verbum Memoria")
st.caption("73-Book Catholic Canon • English API (Douay-Rheims `dra`)")

col_goal, col_pace, col_streak = st.columns(3)
with col_goal:
    monthly_goal = st.select_slider("Monthly Goal", options=[10, 15, 30], value=15)
with col_pace:
    st.metric("Daily Pace", f"~{max(1, round(monthly_goal / 30, 1))} / day")
with col_streak:
    st.metric("Streak", f"{st.session_state.streak} day(s)")

progress = min(len(st.session_state.mastered) / monthly_goal, 1.0)
st.progress(progress, text=f"{len(st.session_state.mastered)} / {monthly_goal} verses mastered this month")

st.divider()

# --- Verse Selector ---
selected_ref = st.selectbox("Pick a starter verse:", DEFAULT_REFERENCES)
custom_ref = st.text_input("Or type any Catholic Bible reference (e.g., Judith 8:1, Sirach 6:14):")
active_ref = custom_ref.strip() if custom_ref.strip() else selected_ref

try:
    verse = fetch_verse(active_ref, translation="dra")
except Exception as e:
    st.error(f"Could not fetch '{active_ref}'. Try a format like 'Wisdom 1:1' or 'Tobit 4:15'. ({e})")
    st.stop()

st.subheader(f"{verse['reference']} ({verse['translation']})")

with st.expander("📖 Read verse to memorize (click to hide while testing)", expanded=True):
    st.markdown(f"> **{verse['text']}**")

tab1, tab2, tab3 = st.tabs(["1. Phrase Order", "2. Fill in the Blanks", "3. Full Recall Check"])

# --- Step 1: Phrase Order ---
with tab1:
    st.write("Arrange the chunks in the correct order to warm up your memory:")
    correct_chunks = make_chunks(verse["text"])
    if active_ref not in st.session_state.shuffled_chunks:
        shuffled = correct_chunks.copy()
        random.shuffle(shuffled)
        st.session_state.shuffled_chunks[active_ref] = shuffled

    chosen = st.multiselect(
        "Click phrases in order:",
        options=st.session_state.shuffled_chunks[active_ref],
        key=f"order_{active_ref}",
    )
    if chosen:
        st.caption("Current order: " + " | ".join(chosen))

    if st.button("Check Order", key=f"btn_order_{active_ref}"):
        if not chosen:
            st.info("Select the phrases in order first, then click Check Order.")
        elif chosen == correct_chunks:
            st.success("Exact order! Move to Tab 2: Fill in the Blanks.")
        else:
            st.warning("Not quite yet—peek at the verse above or try rearranging.")

# --- Step 2: Fill in the Blanks (Multiple Choice) ---
with tab2:
    cloze_text, cloze_answers = make_cloze(verse["text"])
    st.info(cloze_text)

    if not cloze_answers:
        st.write("This verse is very short—head straight to Tab 3!")
    else:
        all_verse_words = list({
            clean_word(w).lower()
            for w in verse["text"].split()
            if len(clean_word(w)) >= 4
        })
        distractors = [w for w in all_verse_words if w not in cloze_answers]

        selections = []
        for idx, correct_word in enumerate(cloze_answers):
            options_key = f"mc_opts_{active_ref}_{idx}"
            if options_key not in st.session_state:
                pool = [correct_word]
                sample_source = distractors if len(distractors) >= 3 else [w for w in cloze_answers if w != correct_word]
                extras = random.sample(sample_source, k=min(3, len(sample_source)))
                pool.extend(extras)
                random.shuffle(pool)
                st.session_state[options_key] = ["-- select word --"] + pool

            choice = st.selectbox(
                f"Blank #{idx + 1}:",
                options=st.session_state[options_key],
                key=f"mc_sel_{active_ref}_{idx}",
            )
            selections.append(choice)

        if st.button("Check Blanks", key=f"btn_cloze_{active_ref}"):
            if selections == cloze_answers:
                st.success("Spot on! You're ready for Tab 3: Full Recall.")
            else:
                st.warning(f"Not quite yet. Expected: **{', '.join(cloze_answers)}**")

# --- Step 3: Full Recall ---
with tab3:
    st.write("Write the full verse from memory (punctuation doesn't matter):")
    attempt = st.text_area("Your recitation:", height=120, key=f"recall_{active_ref}")
    if st.button("Check Recitation", type="primary", key=f"btn_recall_{active_ref}"):
        score, missed = grade_recitation(verse["text"], attempt)
        if score >= 95:
            st.success(f"🎉 **{score}% match!** Marked as mastered for this month.")
            st.session_state.mastered.add(verse["reference"])
        elif score >= 70:
            st.warning(f"**{score}% match.** Almost there! Words to review: {', '.join(missed[:8])}")
        else:
            st.error(f"**{score}% match.** Keep practicing—missed words include: {', '.join(missed[:10])}")
        with st.expander("Compare with exact verse"):
            st.write(verse["text"])