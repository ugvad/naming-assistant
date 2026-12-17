import json
import os
import re
import time
from typing import Any

import streamlit as st

st.set_page_config(page_title="Naming Assistant | Учебный проект", page_icon="✦", layout="centered")

try:
    API_KEY = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    API_KEY = os.getenv("GEMINI_API_KEY", "")

st.markdown("""
<style>
  :root { --navy:#17243b; --blue:#243f63; --red:#b32635; --muted:#667085; }
  .block-container {max-width: 980px; padding-top: 1.5rem; padding-bottom: 3rem;}
  .brandline {display:flex; align-items:center; gap:12px; margin-bottom:1.15rem;}
  .brandmark {width:42px; height:42px; border-radius:10px; background:#17243b; color:#fff;
              display:flex; align-items:center; justify-content:center; font-weight:800; font-size:1.05rem;}
  .brandname {font-size:1.08rem; font-weight:750; color:#17243b; line-height:1.2;}
  .brandmeta {font-size:.72rem; letter-spacing:.12em; font-weight:750; color:#667085; margin-top:5px;}\n  .institution {font-size:.88rem; line-height:1.35; letter-spacing:.035em; font-weight:800; color:#17243b; margin-top:5px;}\n  .institution-short {font-size:1.35rem; line-height:1.15; letter-spacing:.08em; font-weight:900; color:#b32635; margin-top:4px;}
  .hero {padding:1.8rem 1.9rem; border-radius:16px; background:linear-gradient(115deg,#17243b,#294b72);
         color:white; margin-bottom:1.25rem; border-left:5px solid #b32635;}
  .hero h1 {color:white; margin:0 0 .45rem 0; font-size:2.1rem; letter-spacing:-.03em;}
  .hero p {color:#e1e8f0; margin:0; font-size:1rem;}
  .section-note {color:#667085; font-size:.9rem;}
  div.stButton > button[kind="primary"] {border-radius:9px; min-height:2.9rem; font-weight:650; background:#17243b; border-color:#17243b;}
  div.stButton > button[kind="primary"]:hover {background:#294b72; border-color:#294b72;}
  div[data-testid="stMetric"] {background:#f5f7fa; border:1px solid #e4e8ef; padding:12px 14px; border-radius:12px;}
  [data-testid="stProgressBar"] > div > div {background:#b32635;}
  .footerline {border-top:1px solid #e5e7eb; padding-top:1rem; margin-top:1.5rem; color:#667085; font-size:.82rem;}
</style>
<div class="brandline">
  <div class="brandmark">Р</div>
  <div>
    <div class="brandname">Naming Assistant</div>
    <div class="brandmeta">УЧЕБНЫЙ ПРОЕКТ</div>
    <div class="institution">РОССИЙСКАЯ АКАДЕМИЯ НАРОДНОГО ХОЗЯЙСТВА<br>И ГОСУДАРСТВЕННОЙ СЛУЖБЫ ПРИ ПРЕЗИДЕНТЕ РФ</div>
    <div class="institution-short">РАНХиГС</div>
  </div>
</div>
<div class="hero">
  <h1>Анализ названий и брендов</h1>
  <p>Оценка нейминга, ассоциаций и коммуникационного потенциала с помощью искусственного интеллекта.</p>
</div>
""", unsafe_allow_html=True)

st.markdown("<div class=\"section-note\">Инструмент для учебного исследования нейминга: бренды, компании, проекты и организации.</div>", unsafe_allow_html=True)

CRITERIA = ["Звучание", "Запоминаемость", "Доверие", "Современность", "Привлекательность"]
category = st.selectbox("Что оцениваем?", ["Бизнес или бренд", "Политическая организация", "Проект или продукт", "Другое"])
description = st.text_area(
    "Чем занимается организация или проект? (необязательно)",
    placeholder="Кратко опишите сферу деятельности и аудиторию…",
    height=90,
)
language = st.selectbox("Язык названия", ["Неважно", "Русский", "Английский", "Смешанный"])
mode = st.radio(
    "Что хотите сделать?",
    ["Проанализировать одно название", "Сравнить несколько названий"],
    horizontal=True,
)

