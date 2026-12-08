/* Shared chapter selection; the server owns available IDs and persisted scope. */
(() => {
  "use strict";
  const labels = {
    ru: ["Главы для занятий", "Выберите одну главу, диапазон или несколько глав.", "Все", "Снять выбор", "Применить", "Выбрано", "Выберите хотя бы одну главу для начала занятия.", "Введите номера доступных глав, например 1–7 или 1, 3, 6.", "Набор глав", "Сохранённые уроки других глав останутся доступны при возвращении.", "Сохранить не удалось. Повторите попытку."],
    en: ["Chapters to study", "Choose one chapter, a range or several chapters.", "All", "Clear", "Apply", "Selected", "Choose at least one chapter to start studying.", "Enter available chapter numbers, for example 1–7 or 1, 3, 6.", "Chapter selection", "Saved lessons in other chapters will be available when you return.", "Could not save. Please try again."],
    zh: ["学习章节", "选择一个章节、连续范围或多个章节。", "全选", "清除选择", "应用", "已选", "请至少选择一个章节以开始学习。", "请输入可用章节编号，例如 1–7 或 1, 3, 6。", "章节选择", "其他章节中已保存的课程将在返回时保留。", "无法保存，请重试。"],
    ar: ["فصول الدراسة", "اختر فصلاً واحداً أو نطاقاً أو عدة فصول.", "الكل", "إلغاء التحديد", "تطبيق", "المحدد", "اختر فصلاً واحداً على الأقل لبدء الدراسة.", "أدخل أرقام الفصول المتاحة، مثلاً 1–7 أو 1, 3, 6.", "اختيار الفصول", "ستبقى الدروس المحفوظة في الفصول الأخرى متاحة عند العودة.", "تعذر الحفظ. حاول مرة أخرى."],
    es: ["Capítulos para estudiar", "Elige un capítulo, un intervalo o varios capítulos.", "Todos", "Borrar selección", "Aplicar", "Seleccionados", "Elige al menos un capítulo para empezar a estudiar.", "Introduce números de capítulos disponibles, por ejemplo 1–7 o 1, 3, 6.", "Selección de capítulos", "Las lecciones guardadas de otros capítulos seguirán disponibles cuando vuelvas.", "No se pudo guardar. Inténtalo de nuevo."],
    pt: ["Capítulos para estudar", "Escolha um capítulo, um intervalo ou vários capítulos.", "Todos", "Limpar seleção", "Aplicar", "Selecionados", "Escolha pelo menos um capítulo para começar a estudar.", "Introduza números de capítulos disponíveis, por exemplo 1–7 ou 1, 3, 6.", "Seleção de capítulos", "As lições guardadas de outros capítulos continuarão disponíveis quando voltar.", "Não foi possível guardar. Tente novamente."]
  };
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  function parse(value, ids) {
    if (!value.trim()) return [];
    const selected = new Set();
    for (const piece of value.trim().split(/[,，،\s]+/)) {
      const match = piece.match(/^(\d+)(?:[-–](\d+))?$/);
      if (!match) throw Error("invalid_chapters");
      const lo = Number(match[1]), hi = Number(match[2] || match[1]);
      if (lo > hi || hi - lo > ids.length) throw Error("invalid_chapters");
      for (let id = lo; id <= hi; id++) {
        if (!ids.includes(id)) throw Error("invalid_chapters");
        selected.add(id);
      }
    }
    return [...selected].sort((a, b) => a - b);
  }
  const pathLabels = {
    ru: {upcoming:"Ближайшие уроки", rotation:"Уроки чередуются между выбранными главами.", topics:"Что изучаем"},
    en: {upcoming:"Coming up", rotation:"Lessons alternate between the selected chapters.", topics:"What you’ll practise"},
    zh: {upcoming:"接下来的课程", rotation:"课程会在所选章节之间轮换。", topics:"学习内容"},
    ar: {upcoming:"الدروس التالية", rotation:"تتناوب الدروس بين الفصول المحددة.", topics:"ما ستتدرّب عليه"},
    es: {upcoming:"Próximas lecciones", rotation:"Las lecciones alternan entre los capítulos seleccionados.", topics:"Qué practicarás"},
    pt: {upcoming:"Próximas lições", rotation:"As lições alternam entre os capítulos selecionados.", topics:"O que vai praticar"}
  };
  const pathText = (key, lang) => (pathLabels[lang] || pathLabels.en)[key] || "";
  function describe(chapter, lang = "en") {
    const title = typeof chapter?.title === "string" ? chapter.title : "";
    const name = chapter?.names?.[lang] || (lang === "en" ? chapter?.en : "") || title;
    const topics = chapter?.topics?.[lang] || "";
    return {name:String(name || ""), title, topics:Array.isArray(topics) ? topics.join("; ") : String(topics)};
  }
  let pickerCount = 0;
  function create({chapters, selected, lang = "en", disabled = false, onApply}) {
    const t = labels[lang] || labels.en, ids = chapters.map(c => c.id);
    let choice = new Set(selected), busy = false;
    const root = el("form", undefined, "chapter-picker");
    root.dir = lang === "ar" ? "rtl" : "ltr";
    const pickerId = "chapter-picker-" + (++pickerCount);
    root.append(el("h2", t[0]), el("p", t[1], "lesson-muted"));
    const label = el("label", t[8], "chapter-expression-label"), input = el("input");
    input.type = "text"; input.dir = "ltr"; input.placeholder = "1–7 / 1, 3, 6";
    label.append(input); root.append(label);
    const grid = el("fieldset", undefined, "chapter-options");
    grid.append(el("legend", t[8], "sr-only"));
    const boxes = [];
    for (const chapter of chapters) {
      const item = el("label", undefined, "chapter-option"), box = el("input");
      box.type = "checkbox"; box.value = String(chapter.id);
      item.dataset.chapter = String(chapter.id);
      const detail = describe(chapter, lang), copy = el("span", undefined, "chapter-option-copy");
      const heading = el("strong", chapter.id + (detail.name ? ". " + detail.name : ""), "chapter-option-title");
      heading.id = pickerId + "-" + chapter.id + "-title";
      box.setAttribute("aria-labelledby", heading.id); copy.append(heading);
      if (detail.title && detail.title !== detail.name) {
        const original = el("span", detail.title, "chapter-option-original");
        original.lang = "el"; original.dir = "ltr"; copy.append(original);
      }
      if (detail.topics) {
        const topics = el("span", detail.topics, "chapter-option-topics");
        topics.id = pickerId + "-" + chapter.id + "-topics";
        topics.lang = lang; topics.dir = "auto";
        box.setAttribute("aria-describedby", topics.id); copy.append(topics);
      }
      item.append(box, copy); grid.append(item); boxes.push(box);
      box.addEventListener("change", () => { box.checked ? choice.add(chapter.id) : choice.delete(chapter.id); sync(); });
    }
    const summary = el("p", undefined, "chapter-selection-summary"); summary.setAttribute("aria-live", "polite");
    const error = el("p", undefined, "lesson-input-error"); error.setAttribute("role", "alert"); error.hidden = true;
    const actions = el("div", undefined, "chapter-actions");
    const button = (text, fn) => {const b = el("button", text, "secondary"); b.type = "button"; b.addEventListener("click", fn); return b;};
    actions.append(button(t[2], () => {choice = new Set(ids); sync();}), button(t[3], () => {choice.clear(); sync();}));
    const apply = el("button", t[4], "primary"); apply.type = "submit"; actions.append(apply);
    root.append(grid, summary, error, actions, el("p", t[9], "lesson-muted"));
    function sync() {
      input.value = [...choice].sort((a,b) => a-b).join(", ");
      for (const box of boxes) box.checked = choice.has(Number(box.value));
      summary.textContent = choice.size ? t[5] + ": " + input.value : t[6];
      error.hidden = true; input.removeAttribute("aria-invalid");
    }
    function lock() { for (const node of root.querySelectorAll("input,button")) node.disabled = disabled || busy; }
    function read() {
      try { choice = new Set(parse(input.value, ids)); sync(); return true; }
      catch { error.textContent = t[7]; error.hidden = false; input.setAttribute("aria-invalid", "true"); return false; }
    }
    // Parse on submit: changing layout on blur can move the Apply button
    // between pointer-down and click, swallowing the learner's action.
    root.addEventListener("submit", async event => {
      event.preventDefault(); if (disabled || busy || !read()) return;
      busy = true; lock();
      try { await onApply([...choice].sort((a,b) => a-b)); }
      catch { error.textContent = t[10]; error.hidden = false; }
      finally { busy = false; lock(); }
    });
    root.setDisabled = value => { disabled = value; lock(); };
    sync(); lock(); return root;
  }
  const unavailable = {
    ru:"Для части занятий в выбранных главах пока недостаточно материала. Они пропущены без зачёта; можно выбрать дополнительные главы.",
    en:"Some lessons lack enough material in the selected chapters. They are skipped without credit; you can select additional chapters.",
    zh:"所选章节中部分课程的材料不足。这些课程已跳过，不计为完成；您可以选择更多章节。",
    ar:"لا تتوفر مواد كافية لبعض الدروس في الفصول المحددة. تم تجاوزها دون احتساب إتمامها؛ يمكنك اختيار فصول إضافية.",
    es:"Algunas lecciones no tienen suficiente material en los capítulos elegidos. Se omiten sin darlas por completadas; puedes elegir más capítulos.",
    pt:"Algumas lições não têm material suficiente nos capítulos selecionados. São ignoradas sem contar como concluídas; pode selecionar mais capítulos."
  };
  window.LexiChapterPicker = {create, parse, describe, pathText, empty: lang => (labels[lang] || labels.en)[6],
    unavailable: lang => unavailable[lang] || unavailable.en};
})();
