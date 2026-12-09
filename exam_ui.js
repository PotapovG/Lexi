"use strict";
(() => {
  // Isolated exam attempts; ordinary lesson/SRS state is never modified here.
  const locales=["ru","en","zh","ar","es","pt"];
  const copy={
    title:["Пробный экзамен A1","A1 practice exam","A1 模拟考试","اختبار A1 التدريبي","Examen de práctica A1","Exame de prática A1"],
    intro:["Проверь, как понимаешь греческий и используешь его в жизни.","See how well you understand Greek and use it in everyday life.","检验你理解希腊语和在日常生活中使用希腊语的能力。","اختبر فهمك لليونانية واستخدامها في الحياة اليومية.","Comprueba cómo entiendes el griego y lo usas en la vida cotidiana.","Vê como compreendes o grego e o usas no dia a dia."],
    badge:["ΛΕΞΗ · ГЛАВЫ 1–10","LEXI · CHAPTERS 1–10","LEXI · 第 1–10 章","LEXI · الفصول ١–١٠","LEXI · CAPÍTULOS 1–10","LEXI · CAPÍTULOS 1–10"],
    structure:["8 заданий · 3 итоговых блока","8 tasks · 3 scored blocks","8 项任务 · 3 个评分部分","٨ مهام · ٣ أقسام للتقييم","8 tareas · 3 bloques evaluados","8 tarefas · 3 blocos avaliados"],
    passRule:["Для зачёта нужно не меньше 60% в каждом из трёх блоков: понимание, письмо, диалог.","Pass with at least 60% in each of three blocks: comprehension, writing and dialogue.","理解、写作和对话三个部分均达到 60% 才算通过。","للنجاح، يلزم الحصول على ٦٠٪ على الأقل في كل قسم: الفهم والكتابة والحوار.","Para aprobar necesitas al menos un 60% en cada bloque: comprensión, escritura y diálogo.","Para passar, precisas de pelo menos 60% em cada bloco: compreensão, escrita e diálogo."],
    practiceNote:["В каждом задании аудирования — три прослушивания. Попытку можно продолжить позже.","Each listening task allows three plays. You can resume your attempt later.","每项听力任务可播放三次。你可以稍后继续作答。","لكل مهمة استماع ثلاث مرات تشغيل. يمكنك متابعة المحاولة لاحقًا.","Cada tarea de comprensión oral permite tres escuchas. Puedes continuar más tarde.","Cada tarefa de compreensão oral permite três audições. Podes continuar mais tarde."],
    choose:["Выбери вариант","Choose a paper","选择试卷","اختر نموذجًا","Elige una prueba","Escolhe uma prova"],
    paper:["Вариант {n}","Paper {n}","试卷 {n}","النموذج {n}","Prueba {n}","Prova {n}"],
    start:["Начать","Start","开始","ابدأ","Empezar","Começar"],
    resume:["Продолжить","Resume","继续","متابعة","Continuar","Continuar"],
    result:["Результат","Result","结果","النتيجة","Resultado","Resultado"],
    attempts:["Твои попытки","Your attempts","你的作答记录","محاولاتك","Tus intentos","As tuas tentativas"],
    active:["В процессе","In progress","进行中","قيد التقدم","En curso","Em curso"],
    completed:["Завершён","Completed","已完成","مكتمل","Completado","Concluído"],
    grading:["Проверяем открытые ответы…","Assessing your open responses…","正在评估你的开放式回答…","جارٍ تقييم إجاباتك المفتوحة…","Evaluando tus respuestas abiertas…","A avaliar as tuas respostas abertas…"],
    unavailable:["Экзамен пока недоступен для этого аккаунта.","Exams are not available for this account yet.","此账号暂时无法使用考试功能。","الاختبارات غير متاحة لهذا الحساب بعد.","Los exámenes aún no están disponibles para esta cuenta.","Os exames ainda não estão disponíveis para esta conta."],
    loading:["Загружаем…","Loading…","正在加载…","جارٍ التحميل…","Cargando…","A carregar…"],
    back:["К вариантам","All papers","全部试卷","كل النماذج","Todas las pruebas","Todas as provas"],
    previous:["Назад","Back","上一步","السابق","Atrás","Anterior"],
    next:["Дальше","Next","下一步","التالي","Siguiente","Seguinte"],
    step:["Задание {n} из 8","Task {n} of 8","第 {n} 项，共 8 项","المهمة {n} من ٨","Tarea {n} de 8","Tarefa {n} de 8"],
    listen1:["Разговор","Conversation","对话","محادثة","Conversación","Conversa"],
    listen2:["Знакомства","Introductions","自我介绍","تعارف","Presentaciones","Apresentações"],
    listen3:["Картинки","Pictures","图片","صور","Imágenes","Imagens"],
    reading1:["Люди и факты","People and facts","人物与事实","أشخاص وحقائق","Personas y datos","Pessoas e factos"],
    reading2:["Текст с пропусками","Fill the gaps","填空","إكمال الفراغات","Completar el texto","Completar o texto"],
    writing:["Письмо","Writing","写作","الكتابة","Escritura","Escrita"],
    speaking:["Разговор с ИИ","AI conversation","AI 对话","محادثة مع الذكاء الاصطناعي","Conversación con IA","Conversa com IA"],
    listening:["Аудирование","Listening","听力","الاستماع","Comprensión oral","Compreensão oral"],
    reading:["Чтение","Reading","阅读","القراءة","Comprensión escrita","Compreensão escrita"],
    speech:["Разговор","Speaking","口语","التحدث","Expresión oral","Expressão oral"],
    matrixHelp:["Для каждого факта выбери человека, к которому он относится.","Choose the person each fact refers to.","为每条事实选择对应的人。","اختر الشخص الذي تنطبق عليه كل حقيقة.","Elige a la persona a la que corresponde cada dato.","Escolhe a pessoa a quem corresponde cada facto."],
    readingHelp:["Прочитай истории и сопоставь факты. Некоторые факты нужно понять из контекста.","Read the profiles and match the facts. Some facts follow from the context.","阅读人物介绍并匹配事实。有些事实需要根据上下文理解。","اقرأ النصوص وطابق الحقائق. بعض الحقائق تُفهم من السياق.","Lee los textos y relaciona los datos. Algunos se deducen del contexto.","Lê os textos e associa os factos. Alguns deduzem-se do contexto."],
    syntheticVoices:["Голоса в заданиях созданы искусственным интеллектом.","The listening voices are AI-generated.","听力任务中的声音由人工智能生成。","الأصوات في تمارين الاستماع مولّدة بالذكاء الاصطناعي.","Las voces de los ejercicios de comprensión oral se han generado con inteligencia artificial.","As vozes dos exercícios de compreensão oral são geradas por inteligência artificial."],
    picturesHelp:["В одной записи звучат пять описаний по порядку. Выбери номер описания и нажми подходящую картинку A–H. Три картинки лишние.","One recording contains five descriptions in order. Select a description number, then tap its picture A–H. Three pictures are extra.","一段录音按顺序包含五个描述。选择描述编号，再点选 A–H 中的对应图片。有三张多余图片。","يتضمن تسجيل واحد خمسة أوصاف بالترتيب. اختر رقم الوصف ثم اضغط على الصورة المناسبة من A إلى H. توجد ثلاث صور زائدة.","Una grabación contiene cinco descripciones en orden. Elige el número y toca su imagen de A a H. Sobran tres imágenes.","Uma gravação contém cinco descrições por ordem. Escolhe o número e toca na imagem de A a H. Sobram três imagens."],
    clozeHelp:["Выбери подходящие формы из списка. Каждое слово можно использовать один раз; три варианта лишние.","Choose the forms that fit. Use each word only once; three options are extra.","选择合适的词形。每个词只能使用一次，有三个多余选项。","اختر الصيغ المناسبة. استخدم كل كلمة مرة واحدة فقط؛ توجد ثلاثة خيارات زائدة.","Elige las formas adecuadas. Usa cada palabra una sola vez; sobran tres opciones.","Escolhe as formas adequadas. Usa cada palavra uma única vez; sobram três opções."],
    fact:["Факт","Fact","事实","الحقيقة","Dato","Facto"],
    audio:["Аудиозапись","Audio recording","音频","تسجيل صوتي","Grabación","Gravação"],
    audioError:["Запись не загрузилась. Попробуй ещё раз.","The audio could not load. Try again.","音频加载失败，请重试。","تعذّر تحميل التسجيل. حاول مجددًا.","No se pudo cargar el audio. Inténtalo de nuevo.","Não foi possível carregar o áudio. Tenta novamente."],
    reloadAudio:["Загрузить аудио снова","Reload audio","重新加载音频","إعادة تحميل الصوت","Recargar audio","Recarregar áudio"],
    picture:["Картинка {n}","Picture {n}","图片 {n}","الصورة {n}","Imagen {n}","Imagem {n}"],
    description:["Описание {n}","Description {n}","描述 {n}","الوصف {n}","Descripción {n}","Descrição {n}"],
    gap:["Пропуск {n}","Gap {n}","空格 {n}","الفراغ {n}","Hueco {n}","Espaço {n}"],
    select:["Выбрать…","Choose…","请选择…","اختر…","Elegir…","Escolher…"],
    essayLabel:["Твой текст по-гречески","Your text in Greek","你的希腊语作文","نصّك باليونانية","Tu texto en griego","O teu texto em grego"],
    essayHelp:["Напиши не меньше 100 слов строго по теме и раскрой все пункты. Рекомендуемый объём — 100–250 слов.","Write at least 100 words on the assigned topic and cover every required point. The recommended length is 100–250 words.","围绕指定主题写至少 100 个词，并涵盖所有要求。建议写 100–250 个词。","اكتب ١٠٠ كلمة على الأقل في الموضوع المحدد، وتناول جميع النقاط. الطول المقترح من ١٠٠ إلى ٢٥٠ كلمة.","Escribe al menos 100 palabras sobre el tema e incluye todos los puntos. Se recomiendan entre 100 y 250 palabras.","Escreve pelo menos 100 palavras sobre o tema e inclui todos os pontos. Recomendam-se entre 100 e 250 palavras."],
    words:["{n} слов · минимум 100","{n} words · minimum 100","{n} 个词 · 至少 100 个词","{n} كلمة · الحد الأدنى ١٠٠","{n} palabras · mínimo 100","{n} palavras · mínimo 100"],
    wordsShort:["Добавь ещё {n} слов до минимума.","Add {n} more words to reach the minimum.","再写 {n} 个词即可达到最低字数。","أضف {n} كلمة للوصول إلى الحد الأدنى.","Añade {n} palabras para alcanzar el mínimo.","Acrescenta {n} palavras para atingir o mínimo."],
    wordsLong:["Текст длиннее рекомендуемых 250 слов. Можно оставить его, если всё по теме.","Your text exceeds the recommended 250 words. You may keep it if it stays on topic.","作文超出建议的 250 词。只要切合主题，可以保留。","النص أطول من ٢٥٠ كلمة المقترحة. يمكنك الإبقاء عليه إذا بقي في الموضوع.","El texto supera las 250 palabras recomendadas. Puedes mantenerlo si sigue el tema.","O texto ultrapassa as 250 palavras recomendadas. Podes mantê-lo se respeitar o tema."],
    saved:["Сохранено","Saved","已保存","تم الحفظ","Guardado","Guardado"],
    saving:["Сохраняем…","Saving…","正在保存…","جارٍ الحفظ…","Guardando…","A guardar…"],
    unsaved:["Есть несохранённые изменения","Unsaved changes","有未保存的更改","توجد تغييرات غير محفوظة","Cambios sin guardar","Alterações por guardar"],
    saveRetry:["Сохранить ещё раз","Retry saving","重新保存","إعادة الحفظ","Reintentar guardado","Tentar guardar novamente"],
    dialogueHelp:["Поддержи беседу: отвечай по смыслу и задай собеседнику не меньше {q} вопросов. В конце расскажи минимум {f} факта, которые узнал о нём.","Keep the conversation going: answer meaningfully and ask your partner at least {q} questions. At the end, recall at least {f} facts you learned about them.","保持对话：作出切题的回答，并向对方至少提问 {q} 次。最后说出你了解到的至少 {f} 条信息。","واصل الحوار: أجب بما يناسب المعنى واطرح أسئلة على محاورك (الحد الأدنى: {q}). في النهاية اذكر {f} معلومات على الأقل عرفتها عنه.","Mantén la conversación: responde de forma pertinente y haz al menos {q} preguntas. Al final, cuenta al menos {f} datos que hayas aprendido de tu interlocutor.","Mantém a conversa: responde de forma pertinente e faz pelo menos {q} perguntas. No fim, conta pelo menos {f} factos que aprendeste sobre a outra pessoa."],
    turn:["Ответ {n} из {total}","Response {n} of {total}","第 {n} 次回答，共 {total} 次","الإجابة {n} من {total}","Respuesta {n} de {total}","Resposta {n} de {total}"],
    examiner:["Собеседник","Conversation partner","对话伙伴","المحاور","Interlocutor","Interlocutor"],
    learner:["Твой голосовой ответ","Your voice answer","你的语音回答","إجابتك الصوتية","Tu respuesta de voz","A tua resposta de voz"],
    record:["Записать ответ","Record answer","录制回答","تسجيل الإجابة","Grabar respuesta","Gravar resposta"],
    stop:["Остановить запись","Stop recording","停止录音","إيقاف التسجيل","Detener grabación","Parar gravação"],
    recording:["Записываем · {n} / 90 с","Recording · {n} / 90 s","录音中 · {n} / 90 秒","جارٍ التسجيل · {n} / ٩٠ ث","Grabando · {n} / 90 s","A gravar · {n} / 90 s"],
    requestingMic:["Разреши доступ к микрофону в браузере.","Allow microphone access in your browser.","请允许浏览器访问麦克风。","اسمح للمتصفح باستخدام الميكروفون.","Permite el acceso al micrófono en tu navegador.","Permite o acesso ao microfone no navegador."],
    preview:["Послушай свою запись перед отправкой.","Listen to your recording before sending.","发送前可以先听一下自己的录音。","استمع إلى تسجيلك قبل إرساله.","Escucha tu grabación antes de enviarla.","Ouve a tua gravação antes de a enviares."],
    rerecord:["Перезаписать","Record again","重新录音","إعادة التسجيل","Volver a grabar","Gravar novamente"],
    sendAudio:["Отправить ответ","Send answer","发送回答","إرسال الإجابة","Enviar respuesta","Enviar resposta"],
    consent:["При отправке запись передаётся OpenAI для обработки и продолжения беседы. При завершении экзамена ответы передаются для оценки.","Sending shares your recording with OpenAI to process and continue the conversation. Submitting the exam sends your responses for assessment.","发送时，录音将交给 OpenAI 处理并继续对话。提交考试时，答案会用于评估。","عند الإرسال، يُرسل التسجيل إلى OpenAI لمعالجته ومتابعة الحوار. عند تسليم الاختبار، تُرسل الإجابات للتقييم.","Al enviar, la grabación se comparte con OpenAI para procesarla y continuar la conversación. Al entregar el examen, las respuestas se envían para evaluar.","Ao enviar, a gravação é partilhada com a OpenAI para processamento e continuação da conversa. Ao entregar o exame, as respostas são enviadas para avaliação."],
    dialogueDone:["Все ответы сохранены. Можно завершать экзамен.","All responses are saved. You can submit the exam.","所有回答已保存。你可以提交考试。","حُفظت جميع الإجابات. يمكنك تسليم الاختبار.","Todas las respuestas están guardadas. Puedes entregar el examen.","Todas as respostas estão guardadas. Podes entregar o exame."],
    voiceUnavailable:["Голосовой ответ сейчас недоступен. Остальные задания можно сохранить и продолжить позже.","Voice responses are unavailable right now. Save the other tasks and return later.","语音回答暂时不可用。其他任务可以保存并稍后继续。","الإجابات الصوتية غير متاحة الآن. احفظ بقية المهام وعُد لاحقًا.","Las respuestas de voz no están disponibles ahora. Guarda las demás tareas y vuelve más tarde.","As respostas por voz não estão disponíveis agora. Guarda as outras tarefas e volta mais tarde."],
    micDenied:["Доступ к микрофону закрыт. Разреши его в настройках этого сайта в браузере и попробуй снова.","Microphone access is blocked. Allow it in this site's browser settings and try again.","麦克风访问被阻止。请在浏览器的网站设置中允许访问，然后重试。","الوصول إلى الميكروفون محظور. اسمح به في إعدادات هذا الموقع في المتصفح ثم حاول مجددًا.","El acceso al micrófono está bloqueado. Permítelo en la configuración de este sitio y vuelve a intentarlo.","O acesso ao microfone está bloqueado. Permite-o nas definições deste site e tenta novamente."],
    micUnsupported:["Для записи нужен браузер с поддержкой микрофона и защищённое соединение.","Recording needs microphone support and a secure connection.","录音需要支持麦克风的浏览器和安全连接。","يتطلب التسجيل متصفحًا يدعم الميكروفون واتصالًا آمنًا.","Para grabar necesitas un navegador compatible con micrófono y una conexión segura.","Para gravar precisas de um navegador com suporte de microfone e de uma ligação segura."],
    recordingStopped:["Запись остановлена. Вернись к вопросу и запиши ответ заново.","Recording stopped. Return to the prompt and record again.","录音已停止。请返回问题并重新录制。","توقف التسجيل. عُد إلى السؤال وسجّل من جديد.","La grabación se ha detenido. Vuelve a la pregunta y graba de nuevo.","A gravação parou. Volta à pergunta e grava novamente."],
    answerTooLong:["Ответ слишком длинный. Запиши более короткий ответ.","This answer is too long. Record a shorter answer.","回答太长。请重新录制简短一些的回答。","الإجابة طويلة جدًا. سجّل إجابة أقصر.","La respuesta es demasiado larga. Graba una respuesta más corta.","A resposta é demasiado longa. Grava uma resposta mais curta."],
    emptyAudio:["Речь не удалось распознать. Запиши ответ ещё раз, ближе к микрофону.","Speech could not be recognized. Record again closer to the microphone.","未能识别语音。请靠近麦克风重新录制。","تعذّر التعرف على الكلام. أعد التسجيل بالقرب من الميكروفون.","No se pudo reconocer la voz. Graba de nuevo más cerca del micrófono.","Não foi possível reconhecer a fala. Grava novamente mais perto do microfone."],
    working:["ИИ готовит ответ…","AI is preparing a reply…","AI 正在准备回复…","الذكاء الاصطناعي يُعدّ الرد…","La IA está preparando una respuesta…","A IA está a preparar uma resposta…"],
    submit:["Завершить и получить результат","Submit and get results","提交并查看结果","تسليم الاختبار والحصول على النتيجة","Entregar y ver el resultado","Entregar e ver o resultado"],
    submitHelp:["После отправки ответы зафиксируются. ИИ проверит оба сочинения и разговор.","Submitting locks your answers. AI will assess both compositions and the dialogue.","提交后答案将锁定，AI 将评估两篇作文和对话。","بعد التسليم تُثبّت الإجابات، ويقيّم الذكاء الاصطناعي النصّين والحوار.","Al entregar se fijan tus respuestas. La IA evaluará ambos textos y el diálogo.","Ao entregar, as respostas ficam fixas. A IA avaliará os dois textos e o diálogo."],
    incomplete:["Ещё нужно: ответов — {n}; сочинений нужного объёма — {w}; голосовых реплик — {s}.","Still needed: {n} task answers, {w} compositions of the required length, {s} voice replies.","还需完成：{n} 个答案、{w} 篇符合字数要求的作文、{s} 次语音回答。","ما زال مطلوبًا: {n} إجابة، و{w} نصًّا بالطول المطلوب، و{s} ردًّا صوتيًا.","Faltan: {n} respuestas, {w} textos con la extensión requerida y {s} respuestas de voz.","Faltam: {n} respostas, {w} textos com a extensão exigida e {s} respostas por voz."],
    passed:["Экзамен сдан","Exam passed","考试通过","نجحت في الاختبار","Examen aprobado","Exame aprovado"],
    notPassed:["Пока не сдан","Not passed yet","暂未通过","لم تنجح بعد","Aún no aprobado","Ainda não aprovado"],
    resultHelp:["Для зачёта нужно 60% в каждом из трёх блоков. Среднее не перекрывает блок ниже порога.","A pass requires 60% in each of three blocks. The average cannot compensate for a block below the threshold.","三个部分均需达到 60%。平均分不能弥补未达标的部分。","للنجاح، يلزم ٦٠٪ في كل قسم من الأقسام الثلاثة. المتوسط لا يعوّض قسمًا دون الحد المطلوب.","Se requiere un 60% en cada uno de los tres bloques. La media no compensa un bloque bajo el umbral.","É necessário obter 60% em cada um dos três blocos. A média não compensa um bloco abaixo do limite."],
    average:["Среднее: {n}% · справочно","Average: {n}% · for reference","平均分：{n}% · 仅供参考","المتوسط: {n}٪ · للاستئناس","Media: {n}% · orientativa","Média: {n}% · indicativa"],
    review:["Разбор ответов","Answer review","答案解析","مراجعة الإجابات","Revisión de respuestas","Revisão das respostas"],
    correct:["Верно","Correct","正确","صحيح","Correcto","Correto"],
    expected:["Правильный ответ","Correct answer","正确答案","الإجابة الصحيحة","Respuesta correcta","Resposta correta"],
    evidence:["Почему так","Why","依据","السبب","Por qué","Porquê"],
    improvements:["Что улучшить","What to improve","改进建议","ما يمكن تحسينه","Qué mejorar","O que melhorar"],
    corrections:["Исправления с объяснениями","Corrections explained","错误纠正与说明","تصحيحات مع الشرح","Correcciones explicadas","Correções explicadas"],
    requirements:["Пункты задания","Task requirements","题目要求","متطلبات المهمة","Requisitos de la tarea","Requisitos da tarefa"],
    met:["Раскрыто","Covered","已覆盖","تم تناوله","Incluido","Incluído"],
    missing:["Не раскрыто","Not covered","未覆盖","لم يُتناول","No incluido","Não incluído"],
    criteria:["Как получилась оценка","How the score was calculated","评分明细","كيف حُسبت الدرجة","Cómo se calculó la nota","Como se calculou a nota"],
    task:["Тема и условия","Topic and requirements","主题与要求","الموضوع والمتطلبات","Tema y requisitos","Tema e requisitos"],
    intelligibility:["Понятность","Clarity","表达清晰度","الوضوح","Claridad","Clareza"],
    organization:["Связность","Organization","篇章结构","الترابط","Organización","Organização"],
    vocabulary:["Словарь","Vocabulary","词汇","المفردات","Vocabulario","Vocabulário"],
    grammar:["Грамматика и орфография","Grammar and spelling","语法与拼写","القواعد والإملاء","Gramática y ortografía","Gramática e ortografia"],
    understanding:["Понимание вопроса","Understanding the question","理解问题","فهم السؤال","Comprensión de la pregunta","Compreensão da pergunta"],
    meaning:["Передача смысла","Conveying meaning","传达意思","إيصال المعنى","Transmisión del significado","Transmissão do significado"],
    interaction:["Участие в диалоге","Interaction","互动","التفاعل","Interacción","Interação"],
    language:["Языковые средства","Language use","语言运用","استخدام اللغة","Uso de la lengua","Uso da língua"],
    limited:["Достигнут лимит ИИ. Ответы сохранены — продолжи после обновления лимита.","The AI limit has been reached. Your responses are saved; continue when it resets.","AI 使用额度已用完。答案已保存，可在额度恢复后继续。","بلغت حد استخدام الذكاء الاصطناعي. إجاباتك محفوظة؛ تابع بعد تجدد الحد.","Se ha alcanzado el límite de IA. Tus respuestas están guardadas; continúa cuando se renueve.","Foi atingido o limite de IA. As respostas estão guardadas; continua quando for renovado."],
    busy:["Сервис занят. Ответы сохранены, попробуй ещё раз чуть позже.","The service is busy. Your responses are saved; try again shortly.","服务繁忙。答案已保存，请稍后重试。","الخدمة مشغولة. إجاباتك محفوظة؛ حاول بعد قليل.","El servicio está ocupado. Tus respuestas están guardadas; prueba dentro de poco.","O serviço está ocupado. As respostas estão guardadas; tenta daqui a pouco."],
    error:["Не удалось завершить запрос. Ответы в форме сохранены; попробуй ещё раз.","The request could not finish. Your form responses are preserved; try again.","请求未能完成。表单中的答案已保留，请重试。","تعذّر إتمام الطلب. حُفظت إجابات النموذج؛ حاول مجددًا.","No se pudo completar la solicitud. Tus respuestas del formulario se conservan; inténtalo de nuevo.","Não foi possível concluir o pedido. As respostas do formulário foram preservadas; tenta novamente."],
    conflict:["Попытка изменилась в другой вкладке. Твой черновик сохранён здесь. Проверь ответы перед повторным сохранением.","This attempt changed in another tab. Your draft is preserved here. Review it before saving again.","此记录已在另一标签页更改。当前草稿已保留，请检查后再保存。","تغيّرت المحاولة في تبويب آخر. مسودتك محفوظة هنا. راجعها قبل إعادة الحفظ.","El intento cambió en otra pestaña. Tu borrador se conserva aquí. Revísalo antes de guardarlo de nuevo.","A tentativa mudou noutro separador. O rascunho foi preservado aqui. Revê-o antes de guardar novamente."],
    retry:["Повторить запрос","Retry request","重试请求","إعادة الطلب","Reintentar solicitud","Repetir pedido"],
    retryAI:["Повторить проверку ИИ","Retry AI assessment","重试 AI 评估","إعادة تقييم الذكاء الاصطناعي","Reintentar evaluación de IA","Repetir avaliação de IA"],
    noGrade:["Проверка ещё не завершена. Ошибка сервиса не считается ошибкой в экзамене.","Assessment is not finished. A service error is not an exam mistake.","评估尚未完成。服务故障不会算作答题错误。","لم يكتمل التقييم. خطأ الخدمة لا يُحسب خطأً في الاختبار.","La evaluación no ha terminado. Un error del servicio no cuenta como fallo en el examen.","A avaliação ainda não terminou. Um erro do serviço não conta como erro no exame."],
    login:["Войди в Lexi, чтобы сохранять экзамены.","Sign in to Lexi to save exams.","登录 Lexi 以保存考试记录。","سجّل الدخول إلى Lexi لحفظ الاختبارات.","Inicia sesión en Lexi para guardar exámenes.","Inicia sessão na Lexi para guardar exames."],
    signin:["Войти","Sign in","登录","تسجيل الدخول","Iniciar sesión","Iniciar sessão"],
    delete:["Удалить попытку","Delete attempt","删除记录","حذف المحاولة","Borrar intento","Apagar tentativa"],
    deleteConfirm:["Удалить эту попытку и её ответы? Вернуть их не получится.","Delete this attempt and its responses? This cannot be undone.","删除此次记录及其答案？此操作无法撤销。","حذف هذه المحاولة وإجاباتها؟ لا يمكن التراجع عن ذلك.","¿Borrar este intento y sus respuestas? No se puede deshacer.","Apagar esta tentativa e as suas respostas? Não é possível anular."],
    fresh:["Новая попытка","New attempt","重新作答","محاولة جديدة","Nuevo intento","Nova tentativa"],
    transcriptAfter:["Текст аудиозаписи","Audio transcript","音频原文","نص التسجيل","Transcripción del audio","Transcrição do áudio"],
    scoreCap:["Итог ограничен: проверь соответствие теме, обязательные пункты и объём текста.","The final score is capped: check the topic, required points and word count.","最终得分受到限制：请检查主题、必答要点和字数。","حُدّدت الدرجة القصوى: راجع الموضوع والنقاط المطلوبة وعدد الكلمات.","La nota tiene un límite: revisa el tema, los puntos obligatorios y la extensión.","A nota tem um limite: revê o tema, os pontos obrigatórios e a extensão."]
  };
  Object.assign(copy,{
    writing1:["Сочинение 1","Composition 1","作文 1","النص الأول","Redacción 1","Texto 1"],
    writing2:["Сочинение 2","Composition 2","作文 2","النص الثاني","Redacción 2","Texto 2"],
    comprehension:["Понимание","Comprehension","理解","الفهم","Comprensión","Compreensão"],
    comprehensionRule:["Понимание = 60% аудирования + 40% чтения. Письмо = среднее двух сочинений. Грамматика даёт до 10% оценки открытых ответов.","Comprehension = 60% listening + 40% reading. Writing is the mean of both compositions. Grammar accounts for up to 10% of open-response scores.","理解分数 = 60% 听力 + 40% 阅读。写作分数为两篇作文的平均分。语法最多占开放式回答分数的 10%。","الفهم = ٦٠٪ استماع + ٤٠٪ قراءة. الكتابة هي متوسط النصّين. تمثل القواعد حتى ١٠٪ من درجات الإجابات المفتوحة.","Comprensión = 60% de comprensión oral + 40% de lectura. Escritura es la media de ambos textos. La gramática supone hasta el 10% de las respuestas abiertas.","Compreensão = 60% de compreensão oral + 40% de leitura. Escrita é a média dos dois textos. A gramática representa até 10% das respostas abertas."],
    diagnostics:["Аудирование: {l}% · чтение: {r}%","Listening: {l}% · reading: {r}%","听力：{l}% · 阅读：{r}%","الاستماع: {l}٪ · القراءة: {r}٪","Comprensión oral: {l}% · lectura: {r}%","Compreensão oral: {l}% · leitura: {r}%"],
    mediaPreparing:["Аудио и картинки этого варианта пока готовятся.","Audio and pictures for this paper are being prepared.","此试卷的音频和图片正在准备中。","جارٍ إعداد الصوت والصور لهذا النموذج.","Se están preparando el audio y las imágenes de esta prueba.","O áudio e as imagens desta prova estão a ser preparados."],
    imageError:["Картинки не загрузились. Обнови изображения перед выполнением задания.","The pictures could not load. Reload them before answering this task.","图片加载失败。请重新加载后再答题。","تعذّر تحميل الصور. أعد تحميلها قبل الإجابة عن هذه المهمة.","No se pudieron cargar las imágenes. Recárgalas antes de responder.","Não foi possível carregar as imagens. Recarrega-as antes de responder."],
    reloadImages:["Загрузить картинки снова","Reload pictures","重新加载图片","إعادة تحميل الصور","Recargar imágenes","Recarregar imagens"],
    submitIncompleteConfirm:["Есть незаполненные задания или короткое сочинение. Пропуски дадут 0 баллов, текст короче 100 слов ограничит оценку письма. Отправить такую попытку?","Some answers are blank or a composition is short. Unanswered items score zero, and fewer than 100 words caps writing below a pass. Submit this attempt?","存在未答题目或字数不足的作文。未答题目得零分，不足 100 词会使写作分数低于及格线。仍要提交吗？","توجد إجابات فارغة أو نص قصير. الأسئلة غير المجابة تحصل على صفر، والنص الأقل من ١٠٠ كلمة يحد درجة الكتابة دون النجاح. هل تريد التسليم؟","Hay respuestas en blanco o un texto corto. Las preguntas sin responder valen cero y un texto de menos de 100 palabras limita escritura por debajo del aprobado. ¿Entregar?","Há respostas em branco ou um texto curto. As perguntas sem resposta valem zero e um texto com menos de 100 palavras limita a escrita abaixo da nota de aprovação. Entregar?"],
    essayReview:["Задание и твой текст","Prompt and your composition","题目与你的作文","المهمة ونصّك","Enunciado y tu texto","Enunciado e o teu texto"]
  });
  Object.assign(copy,{"legacyDialogueHelp":["Отвечай голосом на реплики собеседника. После отправки он продолжит разговор текстом.","Answer your partner by voice. After you send, they continue in text.","用语音回答对方。发送后，对方会用文字继续对话。","أجب محاورك بصوتك. بعد الإرسال، سيواصل الحوار بالنص.","Responde por voz a tu interlocutor. Después de enviar, continuará por escrito.","Responde por voz à outra pessoa. Depois de enviares, continuará por escrito."]});
  Object.assign(copy,{"playAudio":["Слушать","Listen","播放","استمع","Escuchar","Ouvir"]});
  Object.assign(copy,{"pauseAudio":["Пауза","Pause","暂停","إيقاف مؤقت","Pausa","Pausa"]});
  Object.assign(copy,{"resumeAudio":["Продолжить запись","Resume audio","继续播放","متابعة التسجيل","Continuar audio","Continuar áudio"]});
  Object.assign(copy,{"replayAudio":["Слушать ещё раз","Listen again","再听一次","استمع مرة أخرى","Escuchar otra vez","Ouvir novamente"]});
  Object.assign(copy,{"playsUsed":["Прослушано {used} из {limit}","Plays used: {used} of {limit}","已用 {used} 次，共 {limit} 次","مرات التشغيل: {used} من {limit}","Escuchas usadas: {used} de {limit}","Audições usadas: {used} de {limit}"]});
  Object.assign(copy,{"listenRule":["Пауза и продолжение не расходуют новое прослушивание.","Pausing and resuming do not use another play.","暂停后继续播放不会增加次数。","الإيقاف المؤقت والمتابعة لا يستهلكان مرة جديدة.","Pausar y continuar no consume otra escucha.","Fazer uma pausa e continuar não gasta outra audição."]});
  Object.assign(copy,{"listenExhausted":["Три прослушивания использованы","All three plays used","三次播放已用完","استُخدمت مرات التشغيل الثلاث","Has usado las tres escuchas","Usaste as três audições"]});
  Object.assign(copy,{"tapPlay":["Нажми «Слушать», чтобы запустить запись. Новое прослушивание не спишется.","Tap Listen to start the audio. This will not use another play.","点“播放”启动音频，不会额外扣除次数。","اضغط «استمع» لبدء التسجيل. لن تُستهلك مرة أخرى.","Toca Escuchar para iniciar el audio. No se consumirá otra escucha.","Toca em Ouvir para iniciar o áudio. Não será gasta outra audição."]});
  Object.assign(copy,{"audioProgress":["Ход воспроизведения","Audio progress","播放进度","تقدم التشغيل","Progreso del audio","Progresso do áudio"]});
  Object.assign(copy,{"pictureCurrent":["Описание {n}: выбери картинку","Description {n}: choose a picture","描述 {n}：选择图片","الوصف {n}: اختر صورة","Descripción {n}: elige una imagen","Descrição {n}: escolhe uma imagem"]});
  Object.assign(copy,{"pictureSelected":["Описание {n} — картинка {letter}","Description {n} — picture {letter}","描述 {n} — 图片 {letter}","الوصف {n} — الصورة {letter}","Descripción {n} — imagen {letter}","Descrição {n} — imagem {letter}"]});
  Object.assign(copy,{"pictureEmpty":["Описание {n}: пока без ответа","Description {n}: no answer yet","描述 {n}：尚未作答","الوصف {n}: لم تتم الإجابة بعد","Descripción {n}: sin responder","Descrição {n}: por responder"]});
  Object.assign(copy,{"pictureQuestions":["Номер описания","Description number","描述编号","رقم الوصف","Número de descripción","Número da descrição"]});
  Object.assign(copy,{"clearAnswer":["Снять ответ","Clear answer","清除答案","مسح الإجابة","Borrar respuesta","Limpar resposta"]});
  Object.assign(copy,{"nextDescription":["К описанию {n}","Description {n}","转到描述 {n}","إلى الوصف {n}","Ir a descripción {n}","Ir para a descrição {n}"]});
  Object.assign(copy,{"answerSent":["Голосовой ответ отправлен","Voice answer sent","语音回答已发送","أُرسلت الإجابة الصوتية","Respuesta de voz enviada","Resposta de voz enviada"]});
  Object.assign(copy,{"recallPhase":["Финал: что ты узнал о собеседнике?","Final response: what did you learn about your partner?","最后回答：你了解到了对方的哪些信息？","الإجابة الأخيرة: ماذا عرفت عن محاورك؟","Respuesta final: ¿qué has aprendido de tu interlocutor?","Resposta final: o que aprendeste sobre a outra pessoa?"]});
  Object.assign(copy,{"recallHelp":["Расскажи голосом не меньше {n} фактов из беседы. Отвечай своими словами по-гречески.","Recall at least {n} facts from the conversation by voice. Use your own words in Greek.","用希腊语语音，以自己的话说出对话中的至少 {n} 条信息。","اذكر بصوتك {n} معلومات على الأقل من الحوار. أجب بكلماتك باليونانية.","Cuenta por voz al menos {n} datos de la conversación con tus propias palabras en griego.","Conta por voz pelo menos {n} factos da conversa, pelas tuas próprias palavras em grego."]});
  Object.assign(copy,{"continueProcessing":["Продолжить обработку ответа","Continue processing answer","继续处理回答","متابعة معالجة الإجابة","Continuar procesando la respuesta","Continuar a processar a resposta"]});
  Object.assign(copy,{"recall":["Факты о собеседнике","Facts about your partner","对方的信息","معلومات عن المحاور","Datos del interlocutor","Factos sobre a outra pessoa"]});
  Object.assign(copy,{"speakingCap":["Для зачёта нужны ответы по смыслу, собственные вопросы и верный рассказ о собеседнике. Посмотри, что осталось невыполненным.","A pass needs meaningful answers, your own questions and accurate recall of your partner. Check what is still missing.","通过需要切题回答、主动提问及准确复述对方信息。请查看尚未完成的部分。","للنجاح، يلزم تقديم إجابات مناسبة وطرح أسئلتك وتذكّر معلومات صحيحة عن المحاور. راجع ما ينقص.","Para aprobar hacen falta respuestas pertinentes, preguntas propias y datos correctos del interlocutor. Revisa qué falta.","Para passar são necessárias respostas pertinentes, perguntas próprias e factos corretos sobre a outra pessoa. Revê o que falta."]});
  Object.assign(copy,{"photoTitle":["Сочинение от руки","Handwritten composition","手写作文","نص بخط اليد","Redacción a mano","Texto escrito à mão"],"photoHelp":["Напиши сочинение на бумаге и сфотографируй страницу целиком при хорошем освещении. Несколько страниц можно добавить по очереди.","Write on paper and photograph the whole page in good light. You can add several pages one at a time.","在纸上写作文，然后在光线充足处拍下完整页面。多页可以依次添加。","اكتب على الورق وصوّر الصفحة كاملة في إضاءة جيدة. يمكنك إضافة الصفحات واحدة تلو الأخرى.","Escribe en papel y fotografía la página completa con buena luz. Puedes añadir varias páginas una por una.","Escreve no papel e fotografa a página inteira com boa luz. Podes adicionar várias páginas, uma de cada vez."],"photoCamera":["Сфотографировать","Take a photo","拍照","التقاط صورة","Hacer una foto","Tirar fotografia"],"photoChoose":["Выбрать фото","Choose a photo","选择照片","اختيار صورة","Elegir una foto","Escolher fotografia"],"photoPreview":["Проверь, что весь текст виден и читается.","Check that all of the text is visible and clear.","请确认全文完整、清晰可见。","تأكد من ظهور النص كله بوضوح.","Comprueba que se vea todo el texto y sea legible.","Confirma que todo o texto está visível e legível."],"photoAlt":["Фотография сочинения","Photo of your composition","作文照片","صورة النص المكتوب","Foto de tu redacción","Fotografia do teu texto"],"photoSend":["Распознать текст","Recognize handwriting","识别手写文字","التعرّف على النص المكتوب","Reconocer el texto","Reconhecer o texto"],"photoRemove":["Убрать фото","Remove photo","移除照片","إزالة الصورة","Quitar la foto","Remover fotografia"],"photoPreparing":["Подготавливаем фото…","Preparing photo…","正在处理照片…","جارٍ تجهيز الصورة…","Preparando la foto…","A preparar a fotografia…"],"photoWorking":["Распознаём рукописный текст…","Reading your handwriting…","正在识别手写文字…","جارٍ قراءة خط اليد…","Reconociendo la escritura…","A reconhecer a escrita…"],"photoConsent":["При отправке фото передаётся OpenAI для распознавания за счёт доступного лимита ИИ. Сочинение будет оценено после завершения экзамена.","Sending shares the photo with OpenAI for recognition using the available AI allowance. Your composition is graded when you submit the exam.","发送后，照片将交给 OpenAI 识别，并使用可用的 AI 额度。提交考试后才会评分。","عند الإرسال تُرسل الصورة إلى OpenAI للتعرّف على النص باستخدام رصيد الذكاء الاصطناعي المتاح. يُقيّم النص عند تسليم الاختبار.","Al enviar, la foto se comparte con OpenAI para reconocer el texto con el cupo de IA disponible. La redacción se evalúa al entregar el examen.","Ao enviar, a fotografia é partilhada com a OpenAI para reconhecer o texto com a quota de IA disponível. O texto é avaliado quando entregas o exame."],"photoReview":["Проверь распознанный текст","Review the recognized text","核对识别结果","راجع النص الذي تم التعرّف عليه","Revisa el texto reconocido","Revê o texto reconhecido"],"photoReviewHelp":["Сверь текст с бумагой. Исправляй только ошибки распознавания: ошибки в самом сочинении, включая ударения, оставь как написано.","Compare it with your paper. Correct recognition errors only; keep your original writing mistakes, including accents.","请与纸上原文核对。只修正识别错误，保留作文原有的错误，包括重音。","قارنه بما على الورقة. صحّح أخطاء التعرّف فقط، وأبقِ أخطاء النص الأصلي، بما فيها علامات النبر، كما كتبتها.","Compáralo con el papel. Corrige solo errores de reconocimiento; conserva los errores de tu redacción, incluidas las tildes.","Compara com o papel. Corrige apenas os erros de reconhecimento; mantém os erros do texto original, incluindo os acentos."],"photoUncertain":["Некоторые места неразборчивы. Проверь их по бумаге или пересними страницу. [?] обозначает неразобранный фрагмент.","Some parts are unclear. Check them against the paper or retake the photo. [?] marks an unreadable passage.","部分内容不清楚。请对照纸上原文核对，或重新拍照。[?] 表示无法辨认的片段。","بعض الأجزاء غير واضحة. راجعها على الورقة أو أعد التصوير. تشير [?] إلى جزء غير مقروء.","Algunas partes no están claras. Compruébalas en el papel o repite la foto. [?] indica un fragmento ilegible.","Algumas partes estão pouco claras. Confere-as no papel ou tira outra fotografia. [?] assinala um trecho ilegível."],"photoUse":["Использовать текст","Use this text","使用此文本","استخدام هذا النص","Usar este texto","Usar este texto"],"photoAppend":["Добавить как следующую страницу","Add as the next page","作为下一页添加","إضافة كصفحة تالية","Añadir como página siguiente","Adicionar como página seguinte"],"photoReplaceConfirm":["Заменить уже сохранённое сочинение этим текстом? Для следующей страницы выбери «Добавить как следующую страницу».","Replace the existing composition with this text? To keep it and add another page, choose “Add as the next page”.","要用此文本替换已有作文吗？如需保留已有内容并添加新页，请选择“作为下一页添加”。","هل تريد استبدال النص الحالي بهذا النص؟ للاحتفاظ به وإضافة صفحة، اختر «إضافة كصفحة تالية».","¿Sustituir la redacción actual por este texto? Para conservarla y añadir otra página, elige «Añadir como página siguiente».","Substituir o texto atual por este texto? Para o manter e acrescentar outra página, escolhe «Adicionar como página seguinte»."],"photoDiscard":["Отменить распознавание","Discard recognition","放弃识别结果","إلغاء التعرّف على النص","Descartar el reconocimiento","Descartar o reconhecimento"],"photoNeedsReview":["Перед завершением проверь и добавь распознанные страницы или убери ненужные фото.","Before submitting, review and add the recognized pages or remove unused photos.","提交前，请核对并添加识别出的页面，或移除不需要的照片。","قبل التسليم، راجع الصفحات التي تم التعرّف عليها وأضفها أو أزل الصور غير المطلوبة.","Antes de entregar, revisa y añade las páginas reconocidas o quita las fotos que no necesites.","Antes de entregar, revê e adiciona as páginas reconhecidas ou remove as fotografias de que não precisas."],"photoUnavailable":["Распознавание фото сейчас недоступно. Можно ввести текст или вернуться позже.","Photo recognition is unavailable right now. You can type the text or return later.","照片识别暂不可用。可以输入文字或稍后再试。","التعرّف على الصور غير متاح الآن. يمكنك كتابة النص أو العودة لاحقًا.","El reconocimiento de fotos no está disponible ahora. Puedes escribir el texto o volver más tarde.","O reconhecimento de fotografias não está disponível agora. Podes escrever o texto ou voltar mais tarde."],"photoUnreadable":["Текст на фото не удалось разобрать. Пересними страницу ближе, ровно и при хорошем освещении.","The handwriting could not be read. Retake the photo closer, straight on and in good light.","无法辨认照片中的文字。请靠近页面、正对拍摄，并确保光线充足。","تعذّرت قراءة النص في الصورة. أعد تصوير الصفحة عن قرب وبشكل مستقيم وفي إضاءة جيدة.","No se pudo leer el texto. Repite la foto más cerca, de frente y con buena luz.","Não foi possível ler o texto. Tira outra fotografia mais perto, de frente e com boa luz."],"photoType":["Не удалось открыть фото. Выбери JPEG, PNG или WebP; если это HEIC, сохрани копию в JPEG.","The photo could not be opened. Choose JPEG, PNG or WebP; for HEIC, save a JPEG copy.","无法打开照片。请选择 JPEG、PNG 或 WebP；如果是 HEIC，请另存为 JPEG。","تعذّر فتح الصورة. اختر JPEG أو PNG أو WebP؛ وإذا كانت HEIC فاحفظ نسخة بصيغة JPEG.","No se pudo abrir la foto. Elige JPEG, PNG o WebP; si es HEIC, guarda una copia en JPEG.","Não foi possível abrir a fotografia. Escolhe JPEG, PNG ou WebP; se for HEIC, guarda uma cópia em JPEG."],"photoSize":["Фото слишком большое. Выбери обычный снимок до 20 МБ и 25 мегапикселей.","The photo is too large. Choose a standard photo up to 20 MB and 25 megapixels.","照片过大。请选择不超过 20 MB、2500 万像素的普通照片。","الصورة كبيرة جدًا. اختر صورة عادية لا تتجاوز ٢٠ ميغابايت و٢٥ ميغابكسل.","La foto es demasiado grande. Elige una foto normal de hasta 20 MB y 25 megapíxeles.","A fotografia é demasiado grande. Escolhe uma fotografia normal até 20 MB e 25 megapíxeis."],"photoLimit":["Достигнут лимит фото для этой попытки. Можно закончить вводом текста.","The photo limit for this attempt has been reached. You can finish by typing the text.","本次作答已达到照片数量上限。可以通过输入文字完成。","بلغت الحد الأقصى للصور في هذه المحاولة. يمكنك الإكمال بكتابة النص.","Se ha alcanzado el límite de fotos de este intento. Puedes terminar escribiendo el texto.","Atingiste o limite de fotografias desta tentativa. Podes terminar escrevendo o texto."],"photoBusy":["Сначала дождись распознавания или отмени текущую страницу.","Wait for recognition or discard the current page first.","请先等待识别完成，或放弃当前页面。","انتظر انتهاء التعرّف أو ألغِ الصفحة الحالية أولًا.","Espera al reconocimiento o descarta primero la página actual.","Aguarda o reconhecimento ou descarta primeiro a página atual."],"typedAlternative":["Или введи текст с клавиатуры","Or type your composition","也可以键入作文","أو اكتب النص بلوحة المفاتيح","O escribe la redacción con el teclado","Ou escreve o texto com o teclado"]});
  Object.assign(copy,{"essayTooLong":["После добавления получится слишком длинное сочинение. Максимум — 6000 знаков.","The combined composition is too long. The limit is 6,000 characters.","合并后的作文过长，最多可包含 6000 个字符。","سيكون النص المجمّع طويلًا جدًا. الحد الأقصى ٦٠٠٠ حرف.","La redacción completa es demasiado larga. El límite es de 6000 caracteres.","O texto completo é demasiado longo. O limite é de 6000 caracteres."]});
  for(const [key,row] of Object.entries(copy))if(row.length!==6)throw new Error("Exam locale incomplete: "+key);
  const app=()=>window.LexiApp;
  const lang=()=>locales.includes(app()?.currentLang?.())?app().currentLang():"ru";
  const t=(key,values={})=>Object.entries(values).reduce((text,[name,value])=>text.replaceAll("{"+name+"}",String(value)),copy[key]?.[locales.indexOf(lang())]||key);
  const node=(tag,text,css)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=String(text);if(css)el.className=css;return el;};
  const greek=(tag,text,css)=>{const el=node(tag,text,css);el.lang="el";el.dir="ltr";return el;};
  const uuid=()=>{
    if(crypto.randomUUID)return crypto.randomUUID();
    const bytes=crypto.getRandomValues(new Uint8Array(16));bytes[6]=(bytes[6]&15)|64;bytes[8]=(bytes[8]&63)|128;
    const value=Array.from(bytes,x=>x.toString(16).padStart(2,"0")).join("");
    return value.slice(0,8)+"-"+value.slice(8,12)+"-"+value.slice(12,16)+"-"+value.slice(16,20)+"-"+value.slice(20);
  };
  const storageKey="lexi-exam-draft-v2";
  const steps=["listen1","listen2","listen3","reading1","reading2","writing1","writing2","speaking"];
  const activeJob=job=>["queued","running"].includes(job.status);
  let current=null,epoch=0;
  const alive=ctx=>Boolean(ctx&&current===ctx&&ctx.epoch===epoch&&ctx.owner===app()?.accountKey?.()&&app()?.loggedIn?.());
  const visible=ctx=>alive(ctx)&&ctx.active&&!document.hidden;
  const busy=ctx=>ctx.posting||ctx.saving||ctx.run?.jobs?.some(activeJob)||ctx.run?.speaking?.busy;
  const wordCount=text=>(String(text||"").normalize("NFC").match(/[\p{L}\p{M}]+(?:['’][\p{L}\p{M}]+)?/gu)||[]).length;
  function button(label,action,key,primary=false){
    const el=node("button",label,"exam-button"+(primary?" exam-primary":""));el.type="button";
    if(key)el.dataset.exam=key;el.addEventListener("click",()=>Promise.resolve(action()).catch(()=>{}));return el;
  }
  function keepDraft(ctx){
    if(!alive(ctx)||!ctx.run)return;
    try{sessionStorage.setItem(storageKey,JSON.stringify({owner:ctx.owner,runId:ctx.run.id,step:ctx.step,pictureQuestion:ctx.pictureQuestion||0,answers:ctx.draft.answers,essays:ctx.draft.essays,dirty:ctx.dirty}));}catch{}
  }
  function readDraft(ctx,run){
    try{const value=JSON.parse(sessionStorage.getItem(storageKey)||"null");return value?.owner===ctx.owner&&value.runId===run.id?value:null;}catch{return null;}
  }
  function errorKey(error){
    const code=error?.body?.error||error?.message||"";
    if(error?.status===401||code==="login_required")return "login";
    if(/listen.*limit|listening_exhausted/.test(code))return "listenExhausted";
    if(code==="answer_too_long")return "answerTooLong";
    if(/photo_(recognition_uncertain|unreadable|empty)|handwriting_uncertain|invalid_photo_result/.test(code))return "photoUnreadable";
    if(/photo_(size|dimensions|pixels)/.test(code))return "photoSize";
    if(/photo_(decoder_unavailable|unavailable)/.test(code))return "photoUnavailable";
    if(/photo_(type|decode|animated|invalid)/.test(code))return "photoType";
    if(code==="essay_too_long")return "essayTooLong";
    if(/photo_limit/.test(code))return "photoLimit";
    if(/photo_(busy|preview|pending|review)/.test(code))return "photoBusy";
    if(/budget|daily_limit/.test(code))return "limited";
    if(/queue|preparation_busy/.test(code))return "busy";
    if(/asr_empty|asr_uncertain|recognition_uncertain|audio_empty|audio_silent|audio_duration/.test(code))return "emptyAudio";
    if(/audio_type|audio_decode|audio_decoder/.test(code))return "micUnsupported";
    if(error?.status===409)return "conflict";
    if(code==="exam_media_unavailable")return "mediaPreparing";
    if(/disabled|cohort/.test(code))return "unavailable";
    return "error";
  }
  async function request(ctx,path,body,raw){
    const controller=new AbortController();ctx.controllers.add(controller);
    const timeout=setTimeout(()=>controller.abort(),20000);
    try{
      const options={signal:controller.signal};
      if(body!==undefined||raw){
        options.method="POST";options.headers={"Content-Type":raw?raw.type.split(";")[0]:"application/json","X-Lexi-Owner":ctx.owner};
        options.body=raw||JSON.stringify(body);
      }
      const result=await app().api(path,options);
      if(!alive(ctx))throw Object.assign(new Error("inactive"),{name:"AbortError"});
      return result;
    }catch(error){
      if((error?.body?.error||error.message)==="account_changed"&&alive(ctx)){
        destroy();Promise.resolve(app()?.reconcileAccount?.()).catch(()=>{});
      }
      throw error;
    }finally{clearTimeout(timeout);ctx.controllers.delete(controller);}
  }
  function adopt(ctx,run,initial=false){
    if(!run||!alive(ctx))return;
    if(run.status==="deleted"){pauseListening(ctx);stopPhotos(ctx);ctx.run=null;ctx.draft={answers:{},essays:{writing1:"",writing2:""}};ctx.dirty=false;sessionStorage.removeItem(storageKey);return;}
    if(!initial&&ctx.run?.id===run.id&&Number(run.revision)<Number(ctx.run.revision))return;
    if(initial&&ctx.run?.id!==run.id){pauseListening(ctx);stopPhotos(ctx);ctx.playbacks?.clear();}
    ctx.run=run;
    if(initial||!ctx.dirty)ctx.draft={answers:{...run.answers},essays:{writing1:"",writing2:"",...run.essays}};
    if(initial){
      const saved=readDraft(ctx,run);
      ctx.step=saved&&Number.isInteger(saved.step)?Math.max(0,Math.min(steps.length-1,saved.step)):0;
      ctx.pictureQuestion=Math.max(0,Math.min(4,saved?.pictureQuestion||0));
      if(saved?.dirty&&run.status==="active"){
        ctx.draft={answers:{...run.answers,...saved.answers},essays:{writing1:"",writing2:"",...run.essays,...saved.essays}};
        ctx.dirty=true;ctx.editVersion++;
      }
    }
    if(run.status!=="active"){ctx.dirty=false;ctx.pendingOp=null;}
    keepDraft(ctx);schedulePoll(ctx);
  }
  function markDirty(ctx){
    ctx.dirty=true;ctx.editVersion++;ctx.error=null;keepDraft(ctx);updateSaveStatus(ctx);
    clearTimeout(ctx.saveTimer);ctx.saveTimer=setTimeout(()=>flushSave(ctx),700);
  }
  async function flushSave(ctx){
    clearTimeout(ctx.saveTimer);
    if(!alive(ctx)||!ctx.run||ctx.run.status!=="active"||!ctx.dirty)return true;
    if(ctx.savePromise){await ctx.savePromise;if(ctx.dirty&&alive(ctx)&&!ctx.error)return flushSave(ctx);return !ctx.dirty;}
    const version=ctx.editVersion;
    const body={action:"save",runId:ctx.run.id,revision:ctx.run.revision,requestId:uuid(),answers:{...ctx.draft.answers},essays:{...ctx.draft.essays}};
    ctx.saving=true;updateSaveStatus(ctx);
    ctx.savePromise=(async()=>{
      try{
        const run=await request(ctx,"exam",body);
        if(version===ctx.editVersion)ctx.dirty=false;
        adopt(ctx,run);ctx.error=null;keepDraft(ctx);updateError(ctx);return true;
      }catch(error){
        if(alive(ctx)){
          ctx.error=errorKey(error);
          if(error?.status===409)try{adopt(ctx,await request(ctx,"exam?runId="+encodeURIComponent(ctx.run.id)));}catch{}
          updateError(ctx);keepDraft(ctx);
        }
        return false;
      }finally{
        if(alive(ctx)){ctx.saving=false;ctx.savePromise=null;updateSaveStatus(ctx);}
      }
    })();
    const success=await ctx.savePromise;
    if(success&&ctx.dirty&&alive(ctx))return flushSave(ctx);
    return success;
  }
  async function action(ctx,name,extra={},raw=null,replay=false){
    if(!visible(ctx)||ctx.posting)return;
    if(name!=="start"&&!replay&&!await flushSave(ctx))return;
    const body=replay&&ctx.pendingOp?ctx.pendingOp.body:{action:name,requestId:uuid(),...(ctx.run&&name!=="start"?{runId:ctx.run.id,revision:ctx.run.revision}:{}),...extra};
    const audio=raw||(replay?ctx.pendingOp?.raw:null);
    const photo=body.action==="photo",previousPhotoJob=ctx.run?.handwriting?.[body.taskId]?.preview?.jobId;
    const path=audio?"exam/"+(photo?"photo":"audio")+"?"+new URLSearchParams({runId:body.runId,revision:body.revision,requestId:body.requestId,...(photo?{taskId:body.taskId}:{})}):"exam";
    ctx.pendingOp={body,raw:audio};ctx.posting=true;ctx.error=null;render(ctx);
    try{
      const run=await request(ctx,path,body,audio);
      const initial=name==="start";
      if(initial){ctx.dirty=false;ctx.step=0;}
      adopt(ctx,run,initial);
      ctx.pendingOp=null;
      if(audio&&!photo||name==="continue_turn")stopMedia(ctx);
      if(photo&&ctx.photos?.[body.taskId])ctx.photos[body.taskId].phase="sent";
      if(name==="accept_photo"||name==="discard_photo"){clearPhoto(ctx,body.taskId);delete ctx.photoReviews[body.jobId||previousPhotoJob];}
      if(name==="erase_run")await loadCatalog(ctx);
    }catch(error){
      if(alive(ctx)){
        ctx.error=errorKey(error);
        if(error?.status&&error.status<500)ctx.pendingOp=null;
        if(error?.status===409&&ctx.run)try{adopt(ctx,await request(ctx,"exam?runId="+encodeURIComponent(ctx.run.id)));}catch{}
      }
    }finally{if(alive(ctx)){ctx.posting=false;render(ctx);schedulePoll(ctx);}}
  }
  function schedulePoll(ctx){
    clearTimeout(ctx.pollTimer);
    if(!visible(ctx)||!ctx.run||!(ctx.run.status==="grading"||ctx.run.jobs?.some(activeJob)||ctx.run.speaking?.busy))return;
    ctx.pollTimer=setTimeout(async()=>{
      if(!visible(ctx)||ctx.posting||ctx.saving){schedulePoll(ctx);return;}
      try{
        const previous=ctx.run.revision,status=ctx.run.status;
        adopt(ctx,await request(ctx,"exam?runId="+encodeURIComponent(ctx.run.id)));
        if(previous!==ctx.run?.revision&&(ctx.step===7||ctx.step===5||ctx.step===6||ctx.run?.status!==status)&&!ctx.media)render(ctx);
        else updateSaveStatus(ctx);
        continuePrivateTurn(ctx);
      }catch(error){if(visible(ctx)){ctx.error=errorKey(error);updateError(ctx);}}
      schedulePoll(ctx);
    },2000);
  }
  function stopMedia(ctx){
    pauseListening(ctx);
    ctx.mediaVersion++;const media=ctx.media;ctx.media=null;
    if(media){
      clearInterval(media.timer);
      if(media.recorder?.state==="recording")try{media.recorder.stop();}catch{}
      media.stream?.getTracks().forEach(track=>track.stop());
      if(media.url)URL.revokeObjectURL(media.url);
      media.blob=null;media.chunks=[];
    }
    ctx.host.querySelectorAll("audio").forEach(el=>el.pause());
  }
  function supportedMime(){
    if(typeof MediaRecorder==="undefined"||!navigator.mediaDevices?.getUserMedia)return null;
    return ["audio/webm;codecs=opus","audio/ogg;codecs=opus","audio/mp4","audio/webm","audio/ogg"].find(mime=>MediaRecorder.isTypeSupported?.(mime))||null;
  }
  async function record(ctx){
    if(!visible(ctx)||busy(ctx))return;
    if(!await flushSave(ctx))return;
    const mime=supportedMime();
    if(!mime){ctx.error="micUnsupported";render(ctx);return;}
    stopMedia(ctx);ctx.error=null;
    const generation=ctx.mediaVersion;
    const media={phase:"permission",stream:null,recorder:null,blob:null,url:null,chunks:[],bytes:0};ctx.media=media;render(ctx);
    try{
      const stream=await navigator.mediaDevices.getUserMedia({audio:true});
      if(!visible(ctx)||ctx.mediaVersion!==generation){stream.getTracks().forEach(track=>track.stop());return;}
      media.stream=stream;
      const recorder=new MediaRecorder(stream,{mimeType:mime});media.recorder=recorder;
      recorder.addEventListener("dataavailable",event=>{
        if(ctx.media!==media)return;
        if(event.data.size){media.chunks.push(event.data);media.bytes+=event.data.size;}
        if(media.bytes>10*1024*1024&&recorder.state==="recording")recorder.stop();
      });
      recorder.addEventListener("stop",()=>{
        stream.getTracks().forEach(track=>track.stop());media.stream=null;clearInterval(media.timer);
        if(!visible(ctx)||ctx.mediaVersion!==generation){media.chunks=[];return;}
        media.blob=new Blob(media.chunks,{type:recorder.mimeType||mime});media.chunks=[];
        if(!media.blob.size||media.bytes>10*1024*1024){stopMedia(ctx);ctx.error="emptyAudio";render(ctx);return;}
        media.url=URL.createObjectURL(media.blob);media.phase="preview";render(ctx);
      });
      recorder.addEventListener("error",()=>{stream.getTracks().forEach(track=>track.stop());if(alive(ctx)&&ctx.media===media){stopMedia(ctx);ctx.error="micUnsupported";render(ctx);}});
      recorder.start(250);media.phase="recording";media.started=Date.now();render(ctx);
      media.timer=setInterval(()=>{
        if(!visible(ctx)){stopMedia(ctx);ctx.error="recordingStopped";return;}
        const elapsed=Math.min(90,Math.floor((Date.now()-media.started)/1000));
        const label=ctx.host.querySelector("[data-exam-timer]");if(label)label.textContent=t("recording",{n:elapsed});
        if(elapsed>=90&&recorder.state==="recording")recorder.stop();
      },250);
    }catch(error){
      if(!alive(ctx)||ctx.mediaVersion!==generation)return;
      stopMedia(ctx);ctx.error=["NotAllowedError","SecurityError"].includes(error.name)?"micDenied":"micUnsupported";render(ctx);
    }
  }
  function stopRecording(ctx){if(ctx.media?.recorder?.state==="recording"){ctx.media.phase="stopping";ctx.media.recorder.stop();render(ctx);}}
  async function navigate(ctx,step){
    if(!visible(ctx)||ctx.posting)return;
    if(!await flushSave(ctx))return;
    stopMedia(ctx);ctx.error=null;ctx.step=step;keepDraft(ctx);render(ctx,true);
  }
  async function loadRun(ctx,id){
    if(!visible(ctx))return;ctx.loading=true;ctx.error=null;render(ctx);
    try{const run=await request(ctx,"exam?runId="+encodeURIComponent(id));ctx.dirty=false;adopt(ctx,run,true);}
    catch(error){if(alive(ctx))ctx.error=errorKey(error);}
    finally{if(alive(ctx)){ctx.loading=false;render(ctx,true);}}
  }
  async function loadCatalog(ctx){
    if(!alive(ctx))return;
    ctx.loading=true;render(ctx);
    try{ctx.catalog=await request(ctx,"exam");ctx.error=null;}
    catch(error){if(alive(ctx))ctx.error=errorKey(error);}
    finally{if(alive(ctx)){ctx.loading=false;render(ctx);}}
  }
  async function backToCatalog(ctx){
    if(!await flushSave(ctx))return;
    stopMedia(ctx);stopPhotos(ctx);clearTimeout(ctx.pollTimer);ctx.run=null;ctx.pendingOp=null;ctx.error=null;await loadCatalog(ctx);
  }
  function titleBlock(parent,kicker,title,description){
    const wrap=node("header",undefined,"exam-heading");
    const heading=node("h1",title);heading.tabIndex=-1;wrap.append(node("p",kicker,"exam-eyebrow"),heading);
    if(description)wrap.append(node("p",description,"exam-lead"));parent.append(wrap);return wrap;
  }
  function updateError(ctx){
    const zone=ctx.host.querySelector("[data-exam-errors]");if(!zone)return;
    zone.replaceChildren();
    if(!ctx.error)return;
    const notice=node("div",undefined,"exam-notice exam-error");notice.setAttribute("role","alert");
    notice.append(node("p",t(ctx.error)));
    if(ctx.pendingOp)notice.append(button(t("retry"),()=>action(ctx,ctx.pendingOp.body.action,{},null,true),"retry-request"));
    else if(ctx.dirty)notice.append(button(t("saveRetry"),async()=>{ctx.error=null;await flushSave(ctx);},"retry-save"));
    else if(!ctx.run)notice.append(button(t("retry"),()=>loadCatalog(ctx),"retry-catalog"));
    zone.append(notice);
  }
  function updateSaveStatus(ctx){
    const label=ctx.host.querySelector("[data-exam-saved]");
    if(label){label.textContent=t(ctx.saving?"saving":ctx.dirty?"unsaved":"saved");label.dataset.state=ctx.dirty?"pending":"saved";}
  }
  const playbackStorageKey="lexi-exam-playback-v2";
  function listeningBudget(ctx,taskId){
    const value=ctx.run?.listening?.[taskId]||{};
    const limit=Number.isInteger(value.limit)?value.limit:3;
    const used=Number.isInteger(value.used)?value.used:0;
    return {...value,limit,used,remaining:Math.max(0,limit-used)};
  }
  function savedPlayback(ctx,runId,taskId){
    try{const all=JSON.parse(sessionStorage.getItem(playbackStorageKey)||"null");return all?.owner===ctx.owner?all.runs?.[runId]?.[taskId]||null:null;}catch{return null;}
  }
  function keepPlayback(ctx,state){
    if(!alive(ctx))return;
    try{
      let all=JSON.parse(sessionStorage.getItem(playbackStorageKey)||"null");
      if(all?.owner!==ctx.owner)all={owner:ctx.owner,runs:{}};
      all.runs||={};all.runs[state.runId]||={};
      all.runs[state.runId][state.taskId]={audioId:state.audioId,audioVersion:state.audioVersion,permitId:state.permitId||null,pendingBody:state.pendingBody||null,
        position:Math.max(Number(state.restorePosition)||0,Number.isFinite(state.audio.currentTime)?state.audio.currentTime:0),ended:Boolean(state.ended)};
      sessionStorage.setItem(playbackStorageKey,JSON.stringify(all));
    }catch{}
  }
  function pauseListening(ctx){
    for(const state of ctx.playbacks?.values()||[]){state.audio.pause();keepPlayback(ctx,state);}
  }
  function playbackState(ctx,task){
    ctx.playbacks||=new Map();
    const key=ctx.run.id+":"+task.id;
    if(ctx.playbacks.has(key))return ctx.playbacks.get(key);
    const audioId=task.audioId||(task.kind==="pictures"?ctx.run.paper.id+"-pictures":null);
    const audioVersion=/^[a-f0-9]{64}$/.test(task.audioVersion||"")?task.audioVersion:"";
    const audio=node("audio");audio.preload="none";audio.controls=false;audio.hidden=true;audio.setAttribute("aria-hidden","true");
    if(audioId)audio.src="/greek/exam-media/"+encodeURIComponent(audioId)+".mp3"+(audioVersion?"?v="+audioVersion:"");
    const saved=savedPlayback(ctx,ctx.run.id,task.id),budget=listeningBudget(ctx,task.id);
    const allowed=Boolean(saved?.permitId&&saved.permitId===budget.lastPermitId&&!saved.ended&&saved.audioId===audioId);
    // A corrected recording keeps the unfinished server permit, but an offset
    // from the old voice/duration cannot safely identify the same spoken words.
    const sameRecording=(saved?.audioVersion||"")===audioVersion;
    const state={audio,audioId,audioVersion,runId:ctx.run.id,taskId:task.id,permitId:allowed?saved.permitId:null,
      pendingBody:saved?.audioId===audioId?saved.pendingBody:null,authorized:allowed,ended:Boolean(saved?.ended),
      started:allowed&&sameRecording&&Number(saved.position)>0,restorePosition:allowed&&sameRecording?Number(saved.position)||0:0,pending:false,
      failed:false,gesture:false,update:()=>{},lastStored:0};
    audio.addEventListener("loadedmetadata",()=>{
      if(state.restorePosition>0&&Number.isFinite(audio.duration)){audio.currentTime=Math.min(state.restorePosition,Math.max(0,audio.duration-.05));state.restorePosition=0;}
      state.update();
    });
    audio.addEventListener("timeupdate",()=>{
      state.update();
      if(Date.now()-state.lastStored>800){state.lastStored=Date.now();keepPlayback(ctx,state);}
    });
    audio.addEventListener("pause",()=>{keepPlayback(ctx,state);state.update();});
    audio.addEventListener("play",()=>{
      state.started=true;state.failed=false;state.gesture=false;
      for(const other of ctx.playbacks.values())if(other!==state)other.audio.pause();
      ctx.host.querySelectorAll("audio").forEach(other=>{if(other!==audio)other.pause();});
      keepPlayback(ctx,state);state.update();
    });
    audio.addEventListener("ended",()=>{
      state.ended=true;state.authorized=false;state.pendingBody=null;keepPlayback(ctx,state);state.update();
    });
    audio.addEventListener("error",()=>{state.failed=true;state.update();});
    ctx.playbacks.set(key,state);return state;
  }
  async function startListening(ctx,state){
    if(!visible(ctx)||ctx.run?.id!==state.runId||state.pending||ctx.posting)return;
    if(!state.audio.paused){state.audio.pause();return;}
    if(!state.authorized){
      if(!state.pendingBody&&listeningBudget(ctx,state.taskId).remaining<=0){state.update();return;}
      state.pending=true;state.update();
      try{
        if(!await flushSave(ctx))return;
        if(!visible(ctx)||ctx.run?.id!==state.runId)return;
        state.pendingBody||={action:"listen_start",runId:state.runId,revision:ctx.run.revision,requestId:uuid(),taskId:state.taskId};
        keepPlayback(ctx,state);
        const run=await request(ctx,"exam",state.pendingBody);
        if(!alive(ctx)||ctx.run?.id!==state.runId)return;
        adopt(ctx,run);
        state.permitId=listeningBudget(ctx,state.taskId).lastPermitId;
        state.pendingBody=null;state.authorized=true;state.ended=false;state.started=false;
        state.restorePosition=0;state.audio.currentTime=0;ctx.error=null;updateError(ctx);keepPlayback(ctx,state);
      }catch(error){
        if(alive(ctx)){
          ctx.error=errorKey(error);
          if(error?.status&&error.status<500)state.pendingBody=null;
          if(error?.status===409)try{adopt(ctx,await request(ctx,"exam?runId="+encodeURIComponent(state.runId)));}catch{}
          keepPlayback(ctx,state);updateError(ctx);
        }
        return;
      }finally{state.pending=false;state.update();}
    }
    if(!visible(ctx)||ctx.run?.id!==state.runId||ctx.run.paper.listening[ctx.step]?.id!==state.taskId)return;
    if(state.failed){
      state.restorePosition=Math.max(state.restorePosition||0,Number.isFinite(state.audio.currentTime)?state.audio.currentTime:0);
      keepPlayback(ctx,state);state.audio.load();state.failed=false;
    }
    try{await state.audio.play();state.gesture=false;}
    catch(error){state.gesture=error?.name==="NotAllowedError";state.failed=!state.gesture;}
    state.update();
  }
  function speakingTotal(ctx){return Number(ctx.run?.speaking?.totalTurns||ctx.run?.paper?.speaking?.turns)||5;}
  function continuePrivateTurn(ctx){
    const speaking=ctx.run?.speaking;
    if(!speaking?.needsContinuation||speaking.continuationError||busy(ctx)||ctx.media||ctx.run.status!=="active")return;
    const key=ctx.run.id+":"+ctx.run.revision;
    if(ctx.autoContinuation===key)return;
    ctx.autoContinuation=key;
    setTimeout(()=>{if(visible(ctx)&&ctx.run?.id+":"+ctx.run?.revision===key&&!busy(ctx))action(ctx,"continue_turn");},0);
  }
  function player(ctx,task,label){
    const state=playbackState(ctx,task),audio=state.audio;
    const wrap=node("div",undefined,"exam-audio exam-listening-player");wrap.dataset.listeningTask=task.id;
    wrap.append(node("span",label||t("audio"),"exam-audio-label"));
    const controls=node("div",undefined,"exam-play-controls");
    const play=button(t("playAudio"),()=>startListening(ctx,state),"listen-"+task.id,true);
    const count=node("span",undefined,"exam-listen-count");count.setAttribute("aria-live","polite");
    controls.append(play,count);
    const progress=node("progress");progress.max=1;progress.value=0;progress.setAttribute("aria-label",t("audioProgress"));
    const clock=node("span","0:00","exam-audio-time");clock.dir="ltr";
    const timing=node("div",undefined,"exam-audio-timing");timing.append(progress,clock);
    const notice=node("p",undefined,"exam-audio-error");notice.hidden=true;notice.setAttribute("role","status");
    const format=seconds=>{const n=Math.max(0,Math.floor(Number(seconds)||0));return Math.floor(n/60)+":"+String(n%60).padStart(2,"0");};
    state.update=()=>{
      if(!wrap.isConnected)return;
      const budget=listeningBudget(ctx,task.id);
      count.textContent=t("playsUsed",budget);
      play.textContent=t(state.pending?"loading":!audio.paused?"pauseAudio":
        state.authorized?(state.started?"resumeAudio":"playAudio"):budget.remaining<=0?"listenExhausted":budget.used?"replayAudio":"playAudio");
      play.disabled=state.pending||ctx.posting||(!state.authorized&&!state.pendingBody&&budget.remaining<=0);
      progress.max=Number.isFinite(audio.duration)&&audio.duration>0?audio.duration:1;
      progress.value=Math.min(progress.max,Number(audio.currentTime)||0);
      clock.textContent=format(audio.currentTime)+(Number.isFinite(audio.duration)?" / "+format(audio.duration):"");
      notice.hidden=!state.failed&&!state.gesture;
      notice.textContent=state.gesture?t("tapPlay"):state.failed?t("audioError"):"";
    };
    wrap.append(controls,timing,node("p",t("listenRule"),"exam-fineprint"),audio,notice);
    queueMicrotask(()=>state.update());return wrap;
  }
  function preparationAddress(enabled){
    const address=new URL(location.href);
    if(enabled)address.searchParams.set("prep","1");else address.searchParams.delete("prep");
    history.replaceState(null,"",address.pathname+address.search+address.hash);
  }
  function showPreparation(ctx){
    if(!alive(ctx))return;
    ctx.preparing=true;preparationAddress(true);window.LexiA1Prep?.invalidate();render(ctx,true);
  }
  function showMock(ctx){
    if(!alive(ctx))return;
    ctx.preparing=false;preparationAddress(false);window.LexiA1Prep?.deactivate();
    if(ctx.run)render(ctx,true);else loadCatalog(ctx);
  }
  function preparationEntry(ctx){
    const entry=window.LexiA1Prep?.entry(()=>showPreparation(ctx));if(entry)ctx.host.append(entry);
  }
  function catalog(ctx){
    preparationEntry(ctx);
    titleBlock(ctx.host,t("badge"),t("title"),t("intro"));
    const summary=node("div",undefined,"exam-overview");
    summary.append(node("strong",t("structure")),node("p",t("passRule")),node("p",t("comprehensionRule"),"exam-muted"),node("p",t("practiceNote"),"exam-muted"));
    ctx.host.append(summary);
    if(!ctx.catalog?.capabilities?.enabled){
      const info=node("p",t("unavailable"),"exam-notice");ctx.host.append(info);
      if(ctx.catalog?.capabilities?.accessRequests&&window.LexiAiAccess?.link)
        ctx.host.append(window.LexiAiAccess.link());
    }
    const runs=ctx.catalog?.runs||[];
    if(runs.length){
      const section=node("section",undefined,"exam-attempts");section.append(node("h2",t("attempts")));
      const list=node("div",undefined,"exam-attempt-list");
      for(const run of runs.slice(0,8)){
        const card=node("div",undefined,"exam-attempt");
        const paper=ctx.catalog.papers?.find(p=>p.id===run.paperId);
        const label=node("div");label.append(node("strong",t("paper",{n:Number(run.paperId?.split("-").at(-1))||run.paperId})),greek("span",paper?.title||"","exam-attempt-theme"),node("small",t(run.status==="completed"?"completed":run.status==="grading"?"grading":"active")));
        card.append(label,button(t(run.status==="completed"?"result":"resume"),()=>loadRun(ctx,run.id),"resume-"+run.id));list.append(card);
      }
      section.append(list);ctx.host.append(section);
    }
    ctx.host.append(node("h2",t("choose")));
    const grid=node("div",undefined,"exam-paper-grid");
    const requested=new URLSearchParams(location.search).get("exam");
    for(const paper of ctx.catalog?.papers||[]){
      const card=node("article",undefined,"exam-paper-card");
      if(paper.id===requested)card.classList.add("exam-paper-selected");
      card.append(node("p",t("paper",{n:Number(paper.id.split("-").at(-1))}),"exam-eyebrow"),greek("h3",paper.title),node("p",t("structure"),"exam-muted"));
      const start=button(t("start"),()=>action(ctx,"start",{paperId:paper.id,lang:lang()}),"start-"+paper.id,true);
      start.disabled=ctx.posting||!ctx.catalog?.capabilities?.enabled||paper.mediaReady===false;
      card.append(start);if(paper.mediaReady===false)card.append(node("p",t("mediaPreparing"),"exam-muted"));grid.append(card);
    }
    ctx.host.append(grid);
  }
  function matrix(ctx,task,people,reading=false){
    const box=node("div",undefined,"exam-facts");box.setAttribute("aria-label",t("fact"));
    for(const [index,fact] of task.facts.entries()){
      const field=node("fieldset",undefined,"exam-fact-card");field.dataset.fact=fact.id;
      const legend=greek("legend",undefined,"exam-fact-title");
      legend.append(node("span",String(index+1),"exam-fact-number"),node("span",fact.text));field.append(legend);
      const choices=node("div",undefined,"exam-fact-choices");choices.dir="ltr";
      for(const person of people){
        const label=node("label",undefined,"exam-fact-choice"),input=node("input");
        input.type="radio";input.name="exam-"+fact.id;input.value=person.id;input.checked=ctx.draft.answers[fact.id]===person.id;
        input.setAttribute("aria-label",fact.text+" — "+person.name);input.dataset.answer=fact.id;
        input.addEventListener("change",()=>{ctx.draft.answers[fact.id]=person.id;markDirty(ctx);});
        label.append(input,greek("span",person.name));choices.append(label);
      }
      field.append(choices);box.append(field);
    }
    return box;
  }
  function listeningTask(ctx,body,index){
    const task=ctx.run.paper.listening[index];
    body.append(node("p",t(index===2?"picturesHelp":"matrixHelp"),"exam-instruction"),node("p",t("syntheticVoices"),"exam-muted"),player(ctx,task));
    if(index<2){body.append(matrix(ctx,task,task.speakers));return;}
    const atlasURL="/greek/exam-assets/"+encodeURIComponent(task.atlas)+".png";
    const workspace=node("section",undefined,"exam-picture-workspace");
    const dock=node("div",undefined,"exam-picture-dock");
    const tabs=node("div",undefined,"exam-picture-questions");tabs.setAttribute("role","group");tabs.setAttribute("aria-label",t("pictureQuestions"));tabs.dir="ltr";
    const currentLabel=node("strong",undefined,"exam-picture-current");
    const live=node("p",undefined,"exam-sr-only");live.setAttribute("role","status");live.setAttribute("aria-live","polite");
    const gallery=node("div",undefined,"exam-picture-grid");gallery.setAttribute("role","radiogroup");gallery.dir="ltr";gallery.setAttribute("aria-busy","true");
    ctx.pictureQuestion=Math.max(0,Math.min(task.questions.length-1,ctx.pictureQuestion||0));
    const tile=(item,css="")=>{
      const image=node("span",undefined,"exam-picture-scene"+(css?" "+css:""));
      image.style.backgroundImage='url("'+atlasURL+'")';
      const n=Number(item.tile);image.style.backgroundPosition=(n%4)*100/3+"% "+Math.floor(n/4)*100+"%";image.setAttribute("aria-hidden","true");return image;
    };
    const questionButtons=task.questions.map((question,n)=>{
      const tab=button("",()=>{ctx.pictureQuestion=n;keepDraft(ctx);updatePictures();},"picture-question-"+n);
      tab.classList.add("exam-picture-question");
      tab.append(node("span",String(n+1),"exam-picture-question-number"),node("span","—","exam-picture-answer-mini"));
      tabs.append(tab);return tab;
    });
    const cards=task.items.map((item,n)=>{
      const label=node("label",undefined,"exam-picture"),input=node("input");
      input.type="radio";input.value=item.id;input.className="exam-picture-radio";
      const image=tile(item);image.setAttribute("role","img");image.setAttribute("aria-label",t("picture",{n:String.fromCharCode(65+n)}));image.removeAttribute("aria-hidden");
      const caption=node("span",undefined,"exam-picture-caption");caption.append(node("strong",String.fromCharCode(65+n)),node("span","","exam-picture-assigned"));
      input.addEventListener("change",()=>{
        const question=task.questions[ctx.pictureQuestion];ctx.draft.answers[question.id]=item.id;markDirty(ctx);updatePictures();
        live.textContent=t("pictureSelected",{n:ctx.pictureQuestion+1,letter:String.fromCharCode(65+n)});
      });
      label.append(input,image,caption);gallery.append(label);return {item,input,label};
    });
    const clear=button(t("clearAnswer"),()=>{
      const question=task.questions[ctx.pictureQuestion];delete ctx.draft.answers[question.id];markDirty(ctx);updatePictures();live.textContent=t("pictureEmpty",{n:ctx.pictureQuestion+1});
    },"clear-picture");
    const next=button("",()=>{
      ctx.pictureQuestion=Math.min(task.questions.length-1,ctx.pictureQuestion+1);keepDraft(ctx);updatePictures();
    },"next-description");
    const actions=node("div",undefined,"exam-picture-actions");actions.append(clear,next);
    function updatePictures(){
      const q=task.questions[ctx.pictureQuestion],chosen=ctx.draft.answers[q.id];
      currentLabel.textContent=t("pictureCurrent",{n:ctx.pictureQuestion+1});gallery.setAttribute("aria-label",currentLabel.textContent);
      questionButtons.forEach((tab,n)=>{
        const question=task.questions[n],answer=task.items.find(item=>item.id===ctx.draft.answers[question.id]),letter=answer?String.fromCharCode(65+task.items.indexOf(answer)):"—";
        tab.setAttribute("aria-pressed",String(n===ctx.pictureQuestion));
        tab.setAttribute("aria-label",t(answer?"pictureSelected":"pictureEmpty",{n:n+1,letter}));
        const preview=tab.querySelector(".exam-picture-answer-mini");preview.replaceChildren();
        if(answer)preview.append(tile(answer,"exam-picture-thumbnail"),node("span",letter));else preview.textContent="—";
      });
      // Reset checked radios before moving them to another native group.
      cards.forEach(({input})=>{input.checked=false;input.name="exam-"+q.id;});
      cards.forEach(({item,input,label},n)=>{
        input.name="exam-"+q.id;input.dataset.answer=q.id;input.checked=chosen===item.id;
        input.setAttribute("aria-label",t("description",{n:ctx.pictureQuestion+1})+" — "+t("picture",{n:String.fromCharCode(65+n)}));
        const assigned=task.questions.flatMap((question,i)=>ctx.draft.answers[question.id]===item.id?[i+1]:[]);
        label.querySelector(".exam-picture-assigned").textContent=assigned.join(", ");
      });
      clear.disabled=!chosen;next.textContent=t("nextDescription",{n:Math.min(task.questions.length,ctx.pictureQuestion+2)});
      next.hidden=ctx.pictureQuestion>=task.questions.length-1;
    }
    const imageError=node("div",undefined,"exam-notice exam-image-error");imageError.hidden=true;imageError.setAttribute("role","alert");
    const atlas=new Image();let attempted=false;
    const loadAtlas=()=>{imageError.hidden=true;gallery.setAttribute("aria-busy","true");atlas.src=atlasURL+(attempted?"?retry="+Date.now():"");attempted=true;};
    atlas.onload=()=>{
      gallery.setAttribute("aria-busy","false");
      workspace.querySelectorAll(".exam-picture-scene").forEach(el=>{el.style.backgroundImage='url("'+atlas.src+'")';el.style.aspectRatio=String(atlas.naturalWidth/4)+" / "+String(atlas.naturalHeight/2);});
    };
    atlas.onerror=()=>{gallery.setAttribute("aria-busy","false");imageError.hidden=false;};
    imageError.append(node("p",t("imageError")),button(t("reloadImages"),loadAtlas,"reload-images"));
    dock.append(tabs,currentLabel,actions);workspace.append(dock,live,gallery,imageError);body.append(workspace);updatePictures();loadAtlas();
  }
  function readingTask(ctx,body,index){
    const task=ctx.run.paper.reading[index];body.append(node("p",t(index===0?"readingHelp":"clozeHelp"),"exam-instruction"));
    if(index===0){
      const profiles=node("div",undefined,"exam-profiles");
      task.people.forEach(person=>{const section=node("article",undefined,"exam-profile");section.append(greek("h3",person.name),greek("p",person.text));profiles.append(section);});
      body.append(profiles,matrix(ctx,task,task.people,true));return;
    }
    if(task.instruction)body.append(greek("p",task.instruction,"exam-instruction"));
    const bank=node("div",undefined,"exam-word-bank");bank.lang="el";bank.dir="ltr";
    for(const option of task.options)bank.append(node("span",option.text));body.append(bank);
    const paragraph=greek("p",undefined,"exam-cloze");
    const updateChoices=()=>{
      const fields=Array.from(paragraph.querySelectorAll("select"));
      const used=new Set(fields.map(field=>field.value).filter(Boolean));
      for(const field of fields)for(const option of field.options)
        option.disabled=Boolean(option.value&&option.value!==field.value&&used.has(option.value));
    };
    for(const part of task.text.split(/(\{\{g\d+\}\})/g)){
      const match=/^\{\{(g\d+)\}\}$/.exec(part);
      if(!match){paragraph.append(document.createTextNode(part));continue;}
      const id=match[1],select=node("select");select.lang="el";select.dir="ltr";select.dataset.answer=id;
      select.setAttribute("aria-label",t("gap",{n:id.slice(1)}));select.append(new Option(id.slice(1)+". "+t("select"),""));
      for(const option of task.options)select.append(new Option(option.text,option.id));select.value=ctx.draft.answers[id]||"";
      select.addEventListener("change",()=>{ctx.draft.answers[id]=select.value;updateChoices();markDirty(ctx);});
      paragraph.append(select);
    }
    updateChoices();body.append(paragraph);
  }

  // Photos stay in memory only. They are never put in browser draft storage.
  const PHOTO_INPUT_BYTES=20*1024*1024,PHOTO_PIXELS=25000000;
  function clearPhoto(ctx,taskId){
    const photo=ctx.photos?.[taskId];
    if(photo?.url)URL.revokeObjectURL(photo.url);
    if(ctx.photos)delete ctx.photos[taskId];
    ctx.photoVersion=(ctx.photoVersion||0)+1;
  }
  function stopPhotos(ctx){
    for(const taskId of Object.keys(ctx.photos||{}))clearPhoto(ctx,taskId);
    ctx.photos={};ctx.photoReviews={};ctx.photoVersion=(ctx.photoVersion||0)+1;
  }
  function photoOutstanding(ctx){
    return Object.keys(ctx.photos||{}).length>0||Object.values(ctx.run?.handwriting||{}).some(item=>item.pendingJobId||item.preview);
  }
  function checkPhotoDimensions(width,height){
    if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||width*height>PHOTO_PIXELS||Math.max(width,height)>12000)
      throw new Error("photo_dimensions");
  }
  async function photoHeader(file){
    // Check common raster headers before asking a browser to decode large photos.
    const bytes=new Uint8Array(await file.slice(0,512*1024).arrayBuffer()),view=new DataView(bytes.buffer);
    if(bytes.length>=24&&bytes[0]===137&&bytes[1]===80&&bytes[2]===78&&bytes[3]===71)return [view.getUint32(16),view.getUint32(20)];
    if(bytes.length>=4&&bytes[0]===255&&bytes[1]===216){
      let pos=2;
      while(pos+4<bytes.length){
        if(bytes[pos++]!==255)break;
        while(bytes[pos]===255)pos++;
        const marker=bytes[pos++];
        if(marker===217||marker===218)break;
        if(marker===1||marker>=208&&marker<=215)continue;
        if(pos+2>bytes.length)break;
        const size=view.getUint16(pos);if(size<2||pos+size>bytes.length)break;
        if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(marker)&&size>=7)
          return [view.getUint16(pos+5),view.getUint16(pos+3)];
        pos+=size;
      }
    }
    if(bytes.length>=30&&String.fromCharCode(...bytes.slice(0,4))==="RIFF"&&String.fromCharCode(...bytes.slice(8,12))==="WEBP"){
      const kind=String.fromCharCode(...bytes.slice(12,16));
      if(kind==="VP8X")return [1+bytes[24]+(bytes[25]<<8)+(bytes[26]<<16),1+bytes[27]+(bytes[28]<<8)+(bytes[29]<<16)];
      if(kind==="VP8 "&&bytes[23]===157&&bytes[24]===1&&bytes[25]===42)return [view.getUint16(26,true)&16383,view.getUint16(28,true)&16383];
      if(kind==="VP8L"&&bytes[20]===47)return [1+bytes[21]+((bytes[22]&63)<<8),1+(bytes[22]>>6)+(bytes[23]<<2)+((bytes[24]&15)<<10)];
    }
    return null;
  }
  async function preparePhoto(file,limit,maxBytes){
    if(!file||!file.size||file.size>PHOTO_INPUT_BYTES)throw new Error("photo_size");
    if(!["image/jpeg","image/png","image/webp","image/heic","image/heif"].includes(file.type.toLowerCase()))throw new Error("photo_type");
    const dimensions=await photoHeader(file);if(dimensions)checkPhotoDimensions(...dimensions);
    let source=null,sourceURL=null,canvas=null;
    try{
      if(typeof createImageBitmap==="function"){
        try{source=await createImageBitmap(file,{imageOrientation:"from-image"});}catch{}
      }
      if(!source){
        sourceURL=URL.createObjectURL(file);
        source=await new Promise((resolve,reject)=>{
          const image=new Image();image.onload=()=>resolve(image);image.onerror=()=>reject(new Error("photo_decode"));image.src=sourceURL;
        });
      }
      const width=source.naturalWidth||source.width,height=source.naturalHeight||source.height;
      checkPhotoDimensions(width,height);
      const ratio=Math.min(1,Math.min(2000,limit||2000)/Math.max(width,height));
      canvas=document.createElement("canvas");canvas.width=Math.max(1,Math.round(width*ratio));canvas.height=Math.max(1,Math.round(height*ratio));
      const context=canvas.getContext("2d");if(!context)throw new Error("photo_decode");
      context.fillStyle="#fff";context.fillRect(0,0,canvas.width,canvas.height);context.drawImage(source,0,0,canvas.width,canvas.height);
      const blob=await new Promise((resolve,reject)=>canvas.toBlob(value=>value?resolve(value):reject(new Error("photo_decode")),"image/jpeg",.9));
      if(blob.type!=="image/jpeg"||blob.size>Math.min(8*1024*1024,maxBytes||8*1024*1024))throw new Error("photo_size");
      return blob;
    }finally{
      source?.close?.();if(sourceURL)URL.revokeObjectURL(sourceURL);if(canvas){canvas.width=1;canvas.height=1;}
    }
  }
  async function selectPhoto(ctx,taskId,file){
    if(!alive(ctx)||!ctx.active||ctx.posting||!file||ctx.run?.handwriting?.[taskId]?.pendingJobId||ctx.run?.handwriting?.[taskId]?.preview)return;
    clearPhoto(ctx,taskId);const generation=ctx.photoVersion,runId=ctx.run.id;
    ctx.photos[taskId]={phase:"preparing",runId,generation};ctx.error=null;render(ctx);
    try{
      const caps=ctx.run.capabilities||ctx.catalog?.capabilities||{};
      const blob=await preparePhoto(file,caps.maxPhotoSide,caps.maxPhotoBytes);
      if(!alive(ctx)||!ctx.active||ctx.photos?.[taskId]?.generation!==generation||ctx.run?.id!==runId)return;
      ctx.photos[taskId]={phase:"preview",runId,generation,blob,url:URL.createObjectURL(blob)};render(ctx);
    }catch(error){
      if(alive(ctx)&&ctx.photos?.[taskId]?.generation===generation&&ctx.run?.id===runId){clearPhoto(ctx,taskId);ctx.error=errorKey(error);render(ctx);}
    }
  }
  function photoTask(ctx,body,spec){
    const panel=node("section",undefined,"exam-photo");panel.setAttribute("aria-label",t("photoTitle"));
    panel.append(node("h3",t("photoTitle")));
    const caps=ctx.run.capabilities||ctx.catalog?.capabilities||{};
    if(!caps.photo){panel.append(node("p",t("photoUnavailable"),"exam-muted"));body.append(panel);return;}
    panel.append(node("p",t("photoHelp"),"exam-muted"));
    const state=ctx.run.handwriting?.[spec.id]||{},selected=ctx.photos?.[spec.id],locked=Boolean(state.pendingJobId||state.preview||ctx.pendingOp);
    const picks=node("div",undefined,"exam-actions exam-photo-actions");
    for(const [key,capture] of [["photoCamera",true],["photoChoose",false]]){
      const input=node("input");input.type="file";input.accept="image/jpeg,image/png,image/webp,image/heic,image/heif";
      input.id="exam-photo-"+(capture?"camera":"library")+"-"+spec.id;input.className="exam-sr-only";input.dataset.examPhotoInput=capture?"camera":"library";
      input.setAttribute("aria-label",t(key));if(capture)input.setAttribute("capture","environment");input.disabled=locked;input.tabIndex=-1;
      input.addEventListener("change",()=>{const file=input.files?.[0];input.value="";if(file)selectPhoto(ctx,spec.id,file);});
      const pick=button(t(key),()=>input.click(),(capture?"photo-camera-":"photo-choose-")+spec.id,capture);pick.disabled=locked;
      picks.append(input,pick);
    }
    panel.append(picks);
    if(selected?.phase==="preparing"){
      const status=node("p",t("photoPreparing"),"exam-working");status.setAttribute("role","status");panel.append(status);
    }
    if(selected?.url){
      const figure=node("figure",undefined,"exam-photo-preview"),image=node("img");image.src=selected.url;image.alt=t("photoAlt");image.loading="eager";
      figure.append(image,node("figcaption",t("photoPreview"),"exam-muted"));panel.append(figure);
    }
    if(selected?.phase==="preview"){
      const actions=node("div",undefined,"exam-actions");
      actions.append(button(t("photoSend"),()=>action(ctx,"photo",{taskId:spec.id},selected.blob),"photo-send-"+spec.id,true),
        button(t("photoRemove"),()=>{clearPhoto(ctx,spec.id);ctx.error=null;render(ctx);},"photo-remove-"+spec.id));
      panel.append(actions,node("p",t("photoConsent"),"exam-fineprint"));
    }else if(selected?.phase==="preparing"){
      panel.append(button(t("photoRemove"),()=>{clearPhoto(ctx,spec.id);render(ctx);},"photo-remove-"+spec.id));
    }
    if(state.pendingJobId){
      const status=node("p",t("photoWorking"),"exam-working");status.setAttribute("role","status");panel.append(status);
      panel.append(button(t("photoDiscard"),()=>action(ctx,"discard_photo",{taskId:spec.id}),"photo-discard-"+spec.id));
    }else if(state.preview){
      const preview=state.preview;
      ctx.photoReviews??={};if(!Object.hasOwn(ctx.photoReviews,preview.jobId))ctx.photoReviews[preview.jobId]=preview.transcript||"";
      const title=node("label",t("photoReview"));title.htmlFor="exam-photo-review-"+spec.id;
      const explanation=node("p",t("photoReviewHelp"),"exam-notice");explanation.id="exam-photo-help-"+spec.id;
      const area=node("textarea");area.id=title.htmlFor;area.dataset.exam="photo-review-"+spec.id;area.lang="el";area.dir="ltr";area.rows=9;
      area.maxLength=caps.maxEssayChars||6000;area.value=ctx.photoReviews[preview.jobId];area.autocomplete="off";area.spellcheck=false;area.setAttribute("aria-describedby",explanation.id);
      panel.append(title,explanation);
      if(preview.uncertain){const notice=node("p",t("photoUncertain"),"exam-notice");notice.setAttribute("role","status");panel.append(notice);}
      panel.append(area);
      const accept=append=>{
        const text=ctx.photoReviews[preview.jobId]||"",existing=ctx.draft.essays[spec.id]||"";
        if(!append&&existing.trim()&&existing!==text&&!window.confirm(t("photoReplaceConfirm")))return;
        return action(ctx,"accept_photo",{taskId:spec.id,jobId:preview.jobId,text,append});
      };
      const use=button(t("photoUse"),()=>accept(false),"photo-use-"+spec.id,true),append=button(t("photoAppend"),()=>accept(true),"photo-append-"+spec.id);
      const update=()=>{use.disabled=!area.value.trim();append.disabled=!area.value.trim();};
      area.addEventListener("input",()=>{ctx.photoReviews[preview.jobId]=area.value;update();});update();
      const actions=node("div",undefined,"exam-actions");actions.append(use);if(ctx.draft.essays[spec.id]?.trim())actions.append(append);
      actions.append(button(t("photoDiscard"),()=>action(ctx,"discard_photo",{taskId:spec.id}),"photo-discard-"+spec.id));panel.append(actions);
    }else{
      const failure=[...(ctx.run.jobs||[])].reverse().find(job=>job.kind==="ocr"&&job.taskId===spec.id);
      if(failure&&["failed","unknown"].includes(failure.status)){
        const notice=node("p",t(errorKey({message:failure.error})),"exam-notice exam-error");notice.setAttribute("role","status");panel.append(notice);
        if(selected?.phase==="sent")panel.append(button(t("photoRemove"),()=>{clearPhoto(ctx,spec.id);render(ctx);},"photo-remove-"+spec.id));
      }
    }
    body.append(panel);
  }

  function writingTask(ctx,body,index){
    const spec=ctx.run.paper.writing[index];
    body.append(node("p",t("essayHelp"),"exam-instruction"),greek("p",spec.prompt,"exam-prompt"));
    const list=node("ul",undefined,"exam-requirements");list.lang="el";list.dir="ltr";
    for(const requirement of spec.requirements)list.append(node("li",requirement.text));body.append(list);
    photoTask(ctx,body,spec);
    if(ctx.run.capabilities?.photo)body.append(node("h3",t("typedAlternative"),"exam-typed-alternative"));
    const label=node("label",t("essayLabel"));label.htmlFor="exam-essay";
    const area=node("textarea");area.id="exam-essay";area.dataset.exam="essay";area.lang="el";area.dir="ltr";area.rows=10;area.maxLength=6000;area.value=ctx.draft.essays[spec.id]||"";area.autocomplete="off";area.spellcheck=false;area.setAttribute("aria-describedby","exam-word-count exam-word-note");
    const counter=node("div",undefined,"exam-word-count");counter.id="exam-word-count";counter.setAttribute("aria-live","polite");
    const note=node("p",undefined,"exam-muted");note.id="exam-word-note";
    const count=()=>{
      const words=wordCount(area.value);counter.textContent=t("words",{n:words});counter.dataset.valid=String(words>=100);
      note.textContent=words<100?t("wordsShort",{n:100-words}):words>250?t("wordsLong"):"";
    };
    area.addEventListener("input",()=>{ctx.draft.essays[spec.id]=area.value;count();markDirty(ctx);});
    area.addEventListener("blur",()=>flushSave(ctx));body.append(label,area);
    const helper=window.LexiGreekInput?.attach(area);if(helper)body.append(helper);
    body.append(counter,note);count();
  }
  function jobProblems(ctx,parent){
    const errors=(ctx.run.jobs||[]).filter(job=>job.kind!=="ocr"&&["failed","unknown","cancelled"].includes(job.status));
    for(const job of errors){
      const notice=node("div",undefined,"exam-notice");
      notice.append(node("p",t(errorKey({message:job.error}))));
      if(job.retryable&&job.error!=="answer_too_long")notice.append(button(t("retryAI"),()=>action(ctx,"retry",{jobId:job.id}),"retry-"+job.id));
      parent.append(notice);
    }
  }
  function speakingTask(ctx,body){
    const speaking=ctx.run.speaking||{turn:0,history:[]},spec=ctx.run.paper.speaking,total=speakingTotal(ctx);
    const reciprocal=spec.format==="reciprocal_v2";
    body.append(node("p",t(reciprocal?"dialogueHelp":"legacyDialogueHelp",{q:spec.minQuestions||2,f:spec.minRecallFacts||3}),"exam-instruction"),greek("p",spec.role,"exam-role"));
    if(speaking.history?.length){
      const history=node("details",undefined,"exam-history");history.append(node("summary",t("review")));
      for(const [index,entry] of speaking.history.entries()){
        const item=node("article",undefined,"exam-history-entry");
        item.append(node("strong",t("turn",{n:index+1,total})),greek("p",entry.prompt||"","exam-history-prompt"),node("p",t("answerSent"),"exam-answer-sent"));
        if(entry.reply)item.append(greek("p",entry.reply,"exam-history-reply"));history.append(item);
      }
      body.append(history);
    }
    const latest=speaking.history?.at(-1);
    if(latest){
      const exchange=node("section",undefined,"exam-latest-exchange");exchange.setAttribute("aria-label",t("review"));
      exchange.append(node("p",t("answerSent"),"exam-answer-sent"));
      if(latest.reply&&latest.reply!==speaking.prompt)exchange.append(node("span",t("examiner"),"exam-muted"),greek("p",latest.reply,"exam-history-reply"));
      body.append(exchange);
    }
    if(speaking.turn>=total||speaking.phase==="complete"){body.append(node("p",t("dialogueDone"),"exam-success"));return;}
    const recall=speaking.phase==="recall"||(reciprocal&&speaking.turn===total-1);
    const question=node("section",undefined,"exam-question-bubble"+(recall?" exam-recall-question":""));
    question.append(node("p",t("turn",{n:speaking.turn+1,total}),"exam-eyebrow"),node("span",t(recall?"recallPhase":"examiner"),"exam-muted"),greek("p",speaking.prompt||spec.opening,"exam-dialogue-prompt"));
    if(recall)question.append(node("p",t("recallHelp",{n:spec.minRecallFacts||3}),"exam-fineprint"));body.append(question);
    if(ctx.run.jobs?.some(activeJob)||speaking.busy){const status=node("p",t("working"),"exam-working");status.setAttribute("role","status");body.append(status);return;}
    if(speaking.needsContinuation){
      const notice=node("div",undefined,"exam-notice");notice.setAttribute("role","status");
      notice.append(node("p",t(speaking.continuationError?errorKey({message:speaking.continuationError}):"working")));
      if(speaking.continuationError)notice.append(button(t("continueProcessing"),()=>action(ctx,"continue_turn"),"continue-turn",true));
      body.append(notice);continuePrivateTurn(ctx);return;
    }
    jobProblems(ctx,body);
    if((ctx.run.capabilities||ctx.catalog?.capabilities)?.audio===false){body.append(node("p",t("voiceUnavailable"),"exam-notice"));return;}
    const media=ctx.media;
    if(media?.phase==="permission"){body.append(node("p",t("requestingMic"),"exam-notice"));return;}
    if(media?.phase==="recording"||media?.phase==="stopping"){
      const timer=node("p",t("recording",{n:Math.floor((Date.now()-media.started)/1000)}),"exam-recording");timer.dataset.examTimer="";timer.setAttribute("role","status");
      const stop=button(t("stop"),()=>stopRecording(ctx),"stop-recording",true);stop.disabled=media.phase==="stopping";body.append(timer,stop);return;
    }
    if(media?.phase==="preview"){
      body.append(node("p",t("preview")));const audio=node("audio");audio.src=media.url;audio.controls=true;audio.setAttribute("aria-label",t("learner"));body.append(audio);
      const actions=node("div",undefined,"exam-actions");actions.append(button(t("rerecord"),()=>record(ctx),"rerecord"),button(t("sendAudio"),()=>action(ctx,"audio",{},media.blob),"send-audio",true));body.append(actions,node("p",t("consent"),"exam-fineprint"));return;
    }
    body.append(button(t("record"),()=>record(ctx),"record",true),node("p",t("consent"),"exam-fineprint"));
  }
  function itemIds(paper){
    return [...paper.listening.flatMap(task=>(task.facts||task.questions||[]).map(item=>item.id)),...paper.reading.flatMap(task=>(task.facts||task.gaps||[]).map(item=>item.id))];
  }
  function attempt(ctx){
    const run=ctx.run,paper=run.paper;
    const top=node("div",undefined,"exam-topline");
    top.append(button(t("back"),()=>backToCatalog(ctx),"back-catalog"));
    const saved=node("span",undefined,"exam-save-status");saved.dataset.examSaved="";saved.setAttribute("role","status");top.append(saved);ctx.host.append(top);
    titleBlock(ctx.host,t("paper",{n:Number(paper.id.split("-").at(-1))}),paper.title,t("structure"));
    if(run.status==="completed"&&run.result){report(ctx);return;}
    if(run.status==="grading"){
      const panel=node("section",undefined,"exam-task");
      panel.append(node("h2",t("grading")),node("p",t("noGrade")));jobProblems(ctx,panel);ctx.host.append(panel);return;
    }
    const nav=node("nav",undefined,"exam-step-nav");nav.setAttribute("aria-label",t("title"));
    steps.forEach((key,index)=>{
      const el=button((index+1)+". "+t(key),()=>navigate(ctx,index),"step-"+index);if(ctx.step===index)el.setAttribute("aria-current","step");el.disabled=ctx.posting;nav.append(el);
    });ctx.host.append(nav);
    const body=node("section",undefined,"exam-task");body.dataset.examTask=String(ctx.step);
    const heading=node("header",undefined,"exam-task-heading");const title=node("h2",t(steps[ctx.step]));title.tabIndex=-1;title.dataset.examHeading="";
    heading.append(node("p",t("step",{n:ctx.step+1}),"exam-eyebrow"),title);body.append(heading);
    if(ctx.step<3)listeningTask(ctx,body,ctx.step);
    else if(ctx.step<5)readingTask(ctx,body,ctx.step-3);
    else if(ctx.step<7)writingTask(ctx,body,ctx.step-5);
    else speakingTask(ctx,body);
    const bottom=node("footer",undefined,"exam-task-footer");
    const prev=button(t("previous"),()=>navigate(ctx,ctx.step-1),"previous");prev.disabled=ctx.step===0||ctx.posting;
    bottom.append(prev);
    if(ctx.step<steps.length-1){const next=button(t("next"),()=>navigate(ctx,ctx.step+1),"next",true);next.disabled=ctx.posting;bottom.append(next);}
    else{
      const missing=itemIds(paper).filter(id=>!ctx.draft.answers[id]).length;
      const unfinishedEssays=paper.writing.filter(spec=>{const words=wordCount(ctx.draft.essays[spec.id]);return words<spec.minWords;}).length;
      const remainingTurns=Math.max(0,speakingTotal(ctx)-(run.speaking?.turn||0));
      const submit=button(t("submit"),()=>{if((missing||unfinishedEssays)&&!window.confirm(t("submitIncompleteConfirm")))return;return action(ctx,"submit");},"submit",true);
      submit.disabled=busy(ctx)||photoOutstanding(ctx)||remainingTurns>0||paper.writing.some(spec=>!ctx.draft.essays[spec.id]?.trim());
      bottom.append(submit);
      if(photoOutstanding(ctx)){const notice=node("p",t("photoNeedsReview"),"exam-notice");notice.setAttribute("role","status");bottom.append(notice);}
      const info=node("p",(missing||unfinishedEssays||remainingTurns)?t("incomplete",{n:missing,w:unfinishedEssays,s:remainingTurns}):t("submitHelp"),"exam-fineprint");info.classList.add("exam-submit-note");bottom.append(info);
    }
    body.append(bottom);ctx.host.append(body);
    const remove=button(t("delete"),()=>{if(window.confirm(t("deleteConfirm")))return action(ctx,"erase_run");},"erase-run");remove.classList.add("exam-delete");ctx.host.append(remove);updateSaveStatus(ctx);
  }
  function scoreFormat(value){return Number.isFinite(Number(value))?new Intl.NumberFormat(lang(),{maximumFractionDigits:1}).format(Number(value)):"—";}
  function answerLabel(paper,taskId,answer){
    const task=[...paper.listening,...paper.reading].find(task=>task.id===taskId);
    if(!task)return answer||"—";
    const person=(task.speakers||task.people||[]).find(x=>x.id===answer);if(person)return person.name;
    const option=task.options?.find(x=>x.id===answer);if(option)return option.text;
    const index=task.items?.findIndex(x=>x.id===answer);if(index>=0)return String.fromCharCode(65+index);
    return answer||"—";
  }
  function rubric(parent,feedback,kind,titleKey=kind){
    if(!feedback)return;
    const section=node("section",undefined,"exam-feedback");
    section.append(node("h2",t(titleKey)),node("p",feedback.summary||""));
    if(feedback.caps?.length)section.append(node("p",t(kind==="writing"?"scoreCap":"speakingCap"),"exam-notice"));
    const details=node("details",undefined,"exam-criteria");details.append(node("summary",t("criteria")));
    const maxima=kind==="writing"?{task:40,intelligibility:25,organization:15,vocabulary:10,grammar:10}:feedback.criteria?.recall!==undefined?{understanding:25,meaning:25,interaction:20,recall:20,language:10}:{understanding:40,meaning:30,interaction:20,language:10};
    const list=node("dl");
    for(const [key,max] of Object.entries(maxima)){list.append(node("dt",t(key)),node("dd",scoreFormat(feedback.criteria?.[key])+" / "+max));}
    details.append(list);section.append(details);
    if(feedback.requirements?.length){
      section.append(node("h3",t("requirements")));
      for(const requirement of feedback.requirements){
        const line=node("div",undefined,"exam-requirement-result");line.append(node("strong",t(requirement.met?"met":"missing")),node("p",requirement.comment||""));
        if(requirement.evidence)line.append(greek("blockquote",requirement.evidence));section.append(line);
      }
    }
    if(feedback.turns?.length){
      const turns=node("details");turns.append(node("summary",t("review")));
      for(const turn of feedback.turns){const line=node("div",undefined,"exam-turn-result");line.append(node("h3",t("turn",{n:turn.ordinal,total:feedback.totalTurns||feedback.turns.length})),node("p",turn.comment||""));if(kind==="writing"&&turn.evidence)line.append(greek("blockquote",turn.evidence));turns.append(line);}section.append(turns);
    }
    if(feedback.corrections?.length){
      section.append(node("h3",t("corrections")));
      for(const correction of feedback.corrections){
        const line=node("article",undefined,"exam-correction");
        if(kind==="writing"&&correction.quote)line.append(greek("p",correction.quote,"exam-original"));
        if(correction.replacement)line.append(greek("p",correction.replacement,"exam-replacement"));
        line.append(node("p",correction.explanation||""));section.append(line);
      }
    }
    if(feedback.nextSteps){
      section.append(node("h3",t("improvements")));
      if(Array.isArray(feedback.nextSteps)){const list=node("ul");feedback.nextSteps.forEach(item=>list.append(node("li",typeof item==="string"?item:item.text||"")));section.append(list);}
      else section.append(node("p",feedback.nextSteps));
    }
    parent.append(section);
  }
  function report(ctx){
    const result=ctx.run.result,paper=ctx.run.paper;
    const hero=node("section",undefined,"exam-result-hero"+(result.passed?" exam-result-passed":""));
    hero.append(node("h2",t(result.passed?"passed":"notPassed")),node("p",t("resultHelp")));
    const scores=node("div",undefined,"exam-score-grid");
    for(const [key,label] of [["understanding","comprehension"],["writing","writing"],["speaking","speech"]]){
      const value=result.blocks[key],card=node("div",undefined,"exam-score");
      card.dataset.pass=String(value>=60);card.append(node("span",t(label)),node("strong",scoreFormat(value)+"%"));
      const progress=node("progress");progress.max=100;progress.value=value;progress.setAttribute("aria-label",t(label));card.append(progress);scores.append(card);
    }
    hero.append(scores,node("p",t("diagnostics",{l:scoreFormat(result.skills.listening),r:scoreFormat(result.skills.reading)}),"exam-muted"),node("p",t("comprehensionRule"),"exam-muted"),node("p",t("average",{n:scoreFormat(result.average)}),"exam-muted"));ctx.host.append(hero);
    if(result.writing.caps?.length)ctx.host.append(node("p",t("scoreCap"),"exam-notice"));
    for(const feedback of result.writing.essays){
      const spec=paper.writing.find(item=>item.id===feedback.id);
      rubric(ctx.host,feedback,"writing",feedback.id);
      if(spec){const review=node("details",undefined,"exam-essay-review");review.append(node("summary",t("essayReview")),greek("h3",spec.prompt),greek("p",ctx.run.essays[spec.id]||""));ctx.host.append(review);}
    }
    rubric(ctx.host,result.speaking,"speech");
    const review=node("section",undefined,"exam-feedback");review.append(node("h2",t("review")));
    for(const task of [...paper.listening,...paper.reading]){
      const items=result.details?.filter(item=>item.taskId===task.id)||[];
      const details=node("details",undefined,"exam-answer-review"),key=steps[[...paper.listening,...paper.reading].indexOf(task)];
      details.append(node("summary",t(key)));
      for(const item of items){
        const spec=(task.facts||task.questions||task.gaps||[]).find(spec=>spec.id===item.itemId);
        const card=node("article",undefined,"exam-review-item");card.dataset.correct=String(item.correct);
        card.append(greek("h3",spec?.text||t("gap",{n:item.itemId.replace(/\D/g,"")})),node("strong",t(item.correct?"correct":"expected")+": "+answerLabel(paper,item.taskId,item.expected)));
        if(!item.correct)card.append(node("p",t("learner")+": "+answerLabel(paper,item.taskId,item.answer)));
        if(item.evidence){card.append(node("small",t("evidence")),greek("blockquote",item.evidence));}
        details.append(card);
      }
      if(task.turns?.length){
        const script=node("details",undefined,"exam-script");script.append(node("summary",t("transcriptAfter")));
        for(const turn of task.turns){const name=task.speakers?.find(person=>person.id===turn.speaker)?.name||"";script.append(greek("p",name+": "+turn.text));}details.append(script);
      }
      review.append(details);
    }
    ctx.host.append(review);
    const actions=node("div",undefined,"exam-actions");
    actions.append(button(t("back"),()=>backToCatalog(ctx),"back-catalog-bottom"),button(t("fresh"),()=>action(ctx,"start",{paperId:paper.id,lang:lang()}),"new-attempt",true));ctx.host.append(actions);
  }
  function render(ctx,focus=false){
    if(!alive(ctx)||!ctx.active)return;
    if(ctx.preparing&&window.LexiA1Prep){
      window.LexiA1Prep.mount(ctx.host,{onMock:()=>showMock(ctx)});
      if(focus)ctx.host.querySelector("h1")?.focus({preventScroll:true});
      return;
    }
    window.LexiA1Prep?.deactivate();
    const activeElement=document.activeElement,oldFocus=ctx.host.contains(activeElement)?activeElement?.dataset?.exam:null;
    const selection=oldFocus&&activeElement.tagName==="TEXTAREA"?[activeElement.selectionStart,activeElement.selectionEnd]:null;
    ctx.host.querySelectorAll("audio").forEach(audio=>audio.pause());
    ctx.host.replaceChildren();ctx.host.classList.add("lexi-exam");ctx.host.lang=lang();ctx.host.dir=lang()==="ar"?"rtl":"ltr";
    const errors=node("div");errors.dataset.examErrors="";ctx.host.append(errors);
    if(ctx.loading&&!ctx.run&&!ctx.catalog){preparationEntry(ctx);const loading=node("p",t("loading"),"exam-working");loading.setAttribute("role","status");ctx.host.append(loading);}
    else if(ctx.run)attempt(ctx);else catalog(ctx);
    updateError(ctx);
    if(ctx.posting)ctx.host.querySelectorAll("button,input,textarea,select").forEach(el=>el.disabled=true);
    if(focus)ctx.host.querySelector("[data-exam-heading],h1")?.focus({preventScroll:true});
    else if(oldFocus){const target=ctx.host.querySelector('[data-exam="'+CSS.escape(oldFocus)+'"]');target?.focus({preventScroll:true});if(selection&&target?.tagName==="TEXTAREA")target.setSelectionRange(...selection);}
  }
  function suspend(ctx){
    if(!alive(ctx))return;
    keepDraft(ctx);flushSave(ctx);stopMedia(ctx);stopPhotos(ctx);clearTimeout(ctx.pollTimer);ctx.active=false;
  }
  function destroy(){
    const ctx=current;if(!ctx)return;
    stopMedia(ctx);stopPhotos(ctx);clearTimeout(ctx.saveTimer);clearTimeout(ctx.pollTimer);
    ctx.controllers.forEach(controller=>controller.abort());ctx.controllers.clear();ctx.playbacks?.clear();ctx.host.replaceChildren();
    ctx.active=false;current=null;epoch++;try{sessionStorage.removeItem(storageKey);sessionStorage.removeItem(playbackStorageKey);}catch{}
  }
  async function onOpen(){
    const host=document.getElementById("exam-view");if(!host)return;
    if(!app()?.loggedIn?.()){
      host.replaceChildren(node("p",t("login")),button(t("signin"),()=>app()?.requireLogin?.(),"login"));return;
    }
    if(current?.owner===app().accountKey()){
      const ctx=current;ctx.active=true;ctx.error=null;
      if(new URLSearchParams(location.search).get("prep")==="1")ctx.preparing=true;
      if(ctx.preparing){window.LexiA1Prep?.invalidate();render(ctx,true);return;}
      render(ctx);
      if(ctx.run){
        try{adopt(ctx,await request(ctx,"exam?runId="+encodeURIComponent(ctx.run.id)));render(ctx);if(ctx.dirty)flushSave(ctx);}
        catch(error){if(alive(ctx)){ctx.error=errorKey(error);render(ctx);}}
      }else await loadCatalog(ctx);
      schedulePoll(ctx);return;
    }
    destroy();const ctx={host,owner:app().accountKey(),epoch:++epoch,active:true,loading:true,catalog:null,run:null,step:0,draft:{answers:{},essays:{writing1:"",writing2:""}},dirty:false,editVersion:0,saving:false,savePromise:null,posting:false,controllers:new Set(),media:null,mediaVersion:0,photos:{},photoReviews:{},photoVersion:0,pendingOp:null,error:null};
    current=ctx;ctx.preparing=new URLSearchParams(location.search).get("prep")==="1";
    if(ctx.preparing){ctx.loading=false;render(ctx,true);}else await loadCatalog(ctx);
  }
  function onLanguageChange(){
    if(!current||!alive(current))return;
    keepDraft(current);stopMedia(current);render(current);
  }
  document.addEventListener("lexi:page-leave",event=>{if(event.detail?.reason==="account_changed"){destroy();return;}if(event.detail?.page==="exam")suspend(current);});
  document.addEventListener("lexi:logout",destroy);
  document.addEventListener("visibilitychange",()=>{
    const ctx=current;if(!alive(ctx))return;
    if(document.hidden){
      if(ctx.media){stopMedia(ctx);ctx.error="recordingStopped";}
      ctx.host.querySelectorAll("audio").forEach(audio=>audio.pause());clearTimeout(ctx.pollTimer);keepDraft(ctx);flushSave(ctx);
    }else if(ctx.active){render(ctx);schedulePoll(ctx);}
  });
  window.addEventListener("pagehide",()=>{if(current){keepDraft(current);stopMedia(current);stopPhotos(current);}});
  window.addEventListener("beforeunload",event=>{if(current?.dirty){keepDraft(current);event.preventDefault();event.returnValue="";}});
  function openPreparation(){
    preparationAddress(true);
    if(current&&alive(current)){current.preparing=true;window.LexiA1Prep?.invalidate();}
    app()?.setPage?.("exam",{navigation:true});
  }
  window.LexiExam={onOpen,onLanguageChange,openPreparation};
})();