def offline_analysis(title: str, kind: str, about: str, lang: str) -> dict[str, Any]:
    """Rule-based demo analysis; not a statistical audience survey."""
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
    if any(x in lower for x in ["pro", "проф", "эксперт", "expert"]):
        associations.append("профессионализм и компетентность")
    if any(x in lower for x in ["eco", "эко", "green", "зел"]):
        associations.append("экологичность и забота об окружающей среде")
    if any(x in lower for x in ["lux", "люкс", "gold", "премиум"]):
        associations.append("премиальность и высокий статус")
    if any(x in lower for x in ["tech", "тех", "digital", "диджитал"]):
        associations.append("технологичность и инновации")
    if not associations:
        associations = ["индивидуальность", "современность", "новый бренд или проект"]
    issues = []
    if long:
        issues.append("Название довольно длинное — его может быть сложнее быстро запомнить.")
    if very_short:
        issues.append("Название очень короткое и может быть недостаточно выразительным без контекста.")
    if word_count > 3:
        issues.append("В названии много слов — попробуйте более компактную форму.")
    if has_digits:
        issues.append("Цифры могут усложнить устную передачу названия.")
    if repeated:
        issues.append("Повторяющиеся буквы могут затруднить чтение или написание.")
    if not issues:
        issues.append("Явных формальных сложностей по длине и структуре не обнаружено.")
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


@st.cache_resource
def get_gemini_client(api_key: str):
    from google import genai
    return genai.Client(api_key=api_key)

def generate_with_retry(client, *, model: str, contents: str, config):
    """Retry temporary Gemini overloads; never silently substitute a demo result."""
    delays = [0, 3, 7]  # three total attempts
    last_error = None
    for attempt, delay in enumerate(delays):
        if delay:
            time.sleep(delay)
        try:
            return client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            last_error = exc
            message = str(exc).upper()
            is_temporary = (
                "503" in message
                or "UNAVAILABLE" in message
                or "429" in message
                or "RESOURCE_EXHAUSTED" in message
            )
            if not is_temporary or attempt == len(delays) - 1:
                raise
    raise last_error


def ai_analysis(title: str, kind: str, about: str, lang: str) -> dict[str, Any]:
    from google.genai import types
    client = get_gemini_client(API_KEY)
    prompt = f"""Ты специалист по неймингу и языковым ассоциациям. Проанализируй название для учебного проекта.
Название: {title}
Категория: {kind}
Описание: {about or 'не указано'}
Язык: {lang}
Оцени по шкале 1-10: Звучание, Запоминаемость, Доверие, Современность, Привлекательность.
Не выдавай субъективную оценку за объективный факт и не утверждай, что знаешь реакцию реальной аудитории.
Предложи 3 альтернативы. Пиши кратко: до 2 пунктов в ассоциациях, сильных сторонах и недостатках; summary — одно предложение.
Верни только JSON следующей структуры:
{{"overall": число, "scores": {{"Звучание": число, "Запоминаемость": число, "Доверие": число, "Современность": число, "Привлекательность": число}}, "associations": [строки], "strengths": [строки], "improvements": [строки], "alternatives": [строки], "summary": строка, "mode": "ИИ-анализ"}}"""
    response = generate_with_retry(
        client,
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.5,
            max_output_tokens=1200,
            thinking_config=types.ThinkingConfig(thinking_level="LOW"),
        ),
    )
    result = json.loads(response.text)
    result["scores"] = {key: max(1, min(10, int(result["scores"][key]))) for key in CRITERIA}
    result["overall"] = round(sum(result["scores"].values()) / len(CRITERIA), 1)
    for key in ["associations", "strengths", "improvements", "alternatives"]:
        result[key] = result.get(key, [])[:8]
    return result

