import json
import os
import re
from typing import Any

import streamlit as st

st.set_page_config(page_title="Naming Assistant", page_icon="✨", layout="centered")

# Optional secret: GEMINI_API_KEY. The app remains usable without it in demo mode.
try:
    API_KEY = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    API_KEY = os.getenv("GEMINI_API_KEY", "")

st.markdown("""
<style>
  .block-container {max-width: 900px; padding-top: 2.2rem;}
  .hero {padding: 1.7rem 1.8rem; border-radius: 22px; background: linear-gradient(120deg,#17243b,#294b72); color: white; margin-bottom: 1.2rem;}
  .hero h1 {color:white; margin:0 0 .4rem 0; font-size:2.35rem;}
  .hero p {color:#dbe7f5; margin:0; font-size:1.02rem;}
  .small-note {color:#687386; font-size:.88rem;}
  .score {font-size:2rem; font-weight:750;}
  div.stButton > button[kind="primary"] {border-radius:12px; min-height:3rem; font-weight:650;}
</style>
<div class="hero">
  <h1>✨ Naming Assistant</h1>
  <p>Проверьте, какое впечатление производит название, и найдите идеи для его улучшения.</p>
</div>
""", unsafe_allow_html=True)

st.write("Введите название и выберите сферу. Ассистент оценит звучание, запоминаемость и ассоциации.")

category = st.selectbox("Что оцениваем?", ["Бизнес или бренд", "Политическая организация", "Проект или продукт", "Другое"])
name = st.text_input("Название", placeholder="Например, Velora")
description = st.text_area("Чем занимается организация или проект? (необязательно)", placeholder="Кратко опишите сферу деятельности и аудиторию…", height=90)
language = st.selectbox("Язык названия", ["Неважно", "Русский", "Английский", "Смешанный"])

CRITERIA = ["Звучание", "Запоминаемость", "Доверие", "Современность", "Привлекательность"]


def offline_analysis(title: str, kind: str, about: str, lang: str) -> dict[str, Any]:
    """Transparent rule-based demo analysis; not a statistical audience survey."""
    clean = title.strip()
    words = re.findall(r"[A-Za-zА-Яа-яЁё0-9]+", clean)
    letters = re.sub(r"[^A-Za-zА-Яа-яЁё]", "", clean)
    length = len(letters)
    word_count = len(words)
    vowels = len(re.findall(r"[аеёиоуыэюяaeiouy]", clean.lower()))
    vowel_ratio = vowels / max(length, 1)
    has_digits = bool(re.search(r"\d", clean))
    has_symbols = bool(re.search(r"[^\w\s-]", clean, flags=re.UNICODE))
    long = length > 14
    very_short = length < 4
    repeated = bool(re.search(r"(.)\1\1", clean.lower()))

    base = 7.0
    sound = base + (0.8 if 0.30 <= vowel_ratio <= 0.55 else -0.5) - (0.8 if long else 0) - (0.7 if very_short else 0) - (0.5 if repeated else 0)
    memory = base + (0.6 if 4 <= length <= 10 else -0.6) - (0.5 if word_count > 3 else 0) - (0.5 if has_digits else 0)
    trust = base + (0.3 if word_count <= 2 else -0.2) - (0.4 if has_symbols else 0)
    modern = base + (0.5 if 5 <= length <= 11 else 0) + (0.2 if lang == "Английский" else 0)
    appeal = base + (0.4 if 4 <= length <= 12 else -0.3) - (0.3 if has_digits else 0)
    scores = {
        "Звучание": round(max(1, min(10, sound))),
        "Запоминаемость": round(max(1, min(10, memory))),
        "Доверие": round(max(1, min(10, trust))),
        "Современность": round(max(1, min(10, modern))),
        "Привлекательность": round(max(1, min(10, appeal))),
    }

    associations = []
    lower = clean.lower()
    if any(x in lower for x in ["pro", "проф", "эксперт", "expert"]): associations.append("профессионализм и компетентность")
    if any(x in lower for x in ["eco", "эко", "green", "зел"]): associations.append("экологичность и забота об окружающей среде")
    if any(x in lower for x in ["lux", "люкс", "gold", "премиум"]): associations.append("премиальность и высокий статус")
    if any(x in lower for x in ["tech", "тех", "digital", "диджитал"]): associations.append("технологичность и инновации")
    if not associations:
        associations = ["индивидуальность", "современность", "новый бренд или проект"]

    issues = []
    if long: issues.append("Название довольно длинное — его может быть сложнее быстро запомнить.")
    if very_short: issues.append("Название очень короткое и может быть недостаточно выразительным без контекста.")
    if word_count > 3: issues.append("В названии много слов — попробуйте более компактную форму.")
    if has_digits: issues.append("Цифры могут усложнить устную передачу названия.")
    if repeated: issues.append("Повторяющиеся буквы могут затруднить чтение или написание.")
    if not issues: issues.append("Явных формальных сложностей по длине и структуре не обнаружено.")

    stem = re.sub(r"[^A-Za-zА-Яа-яЁё]", "", clean)
    stem = stem[:1].upper() + stem[1:].lower() if stem else clean
    suggestions = [f"{stem} Studio", f"{stem} Lab", f"{stem} Pro", f"{stem} Group", f"New {stem}"]
    if kind == "Политическая организация":
        suggestions = [f"{stem} — движение", f"Новая {stem}", f"{stem} — союз", f"{stem} — инициатива", f"{stem} — команда"]
    elif kind == "Проект или продукт":
        suggestions = [f"{stem} Next", f"{stem} One", f"{stem} Lab", f"{stem} Start", f"{stem} Plus"]

    average = round(sum(scores.values()) / len(scores), 1)
    positives = "Название имеет компактную структуру." if 4 <= length <= 12 else "Есть потенциал сделать название более компактным."
    return {
        "overall": average,
        "scores": scores,
        "associations": associations,
        "strengths": [positives, "Оценка может измениться, если учитывать сферу деятельности и целевую аудиторию."],
        "improvements": issues,
        "alternatives": suggestions,
        "summary": f"«{clean}» может восприниматься как название {kind.lower()}. Для более точной оценки важно учитывать продукт, аудиторию и контекст использования.",
        "mode": "Демонстрационный анализ по формальным признакам",
    }


