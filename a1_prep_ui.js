"use strict";
(() => {
  // Syllabus navigation and self-practice only. Scored work uses ordinary Weak Points.
  const locales=["ru","en","zh","ar","es","pt"];
  const copy={
    title:["Подготовка к А1","A1 preparation","A1 备考","التحضير لمستوى A1","Preparación A1","Preparação A1"],
    eyebrow:["ПО СПИСКУ ПРЕПОДАВАТЕЛЯ","YOUR TEACHER’S CHECKLIST","根据教师清单","وفق قائمة المعلّم","SEGÚN LA LISTA DEL PROFESOR","SEGUNDO A LISTA DO PROFESSOR"],
    intro:["Темы, конструкции и диалоги с экзаменационных листов. Выбери, что повторить, и проверь себя на упражнениях.","Topics, language patterns and dialogues from your exam handouts. Choose what to review and practise with exercises.","复习考试清单中的主题、句型和对话，选择需要巩固的内容并完成练习。","موضوعات وتراكيب وحوارات من أوراق الامتحان. اختر ما تريد مراجعته وتدرّب بالتمارين.","Temas, estructuras y diálogos de las hojas del examen. Elige qué repasar y practica con ejercicios.","Temas, estruturas e diálogos das folhas do exame. Escolhe o que rever e pratica com exercícios."],
    entryText:["5 тем · 6 типов диалогов · упражнения и разбор ошибок","5 topics · 6 dialogue types · exercises and feedback","5 个主题 · 6 类对话 · 练习与讲解","٥ موضوعات · ٦ أنواع حوار · تمارين وشرح الأخطاء","5 temas · 6 tipos de diálogo · ejercicios y explicaciones","5 temas · 6 tipos de diálogo · exercícios e explicações"],
    open:["Открыть подготовку","Open preparation","开始备考","فتح التحضير","Abrir preparación","Abrir preparação"],
    mock:["К пробным экзаменам","Practice exams","模拟考试","الاختبارات التدريبية","Exámenes de práctica","Exames de prática"],
    back:["К подготовке А1","Back to A1 preparation","返回 A1 备考","العودة إلى تحضير A1","Volver a la preparación A1","Voltar à preparação A1"],
    trainAll:["Смешанная тренировка","Mixed practice","综合练习","تدريب مختلط","Práctica mixta","Prática mista"],
    trainTopic:["Тренировать тему","Practise this topic","练习此主题","التدرّب على الموضوع","Practicar este tema","Praticar este tema"],
    trainObjective:["Тренировать","Practise","开始练习","تدرّب","Practicar","Praticar"],
    trainDialogue:["Тренировать реплики","Practise dialogue lines","练习对话表达","التدرّب على العبارات","Practicar las expresiones","Praticar as expressões"],
    topics:["Что нужно знать","What to know","需要掌握的内容","ما تحتاج إلى معرفته","Qué debes saber","O que precisas de saber"],
    dialogues:["Диалоги к экзамену","Exam dialogues","考试对话","حوارات الامتحان","Diálogos para el examen","Diálogos para o exame"],
    dialogueIntro:["Разыграй ситуацию вслух: сначала без образца, затем сверь реплики и пункты. Отметки ниже — твоя самопроверка; они не влияют на результаты упражнений.","Act out the situation aloud, first without the model, then compare your lines with the checklist. The checks below are your self-assessment and do not affect exercise results.","先不看示例，大声演练情景，再对照示例和清单。下面的勾选仅用于自查，不影响练习成绩。","مثّل الموقف بصوت عالٍ دون المثال أولًا، ثم قارن عباراتك بالقائمة. العلامات أدناه للتقييم الذاتي ولا تؤثر في نتائج التمارين.","Representa la situación en voz alta, primero sin el ejemplo; después compara tus frases con la lista. Las marcas son una autoevaluación y no afectan a los resultados.","Representa a situação em voz alta, primeiro sem o exemplo; depois compara as tuas frases com a lista. As marcas são uma autoavaliação e não afetam os resultados."],
    checklist:["Проверить себя","Check yourself","自查清单","راجع أداءك","Comprueba tu trabajo","Verifica o teu desempenho"],
    model:["Показать пример беседы","Show a model conversation","查看对话示例","عرض مثال للحوار","Mostrar un diálogo de ejemplo","Mostrar um exemplo de diálogo"],
    modelNote:["Авторский пример для самостоятельной практики. Можно отвечать иначе, сохраняя смысл и нужную грамматику.","An original model for self-practice. Other answers are possible when the meaning and grammar fit.","这是为自主练习编写的示例。只要意思和语法合适，也可以使用其他回答。","مثال مؤلّف للتدرّب الذاتي. يمكن الإجابة بصيغ أخرى ما دام المعنى والقواعد مناسبين.","Ejemplo original para practicar por tu cuenta. Puedes responder de otra forma si el sentido y la gramática son adecuados.","Exemplo original para prática autónoma. Podes responder de outra forma se o sentido e a gramática forem adequados."],
    examples:["Примеры","Examples","示例","أمثلة","Ejemplos","Exemplos"],
    pages:["Страницы в списке: {n}","Pages in the checklist: {n}","清单中的页码：{n}","الصفحات في القائمة: {n}","Páginas de la lista: {n}","Páginas da lista: {n}"],
    chapters:["Главы {n}","Chapters {n}","第 {n} 章","الفصول {n}","Capítulos {n}","Capítulos {n}"],
    source:["Основа подготовки","Preparation source","备考依据","مصدر التحضير","Fuente de la preparación","Fonte da preparação"],
    sourceDefault:["По трём листам преподавателя.","Based on the teacher’s three handouts.","依据教师的三页资料。","بناءً على أوراق المدرّس الثلاث.","Basado en las tres hojas del profesor.","Baseado nas três folhas do professor."],
    notes:["О программе и прогрессе","About the plan and progress","关于计划和进度","عن الخطة والتقدّم","Sobre el plan y el progreso","Sobre o plano e o progresso"],
    progressNote:["Пройденные задания учитываются за всё время, ответы и ошибки — за последние {days} дней. Чтение примеров и отметки самопроверки не считаются знанием темы. Это не оценка за экзамен.","Task coverage accumulates over time; answer counts and mistakes cover the last {days} days. Reading examples and self-checks do not count as mastery. This is not an exam grade.","已练题目数为累计数据，作答和错误统计涵盖最近 {days} 天。阅读示例和自查勾选不计为掌握，也不属于考试成绩。","تتراكم الأسئلة المتدرَّب عليها مع الوقت؛ وتشمل الإجابات والأخطاء آخر {days} يومًا. قراءة الأمثلة وعلامات التقييم الذاتي لا تعني الإتقان. هذه ليست درجة امتحان.","Los ejercicios practicados se acumulan; las respuestas y los errores corresponden a los últimos {days} días. Leer ejemplos y marcar casillas no demuestra dominio. No es una nota de examen.","Os exercícios praticados acumulam-se; as respostas e os erros correspondem aos últimos {days} dias. Ler exemplos e marcar caixas não demonstra domínio. Não é uma nota de exame."],
    noEvidence:["Ещё не тренировалось","Not practised yet","尚未练习","لم يُتدرّب عليه بعد","Aún sin practicar","Ainda sem prática"],
    noRecent:["Нет недавних ответов","No recent answers","近期没有作答","لا توجد إجابات حديثة","Sin respuestas recientes","Sem respostas recentes"],
    evidence:["За {days} дней: {correct} верных из {answers}","Last {days} days: {correct} correct of {answers}","最近 {days} 天：答对 {correct} / {answers}","آخر {days} يومًا: {correct} صحيحة من {answers}","Últimos {days} días: {correct} correctas de {answers}","Últimos {days} dias: {correct} certas de {answers}"],
    coverage:["Пройдено за всё время: {done} из {total}","Tasks practised overall: {done} of {total}","累计已练题目：{done} / {total}","إجمالي الأسئلة المتدرَّب عليها: {done} من {total}","Ejercicios practicados en total: {done} de {total}","Exercícios praticados no total: {done} de {total}"],
    responseTypes:["Ввод ответа: {typed} · выбор ответа: {choice}","Typed answers: {typed} · choices: {choice}","输入答案：{typed} · 选择答案：{choice}","إجابات مكتوبة: {typed} · اختيارات: {choice}","Respuestas escritas: {typed} · opciones elegidas: {choice}","Respostas escritas: {typed} · escolhas: {choice}"],
    errors:["Ошибки в последних ответах: {n}","Tasks with recent mistakes: {n}","近期回答有误的题目：{n}","أسئلة بها أخطاء حديثة: {n}","Ejercicios con errores recientes: {n}","Exercícios com erros recentes: {n}"],
    unavailable:["Упражнения для этого пункта ещё не добавлены.","Exercises for this objective have not been added yet.","此项目的练习尚未添加。","لم تُضف تمارين لهذا البند بعد.","Aún no se han añadido ejercicios para este punto.","Ainda não foram adicionados exercícios para este ponto."],
    loading:["Загружаем программу подготовки…","Loading your preparation plan…","正在加载备考计划…","جارٍ تحميل خطة التحضير…","Cargando el plan de preparación…","A carregar o plano de preparação…"],
    error:["Не удалось загрузить подготовку. Попробуй ещё раз.","Could not load preparation. Please try again.","无法加载备考内容，请重试。","تعذّر تحميل التحضير. حاول مرة أخرى.","No se pudo cargar la preparación. Inténtalo de nuevo.","Não foi possível carregar a preparação. Tenta novamente."],
    retry:["Повторить","Try again","重试","حاول مرة أخرى","Reintentar","Tentar novamente"],
    busy:["Дождись сохранения текущего ответа, затем попробуй ещё раз.","Wait for the current answer to save, then try again.","请等待当前答案保存完成后重试。","انتظر حفظ الإجابة الحالية ثم حاول مرة أخرى.","Espera a que se guarde la respuesta actual y vuelve a intentarlo.","Espera que a resposta atual seja guardada e tenta novamente."],
    changed:["Программа обновилась. Выбери упражнение ещё раз.","The plan has changed. Choose an exercise again.","计划已更新，请重新选择练习。","تحدّثت الخطة. اختر التمرين مرة أخرى.","El plan ha cambiado. Elige un ejercicio de nuevo.","O plano foi atualizado. Escolhe um exercício novamente."],
    login:["Войди, чтобы сохранить прогресс подготовки.","Sign in to keep your preparation progress.","请登录以保存备考进度。","سجّل الدخول لحفظ تقدّمك في التحضير.","Inicia sesión para guardar tu progreso.","Inicia sessão para guardar o teu progresso."],
    scope:["Тренировка по экзаменационному списку","Practice from the exam checklist","按考试清单练习","تدريب وفق قائمة الامتحان","Práctica según la lista del examen","Prática segundo a lista do exame"],
    selfOnly:["Самопроверка беседы сохраняется только пока открыт этот раздел.","Dialogue self-checks last only while this section is open.","对话自查勾选仅在此页面打开期间保留。","تبقى علامات التقييم الذاتي للحوار ما دام هذا القسم مفتوحًا فقط.","La autoevaluación del diálogo se conserva solo mientras esta sección esté abierta.","A autoavaliação do diálogo é mantida apenas enquanto esta secção estiver aberta."],
    refreshed:["Обновить прогресс","Refresh progress","刷新进度","تحديث التقدّم","Actualizar progreso","Atualizar progresso"]
  };
  for(const [key,row] of Object.entries(copy))if(row.length!==6||row.some(v=>!v))throw Error("A1 prep locale incomplete: "+key);
  const app=()=>window.LexiApp;
  const lang=()=>locales.includes(app()?.currentLang?.())?app().currentLang():"ru";
  const t=(key,values={})=>Object.entries(values).reduce((s,[key,value])=>s.replaceAll("{"+key+"}",String(value)),copy[key]?.[locales.indexOf(lang())]||key);
  const text=value=>typeof value==="string"?value:value?.[lang()]||"";
  const node=(tag,value,css)=>{const el=document.createElement(tag);if(value!==undefined)el.textContent=String(value);if(css)el.className=css;return el;};
  const greek=(tag,value,css)=>{const el=node(tag,value,css);el.lang="el";el.dir="ltr";return el;};
  const button=(label,fn,key,primary=false)=>{const el=node("button",label,"a1-prep-button"+(primary?" a1-prep-primary":""));el.type="button";if(key)el.dataset.prep=key;el.addEventListener("click",()=>Promise.resolve(fn()).catch(()=>{}));return el;};
  const number=value=>Number.isFinite(Number(value))?Math.max(0,Number(value)):0;
  let state=null,epoch=0;
  const alive=s=>Boolean(s&&state===s&&s.epoch===epoch&&s.active&&s.owner===app()?.accountKey?.()&&app()?.loggedIn?.());
  const shown=s=>alive(s)&&s.host?.isConnected&&!document.getElementById("exam-view")?.hidden;
  function reset(){
    if(state){state.controller?.abort();state.host=null;state.active=false;}
    state=null;epoch++;
  }
  function deactivate(){
    if(!state)return;
    state.controller?.abort();state.controller=null;state.loading=false;state.busy=false;state.active=false;state.host=null;epoch++;state.epoch=epoch;
    state.selfChecks.clear();
  }
  function entry(onOpen){
    const box=node("section",undefined,"a1-prep-entry");box.dataset.prepEntry="";
    const content=node("div");content.append(node("p",t("eyebrow"),"a1-prep-eyebrow"),node("h2",t("title")),node("p",t("entryText")));
    box.append(content,button(t("open"),onOpen,"open",true));return box;
  }
  function progress(parent,value={},cardCount){
    const answers=number(value.answers),available=number(value.availableCards??cardCount),done=Math.min(available,number(value.practicedCards));
    const box=node("div",undefined,"a1-prep-progress");box.dataset.prepEvidence="";
    box.append(node("strong",answers?t("evidence",{correct:number(value.correctAnswers),answers,days:state?.data?.progressWindowDays||30}):t(done?"noRecent":"noEvidence")));
    if(available){
      const label=t("coverage",{done,total:available});box.append(node("span",label,"a1-prep-small"));
      const bar=node("progress");bar.max=available;bar.value=done;bar.setAttribute("aria-label",label);box.append(bar);
    }
    if(answers)box.append(node("small",t("responseTypes",{typed:number(value.typedAnswers),choice:number(value.choiceAnswers)})));
    if(number(value.errorCards))box.append(node("span",t("errors",{n:number(value.errorCards)}),"a1-prep-errors"));
    parent.append(box);
  }
  function startButton(s,id,label,available,key){
    const el=button(label,()=>start(s,id),key||"start-"+id,true);
    el.dataset.prepStart=id;el.dataset.available=String(number(available)>0);el.disabled=s.busy||number(available)<=0;return el;
  }
  function detail(s,id,label,css){
    const el=node("details",undefined,css);el.dataset.prepDetail=id;el.open=s.openDetails.has(id);
    el.append(node("summary",label));el.addEventListener("toggle",()=>{if(el.open)s.openDetails.add(id);else s.openDetails.delete(id);});return el;
  }
  function refs(parent,item){
    const refs=node("p",undefined,"a1-prep-reference"),parts=[];
    if(item.chapters?.length)parts.push(t("chapters",{n:item.chapters.join(", ")}));
    if(item.pages?.length)parts.push(t("pages",{n:item.pages.join(", ")}));
    if(parts.length){refs.textContent=parts.join(" · ");parent.append(refs);}
  }
  function examples(parent,items){
    if(!items?.length)return;
    const list=node("ul",undefined,"a1-prep-examples");
    for(const example of items){
      const item=node("li"),value=typeof example==="string"?example:example.gr||example.text;
      if(value)item.append(greek("p",value));
      if(example?.translation)item.append(node("p",text(example.translation),"a1-prep-small"));
      if(example?.explanation)item.append(node("p",text(example.explanation),"a1-prep-small"));
      list.append(item);
    }
    parent.append(list);
  }
  function objective(s,obj,index){
    const box=detail(s,"objective-"+obj.id,text(obj.title),"a1-prep-objective");box.dataset.prepObjective=obj.id;
    const summary=box.querySelector("summary");
    summary.prepend(node("span",String(index+1).padStart(2,"0"),"a1-prep-objective-number"));
    const body=node("div",undefined,"a1-prep-objective-body");
    if(obj.description)body.append(node("p",text(obj.description),"a1-prep-rule"));
    examples(body,obj.examples);refs(body,obj);progress(body,obj.progress,obj.cardCount);
    const count=obj.cardCount??obj.progress?.availableCards;
    if(number(count)>0)body.append(startButton(s,obj.practiceId||obj.id,t("trainObjective"),count));
    else body.append(node("p",t("unavailable"),"a1-prep-small"));
    box.append(body);return box;
  }
  function topic(s,item,index){
    const card=node("article",undefined,"a1-prep-topic");card.dataset.prepTopic=item.id;
    const heading=node("div",undefined,"a1-prep-topic-heading");
    heading.append(node("span",String(index+1).padStart(2,"0"),"a1-prep-topic-number"),node("h3",text(item.title)));
    card.append(heading);refs(card,item);
    if(item.description)card.append(node("p",text(item.description),"a1-prep-muted"));
    progress(card,item.progress,item.cardCount);
    const objectives=node("div",undefined,"a1-prep-objectives");
    (item.objectives||[]).forEach((obj,i)=>objectives.append(objective(s,obj,i)));card.append(objectives);
    const count=item.cardCount??item.progress?.availableCards??(item.objectives||[]).reduce((n,o)=>n+number(o.cardCount),0);
    card.append(startButton(s,item.practiceId||item.id,t("trainTopic"),count));return card;
  }
  function scenario(s,item,familyId,index){
    const panel=node("section",undefined,"a1-prep-scenario");panel.dataset.prepScenario=item.id||familyId+"-"+index;
    if(item.title)panel.append(node("h4",text(item.title)));
    if(item.role||item.description)panel.append(node("p",text(item.role||item.description),"a1-prep-role"));
    if(item.checklist?.length){
      const field=node("fieldset",undefined,"a1-prep-self-check");field.append(node("legend",t("checklist")));
      item.checklist.forEach((value,i)=>{
        const id=familyId+":"+(item.id||index)+":"+i,label=node("label"),input=node("input");
        input.type="checkbox";input.checked=s.selfChecks.has(id);input.dataset.prepSelfCheck=id;
        input.addEventListener("change",()=>{if(input.checked)s.selfChecks.add(id);else s.selfChecks.delete(id);});
        label.append(input,node("span",text(value)));field.append(label);
      });panel.append(field);
    }
    if(item.turns?.length){
      const model=detail(s,"model-"+familyId+"-"+(item.id||index),t("model"),"a1-prep-model");
      model.append(node("p",t("modelNote"),"a1-prep-small"));
      const list=node("ol",undefined,"a1-prep-turns");list.lang="el";list.dir="ltr";
      item.turns.forEach(turn=>{const line=node("li",undefined,"a1-prep-turn");line.append(node("span",turn.speaker||"","a1-prep-speaker"),greek("p",turn.text||turn.gr||""));list.append(line);});model.append(list);panel.append(model);
    }
    return panel;
  }
  function dialogue(s,item,index){
    const card=node("article",undefined,"a1-prep-dialogue");card.dataset.prepDialogue=item.id;
    const header=node("header");header.append(node("span",String(index+1).padStart(2,"0"),"a1-prep-dialogue-number"),node("h3",text(item.title)));card.append(header);refs(card,item);
    if(item.description)card.append(node("p",text(item.description),"a1-prep-muted"));
    (item.variants?.length?item.variants:[item]).forEach((variant,i)=>card.append(scenario(s,variant,item.id,i)));
    if(item.objectives?.length){const list=detail(s,"dialogue-objectives-"+item.id,t("topics"),"a1-prep-dialogue-objectives");item.objectives.forEach((obj,i)=>list.append(objective(s,obj,i)));card.append(list);}
    const count=item.cardCount??item.progress?.availableCards;
    if(number(count)>0)card.append(startButton(s,item.practiceId||item.id,t("trainDialogue"),count));
    return card;
  }
  function setBusy(s){
    if(!shown(s))return;
    s.host.querySelectorAll("[data-prep-start]").forEach(el=>el.disabled=s.busy||el.dataset.available!=="true");
    const refresh=s.host.querySelector('[data-prep="refresh"]');if(refresh)refresh.disabled=s.loading||s.busy;
  }
  function showError(s){
    if(!shown(s))return;
    const box=s.host.querySelector("[data-prep-error]");if(!box)return;box.replaceChildren();box.hidden=!s.error;
    if(s.error)box.append(node("p",t(s.error)),button(t("retry"),()=>refresh(s),"retry"));
  }
  async function start(s,objectiveId){
    if(!shown(s)||s.busy)return;
    const requestEpoch=epoch;
    s.busy=true;s.error=null;setBusy(s);showError(s);
    try{
      await window.lexiWeak.applyPreparation({objectiveId});
      if(epoch===requestEpoch&&shown(s))app().setPage("weak",{navigation:true});
    }catch(error){
      if(epoch===requestEpoch&&alive(s)){s.error=error.message==="practice_busy"?"busy":error.status===401?"login":/preparation_unavailable|stale_track/.test(error.message)?"changed":"error";showError(s);}
    }finally{if(epoch===requestEpoch&&alive(s)){s.busy=false;setBusy(s);}}
  }
  function render(s){
    if(!shown(s))return;
    const focus=s.host.contains(document.activeElement)?document.activeElement?.dataset?.prep:null;
    s.host.replaceChildren();s.host.classList.add("lexi-exam");s.host.lang=lang();s.host.dir=lang()==="ar"?"rtl":"ltr";
    const shell=node("div",undefined,"a1-preparation");shell.dataset.prepRoot="";
    const nav=node("nav",undefined,"a1-prep-topbar");nav.setAttribute("aria-label",t("title"));
    nav.append(button(t("mock"),s.onMock,"mock"),button(t("refreshed"),()=>refresh(s),"refresh"));shell.append(nav);
    const hero=node("header",undefined,"a1-prep-hero"),heading=node("h1",t("title"));heading.tabIndex=-1;
    hero.append(node("p",t("eyebrow"),"a1-prep-eyebrow"),heading,node("p",t("intro"),"a1-prep-lead"));
    const source=node("p",text(s.data?.sourceNote)||t("sourceDefault"),"a1-prep-source");hero.append(source);
    if(s.data){
      const total=s.data.summary?.availableCards??s.data.summary?.cardCount??s.data.topics?.reduce((n,x)=>n+number(x.cardCount??x.progress?.availableCards),0);
      hero.append(startButton(s,"all",t("trainAll"),total,"mixed"));
    }shell.append(hero);
    const errors=node("div",undefined,"a1-prep-error");errors.dataset.prepError="";errors.hidden=true;errors.setAttribute("role","alert");shell.append(errors);
    if(s.loading&&!s.data){const waiting=node("p",t("loading"),"a1-prep-loading");waiting.setAttribute("role","status");shell.append(waiting);}
    if(s.data){
      const note=detail(s,"about",t("notes"),"a1-prep-notes");
      note.append(node("p",t("progressNote",{days:s.data.progressWindowDays||30})));
      const missing=Array.isArray(s.data.missingMaterials)?s.data.missingMaterials:[s.data.missingMaterials].filter(Boolean);
      missing.forEach(value=>{const textValue=text(value);if(textValue)note.append(node("p",textValue));});shell.append(note);
      const topics=node("section",undefined,"a1-prep-topics");topics.setAttribute("aria-labelledby","a1-prep-topics-title");
      const topicsHeading=node("h2",t("topics"));topicsHeading.id="a1-prep-topics-title";topics.append(topicsHeading);
      const grid=node("div",undefined,"a1-prep-topic-grid");(s.data.topics||[]).forEach((item,i)=>grid.append(topic(s,item,i)));topics.append(grid);shell.append(topics);
      const dialogues=node("section",undefined,"a1-prep-dialogues");dialogues.setAttribute("aria-labelledby","a1-prep-dialogues-title");
      const dialoguesHeading=node("h2",t("dialogues"));dialoguesHeading.id="a1-prep-dialogues-title";
      dialogues.append(dialoguesHeading,node("p",t("dialogueIntro"),"a1-prep-lead"),node("p",t("selfOnly"),"a1-prep-small"));
      const dialogueGrid=node("div",undefined,"a1-prep-dialogue-grid");(s.data.dialogues||[]).forEach((item,i)=>dialogueGrid.append(dialogue(s,item,i)));dialogues.append(dialogueGrid);shell.append(dialogues);
    }
    s.host.append(shell);showError(s);setBusy(s);
    if(focus)s.host.querySelector('[data-prep="'+CSS.escape(focus)+'"]')?.focus({preventScroll:true});
  }
  async function refresh(s=state){
    if(!alive(s)||s.loading)return;
    s.controller?.abort();const controller=new AbortController();s.controller=controller;s.loading=true;s.error=null;render(s);
    const requestedLang=s.locale,timeout=setTimeout(()=>controller.abort(),20000);
    try{
      const data=await app().api("a1-preparation?lang="+encodeURIComponent(requestedLang),{signal:controller.signal});
      if(alive(s)&&s.controller===controller&&s.locale===requestedLang){s.data=data;s.error=null;}
    }catch(error){if(alive(s)&&s.controller===controller)s.error=error.status===401?"login":"error";}
    finally{clearTimeout(timeout);if(alive(s)&&s.controller===controller){s.loading=false;s.controller=null;render(s);}}
  }
  function mount(host,{onMock}={}){
    const owner=app()?.accountKey?.(),locale=lang();
    if(!state||state.owner!==owner||state.locale!==locale){
      reset();state={owner,locale,epoch,active:true,host,onMock,data:null,error:null,loading:false,busy:false,controller:null,openDetails:new Set(),selfChecks:new Set()};
    }else{state.host=host;state.onMock=onMock;state.active=true;}
    render(state);if(!state.data&&!state.loading)refresh(state);
  }
  function invalidate(){if(state){state.controller?.abort();state.loading=false;state.data=null;}}
  function banner(parent,preparation,onBack){
    if(!preparation)return;
    const box=node("aside",undefined,"a1-prep-practice-banner");box.dataset.prepPractice="";
    const caption=node("div");caption.append(node("small",t("scope")),node("strong",preparation.title||t("title")));
    box.append(caption,button(t("back"),onBack,"return"));parent.append(box);
  }
  document.addEventListener("lexi:logout",reset);
  document.addEventListener("lexi:page-leave",event=>{if(event.detail?.reason==="account_changed")reset();else if(event.detail?.page==="exam")deactivate();});
  window.LexiA1Prep={entry,mount,deactivate,invalidate,banner,text:t};
})();
