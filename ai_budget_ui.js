/* Shared AI allowance; percentages only, scoped to the current signed-in account. */
(()=>{
  "use strict";
  const host=document.getElementById("ai-budget");if(!host)return;
  const locales=["ru","en","zh","ar","es","pt"];
  const copy={
    title:["Лимиты ИИ","AI limits","AI 使用限额","حدود استخدام الذكاء الاصطناعي","Límites de IA","Limites de IA"],
    pool:["Общий бонус","Shared credit","共享赠送额度","الرصيد الترويجي المشترك","Crédito promocional compartido","Crédito promocional partilhado"],
    month:["Общий лимит месяца","Shared monthly limit","共享月度限额","الحد الشهري المشترك","Límite mensual compartido","Limite mensal partilhado"],
    day:["Твой лимит на сегодня","Your daily limit","你的每日限额","حدك اليومي","Tu límite diario","O teu limite diário"],
    requests:["Запросы за день","Daily requests","每日请求次数","الطلبات اليومية","Solicitudes diarias","Pedidos diários"],
    left:["осталось {p}","{p} left","剩余 {p}","المتبقي {p}","queda {p}","restam {p}"],
    reserve:["Включая резерв: {p}","Includes reservations: {p}","包含预留额度：{p}","يشمل المبلغ المحجوز: {p}","Incluye reservas: {p}","Inclui reservas: {p}"],
    end:["До {date}","Until {date}","截至 {date}","حتى {date}","Hasta {date}","Até {date}"],
    reset:["Дневные лимиты обновляются в 00:00 UTC.","Daily limits reset at 00:00 UTC.","每日限额在 UTC 00:00 重置。","تُجدّد الحدود اليومية عند 00:00 بتوقيت UTC.","Los límites diarios se renuevan a las 00:00 UTC.","Os limites diários são renovados às 00:00 UTC."],
    estimate:["Оценка по занятиям Lexi; резерв освобождается после получения расхода. Неизвестный расход остаётся в резерве.","Estimated from Lexi activity; reservations are released when usage is known. Unknown usage stays reserved.","根据 Lexi 学习活动估算；用量确认后释放预留额度。未知用量仍保持预留。","تقدير حسب النشاط في Lexi؛ تُحرر الحجوزات عند معرفة الاستخدام. يبقى الاستخدام غير المعروف محجوزًا.","Estimación según la actividad en Lexi; las reservas se liberan al conocer el consumo. El consumo desconocido sigue reservado.","Estimativa da atividade no Lexi; as reservas são libertadas quando o consumo é conhecido. O consumo desconhecido mantém-se reservado."],
    checked:["Бонус сверен с OpenAI: {date}. Новые расходы вне занятий Lexi сюда автоматически не поступают.","Credit checked against OpenAI: {date}. New spending outside Lexi sessions is not synced automatically.","赠送额度已与 OpenAI 核对：{date}。Lexi 学习活动之外的新支出不会自动同步。","تمت مطابقة الرصيد مع OpenAI: {date}. لا تتم مزامنة النفقات الجديدة خارج جلسات Lexi تلقائيًا.","Crédito comprobado en OpenAI: {date}. Los nuevos gastos fuera de las sesiones de Lexi no se sincronizan automáticamente.","Crédito verificado no OpenAI: {date}. Novas despesas fora das sessões do Lexi não são sincronizadas automaticamente."],
    stale:["Сверка бонуса старше суток — остаток приблизительный.","Credit reconciliation is over a day old — remaining credit is approximate.","额度核对已超过一天，剩余额度为近似值。","مرّ أكثر من يوم على مطابقة الرصيد؛ المتبقي تقريبي.","La comprobación tiene más de un día; el crédito restante es aproximado.","A verificação tem mais de um dia; o crédito restante é aproximado."],
    expired:["Период бонуса закончился. Новые запросы ИИ приостановлены до сверки нового бонуса.","The credit period has ended. New AI requests are paused until the next credit is verified.","赠送额度周期已结束。在核实下一期额度前，新的 AI 请求将暂停。","انتهت فترة الرصيد. الطلبات الجديدة معلّقة حتى التحقق من الرصيد التالي.","El periodo del crédito ha terminado. Las nuevas solicitudes de IA están pausadas hasta verificar el siguiente crédito.","O período do crédito terminou. Os novos pedidos de IA estão suspensos até à verificação do próximo crédito."],
    unavailable:["Лимиты ИИ сейчас недоступны","AI limits are currently unavailable","AI 限额暂时不可用","حدود الذكاء الاصطناعي غير متاحة حاليًا","Los límites de IA no están disponibles ahora","Os limites de IA estão indisponíveis de momento"],
    refresh:["Обновить","Refresh","刷新","تحديث","Actualizar","Atualizar"]
  };
  const app=()=>window.LexiApp,lang=()=>locales.includes(app()?.currentLang?.())?app().currentLang():"en";
  const t=(key,values={})=>Object.entries(values).reduce((s,[k,v])=>s.replaceAll("{"+k+"}",v),copy[key][locales.indexOf(lang())]);
  const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
  const pct=n=>new Intl.NumberFormat(lang(),{style:"percent",maximumFractionDigits:2}).format(n/100);
  const date=s=>new Date(s).toLocaleString(lang(),{dateStyle:"medium",timeStyle:"short"});
  let generation=0,data=null,owner=null,busy=false,last=0,timer=null;
  function reset(){generation++;data=null;owner=null;busy=false;last=0;clearTimeout(timer);timer=null;host.replaceChildren();host.hidden=true;}
  function render(error=false){
    if(!app()?.loggedIn?.()||owner!==app().accountKey())return;
    if(data&&!data.visible){host.hidden=true;host.replaceChildren();return;}
    const opened=host.querySelector("details")?.open||false;
    host.hidden=false;host.replaceChildren();
    const details=el("details"),summary=el("summary"),panel=el("div",undefined,"ai-budget-panel");
    details.open=opened;summary.append(el("strong",t("title")));
    const addMeter=(label,value,approx=false)=>{
      const text=t(label)+": "+t("left",{p:(approx?"≈ ":"")+pct(value.remainingPercent)});
      summary.append(el("span",text,"ai-budget-chip"));
      const row=el("div",undefined,"ai-budget-meter");row.append(el("strong",text));
      const bar=el("progress");bar.max=100;bar.value=value.remainingPercent;bar.setAttribute("aria-label",text);row.append(bar);
      if(value.hasReservations)row.append(el("small",t("reserve",{p:pct(value.reservedPercent)})));
      panel.append(row);
    };
    if(error||!data){summary.append(el("span",t("unavailable")));}
    else{
      const pool=data.grant||data.month;
      if(data.grant&&pool.state!=="active")summary.append(el("span",t(pool.state==="expired"?"expired":"unavailable")));
      else addMeter(data.grant?"pool":"month",pool,Boolean(data.grant));
      addMeter("day",data.day);
      if(data.grant?.endsAt)panel.append(el("p",t("end",{date:date(data.grant.endsAt)})));
      panel.append(el("p",t("requests")+": "+t("left",{p:pct(data.requests.remainingPercent)})),el("p",t("reset")),el("p",t("estimate")));
      if(data.grant?.checkedAt)panel.append(el("p",t("checked",{date:date(data.grant.checkedAt)})));
      if(data.grant?.reconciliationStale)panel.append(el("p",t("stale"),"notice"));
      if(data.grant&&data.month.remainingPercent<pool.remainingPercent)panel.append(el("p",t("month")+": "+t("left",{p:pct(data.month.remainingPercent)})));
    }
    const refresh=el("button",t("refresh"),"text-button");refresh.type="button";refresh.addEventListener("click",()=>load(true));panel.append(refresh);
    details.append(summary,panel);host.append(details);
  }
  async function load(force=false){
    if(document.hidden||!app()?.loggedIn?.()){if(!app()?.loggedIn?.())reset();return;}
    if(owner&&owner!==app().accountKey())reset();
    if(busy)return;
    if(!force&&Date.now()-last<3000){if(!timer)timer=setTimeout(()=>{timer=null;load();},3100);return;}
    owner=app().accountKey();const expected=owner,version=++generation;busy=true;last=Date.now();
    try{
      const value=await app().api("ai/budget");
      if(version!==generation||!app()?.loggedIn?.()||app().accountKey()!==expected)return;
      if(value.accountKey!==expected){reset();app().reconcileAccount?.();return;}
      data=value;render();
    }catch{if(version===generation&&app()?.loggedIn?.()&&app().accountKey()===expected){data=null;render(true);}}
    finally{if(version===generation)busy=false;}
  }
  document.addEventListener("lexi:logout",reset);
  document.addEventListener("lexi:page-enter",()=>load());
  document.addEventListener("lexi:ai-usage",()=>load());
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)load(true);});
  document.getElementById("lang")?.addEventListener("change",()=>{if(data)render();});
  setInterval(()=>load(),30000);
  load();
})();
