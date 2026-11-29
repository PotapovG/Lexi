"""Original, bounded practice guidance. Examples/rules come from scored sources.

These are practice strategies, not inferred diagnoses. Greek examples are never
generated here. The six translations share the same deliberately narrow claims.
"""
LANGUAGES = ("ru", "en", "zh", "ar", "es", "pt")
VERSION = "insight-guidance-1"

# title, explanation, first practice action, delayed transfer action
GUIDANCE = {
    "meaning": (
        ("Значения слов", "Word meanings", "词义", "معاني الكلمات", "Significados de palabras", "Significados das palavras"),
        ("Различай значение ожидаемого слова и выбранного ответа. Сначала восстанови смысл без вариантов, затем проверь себя по переводу и примеру.",
         "Distinguish the expected word's meaning from the answer you selected. Recall the meaning before looking at choices, then check the translation and example.",
         "区分目标词与所选答案的意思。先不看选项回想词义，再用翻译和例句核对。",
         "ميّز معنى الكلمة المطلوبة عن معنى الإجابة التي اخترتها. حاول تذكّر المعنى قبل النظر إلى الخيارات، ثم راجع الترجمة والمثال.",
         "Distingue el significado de la palabra esperada del de tu respuesta. Recuerda el significado antes de mirar las opciones y compruébalo con la traducción y el ejemplo.",
         "Distingue o significado da palavra esperada do da tua resposta. Recorda o significado antes de olhar para as opções e confirma com a tradução e o exemplo."),
        ("Вспомни значения до просмотра вариантов; затем разбери ошибки.", "Recall meanings before viewing choices; then review errors.", "先回想词义，再看选项并复习错误。", "تذكّر المعاني قبل عرض الخيارات، ثم راجع الأخطاء.", "Recuerda los significados antes de ver las opciones; después revisa los errores.", "Recorda os significados antes de ver as opções; depois revê os erros."),
        ("Через день проверь те же различия на других словах и примерах.", "A day later, practise the same distinctions with other words and examples.", "一天后用其他词语和例句练习同类区别。", "بعد يوم، تدرّب على الفروق نفسها بكلمات وأمثلة أخرى.", "Un día después, practica las mismas distinciones con otras palabras y ejemplos.", "Um dia depois, pratica as mesmas distinções com outras palavras e exemplos.")),
    "verb": (
        ("Лицо и форма глагола", "Verb person and form", "动词的人称与形式", "شخص الفعل وصيغته", "Persona y forma verbal", "Pessoa e forma verbal"),
        ("Сначала найди, кто выполняет действие: одно лицо или несколько, говорящий, собеседник или кто-то другой. Затем выбери форму нужного глагола. Ударение и принятые варианты проверяй по пояснению конкретного задания.",
         "First identify who performs the action: one person or several, the speaker, the listener or someone else. Then choose the appropriate verb form. Check stress and accepted alternatives against the explanation for that item.",
         "先确定动作的主体：一个人还是多人，是说话者、听话者还是其他人。再选择相应的动词形式。重音和可接受的变体应以该题的说明为准。",
         "حدّد أولًا من يقوم بالفعل: شخص واحد أم عدة أشخاص، المتكلم أم المخاطَب أم شخص آخر. ثم اختر صيغة الفعل المناسبة. راجع النبرة والصيغ المقبولة في شرح السؤال.",
         "Identifica primero quién realiza la acción: una o varias personas, quien habla, su interlocutor u otra persona. Después elige la forma verbal. Comprueba el acento y las variantes aceptadas en la explicación del ejercicio.",
         "Identifica primeiro quem realiza a ação: uma ou várias pessoas, quem fala, o interlocutor ou outra pessoa. Depois escolhe a forma verbal. Confirma o acento e as variantes aceites na explicação do exercício."),
        ("Перед ответом назови лицо, затем выбери окончание и проверь ударение.", "Name the person before answering, then choose the ending and check stress.", "作答前先确定人称，再选择词尾并检查重音。", "حدّد الشخص قبل الإجابة، ثم اختر النهاية وتحقّق من النبرة.", "Identifica la persona, elige la terminación y comprueba el acento.", "Identifica a pessoa, escolhe a terminação e confirma o acento."),
        ("Через день проверь формы в новых предложениях, без подсказки предыдущего ответа.", "A day later, check the forms in new sentences without the previous answer as a cue.", "一天后用新句子检查这些形式，不依赖上一题答案。", "بعد يوم، اختبر الصيغ في جمل جديدة دون الاستعانة بالإجابة السابقة.", "Un día después, comprueba las formas en frases nuevas sin usar la respuesta anterior como pista.", "Um dia depois, verifica as formas em frases novas sem usar a resposta anterior como pista.")),
    "grammar": (
        ("Формы в контексте", "Forms in context", "语境中的词形", "الصيغ في السياق", "Formas en contexto", "Formas no contexto"),
        ("Разбери правило из пояснения к каждому примеру. Отдельно проверь смысл предложения и признаки, от которых зависит форма: лицо, род, число или падеж. Не переноси одно окончание на все случаи.",
         "Use the rule supplied with each example. Check the sentence's meaning and the features that determine the form: person, gender, number or case. Do not apply one ending to every context.",
         "根据每个例题附带的规则进行分析。分别检查句意以及决定词形的人称、性、数或格，不要把同一个词尾用于所有语境。",
         "راجع القاعدة المرفقة بكل مثال. تحقّق من معنى الجملة والخصائص التي تحدّد الصيغة: الشخص أو الجنس أو العدد أو الحالة الإعرابية. لا تستخدم نهاية واحدة في جميع السياقات.",
         "Utiliza la regla que acompaña a cada ejemplo. Comprueba el significado y los rasgos que determinan la forma: persona, género, número o caso. No apliques una sola terminación a todos los contextos.",
         "Usa a regra que acompanha cada exemplo. Confirma o significado e os traços que determinam a forma: pessoa, género, número ou caso. Não apliques uma única terminação a todos os contextos."),
        ("Прочитай пояснения к примерам и реши задания, каждый раз называя нужный признак формы.", "Read the example explanations and identify the relevant feature before answering each item.", "阅读下面的说明，每次作答前指出决定词形的特征。", "اقرأ شروح الأمثلة وحدّد الخاصية المطلوبة قبل كل إجابة.", "Lee las explicaciones e identifica el rasgo relevante antes de cada respuesta.", "Lê as explicações e identifica o traço relevante antes de cada resposta."),
        ("Через день примени правило в других заданиях той же группы.", "A day later, apply the rule to other items in the same group.", "一天后将规则应用于同组的其他题目。", "بعد يوم، طبّق القاعدة على أسئلة أخرى من المجموعة نفسها.", "Un día después, aplica la regla a otros ejercicios del mismo grupo.", "Um dia depois, aplica a regra a outros exercícios do mesmo grupo.")),
    "stress": (
        ("Ударение и слоги", "Stress and syllables", "重音与音节", "النبرة والمقاطع", "Acento y sílabas", "Acento e sílabas"),
        ("Раздели слово на слоги и найди ударный слог по образцу. Письменное ударение ставится над гласной. Сверяй конкретное слово: похожие формы могут иметь разное ударение.",
         "Divide the word into syllables and locate the stressed syllable using the supplied model. The written accent goes over a vowel. Check the particular word: similar forms can have different stress.",
         "按示例将单词划分为音节并找出重读音节。书面重音符号标在元音上。要核对具体单词，因为相似词形的重音可能不同。",
         "قسّم الكلمة إلى مقاطع وحدّد المقطع المنبور وفق النموذج. توضع علامة النبرة فوق حرف علّة. تحقّق من الكلمة نفسها؛ فقد يختلف موضع النبرة بين صيغ متشابهة.",
         "Divide la palabra en sílabas y localiza la sílaba tónica según el modelo. El acento escrito se coloca sobre una vocal. Comprueba cada palabra: formas parecidas pueden tener distinto acento.",
         "Divide a palavra em sílabas e localiza a sílaba tónica segundo o modelo. O acento escrito coloca-se sobre uma vogal. Confirma cada palavra: formas semelhantes podem ter acentos diferentes."),
        ("Сначала найди ударный слог, затем отметь гласную.", "Locate the stressed syllable first, then mark its vowel.", "先找出重读音节，再标出元音。", "حدّد المقطع المنبور أولًا، ثم حرف العلّة.", "Localiza primero la sílaba tónica y después marca su vocal.", "Localiza primeiro a sílaba tónica e depois marca a vogal."),
        ("Через день проверь ударение на других словах; это не оценка произношения.", "A day later, check stress in other words; this does not assess pronunciation.", "一天后用其他单词检查重音；这不属于发音评估。", "بعد يوم، اختبر النبرة في كلمات أخرى؛ هذا ليس تقييمًا للنطق.", "Un día después, comprueba el acento en otras palabras; esto no evalúa la pronunciación.", "Um dia depois, verifica o acento noutras palavras; isto não avalia a pronúncia.")),
    "dialogue": (
        ("Смысл реплик", "Dialogue meaning", "对话含义", "معنى الحوار", "Sentido del diálogo", "Sentido do diálogo"),
        ("Прочитай реплику до пропуска и ответ после него. Определи, что спрашивают или сообщают, и проверь, подходит ли выбранная фраза по смыслу и обращению. Выбор реплики не доказывает умение свободно говорить.",
         "Read the line before the gap and the reply after it. Identify what is being asked or stated, then check meaning and form of address. Choosing a line does not establish spontaneous speaking ability.",
         "阅读空缺前的句子和后面的回答，确定提问或陈述的内容，再检查所选短语的意思及称呼方式。选对对话句子并不证明能够自发表达。",
         "اقرأ العبارة قبل الفراغ والرد بعدها. حدّد السؤال أو المعلومة، ثم تحقّق من المعنى وصيغة المخاطبة. اختيار عبارة لا يثبت القدرة على التحدث تلقائيًا.",
         "Lee la intervención anterior al hueco y la respuesta posterior. Identifica qué se pregunta o afirma y comprueba el sentido y el tratamiento. Elegir una frase no demuestra capacidad de hablar espontáneamente.",
         "Lê a fala antes da lacuna e a resposta seguinte. Identifica o que se pergunta ou afirma e confirma o sentido e a forma de tratamento. Escolher uma fala não demonstra capacidade de falar espontaneamente."),
        ("Перед выбором кратко сформулируй смысл вопроса и ожидаемого ответа.", "Before choosing, state the question's meaning and the kind of reply it needs.", "选择前先概括问题的意思及所需回答的类型。", "قبل الاختيار، حدّد معنى السؤال ونوع الإجابة المطلوبة.", "Antes de elegir, identifica el sentido de la pregunta y el tipo de respuesta.", "Antes de escolher, identifica o sentido da pergunta e o tipo de resposta."),
        ("Через день реши другие диалоги с похожей задачей общения.", "A day later, try other dialogues with a similar communicative purpose.", "一天后练习交际目的相似的其他对话。", "بعد يوم، جرّب حوارات أخرى ذات غرض تواصلي مشابه.", "Un día después, practica otros diálogos con un propósito comunicativo parecido.", "Um dia depois, pratica outros diálogos com um objetivo comunicativo semelhante.")),
    "listening": (
        ("Понимание на слух", "Listening comprehension", "听力理解", "فهم المسموع", "Comprensión auditiva", "Compreensão oral"),
        ("Сначала прослушай запись и выдели ключевые слова. После ответа сравни услышанное с расшифровкой и переводом: какие слова изменили смысл? Это данные о понимании записи, не о твоём произношении.",
         "Listen first and identify the key words. After answering, compare what you heard with the transcript and translation: which words changed the meaning? This measures understanding of the recording, not your pronunciation.",
         "先听录音并找出关键词。作答后将听到的内容与文本和翻译比较：哪些词改变了意思？这反映对录音的理解，不是你的发音水平。",
         "استمع أولًا وحدّد الكلمات الأساسية. بعد الإجابة، قارن ما سمعته بالنص والترجمة: ما الكلمات التي غيّرت المعنى؟ هذا يقيس فهم التسجيل، لا نطقك.",
         "Escucha primero e identifica las palabras clave. Tras responder, compara lo que oíste con la transcripción y la traducción: ¿qué palabras cambiaron el sentido? Esto mide la comprensión de la grabación, no tu pronunciación.",
         "Ouve primeiro e identifica as palavras-chave. Depois de responder, compara o que ouviste com a transcrição e a tradução: que palavras mudaram o sentido? Isto mede a compreensão da gravação, não a tua pronúncia."),
        ("Ответь по записи, затем разбери расшифровку и повтори прослушивание.", "Answer from the recording, then review its transcript and listen again.", "根据录音作答，再查看文本并重听。", "أجب اعتمادًا على التسجيل، ثم راجع النص واستمع مرة أخرى.", "Responde a partir del audio; después revisa la transcripción y vuelve a escuchar.", "Responde a partir do áudio; depois revê a transcrição e ouve novamente."),
        ("Через день начни с другой записи до просмотра текста.", "A day later, start with a different recording before reading its text.", "一天后先听另一段录音，不要先看文本。", "بعد يوم، ابدأ بتسجيل آخر قبل قراءة نصّه.", "Un día después, empieza con otra grabación antes de leer el texto.", "Um dia depois, começa com outra gravação antes de ler o texto.")),
    "writing": (
        ("Построение фразы", "Building a sentence", "组织句子", "بناء الجملة", "Construcción de frases", "Construção de frases"),
        ("Сначала определи, какую мысль нужно выразить, затем проверь связи между словами. Сопоставь ответ с принятыми вариантами и пояснением. Непроверенные формулировки не считаются доказанной ошибкой.",
         "First identify the intended message, then check the relationships between the words. Compare your answer with accepted alternatives and the explanation. Unverified wording is not counted as a confirmed error.",
         "先确定要表达的意思，再检查词语之间的关系。将答案与可接受的变体及说明比较。未经核实的表达不计为已确认的错误。",
         "حدّد أولًا المعنى المطلوب، ثم راجع العلاقات بين الكلمات. قارن إجابتك بالصيغ المقبولة والشرح. الصياغة غير المتحقَّق منها لا تُعدّ خطأ مؤكدًا.",
         "Identifica primero el mensaje y después las relaciones entre las palabras. Compara tu respuesta con las variantes aceptadas y la explicación. Una formulación no verificada no cuenta como error confirmado.",
         "Identifica primeiro a mensagem e depois as relações entre as palavras. Compara a tua resposta com as variantes aceites e a explicação. Uma formulação não verificada não conta como erro confirmado."),
        ("Сформулируй фразу, затем сравни её с допустимыми ответами.", "Build the sentence, then compare it with the accepted answers.", "先组织句子，再与可接受的答案比较。", "كوّن الجملة ثم قارنها بالإجابات المقبولة.", "Construye la frase y compárala con las respuestas aceptadas.", "Constrói a frase e compara-a com as respostas aceites."),
        ("Через день вырази похожую мысль в другом задании.", "A day later, express a similar message in another task.", "一天后在另一道题中表达相似的意思。", "بعد يوم، عبّر عن معنى مشابه في سؤال آخر.", "Un día después, expresa una idea parecida en otro ejercicio.", "Um dia depois, exprime uma ideia semelhante noutro exercício.")),
}


