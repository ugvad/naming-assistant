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
st.caption("Naming Assistant · Учебный прототип для исследования нейминга в бизнесе и политике")
if not API_KEY:
    st.caption("Сейчас включён демонстрационный режим. Чтобы включить генеративный ИИ, добавьте бесплатный API-ключ Gemini в Secrets приложения.")