def ai_brand_check(title: str, kind: str, about: str) -> dict[str, Any]:
    """Search the public web for known brands and close name matches."""
    from google.genai import types

    client = get_gemini_client(API_KEY)
    prompt = f"""Проведи веб-проверку названия на существующие известные бренды и организации.
Название: {title}
Сфера, для которой его хотят использовать: {kind}
Описание проекта: {about or 'не указано'}

Используй Google Search. Ищи:
1) точные совпадения названия с существующими брендами, компаниями, продуктами и организациями;
2) близкие по написанию или звучанию названия;
3) особенно известные совпадения, которые могут вызвать путаницу в указанной сфере.

Отделяй подтверждённые совпадения от похожих названий и случайных упоминаний.
Для каждого найденного примера укажи название, сферу деятельности, почему это совпадение важно и насколько оно близкое.
Если надёжных совпадений не найдено, прямо скажи, что поиск не выявил заметных совпадений, но это не доказывает уникальность.
Не делай юридический вывод о возможности регистрации или использования товарного знака.
Заверши коротким предупреждением, что это предварительный поиск в открытом интернете, а не юридическая проверка реестров.
Пиши по-русски кратко и по существу."""
    response = generate_with_retry(
        client,
        model="gemini-3.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            temperature=0.2,
            max_output_tokens=1200,
            thinking_config=types.ThinkingConfig(thinking_level="LOW"),
        ),
    )

    sources = []
    try:
        candidate = response.candidates[0]
        metadata = candidate.grounding_metadata
        for chunk in (metadata.grounding_chunks or []):
            web_source = getattr(chunk, "web", None)
            if web_source:
                uri = getattr(web_source, "uri", None)
                source_title = getattr(web_source, "title", None) or uri
                if uri and all(item["url"] != uri for item in sources):
                    sources.append({"title": source_title, "url": uri})
    except (AttributeError, IndexError, TypeError):
        pass

    return {
        "text": response.text or "Поиск завершился, но модель не вернула текстовый результат.",
        "sources": sources[:8],
    }


def ai_comparison(names: list[str], kind: str, about: str, lang: str) -> dict[str, Any]:
    from google.genai import types
    client = get_gemini_client(API_KEY)
    names_text = "\n".join(f"- {name}" for name in names)
    prompt = f"""Ты специалист по неймингу. Сравни названия для учебного проекта.
Названия для сравнения:
{names_text}
Категория: {kind}
Описание сферы и аудитории: {about or 'не указано'}
Язык: {lang}
Для КАЖДОГО названия отдельно выставь оценки от 1 до 10 по одним и тем же критериям:
{", ".join(CRITERIA)}.
Для каждого названия кратко укажи ассоциации, до 2 сильных сторон, до 2 недостатков и соответствие сфере в одном предложении.
Будь последовательным: используй одинаковые критерии и шкалу для всех названий.
Не выдумывай факты о брендах и не утверждай, что знаешь реакцию реальной аудитории.
Если категория — политическая организация, не объявляй победителя и не оценивай политические взгляды:
сделай нейтральное сравнение языковых и коммуникационных характеристик.
Для остальных категорий можно дать аргументированную рекомендацию, но не представляй субъективную оценку как объективный факт.
Верни ТОЛЬКО JSON такой структуры:
{{
  "items": [
    {{
      "name": "точное название",
      "scores": {{"Звучание": 7, "Запоминаемость": 7, "Доверие": 7, "Современность": 7, "Привлекательность": 7}},
      "associations": ["ассоциация"],
      "strengths": ["сильная сторона"],
      "improvements": ["возможный недостаток"],
      "fit": "соответствие сфере в 1-2 предложениях"
    }}
  ],
  "conclusion": "краткий аргументированный итог сравнения (до 3 предложений)"
}}
В items должны быть все названия в исходном порядке."""
    response = generate_with_retry(
        client,
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.4,
            max_output_tokens=2200,
            thinking_config=types.ThinkingConfig(thinking_level="LOW"),
        ),
    )
    result = json.loads(response.text)
    items = result.get("items", [])
    if len(items) != len(names):
        raise ValueError("ИИ вернул неполный список названий для сравнения.")
    for item, name in zip(items, names):
        item["name"] = name
        item["scores"] = {key: max(1, min(10, int(item["scores"][key]))) for key in CRITERIA}
        for key in ["associations", "strengths", "improvements"]:
            item[key] = item.get(key, [])[:6]
    result["items"] = items
    return result