def guidance(kind, lang):
    index = LANGUAGES.index(lang)
    result = dict(zip(("title", "rule", "practice", "transfer"),
                     (part[index] for part in GUIDANCE[kind])))
    # The plan separately renders its chosen delay (one or three days).
    prefix = ("Через день ", "A day later, ", "一天后", "بعد يوم، ", "Un día después, ", "Um dia depois, ")[index]
    result["transfer"] = result["transfer"].removeprefix(prefix)
    if lang in ("ru", "en", "es", "pt"):
        result["transfer"] = result["transfer"][0].upper()+result["transfer"][1:]
    return result


def classify(card):
    """Exercise requirements, never a claim about the cause of an error."""
    kind = card.get("kind")
    if kind in ("word", "number", "lexicon"):
        return "meaning", "meaning", "words"
    if kind == "verb" or kind == "grammar" and str(card.get("group", "")).startswith("verb"):
        return "verb:" + str(card.get("group", "present")), "verb", "grammar"
    if kind in ("accent", "syllable"):
        return "stress", "stress", "grammar"
    if kind in ("article", "plural", "enclitic", "clock", "grammar"):
        return kind + ":" + str(card.get("group", kind)), "grammar", "grammar"
    if kind == "dialogue":
        return "dialogue", "dialogue", "dialogue"
    if kind == "listening":
        return "listening", "listening", "listening"
    if kind in ("order", "life"):
        return kind, "writing", "writing"
    if kind in ("phrase", "sentence"):
        return "meaning_context", "meaning", "reading"
    return None
