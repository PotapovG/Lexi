/* Optional longitudinal coaching in Statistics. Opening this view never generates. */
(()=>{
  "use strict";
  const host=document.getElementById("ai-insights");if(!host)return;
  const languages=["ru","en","zh","ar","es","pt"],app=()=>window.LexiApp;
  const lang=()=>languages.includes(app()?.currentLang?.())?app().currentLang():"en";
  const copy={
    title:["Твой план с ИИ","Your AI learning plan","你的 AI 学习计划","خطتك التعليمية بالذكاء الاصطناعي","Tu plan de aprendizaje con IA","O teu plano de aprendizagem com IA"],
    intro:["Повторяющиеся ошибки, пояснения и следующие шаги по занятиям за последние 30 дней.","Recurring errors, explanations and next steps from your last 30 days of practice.","根据最近 30 天的练习，分析重复错误、提供说明及后续步骤。","أخطاء متكررة وشروح وخطوات تالية بناءً على تدريبات آخر 30 يومًا.","Errores recurrentes, explicaciones y próximos pasos a partir de tus últimos 30 días de práctica.","Erros recorrentes, explicações e próximos passos com base nos teus últimos 30 dias de prática."],
    loading:["Загружаю историю…","Loading practice history…","正在加载练习记录…","جارٍ تحميل سجل التدريب…","Cargando el historial…","A carregar o histórico…"],
    progress:["Уроков с подходящими данными: {n} / {required}","Lessons with usable evidence: {n} / {required}","具有可用记录的课程：{n} / {required}","دروس ذات بيانات صالحة: {n} / {required}","Lecciones con datos utilizables: {n} / {required}","Lições com dados utilizáveis: {n} / {required}"],
    wait:["Заверши ещё уроки: первый отчёт появится после десяти. Пропуски и неполные записи не подтверждают пробел в знаниях.","Complete more lessons: the first report unlocks after ten. Skips and incomplete records do not establish a knowledge gap.","继续完成课程，满十课后可生成首份报告。跳过的题目和不完整记录不能证明知识缺漏。","أكمل مزيدًا من الدروس؛ يتاح التقرير الأول بعد عشرة دروس. التخطي والسجلات الناقصة لا تثبت وجود نقص معرفي.","Completa más lecciones: el primer informe se habilita tras diez. Las omisiones y los registros incompletos no demuestran una carencia.","Completa mais lições: o primeiro relatório fica disponível após dez. Omissões e registos incompletos não demonstram uma lacuna."],
    patterns:["Пока недостаточно разных заданий по одному навыку. Продолжай уроки — устойчивый пробел по этим данным определить нельзя.","There are not yet enough distinct tasks for a skill. Continue lessons; these records cannot establish a recurring difficulty yet.","同一技能的不同题目数量还不够。请继续学习；目前无法据此确定反复出现的困难。","لا توجد بعد مهام متنوعة كافية لمهارة واحدة. واصل الدروس؛ لا يمكن تحديد صعوبة متكررة من هذه البيانات بعد.","Todavía faltan tareas distintas de una misma habilidad. Sigue con las lecciones; estos datos aún no permiten identificar una dificultad recurrente.","Ainda faltam tarefas distintas de uma mesma competência. Continua as lições; estes dados ainda não permitem identificar uma dificuldade recorrente."],
    create:["Составить план","Create my plan","生成计划","إنشاء خطتي","Crear mi plan","Criar o meu plano"],
    update:["Обновить план","Update my plan","更新计划","تحديث خطتي","Actualizar mi plan","Atualizar o meu plano"],
    refresh:["Проверить обновления","Check for updates","检查更新","التحقق من التحديثات","Comprobar actualizaciones","Verificar atualizações"],
    refreshAfter:["Для нового отчёта: ещё {n} завершённых урока. Сохранённый отчёт можно читать без расхода лимита.","Complete {n} more lessons for a new report. Reading the saved report uses no AI allowance.","再完成 {n} 课即可生成新报告。阅读已保存报告不消耗 AI 限额。","أكمل {n} دروس إضافية لتقرير جديد. قراءة التقرير المحفوظ لا تستهلك حصة الذكاء الاصطناعي.","Completa {n} lecciones más para un nuevo informe. Leer el guardado no consume tu límite de IA.","Completa mais {n} lições para um novo relatório. Ler o relatório guardado não consome o limite de IA."],
    consent:["Отправить выбранные ответы и результаты за этот период в OpenAI для разбора. Новый отчёт использует лимит ИИ.","Send selected answers and results from this period to OpenAI for analysis. A new report uses your AI allowance.","将此期间选取的答案和结果发送给 OpenAI 分析。生成新报告会消耗 AI 限额。","إرسال الإجابات والنتائج المختارة من هذه الفترة إلى OpenAI لتحليلها. التقرير الجديد يستهلك حصة الذكاء الاصطناعي.","Enviar las respuestas y los resultados seleccionados de este periodo a OpenAI para analizarlos. Un nuevo informe consume tu límite de IA.","Enviar as respostas e os resultados selecionados deste período para análise no OpenAI. Um novo relatório consome o limite de IA."],
    pending:["Запрос отправлен. Проверяем результат…","Request sent. Checking its result…","请求已发送，正在检查结果…","أُرسل الطلب. جارٍ التحقق من النتيجة…","Solicitud enviada. Comprobando el resultado…","Pedido enviado. A verificar o resultado…"],
    unknown:["Ответ на запрос не получен. Проверь его статус перед повторной отправкой.","The request response was not received. Check its status before sending again.","未收到请求响应。再次发送前请检查状态。","لم يصل ردّ الطلب. تحقّق من حالته قبل الإرسال مجددًا.","No se recibió la respuesta. Comprueba el estado antes de volver a enviar.","A resposta não foi recebida. Verifica o estado antes de enviar novamente."],
    recover:["Проверить запрос","Check request","检查请求","التحقق من الطلب","Comprobar solicitud","Verificar pedido"],
    resend:["Повторить тот же запрос","Resend the same request","重新发送同一请求","إعادة إرسال الطلب نفسه","Reenviar la misma solicitud","Reenviar o mesmo pedido"],
    retry:["Повторить разбор","Retry analysis","重试分析","إعادة التحليل","Reintentar análisis","Repetir análise"],
    retryNote:["Предыдущий разбор не завершён. Новый запуск может снова использовать лимит; неизвестный расход остаётся в резерве.","The previous analysis did not finish. Retrying may use allowance again; unknown usage stays reserved.","上次分析未完成。重试可能再次消耗限额；未知用量仍保持预留。","لم يكتمل التحليل السابق. قد تستهلك الإعادة حصة إضافية؛ ويظل الاستهلاك المجهول محجوزًا.","El análisis anterior no terminó. Reintentarlo puede consumir más límite; el uso desconocido sigue reservado.","A análise anterior não terminou. Repetir pode consumir mais limite; o uso desconhecido continua reservado."],
    unavailable:["Разбор сейчас недоступен. Попробуй проверить обновления позже.","Analysis is unavailable right now. Try checking again later.","分析暂不可用，请稍后重试。","التحليل غير متاح الآن. حاول التحقق لاحقًا.","El análisis no está disponible ahora. Vuelve a comprobarlo más tarde.","A análise está indisponível de momento. Volta a verificar mais tarde."],
    limit:["Достигнут лимит ИИ или очередь заполнена. Проверь лимиты вверху страницы.","An AI limit was reached or the queue is full. Check the limits at the top of the page.","已达到 AI 限额或队列已满，请查看页面顶部的限额。","بُلغ حد الذكاء الاصطناعي أو امتلأ الطابور. راجع الحدود أعلى الصفحة.","Se alcanzó un límite de IA o la cola está llena. Consulta los límites arriba.","Foi atingido um limite de IA ou a fila está cheia. Consulta os limites no topo."],
    changed:["История обновилась. Проверь новые данные перед запуском.","Your history changed. Review the updated data before generating.","学习记录已更新，请先检查新数据再生成报告。","تغيّر السجل. راجع البيانات الجديدة قبل إنشاء التقرير.","El historial cambió. Revisa los datos nuevos antes de generar el informe.","O histórico mudou. Revê os novos dados antes de gerar o relatório."],
    access:["Для разбора нужен одобренный доступ к ИИ.","Approved AI access is required for analysis.","分析需要已批准的 AI 访问权限。","يتطلب التحليل موافقة على الوصول إلى الذكاء الاصطناعي.","El análisis requiere acceso aprobado a la IA.","A análise requer acesso aprovado à IA."],
    period:["Основано на {lessons} уроках и {practice} тренировках · {from} — {to}","Based on {lessons} lessons and {practice} practice runs · {from} — {to}","依据 {lessons} 课和 {practice} 次练习 · {from} — {to}","بناءً على {lessons} دروس و{practice} تدريبات · {from} — {to}","Basado en {lessons} lecciones y {practice} prácticas · {from} — {to}","Baseado em {lessons} lições e {practice} treinos · {from} — {to}"],
    repair:["Повторяющееся затруднение","Recurring difficulty","反复出现的困难","صعوبة متكررة","Dificultad recurrente","Dificuldade recorrente"],
    consolidate:["Закрепление","Consolidation","巩固","ترسيخ","Consolidación","Consolidação"],
    counts:["{errors} ошибок / {answers} ответов · {targets} разных заданий · {lessons} занятий","{errors} errors / {answers} answers · {targets} distinct tasks · {lessons} sessions","{errors} 次错误 / {answers} 次作答 · {targets} 道不同题目 · {lessons} 次学习","{errors} أخطاء / {answers} إجابات · {targets} مهام مختلفة · {lessons} جلسات","{errors} errores / {answers} respuestas · {targets} tareas distintas · {lessons} sesiones","{errors} erros / {answers} respostas · {targets} tarefas distintas · {lessons} sessões"],
    evidence:["Примеры из твоих ответов","Examples from your answers","你的作答示例","أمثلة من إجاباتك","Ejemplos de tus respuestas","Exemplos das tuas respostas"],
    selected:["Твой ответ","Your answer","你的答案","إجابتك","Tu respuesta","A tua resposta"],
    expected:["Принятый ответ","Accepted answer","可接受的答案","الإجابة المقبولة","Respuesta aceptada","Resposta aceite"],
    plan:["Следующие занятия","Next practice sessions","后续练习","التدريبات التالية","Próximas sesiones","Próximos treinos"],
    step:["День +{days} · {minutes} мин.","Day +{days} · {minutes} min","第 {days} 天 · {minutes} 分钟","اليوم +{days} · {minutes} دقائق","Día +{days} · {minutes} min","Dia +{days} · {minutes} min"],
    today:["Сегодня · {minutes} мин.","Today · {minutes} min","今天 · {minutes} 分钟","اليوم · {minutes} دقائق","Hoy · {minutes} min","Hoje · {minutes} min"],
    start:["Открыть тренировку","Open practice","打开练习","فتح التدريب","Abrir práctica","Abrir treino"],
    clearFocus:["Убрать фокус плана","Clear plan focus","清除计划重点","إلغاء تركيز الخطة","Quitar el enfoque del plan","Remover o foco do plano"],
    focused:["По плану ИИ: {title}","AI plan focus: {title}","AI 计划重点：{title}","تركيز خطة الذكاء الاصطناعي: {title}","Enfoque del plan de IA: {title}","Foco do plano de IA: {title}"],
    follow:["Проверка на новых примерах","Check with new examples","用新例子检验","التحقق بأمثلة جديدة","Comprobación con ejemplos nuevos","Verificação com exemplos novos"],
    newResults:["Новые примеры: {correct} / {answers} верно. Повторы знакомых заданий: {repeated}.","New examples: {correct} / {answers} correct. Repeated familiar tasks: {repeated}.","新例子：{correct} / {answers} 答对。熟悉题目的重复作答：{repeated}。","أمثلة جديدة: {correct} / {answers} صحيحة. تكرارات مهام مألوفة: {repeated}.","Ejemplos nuevos: {correct} / {answers} correctos. Repeticiones de tareas conocidas: {repeated}.","Exemplos novos: {correct} / {answers} corretos. Repetições de tarefas conhecidas: {repeated}."],
    tooEarly:["Пока мало новых примеров для сравнения.","Not enough new examples to compare yet.","新例子数量还不足以进行比较。","لا توجد أمثلة جديدة كافية للمقارنة بعد.","Aún faltan ejemplos nuevos para comparar.","Ainda faltam exemplos novos para comparar."],
    compare:["Сравни с исходными результатами выше. Сложность заданий может отличаться.","Compare with the original results above. Task difficulty may differ.","请与上方原始结果比较。题目难度可能不同。","قارن بالنتائج الأصلية أعلاه. قد تختلف صعوبة المهام.","Compara con los resultados iniciales de arriba. La dificultad puede variar.","Compara com os resultados iniciais acima. A dificuldade pode variar."],
    advisory:["Совет ИИ: выводы относятся только к показанным заданиям. Отчёт не меняет оценки и прогресс.","AI advice applies only to the shown tasks. This report does not change grades or progress.","AI 建议仅适用于所示题目。报告不会改变成绩或进度。","تنطبق نصيحة الذكاء الاصطناعي على المهام المعروضة فقط. لا يغيّر التقرير الدرجات أو التقدم.","El consejo de IA se refiere solo a las tareas mostradas. El informe no cambia notas ni progreso.","O conselho de IA refere-se apenas às tarefas apresentadas. O relatório não altera notas nem progresso."],
    report:["Сообщить о неверном разборе","Report incorrect feedback","报告错误反馈","الإبلاغ عن شرح خاطئ","Informar de un análisis incorrecto","Comunicar uma análise incorreta"],
    reported:["Сообщение сохранено","Report saved","报告已保存","حُفظ البلاغ","Aviso guardado","Aviso guardado"],
    privacy:["Хранение и удаление","Retention and deletion","保存与删除","الحفظ والحذف","Conservación y eliminación","Conservação e eliminação"],
    retention:["Используются подробные ответы за 30 дней. Отчёт перестаёт быть доступен, когда истекает срок его исходных данных.","Detailed answers are retained for 30 days. A report becomes unavailable when its source evidence expires.","详细答案保留 30 天。源数据到期后，相关报告将不再可用。","تُحفظ الإجابات التفصيلية لمدة 30 يومًا. يصبح التقرير غير متاح عند انتهاء صلاحية بياناته الأصلية.","Las respuestas detalladas se conservan 30 días. El informe deja de estar disponible cuando caducan sus datos de origen.","As respostas detalhadas são conservadas durante 30 dias. O relatório deixa de estar disponível quando os dados de origem expiram."],
    erase:["Удалить все данные ИИ","Delete all AI data","删除全部 AI 数据","حذف جميع بيانات الذكاء الاصطناعي","Eliminar todos los datos de IA","Eliminar todos os dados de IA"],
    eraseConfirm:["Удалить отчёты, записи ИИ-практики и данные ИИ экзаменов? Обычный учебный прогресс сохранится.","Delete reports, AI practice records and exam AI data? Ordinary learning progress will be preserved.","删除报告、AI 练习记录及考试 AI 数据？普通学习进度将保留。","حذف التقارير وسجلات تدريب الذكاء الاصطناعي وبياناته في الامتحانات؟ سيُحفظ التقدم الدراسي العادي.","¿Eliminar informes, registros de práctica de IA y datos de IA de exámenes? Se conservará el progreso habitual.","Eliminar relatórios, registos de prática de IA e dados de IA dos exames? O progresso habitual será mantido."],
    confirm:["Подтвердить удаление","Confirm deletion","确认删除","تأكيد الحذف","Confirmar eliminación","Confirmar eliminação"],
    cancel:["Отмена","Cancel","取消","إلغاء","Cancelar","Cancelar"],
    partial:["Учитывается только доступная подробная история; старые или неполные занятия исключены.","Only available detailed history is included; older or incomplete sessions are excluded.","仅统计可用的详细记录；较旧或不完整的学习记录已排除。","يشمل التحليل السجل التفصيلي المتاح فقط؛ وتُستبعد الجلسات القديمة أو الناقصة.","Solo se incluye el historial detallado disponible; se excluyen sesiones antiguas o incompletas.","Inclui-se apenas o histórico detalhado disponível; sessões antigas ou incompletas são excluídas."]
  };
  const text=(key,values={})=>Object.entries(values).reduce((s,[k,v])=>s.replaceAll("{"+k+"}",String(v)),copy[key][languages.indexOf(lang())]);
  const el=(tag,value,cls)=>{const n=document.createElement(tag);if(value!==undefined)n.textContent=value;if(cls)n.className=cls;return n;};
  const active=job=>["queued","running"].includes(job?.status);
  let epoch=0,serial=0,owner=null,data=null,busy=false,error=null,pending=null,timer=null,polls=0,eraseConfirm=false;
  const visible=()=>!document.getElementById("stats-view")?.hidden&&!document.hidden;
  const key=()=>"lexi-insights-operation:"+owner+":"+lang();
  function persist(){try{if(pending)sessionStorage.setItem(key(),JSON.stringify(pending));else sessionStorage.removeItem(key());}catch{}}
  function restore(){try{const p=JSON.parse(sessionStorage.getItem(key())||"null");pending=p?.owner===owner&&p?.lang===lang()&&p.body?.operationId?p:null;}catch{pending=null;}}
  function valid(e,o,l){return epoch===e&&owner===o&&app()?.loggedIn?.()&&app().accountKey()===o&&lang()===l;}
  function reset(){epoch++;serial++;owner=null;data=null;pending=null;busy=false;error=null;eraseConfirm=false;clearTimeout(timer);host.replaceChildren();host.hidden=true;}
  function button(label,action,id){const b=el("button",text(label));b.type="button";b.dataset.insightAction=id||label;b.disabled=busy;b.addEventListener("click",action);return b;}
  function message(key,role="status"){const n=el("p",text(key),"quiet");n.setAttribute("role",role);return n;}
  const bodyOptions=body=>({method:"POST",headers:{"Content-Type":"application/json","X-Lexi-Owner":owner},body:JSON.stringify(body)});
  function errorKey(e){return e.status===429?"limit":["insights_changed","insights_insufficient_evidence","insights_refresh_locked"].includes(e.message)?"changed":"unavailable";}
  async function load(){
    if(!app()?.loggedIn?.()||!visible())return;
    if(owner!==app().accountKey()){reset();owner=app().accountKey();restore();}
    const e=epoch,o=owner,l=lang(),request=++serial;
    try{
      const value=await app().api("ai/insights?lang="+encodeURIComponent(l));
      if(!valid(e,o,l)||request!==serial)return;
      if(value.accountKey!==o){reset();app().reconcileAccount?.();return;}
      data=value;render();
      clearTimeout(timer);if(active(value.job)&&polls++<30)timer=setTimeout(load,2000);
    }catch(failure){if(valid(e,o,l)&&request===serial){data=null;error=errorKey(failure);render();}}
  }
  async function send(retry=false,resend=false){
    if(busy||!data?.enabled||!visible())return;
    if(!resend&&!host.querySelector("[data-insight-consent]")?.checked)return;
    if(!pending){pending={owner,lang:lang(),body:{lang:lang(),fingerprint:data.fingerprint,operationId:crypto.randomUUID(),...(retry?{retryOf:data.job.id}:{})}};persist();}
    const e=epoch,o=owner,l=lang();busy=true;error=null;render();
    try{
      await app().api("ai/insights",bodyOptions(pending.body));
      if(!valid(e,o,l))return;
      pending=null;persist();polls=0;
    }catch(failure){if(valid(e,o,l)){
      if(failure.status){pending=null;persist();error=errorKey(failure);}else error="unknown";
    }}finally{if(valid(e,o,l)){busy=false;await load();render();}}
  }
  async function recover(){
    if(!pending||busy)return;const e=epoch,o=owner,l=lang();busy=true;render();
    try{await app().api("ai/operations/"+encodeURIComponent(pending.body.operationId));
      if(valid(e,o,l)){pending=null;persist();error=null;polls=0;}
    }catch(failure){if(valid(e,o,l)){
      if(failure.status===404){pending.missing=true;persist();}
      else if(failure.status===410){pending=null;persist();error="changed";}
      else error=errorKey(failure);
    }}
    finally{if(valid(e,o,l)){busy=false;await load();render();}}
  }
  async function mutate(path,body){
    if(busy)return;const e=epoch,o=owner,l=lang();busy=true;error=null;render();
    try{await app().api(path,bodyOptions(body));if(!valid(e,o,l))return;await load();}
    catch(failure){if(valid(e,o,l))error=errorKey(failure);}
    finally{if(valid(e,o,l)){busy=false;render();}}
  }
  async function practice(step){
    if(busy)return;const e=epoch,o=owner,l=lang();busy=true;error=null;render();
    try{
      await window.lexiWeak.applyPlan({skills:[step.skill],chapters:step.chapters,focus:step.patternId.slice(0,step.patternId.lastIndexOf(":"))});
      if(valid(e,o,l))app().setPage("weak");
    }catch(failure){if(valid(e,o,l))error=errorKey(failure);}
    finally{if(valid(e,o,l)){busy=false;render();}}
  }
  function render(){
    if(!owner||!app()?.loggedIn?.()||app().accountKey()!==owner)return;
    const focused=host.contains(document.activeElement)?document.activeElement.dataset.insightAction:null;
    host.hidden=false;host.dir=lang()==="ar"?"rtl":"ltr";host.lang=lang();host.replaceChildren();
    const title=el("h2",text("title"));title.id="insights-title";host.setAttribute("aria-labelledby",title.id);
    host.append(title,el("p",text("intro"),"quiet"));
    if(error)host.append(message(error,"alert"));
    if(!data){host.append(message("loading"),button("refresh",load));return;}
    if(!data.enabled){host.append(message("access"));const link=window.LexiAiAccess?.link?.();if(link)host.append(link);return;}
    const progress=el("p",text("progress",{n:data.period.lessons,required:data.requiredLessons}));host.append(progress);
    if(data.period.lessons<data.requiredLessons){const bar=el("progress");bar.max=data.requiredLessons;bar.value=data.period.lessons;bar.setAttribute("aria-label",progress.textContent);host.append(bar);}
    if(data.period.excludedRuns||data.period.truncated)host.append(message("partial"));
    if(!data.ready)host.append(message(data.reason==="lessons"?"wait":"patterns"));
    if(pending){host.append(message("unknown"),button("recover",recover));if(pending.missing)host.append(button("resend",()=>send(false,true)));}
    else if(active(data.job))host.append(message("pending"),button("cancel",()=>mutate("ai/jobs/"+data.job.id+"/cancel",{})));
    else if(data.canGenerate||data.canRetry){
      if(data.canRetry)host.append(message("retryNote"));
      const label=el("label",undefined,"insights-consent"),check=el("input");check.type="checkbox";check.dataset.insightConsent="true";check.disabled=busy;
      const create=button(data.canRetry?"retry":data.report?"update":"create",()=>send(data.canRetry),"generate");create.disabled=true;
      check.addEventListener("change",()=>{create.disabled=busy||!check.checked;});
      label.append(check,el("span",text("consent")));host.append(label,create);
    }else if(data.job&&data.ready)host.append(el("p",text("refreshAfter",{n:Math.max(0,data.refreshLessons-data.newLessons)}),"quiet"));
    if(data.report?.result){
      const result=data.report.result,report=el("div",undefined,"insights-report");report.lang=result.interfaceLanguage;
      report.append(el("p",text("period",{lessons:result.period.lessons,practice:result.period.practiceRuns,from:result.period.fromDate,to:result.period.toDate}),"quiet"),el("p",result.overview));
      const priorities=el("div",undefined,"insights-priorities");
      for(const p of result.priorities){
        const card=el("article",undefined,"insights-priority");card.append(el("span",text(p.mode==="repair"?"repair":"consolidate"),"eyebrow"),el("h3",p.title),el("p",text("counts",p.counts),"quiet"),el("p",p.explanation),el("p",p.rule));
        const detail=el("details");detail.append(el("summary",text("evidence")));
        for(const sample of p.examples){
          const ex=el("div",undefined,"insights-example");ex.append(el("small",sample.date),el("p",sample.prompt));
          for(const [label,value] of [["selected",sample.selected],["expected",sample.answer]]){const line=el("p");line.append(el("strong",text(label)+": "),el("span",value));ex.append(line);}
          if(sample.greek){const gr=el("p",sample.greek);gr.lang="el";gr.dir="ltr";ex.append(gr);}
          if(sample.translation)ex.append(el("p",sample.translation));if(sample.explanation)ex.append(el("p",sample.explanation));detail.append(ex);
        }
        card.append(detail);const later=data.followup.find(f=>f.patternId===p.id);
        if(later){card.append(el("h4",text("follow")),el("p",text("newResults",{...later.newContexts,repeated:later.repeatedAnswers})),message(later.sufficient?"compare":"tooEarly"));}
        priorities.append(card);
      }
      report.append(priorities,el("h3",text("plan")));const steps=el("ol",undefined,"insights-plan");
      for(const step of result.plan){const li=el("li");li.append(el("strong",step.title),el("p",text(step.afterDays?"step":"today",{days:step.afterDays,minutes:step.minutes}),"quiet"),el("p",step.instruction),button("start",()=>practice(step),"practice-"+steps.children.length));steps.append(li);}
      report.append(steps,message("advisory"));
      if(data.report.reported)report.append(message("reported"));else report.append(button("report",()=>mutate("ai/jobs/"+data.report.id+"/report",{reason:"incorrect"})));
      host.append(report);
    }
    host.append(button("refresh",()=>{error=null;polls=0;load();}));
    const privacy=el("details");privacy.append(el("summary",text("privacy")),message("retention"));
    if(eraseConfirm){privacy.open=true;privacy.append(message("eraseConfirm"),button("confirm",()=>mutate("ai/erase",{confirm:true})),button("cancel",()=>{eraseConfirm=false;render();}));}
    else privacy.append(button("erase",()=>{eraseConfirm=true;render();}));host.append(privacy);
    if(focused)host.querySelector('[data-insight-action="'+CSS.escape(focused)+'"]')?.focus({preventScroll:true});
  }
  document.addEventListener("lexi:page-enter",event=>{if(event.detail?.page==="stats"){polls=0;load();}});
  document.addEventListener("lexi:page-leave",()=>clearTimeout(timer));
  document.addEventListener("lexi:logout",reset);
  document.addEventListener("lexi:ai-erased",()=>{if(owner)try{for(const l of languages)sessionStorage.removeItem("lexi-insights-operation:"+owner+":"+l);}catch{}reset();load();});
  document.addEventListener("visibilitychange",()=>{clearTimeout(timer);if(visible()){polls=0;load();}});
  document.getElementById("lang")?.addEventListener("change",()=>{epoch++;serial++;clearTimeout(timer);data=null;busy=false;error=null;restore();render();load();});
  window.LexiInsights={text};
  if(visible())load();
})();