def offline_comparison(names: list[str]) -> dict[str, Any]:
    items = []
    for name in names:
        result = offline_analysis(name, category, description, language)
        items.append({
            "name": name,
            "scores": result["scores"],
            "associations": result["associations"],
            "strengths": result["strengths"],
            "improvements": result["improvements"],
            "fit": "Демонстрационная оценка по формальным признакам; без глубокого анализа смысла и рынка.",
        })
    return {
        "items": items,
        "conclusion": "Это демонстрационное сравнение. Для содержательного вывода важно учитывать сферу, аудиторию, конкурентов и результаты тестирования названий на потенциальных клиентах.",
    }

def show_single_result(r: dict[str, Any], title: str):
    st.divider()
    st.subheader(f"Результат анализа: {title}")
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
        for item in r.get("associations", []):
            st.markdown(f"- {item}")
        st.markdown("#### Сильные стороны")
        for item in r.get("strengths", []):
            st.markdown(f"- {item}")
    with right:
        st.markdown("#### Что можно улучшить")
        for item in r.get("improvements", []):
            st.markdown(f"- {item}")
        st.markdown("#### Идеи альтернатив")
        for item in r.get("alternatives", []):
            st.markdown(f"- {item}")

if mode == "Проанализировать одно название":
    name = st.text_input("Название", placeholder="Например, Velora")
    if st.button("✨ Проанализировать название", type="primary", use_container_width=True):
        if not name.strip():
            st.warning("Сначала введите название.")
        else:
            with st.spinner("Анализирую название…"):
                try:
                    result = ai_analysis(name.strip(), category, description.strip(), language) if API_KEY else offline_analysis(name.strip(), category, description.strip(), language)
                    st.session_state["analysis_result"] = result
                    st.session_state["analysis_name"] = name.strip()
                    st.session_state.pop("comparison_result", None)
                except Exception as exc:
                    safe_detail = str(exc).replace(API_KEY, "[API-KEY СКРЫТ]") if API_KEY else str(exc)
                    if API_KEY:
                        st.error("Не удалось получить ответ от ИИ даже после трёх попыток. Возможно, Gemini временно перегружен. Попробуйте ещё раз через минуту.")
                        st.caption(f"Техническая информация: {type(exc).__name__}")
                        st.code(safe_detail[:1200] or "Google SDK не вернул описание ошибки.")
                    else:
                        st.warning("API-ключ Gemini не подключён. Ниже показан демонстрационный анализ без ИИ.")
                        st.session_state["analysis_result"] = offline_analysis(name.strip(), category, description.strip(), language)
                        st.session_state["analysis_name"] = name.strip()
                    st.session_state.pop("comparison_result", None)
    if "analysis_result" in st.session_state:
        show_single_result(st.session_state["analysis_result"], st.session_state["analysis_name"])

        st.divider()
        st.markdown("#### Проверка существующих брендов")
        st.caption("Отдельный поиск в интернете по известным брендам и похожим названиям. Он не заменяет юридическую проверку товарного знака.")
        if API_KEY:
            if st.button("🔎 Проверить совпадения в интернете", use_container_width=True):
                with st.spinner("Ищу существующие бренды и проверяю источники…"):
                    try:
                        brand_result = ai_brand_check(
                            st.session_state["analysis_name"],
                            category,
                            description.strip(),
                        )
                        st.session_state["brand_check_result"] = brand_result
                        st.session_state["brand_check_name"] = st.session_state["analysis_name"]
                    except Exception as exc:
                        st.error("Не удалось выполнить поиск брендов. Попробуйте ещё раз позже.")
                        st.caption(f"Техническая информация: {type(exc).__name__}")
                        st.code(str(exc)[:800])
            if (
                st.session_state.get("brand_check_result")
                and st.session_state.get("brand_check_name") == st.session_state.get("analysis_name")
            ):
                checked = st.session_state["brand_check_result"]
                st.markdown("**Результаты поиска**")
                st.write(checked["text"])
                if checked["sources"]:
                    st.markdown("**Источники**")
                    for source in checked["sources"]:
                        st.markdown(f"- [{source['title']}]({source['url']})")
                else:
                    st.caption("Список ссылок от поискового сервиса не был предоставлен для этого ответа.")
                st.caption("Поиск по открытым интернет-источникам не подтверждает юридическую доступность названия. Для этого нужна отдельная проверка товарных знаков.")
        else:
            st.info("Для проверки существующих брендов подключите Gemini API-ключ в Secrets.")

