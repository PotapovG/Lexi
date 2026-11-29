"use strict";
(() => {
  // Input assistance only: no answer lookup, transliteration or grading changes.
  const locales = ["ru", "en", "zh", "ar", "es", "pt"];
  const rows = {
    keyboard: ["Греческая клавиатура", "Greek keyboard", "希腊语键盘", "لوحة المفاتيح اليونانية", "Teclado griego", "Teclado grego"],
    help: ["Нажимай на буквы. Буквы с ударением — в отдельном ряду.", "Select letters below. Accented letters have their own row.", "点击下方字母。带重音的字母单独列出。", "اضغط على الحروف أدناه. الحروف ذات النبرة في صف منفصل.", "Pulsa las letras. Las letras con acento tienen su propia fila.", "Seleciona as letras. As letras com acento têm uma fila própria."],
    letters: ["Буквы", "Letters", "字母", "الحروف", "Letras", "Letras"],
    marks: ["Ударения и две точки", "Accents and diaeresis", "重音与分音符", "النبرات وعلامة الفصل", "Acentos y diéresis", "Acentos e trema"],
    uppercase: ["Заглавные буквы", "Uppercase letters", "大写字母", "الحروف الكبيرة", "Mayúsculas", "Maiúsculas"],
    space: ["Пробел", "Space", "空格", "مسافة", "Espacio", "Espaço"],
    backspace: ["Удалить слева", "Delete to the left", "删除前一个字符", "حذف الحرف السابق", "Borrar a la izquierda", "Apagar à esquerda"],
    physical: ["Набирать латинскими клавишами", "Type with Latin keys", "使用拉丁字母键输入", "الكتابة بالمفاتيح اللاتينية", "Escribir con teclas latinas", "Escrever com teclas latinas"],
    physicalHelp: [
      "Включи английскую раскладку. Под буквами показаны клавиши: U → θ, J → ξ, W → ς. Для ударения нажми ; перед гласной, для двух точек — : перед i или y.",
      "Use your English layout. Keys appear below the letters: U → θ, J → ξ, W → ς. Press ; before a vowel for an accent, or : before i or y for a diaeresis.",
      "请使用英语键盘布局。字母下方显示对应按键：U → θ、J → ξ、W → ς。在元音前按 ; 添加重音；在 i 或 y 前按 : 添加分音符。",
      "استخدم تخطيط لوحة المفاتيح الإنجليزية. تظهر المفاتيح أسفل الحروف: U → θ، J → ξ، W → ς. اضغط ; قبل حرف صوتي لإضافة نبرة، أو : قبل i أو y لإضافة علامة الفصل.",
      "Usa la distribución inglesa. Las teclas aparecen debajo de las letras: U → θ, J → ξ, W → ς. Pulsa ; antes de una vocal para poner acento, o : antes de i o y para la diéresis.",
      "Usa o esquema de teclado inglês. As teclas aparecem por baixo das letras: U → θ, J → ξ, W → ς. Prime ; antes de uma vogal para o acento, ou : antes de i ou y para o trema."
    ],
    physicalActive: ["Латинские клавиши → греческие буквы", "Latin keys → Greek letters", "拉丁字母键 → 希腊字母", "المفاتيح اللاتينية ← الحروف اليونانية", "Teclas latinas → letras griegas", "Teclas latinas → letras gregas"],
    pendingAccent: ["Ударение: теперь введи гласную", "Accent: enter a vowel next", "重音：接下来输入元音", "النبرة: أدخل حرفًا صوتيًا الآن", "Acento: escribe una vocal", "Acento: escreve uma vogal"],
    pendingDiaeresis: ["Две точки: теперь введи ι или υ", "Diaeresis: enter ι or υ next", "分音符：接下来输入 ι 或 υ", "علامة الفصل: أدخل ι أو υ الآن", "Diéresis: escribe ι o υ", "Trema: escreve ι ou υ"],
    pendingBoth: ["Ударение и две точки: введи ι или υ", "Accent and diaeresis: enter ι or υ", "重音和分音符：输入 ι 或 υ", "النبرة وعلامة الفصل: أدخل ι أو υ", "Acento y diéresis: escribe ι o υ", "Acento e trema: escreve ι ou υ"]
  };
  const alphabet = Array.from("αβγδεζηθικλμνξοπρσςτυφχψω");
  const marked = Array.from("άέήίόύώϊϋΐΰ");
  const physicalMap = {a:"α",b:"β",c:"ψ",d:"δ",e:"ε",f:"φ",g:"γ",h:"η",i:"ι",j:"ξ",k:"κ",l:"λ",m:"μ",n:"ν",o:"ο",p:"π",q:";",r:"ρ",s:"σ",t:"τ",u:"θ",v:"ω",w:"ς",x:"χ",y:"υ",z:"ζ"};
  const latinFor = Object.fromEntries(Object.entries(physicalMap).map(([key,value]) => [value,key.toUpperCase()]));
  const attached = new WeakMap();
  const preferenceKey = "lexi-greek-input-preferences-v1";
  let serial = 0;
  function preferences() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(preferenceKey) || "{}");
      return {open:saved.open === true,physical:saved.physical === true};
    } catch { return {open:false,physical:false}; }
  }
  function remember(open,physical) {
    try { sessionStorage.setItem(preferenceKey,JSON.stringify({open,physical})); } catch {}
  }
  function element(tag,css,text) {
    const node = document.createElement(tag);
    if (css) node.className = css;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function previousBoundary(value,end) {
    const prefix = value.slice(0,end);
    if (typeof Intl.Segmenter === "function") {
      let boundary = 0;
      for (const part of new Intl.Segmenter("el",{granularity:"grapheme"}).segment(prefix)) boundary = part.index;
      return boundary;
    }
    const points = Array.from(prefix);
    while (points.length && /\p{M}/u.test(points[points.length-1])) points.pop();
    points.pop();
    return points.join("").length;
  }
  function attach(input) {
    if (attached.has(input)) return attached.get(input);
    if (!(input instanceof HTMLInputElement || input instanceof HTMLTextAreaElement)) throw new TypeError("Greek input requires a text field");
    const language = window.LexiUI?.lang?.() || document.documentElement.lang || "ru";
    const localeIndex = Math.max(0,locales.indexOf(language));
    const t = key => rows[key][localeIndex];
    const pref = preferences();
    const root = element("div","greek-input");
    root.lang = locales[localeIndex];
    root.dir = root.lang === "ar" ? "rtl" : "ltr";
    input.lang = "el";
    input.dir = "ltr";
    const prefix = "greek-input-" + (++serial);
    const toggle = element("button","greek-input-toggle",t("keyboard"));
    toggle.type = "button";
    toggle.setAttribute("aria-expanded",String(pref.open));
    toggle.setAttribute("aria-controls",prefix+"-panel");
    const active = element("p","greek-input-active",t("physicalActive"));
    active.hidden = !pref.physical;
    const panel = element("div","greek-input-panel");
    panel.id = prefix+"-panel";
    panel.hidden = !pref.open;
    const help = element("p","greek-input-help",t("help"));
    help.id = prefix+"-help";
    const oldDescription = input.getAttribute("aria-describedby");
    input.setAttribute("aria-describedby",[oldDescription,help.id].filter(Boolean).join(" "));
    const physicalLabel = element("label","greek-input-physical-label");
    const physical = element("input","greek-input-physical");
    physical.type = "checkbox";
    physical.checked = pref.physical;
    physical.id = prefix+"-physical";
    physicalLabel.htmlFor = physical.id;
    physicalLabel.append(physical,element("span","",t("physical")));
    const physicalHelp = element("p","greek-input-help greek-input-physical-help",t("physicalHelp"));
    physicalHelp.id = prefix+"-physical-help";
    physicalHelp.hidden = !physical.checked;
    physical.setAttribute("aria-describedby",physicalHelp.id);
    const status = element("p","greek-input-status");
    status.setAttribute("role","status");
    status.setAttribute("aria-live","polite");
    status.hidden = true;
    let upper = false,composing = false,tonos = false,diaeresis = false;
    const letterButtons = [];
    const disabled = () => input.disabled || input.readOnly || input.matches(":disabled");
    function updateStatus() {
      const key = tonos && diaeresis ? "pendingBoth" : tonos ? "pendingAccent" : diaeresis ? "pendingDiaeresis" : null;
      status.textContent = key ? t(key) : "";
      status.hidden = !key;
    }
    function clearMarks() { tonos = false;diaeresis = false;updateStatus(); }
    // execCommand retains native undo in supporting browsers. The fallback
    // still uses the original field and emits exactly one ordinary input event.
    function replace(text,start=input.selectionStart,end=input.selectionEnd,restoreControlFocus=false) {
      if (disabled() || composing) return;
      start = start ?? input.value.length;
      end = end ?? start;
      const maximum = input.maxLength;
      if (maximum >= 0 && input.value.length - (end-start) + text.length > maximum) return;
      const before = input.value;
      if (before.slice(start,end) === text) {
        input.setSelectionRange(start+text.length,start+text.length);
        return;
      }
      const focused = document.activeElement;
      const keepControlFocus = restoreControlFocus && root.contains(focused) && focused !== physical;
      input.focus({preventScroll:true});
      input.setSelectionRange(start,end);
      let emitted = false;
      const trackInput = () => { emitted = true; };
      input.addEventListener("input",trackInput);
      try {
        if (typeof document.execCommand === "function") document.execCommand(text ? "insertText" : "delete",false,text);
      } catch {}
      input.removeEventListener("input",trackInput);
      if (input.value === before) {
        input.setRangeText(text,start,end,"end");
        if (input.value !== before) input.dispatchEvent(new InputEvent("input",{bubbles:true,inputType:text?"insertText":"deleteContentBackward",data:text || null}));
      } else if (!emitted) {
        input.dispatchEvent(new InputEvent("input",{bubbles:true,inputType:text?"insertText":"deleteContentBackward",data:text || null}));
      }
      if (keepControlFocus && focused.isConnected && !focused.disabled) focused.focus({preventScroll:true});
    }
    function addMarks(letter) {
      const lower = letter.toLowerCase();
      let result = letter;
      if (diaeresis && (lower === "ι" || lower === "υ")) result += "\u0308";
      if (tonos && "αεηιουω".includes(lower)) result += "\u0301";
      clearMarks();
      return result.normalize("NFC");
    }
    function insertLetter(letter,restoreControlFocus=false) {
      if (disabled() || composing) return;
      replace(addMarks(letter),undefined,undefined,restoreControlFocus);
    }
    function remove(restoreControlFocus=false) {
      if (disabled() || composing) return;
      if (tonos || diaeresis) { clearMarks();return; }
      const end = input.selectionEnd ?? input.value.length;
      let start = input.selectionStart ?? end;
      if (start === end) start = previousBoundary(input.value,start);
      if (start !== end) replace("",start,end,restoreControlFocus);
    }
    function actionButton(label,action,text,fn) {
      const button = element("button","greek-input-key greek-input-action",text);
      button.type = "button";
      button.dataset.action = action;
      button.setAttribute("aria-label",label);
      button.title = label;
      button.addEventListener("click",event => { if (!disabled() && !composing) fn(event); });
      return button;
    }
    function keyGroup(characters,label) {
      const group = element("div","greek-input-group");
      const heading = element("p","greek-input-group-label",label);
      const grid = element("div","greek-input-keys");
      grid.dir = "ltr";
      grid.setAttribute("role","group");
      grid.setAttribute("aria-label",label);
      for (const letter of characters) {
        const button = element("button","greek-input-key greek-input-letter");
        button.type = "button";
        button.lang = "el";
        button.dir = "ltr";
        button.dataset.letter = letter;
        const glyph = element("span","greek-input-glyph",letter);
        const hint = element("small","greek-input-latin",latinFor[letter] || "");
        hint.setAttribute("aria-hidden","true");
        hint.hidden = !physical.checked || !latinFor[letter];
        button.setAttribute("aria-label",letter);
        button.append(glyph,hint);
        button.addEventListener("click",event => insertLetter(glyph.textContent,event.detail === 0));
        letterButtons.push({button,glyph,hint,letter});
        grid.append(button);
      }
      group.append(heading,grid);
      return group;
    }
    const keys = keyGroup(alphabet,t("letters"));
    const accents = keyGroup(marked,t("marks"));
    const controls = element("div","greek-input-controls");
    const uppercase = actionButton(t("uppercase"),"uppercase","⇧",() => {
      upper = !upper;
      uppercase.setAttribute("aria-pressed",String(upper));
      for (const item of letterButtons) {
        // Final sigma stays available explicitly, rather than being guessed.
        const letter = upper && item.letter !== "ς" ? item.letter.toUpperCase().normalize("NFC") : item.letter;
        item.glyph.textContent = letter;
        item.button.setAttribute("aria-label",letter);
      }
    });
    uppercase.setAttribute("aria-pressed","false");
    const space = actionButton(t("space"),"space",t("space"),event => { clearMarks();replace(" ",undefined,undefined,event.detail === 0); });
    const backspace = actionButton(t("backspace"),"backspace","⌫",event => remove(event.detail === 0));
    controls.append(uppercase,space,backspace);
    panel.append(help,keys,accents,controls,physicalLabel,physicalHelp);
    root.append(toggle,active,panel,status);
    // Pointer typing keeps the input selection/focus and avoids reopening a
    // device keyboard. Tab/Enter remains ordinary native button navigation.
    root.addEventListener("pointerdown",event => {
      if (event.button === 0 && event.target.closest(".greek-input-key")) event.preventDefault();
    });
    toggle.addEventListener("click",() => {
      if (disabled()) return;
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded",String(!panel.hidden));
      remember(!panel.hidden,physical.checked);
    });
    physical.addEventListener("change",() => {
      clearMarks();
      active.hidden = !physical.checked;
      physicalHelp.hidden = !physical.checked;
      for (const item of letterButtons) item.hint.hidden = !physical.checked || !latinFor[item.letter];
      remember(!panel.hidden,physical.checked);
    });
    input.addEventListener("compositionstart",() => { composing = true;clearMarks(); });
    input.addEventListener("compositionend",() => { composing = false; });
    input.addEventListener("blur",clearMarks);
    input.addEventListener("input",clearMarks);
    input.addEventListener("keydown",event => {
      if (!physical.checked || disabled() || composing || event.isComposing || event.keyCode === 229 || event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return;
      if ((event.key === "Backspace" || event.key === "Escape") && (tonos || diaeresis)) {
        event.preventDefault();clearMarks();return;
      }
      if (event.key === ";" || event.key === ":") {
        event.preventDefault();
        if (event.key === ";") tonos = !tonos; else diaeresis = !diaeresis;
        updateStatus();return;
      }
      if (/^[a-z]$/i.test(event.key)) {
        event.preventDefault();
        const letter = physicalMap[event.key.toLowerCase()];
        insertLetter(event.key === event.key.toUpperCase() ? letter.toUpperCase() : letter);
      } else if (event.key.length === 1 || event.key === "Enter") clearMarks();
    });
    function syncDisabled() {
      const locked = disabled();
      root.setAttribute("aria-disabled",String(locked));
      for (const control of root.querySelectorAll("button,input")) control.disabled = locked;
      if (locked) clearMarks();
    }
    // Only observe this field; no document-wide listener or retained input list.
    const observer = new MutationObserver(syncDisabled);
    observer.observe(input,{attributes:true,attributeFilter:["disabled","readonly"]});
    syncDisabled();
    attached.set(input,root);
    return root;
  }
  window.LexiGreekInput = Object.freeze({attach});
})();
