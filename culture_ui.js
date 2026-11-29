"use strict";
// One existing Culture section; shared quiz, vocabulary, receipts and SRS engines.
(() => {
  const $=id=>document.getElementById(id);
  const ui={
    ru:{beta:"Бета · факты сверены с источниками. Независимая проверка носителем греческого ещё не завершена.",title:"Культура Кипра",intro:"320 вопросов, 500 слов и 14 кратких уроков о государстве, истории, географии и жизни Кипра. Вопросы на греческом, переводы и объяснения на русском или английском.",unofficial:"Независимый учебный тренажёр — не официальный государственный экзамен.",available:"Доступно вопросов",mastered:"Освоено фактов",weak:"Мои ошибки",language:"Язык перевода",duration:"Тренировка",srs:"Интервальное повторение (SRS)",topics:"Темы экзамена",start:"Начать тренировку",review:"Повторить ошибки",exam:"Начать экзамен · 25/45",examInfo:"Нужны минимум 25 опубликованных и актуальных разных фактов.",examReady:"25 вопросов · 45 минут · только греческий до завершения.",rules:"Можно менять ответы, отмечать вопросы и продолжать после перезагрузки. Переводы, теория и словарь закрыты до завершения. Ориентир для гражданства: 15 из 25 (60%). Пропущенные вопросы считаются ошибками.",empty:"Нет опубликованных вопросов с действующей проверкой.",noWeak:"Ошибок для повторения пока нет.",loading:"Загружаю темы и прогресс…",failed:"Не удалось загрузить Culture: ",noSelection:"Выбери хотя бы одну доступную тему.",started:"Открываю тренировку…",disabled:"Нет доступных вопросов для этой выборки.",langNotice:"Для Culture переводы пока доступны только на русском и английском.",study:"Учиться",vocabulary:"Словарь",mistakes:"Ошибки",examTab:"Пробный экзамен",theory:"Краткие уроки",history:"Последние 10 попыток",noHistory:"Завершённых попыток пока нет.",due:"Повторить вопросы по расписанию",wordReview:"Повторить ошибки в словах",mistakesNote:"Здесь ошибки из тренировок и завершённых экзаменов Culture. Ошибки в словах повторяются в словарных карточках.",search:"Поиск EL / RU / EN",find:"Найти",saved:"Мои слова",save:"☆ Сохранить",remove:"★ Сохранено",known:"Знакомо из греческого курса",source:"Источник",related:"Связанные вопросы",practice:"Практика темы",found:"Найдено",none:"Ничего не найдено.",locked:"Во время экзамена учебные материалы закрыты.",allTopics:"Все темы",previous:"Предыдущие слова",next:"Следующие слова"},
    en:{beta:"Beta · facts checked against sources. Independent native Greek review is still pending.",title:"Cyprus Culture",intro:"320 questions, 500 words and 14 short lessons on Cypriot government, history, geography and daily life. Greek questions with Russian or English translations and explanations.",unofficial:"Independent study tool — not an official government examination.",available:"Available questions",mastered:"Facts mastered",weak:"Mistakes",language:"Translation language",duration:"Study session",srs:"Spaced repetition (SRS)",topics:"Exam topics",start:"Start practice",review:"Review mistakes",exam:"Start mock exam · 25/45",examInfo:"At least 25 current, published distinct facts are required.",examReady:"25 questions · 45 minutes · Greek only until completion.",rules:"Change answers, flag questions and resume after reloading. Translations, theory and vocabulary stay locked until completion. Citizenship reference threshold: 15/25 (60%). Unanswered questions count as mistakes.",empty:"No published questions have a current review.",noWeak:"No mistakes to review yet.",loading:"Loading topics and progress…",failed:"Could not load Culture: ",noSelection:"Select at least one available topic.",started:"Starting practice…",disabled:"No questions available for this selection.",langNotice:"Culture translations are currently available only in Russian and English.",study:"Study",vocabulary:"Vocabulary",mistakes:"Mistakes",examTab:"Mock exam",theory:"Short lessons",history:"Last 10 attempts",noHistory:"No completed attempts yet.",due:"Spaced question review",wordReview:"Review vocabulary mistakes",mistakesNote:"Review mistakes from Culture practice and completed exams. Vocabulary mistakes use the word cards.",search:"Search EL / RU / EN",find:"Search",saved:"My words",save:"☆ Save word",remove:"★ Saved",known:"Familiar from the Greek course",source:"Source",related:"Related questions",practice:"Practise topic",found:"Found",none:"No matching words.",locked:"Study materials are locked during the exam.",allTopics:"All topics",previous:"Previous words",next:"Next words"}
  };
  let meta=null,stats=null,working=false,pane="study",offset=0,wordIds="",generation=0;
  const locale=()=>$("culture-lang").value==="ru"?"ru":"en";
  const t=key=>ui[locale()][key];
  const err=value=>{$("culture-status").textContent=value;};
  const api=(...args)=>window.lexiCultureBridge.api(...args);
  const node=(tag,value,cls)=>{const el=document.createElement(tag);if(value!==undefined)el.textContent=String(value);if(cls)el.className=cls;return el;};
  const topicName=(topic,lang)=>topic?.[lang==="ru"?"ru":"en"]||topic?.en||topic?.code||"";
  function save(){try{localStorage.setItem("lexi-culture-settings",JSON.stringify({lang:locale(),duration:$("culture-duration").value,srs:$("culture-srs").checked,topics:[...$("culture-topics").querySelectorAll("input:checked")].map(x=>x.value)}));}catch{}}
  function previous(){try{return JSON.parse(localStorage.getItem("lexi-culture-settings")||"null")||{};}catch{return {};}}
  function render(){
    $("culture-view").lang=locale();$("culture-view").dir="ltr";
    for(const [id,key] of Object.entries({beta:"beta",title:"title",intro:"intro",unofficial:"unofficial","available-label":"available","mastered-label":"mastered","weak-label":"weak","srs-label":"srs","topics-title":"topics",start:"start",review:"review",exam:"exam",due:"due","theory-title":"theory","history-title":"history","exam-rules":"rules","word-review":"wordReview","mistakes-note":"mistakesNote","dictionary-title":"vocabulary","search-label":"search","dictionary-topic-label":"topics","search-button":"find","saved-label":"saved"}))$("culture-"+id).textContent=t(key);
    $("culture-lang-label").firstChild.textContent=t("language")+" ";$("culture-duration-label").firstChild.textContent=t("duration")+" ";
    for(const option of $("culture-duration").options)option.textContent=option.value+(locale()==="ru"?" мин":" min");
    document.querySelectorAll("[data-culture-pane]").forEach(b=>{b.textContent=t(b.dataset.culturePane==="exam"?"examTab":b.dataset.culturePane);b.setAttribute("aria-pressed",String(b.dataset.culturePane===pane));});
    $("culture-available").textContent=String(meta?.available||0);$("culture-mastered").textContent=String(stats?.masteredFacts||0);$("culture-weak-count").textContent=String(stats?.weak||0);
    const host=$("culture-topics"),selected=host.children.length?[...host.querySelectorAll("input:checked")].map(x=>x.value):previous().topics;
    host.replaceChildren();
    for(const topic of meta?.topics||[]){
      const row=node("label",undefined,"culture-topic"),checkbox=node("input");checkbox.type="checkbox";checkbox.value=topic.code;checkbox.disabled=!topic.count;
      checkbox.checked=topic.count>0&&(!Array.isArray(selected)||selected.includes(topic.code));checkbox.addEventListener("change",save);
      row.append(checkbox,node("span",topicName(topic,locale())),node("small",topic.count||0));host.append(row);
    }
    const select=$("culture-dictionary-topic"),chosen=select.value;select.replaceChildren();
    for(const topic of [{code:"all",ru:t("allTopics"),en:t("allTopics")},...(meta?.topics||[])]){const option=node("option",topicName(topic,locale()));option.value=topic.code;select.append(option);}
    if([...select.options].some(x=>x.value===chosen))select.value=chosen;
    const hasItems=(meta?.available||0)>0,examReady=(stats?.availableFacts||0)>=25&&(meta?.available||0)>=25;
    $("culture-start").disabled=working||!hasItems;$("culture-due").disabled=working||!hasItems;
    $("culture-review").disabled=working||!hasItems||!(stats?.weak>0);$("culture-exam").disabled=working||!examReady;
    $("culture-exam-status").textContent=examReady?t("examReady"):t("examInfo");
    $("culture-dictionary-prev").setAttribute("aria-label",t("previous"));$("culture-dictionary-next").setAttribute("aria-label",t("next"));
  }
  async function choosePane(value){
    if(!["study","vocabulary","mistakes","exam"].includes(value))return;
    if(pane==="vocabulary")window.lexiCultureVocab?.onLeave();
    pane=value;
    for(const key of ["study","vocabulary","mistakes","exam"])$("culture-"+key+"-pane").hidden=key!==pane;
    $("culture-vocab-view").hidden=pane!=="vocabulary";render();
    if(pane==="vocabulary")await Promise.all([window.lexiCultureVocab.onOpen(),dictionary()]);
    else if(pane==="study")await theory();
    else if(pane==="exam")await history();
  }
  async function open(){
    const ticket=++generation;err(t("loading"));
    try{
      if(!window.lexiCultureBridge?.loggedIn())return;
      const [catalog,summary,exam]=await Promise.all([api("catalog?scope=culture"),api("stats?scope=culture"),api("culture/exam")]);
      if(ticket!==generation)return;
      if(exam.status==="active"){await window.lexiCultureBridge.viewExam(exam.sessionId);return;}
      meta=catalog;stats=summary;render();
      err(!meta.available?t("empty"):!["ru","en"].includes($("lang").value)?t("langNotice"):"");
      await choosePane(pane);
    }catch(error){if(ticket===generation)err(t("failed")+String(error.message||error));}
  }
  async function practice(mode,overrides={}){
    if(working||!meta?.available)return;
    const selected=[...$("culture-topics").querySelectorAll("input:checked")].map(x=>x.value);
    if(!selected.length&&!overrides.topics&&!overrides.ids){err(t("noSelection"));return;}
    working=true;render();err(t("started"));
    try{
      const ok=await window.lexiCultureBridge.start({scope:"culture",mode,topics:selected.join(","),lang:locale(),duration:Number($("culture-duration").value),count:25,srsOptIn:$("culture-srs").checked,...overrides});
      if(!ok)err(t("disabled"));
    }catch(error){err(t("failed")+String(error.message||error));}
    finally{working=false;render();}
  }
  function sourceLink(source){const a=node("a",source.title||t("source"));if(source.url?.startsWith("https://")){a.href=source.url;a.target="_blank";a.rel="noopener noreferrer";}return a;}
  async function theory(){
    const ticket=generation,lang=locale(),host=$("culture-theory");host.replaceChildren();
    try{
      const data=await api("culture/materials?lang="+lang);if(ticket!==generation||lang!==locale())return;
      for(const lesson of data.lessons){
        const block=node("details",undefined,"culture-theory-item");block.append(node("summary",lesson.title));
        const greek=node("p",lesson.greek,"culture-prose");greek.lang="el";block.append(greek,node("p",lesson.body,"culture-prose quiet"));
        const links=node("ul");for(const source of lesson.sources){const li=node("li");li.append(sourceLink(source));links.append(li);}block.append(links);
        const button=node("button",t("practice"),"secondary compact");button.type="button";button.addEventListener("click",()=>practice("all",{topics:lesson.topic}));block.append(button);host.append(block);
      }
    }catch(error){host.textContent=error.message==="active_culture_exam"?t("locked"):t("failed")+error.message;}
  }
  async function history(){
    const ticket=generation,host=$("culture-exam-history");host.replaceChildren();
    try{
      const data=await api("culture/exam");if(ticket!==generation)return;
      if(data.status==="active"){await window.lexiCultureBridge.viewExam(data.sessionId);return;}
      if(!data.history.length){host.textContent=t("noHistory");return;}
      for(const attempt of data.history){
        const button=node("button",new Date(attempt.finishedAt).toLocaleString(locale())+" · "+attempt.score+"/25","secondary culture-history-item");button.type="button";
        button.addEventListener("click",async()=>{try{await window.lexiCultureBridge.viewExam(attempt.sessionId);}catch(error){err(t("failed")+error.message);}});host.append(button);
      }
    }catch(error){host.textContent=t("failed")+error.message;}
  }
  async function dictionary(){
    const ticket=++dictionary.ticket,ownerGeneration=generation,lang=locale();
    const host=$("culture-dictionary"),status=$("culture-dictionary-status");host.replaceChildren();status.textContent=t("loading");
    try{
      const params=new URLSearchParams({scope:"culture",lang,q:$("culture-search").value,topic:$("culture-dictionary-topic").value||"all",saved:$("culture-saved-only").checked?"1":"0",offset,ids:wordIds});
      const data=await api("vocab/words?"+params);if(ticket!==dictionary.ticket||ownerGeneration!==generation||lang!==locale())return;
      status.textContent=t("found")+": "+data.total+(data.total?" · "+(offset+1)+"–"+(offset+data.words.length):" · "+t("none"));
      $("culture-dictionary-prev").disabled=offset===0;$("culture-dictionary-next").disabled=offset+data.words.length>=data.total;
      for(const word of data.words){
        const row=node("article",undefined,"culture-word");row.id="dictionary-"+word.id;
        const heading=node("h4",word.gr);heading.lang="el";row.append(heading,node("p",word.translation));
        if(word.knownFromGreek)row.append(node("small",t("known"),"quiet"));
        const example=node("p",word.example,"culture-prose");example.lang="el";row.append(example,node("p",word.exampleTranslation,"quiet"));
        const controls=node("div",undefined,"culture-actions"),saveButton=node("button",word.saved?t("remove"):t("save"),"secondary compact");saveButton.type="button";saveButton.setAttribute("aria-pressed",String(word.saved));
        saveButton.addEventListener("click",async()=>{
          saveButton.disabled=true;
          try{const result=await api("vocab/save",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({scope:"culture",id:word.id,saved:!word.saved,requestId:crypto.randomUUID()})});
            word.saved=result.saved;saveButton.textContent=word.saved?t("remove"):t("save");saveButton.setAttribute("aria-pressed",String(word.saved));
          }catch(error){status.textContent=t("failed")+error.message;}finally{saveButton.disabled=false;}
        });controls.append(saveButton);
        const sound=node("button","♪","secondary compact");sound.type="button";sound.setAttribute("aria-label",locale()==="ru"?"Послушать слово":"Hear word");sound.disabled=!(window.LexiWordAudio?.available(word.wordAudio));
        sound.addEventListener("click",()=>window.LexiWordAudio.play(word.wordAudio,{}));controls.append(sound);
        if(word.questionIds.length){const button=node("button",t("related"),"secondary compact");button.type="button";button.addEventListener("click",()=>practice("all",{ids:word.questionIds.join(","),topics:""}));controls.append(button);}
        row.append(controls,sourceLink(word.source));host.append(row);
      }
    }catch(error){if(ticket===dictionary.ticket)status.textContent=error.message==="active_culture_exam"?t("locked"):t("failed")+error.message;}
  }
  dictionary.ticket=0;
  async function mockExam(){if(working||(stats?.availableFacts||0)<25)return;working=true;render();try{await window.lexiCultureBridge.startExam();}catch(error){err(t("failed")+error.message);}finally{working=false;render();}}
  const preference=previous();$("culture-lang").value=["ru","en"].includes(preference.lang)?preference.lang:$("lang").value==="ru"?"ru":"en";
  if(["10","20","30","45"].includes(String(preference.duration)))$("culture-duration").value=String(preference.duration);$("culture-srs").checked=preference.srs===true;
  for(const id of ["culture-duration","culture-srs"])$(id).addEventListener("change",save);
  $("culture-lang").addEventListener("change",()=>{save();render();window.lexiCultureVocab.onLanguageChange();choosePane(pane);});
  document.querySelectorAll("[data-culture-pane]").forEach(button=>button.addEventListener("click",()=>choosePane(button.dataset.culturePane)));
  $("culture-start").addEventListener("click",()=>practice("all"));$("culture-review").addEventListener("click",()=>practice("weak",{topics:""}));$("culture-due").addEventListener("click",()=>practice("srs_due",{srsOptIn:true}));$("culture-exam").addEventListener("click",mockExam);
  $("culture-word-review").addEventListener("click",async()=>{await choosePane("vocabulary");window.lexiCultureVocab.review();});
  $("culture-dictionary-topic").addEventListener("change",()=>{wordIds="";offset=0;dictionary();});
  $("culture-search-form").addEventListener("submit",event=>{event.preventDefault();wordIds="";offset=0;dictionary();});$("culture-saved-only").addEventListener("change",()=>{wordIds="";offset=0;dictionary();});
  $("culture-dictionary-prev").addEventListener("click",()=>{offset=Math.max(0,offset-50);dictionary();});$("culture-dictionary-next").addEventListener("click",()=>{offset+=50;dictionary();});
  document.addEventListener("lexi:logout",()=>{generation++;dictionary.ticket++;meta=stats=null;offset=0;wordIds="";for(const id of ["culture-theory","culture-dictionary","culture-exam-history"])$(id).replaceChildren();$("culture-dictionary-status").textContent="";err("");render();});
  window.lexiCulture={ensureTopics:async()=>{if(!meta)meta=await api("catalog?scope=culture");},onOpen:open,onLanguageChange:()=>{if(!$("culture-view").hidden){$("culture-lang").value=$("lang").value==="ru"?"ru":"en";render();choosePane(pane);}},onSessionFinished:()=>{stats=null;},onLeave:()=>window.lexiCultureVocab.onLeave(),
    showWords:async ids=>{wordIds=ids.join(",");offset=0;$("culture-search").value="";$("culture-dictionary-topic").value="all";$("culture-saved-only").checked=false;pane="vocabulary";await window.LexiApp.setPage("culture");},
    topicLabel:(code,lang)=>topicName(meta?.topics?.find(x=>x.code===code),lang||locale())};
})();