else:
    st.write("Введите от двух до трёх названий. Ассистент оценит их по одинаковым критериям.")
    name1 = st.text_input("Первое название", placeholder="Например, Velar")
    name2 = st.text_input("Второе название", placeholder="Например, Velora")
    name3 = st.text_input("Третье название (необязательно)", placeholder="Например, Velluto")
    if st.button("⚖️ Сравнить названия", type="primary", use_container_width=True):
        names = [x.strip() for x in [name1, name2, name3] if x.strip()]
        if len(names) < 2:
            st.warning("Для сравнения нужно ввести минимум два названия.")
        elif len(set(x.casefold() for x in names)) != len(names):
            st.warning("Названия должны отличаться друг от друга.")
        else:
            with st.spinner("Сравниваю названия по одинаковым критериям… Это может занять некоторое время."):
                try:
                    result = ai_comparison(names, category, description.strip(), language) if API_KEY else offline_comparison(names)
                    st.session_state["comparison_result"] = result
                    st.session_state.pop("analysis_result", None)
                except Exception as exc:
                    safe_detail = str(exc).replace(API_KEY, "[API-KEY СКРЫТ]") if API_KEY else str(exc)
                    if API_KEY:
                        st.error("Не удалось получить сравнение от ИИ даже после трёх попыток. Возможно, Gemini временно перегружен. Попробуйте ещё раз через минуту.")
                        st.caption(f"Техническая информация: {type(exc).__name__}")
                        st.code(safe_detail[:1200] or "Google SDK не вернул описание ошибки.")
                    else:
                        st.warning("API-ключ Gemini не подключён. Ниже показано демонстрационное сравнение без ИИ.")
                        st.session_state["comparison_result"] = offline_comparison(names)
                    st.session_state.pop("analysis_result", None)

    if "comparison_result" in st.session_state:
        result = st.session_state["comparison_result"]
        st.divider()
        st.subheader("Сравнение названий")
        st.caption("ИИ-анализ" if API_KEY else "Демонстрационное сравнение")
        rows = []
        for criterion in CRITERIA:
            row = {"Критерий": criterion}
            for item in result["items"]:
                row[item["name"]] = item["scores"][criterion]
            rows.append(row)
        st.dataframe(rows, hide_index=True, use_container_width=True)
        st.markdown("#### Оценки по каждому названию")
        for item in result["items"]:
            with st.expander(item["name"], expanded=True):
                average = round(sum(item["scores"].values()) / len(CRITERIA), 1)
                st.metric("Средняя оценка", f"{average}/10")
                for criterion in CRITERIA:
                    score = item["scores"][criterion]
                    st.write(f"**{criterion} — {score}/10**")
                    st.progress(score / 10)
                st.markdown("**Ассоциации**")
                for value in item.get("associations", []):
                    st.markdown(f"- {value}")
                st.markdown("**Сильные стороны**")
                for value in item.get("strengths", []):
                    st.markdown(f"- {value}")
                st.markdown("**Возможные недостатки**")
                for value in item.get("improvements", []):
                    st.markdown(f"- {value}")
                st.markdown("**Соответствие выбранной сфере**")
                st.write(item.get("fit", ""))
        st.markdown("#### Итог сравнения")
        st.write(result.get("conclusion", ""))

st.divider()
st.info("Важно: оценки являются предварительным экспертным анализом, а не результатом опроса респондентов. Реальное восприятие названия можно проверить только на целевой аудитории.")
st.markdown('<div class="footerline">Naming Assistant · Учебный прототип для исследования нейминга.<br>Проект выполнен в учебных целях и не является официальным продуктом РАНХиГС.</div>', unsafe_allow_html=True)
if not API_KEY:
    st.caption("Сейчас включён демонстрационный режим. Чтобы включить генеративный ИИ, добавьте бесплатный API-ключ Gemini в Secrets приложения.")