def ai_analysis(title: str, kind: str, about: str, lang: str) -> dict[str, Any]:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=API_KEY)
    prompt = f"""Ты специалист по неймингу и языковым ассоциациям. Проанализируй название для учебного проекта.
Название: {title}
Категория: {kind}
Описание: {about or 'не указано'}
Язык: {lang}
Оцени по шкале 1-10: Звучание, Запоминаемость, Доверие, Современность, Привлекательность.
Не выдавай субъективную оценку за объективный факт и не утверждай, что знаешь реакцию реальной аудитории.
Предложи 5 альтернатив и кратко объясни ассоциации, сильные стороны и недостатки.
Верни только JSON следующей структуры:
{{"overall": число, "scores": {{"Звучание": число, "Запоминаемость": число, "Доверие": число, "Современность": число, "Привлекательность": число}}, "associations": [строки], "strengths": [строки], "improvements": [строки], "alternatives": [строки], "summary": строка, "mode": "ИИ-анализ"}}"""
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.7),
    )
    result = json.loads(response.text)
    # Validate and normalize the fields used by the interface.
    result["scores"] = {key: max(1, min(10, int(result["scores"][key]))) for key in CRITERIA}
    result["overall"] = round(sum(result["scores"].values()) / len(CRITERIA), 1)
    for key in ["associations", "strengths", "improvements", "alternatives"]:
        result[key] = result.get(key, [])[:8]
    return result

if st.button("✨ Проанализировать название", type="primary", use_container_width=True):
    if not name.strip():
        st.warning("Сначала введите название.")
    else:
        with st.spinner("Анализирую название…"):
            try:
                if API_KEY:
                    result = ai_analysis(name.strip(), category, description.strip(), language)
                else:
                    result = offline_analysis(name.strip(), category, description.strip(), language)
                st.session_state["analysis_result"] = result
                st.session_state["analysis_name"] = name.strip()
            except Exception as exc:
                st.error("Не удалось обратиться к ИИ. Ниже показана подробная техническая причина; API-ключ в ней скрыт.")
                st.caption(f"Тип ошибки: {type(exc).__name__}")
                # Show the provider's diagnostic message, but never echo the secret.
                safe_detail = str(exc)
                if API_KEY:
                    safe_detail = safe_detail.replace(API_KEY, "[API-KEY СКРЫТ]")
                st.code(safe_detail[:1800] or "Google SDK не вернул описание ошибки.")
                st.session_state["analysis_result"] = offline_analysis(name.strip(), category, description.strip(), language)
                st.session_state["analysis_name"] = name.strip()

if "analysis_result" in st.session_state:
    r = st.session_state["analysis_result"]
    st.divider()
    st.subheader(f"Результат анализа: {st.session_state['analysis_name']}")
    st.caption(r.get("mode", "Анализ"))
    c1, c2 = st.columns([1, 2])
    with c1:
        st.metric("Общая оценка", f"{r['overall']}/10")
    with c2:
        st.write(r.get("summary", ""))
    st.markdown("#### Оценка по критериям")
    for criterion in CRITERIA:
        value = r["scores"][criterion]
        st.write(f"**{criterion} — {value}/10**")
        st.progress(value / 10)
    left, right = st.columns(2)
    with left:
        st.markdown("#### Возможные ассоциации")
        for item in r.get("associations", []): st.markdown(f"- {item}")
        st.markdown("#### Сильные стороны")
        for item in r.get("strengths", []): st.markdown(f"- {item}")
    with right:
        st.markdown("#### Что можно улучшить")
        for item in r.get("improvements", []): st.markdown(f"- {item}")
        st.markdown("#### Идеи альтернатив")
        for item in r.get("alternatives", []): st.markdown(f"- {item}")
    st.info("Важно: это предварительная экспертная/демонстрационная оценка, а не результат опроса респондентов. Реальное восприятие названия можно проверить только на целевой аудитории.")

st.divider()
st.caption("Naming Assistant · Учебный прототип для исследования нейминга в бизнесе и политике")
if not API_KEY:
    st.caption("Сейчас включён демонстрационный режим. Чтобы включить генеративный ИИ, добавьте бесплатный API-ключ Gemini в Secrets приложения.")
