"""Six-language explanations for existing 46 morphology cards; IDs/answers intact."""
LANGS = ("ru", "en", "zh", "ar", "es", "pt")
def loc(*values):
    assert len(values)==6
    return dict(zip(LANGS, values))

TITLES={
 "agreement":loc("Согласование прилагательного","Adjective agreement","形容词的一致关系","مطابقة الصفة","Concordancia del adjetivo","Concordância do adjetivo"),
 "comparison":loc("Сравнительная степень","Comparative adjectives","形容词比较级","صيغة المقارنة","Adjetivos comparativos","Adjetivos comparativos"),
 "past":loc("Форма прошедшего времени","Past-tense forms","过去时形式","صيغ الماضي","Formas del pasado","Formas do passado"),
 "future":loc("Простой будущий","Simple future","简单将来时","المستقبل البسيط","Futuro simple","Futuro simples"),
 "subjunctive":loc("Выбор формы после να","Choosing a form after να","选择 να 后的形式","اختيار الصيغة بعد να","La forma después de να","A forma depois de να"),
}
RULES={
 "agreement":loc(
  "Прилагательное согласуется с существительным в роде, числе и падеже. Сначала определи, к какому существительному оно относится и какую роль это существительное играет в предложении.",
  "An adjective agrees with its noun in gender, number and case. Identify the noun it describes and the noun's role in the sentence before choosing the ending.",
  "形容词在性、数和格上与名词一致。先确定它修饰的名词，以及名词在句子中的作用，再选择词尾。",
  "تطابق الصفة الاسم في الجنس والعدد والحالة الإعرابية. حدّد الاسم الذي تصفه ودوره في الجملة قبل اختيار النهاية.",
  "El adjetivo concuerda con el sustantivo en género, número y caso. Identifica el sustantivo y su función en la frase antes de elegir la terminación.",
  "O adjetivo concorda com o nome em género, número e caso. Identifica o nome e a sua função na frase antes de escolher a terminação."),
 "comparison":loc(
  "Для сравнения используют сравнительную форму или πιο + прилагательное. Прилагательное согласуется с тем, что сравниваем; после από назван второй участник сравнения.",
  "A comparison uses a comparative form or πιο + adjective. The adjective agrees with the item being described; από introduces the other item in the comparison.",
  "比较可用比较级形式，也可用 πιο 加形容词。形容词与被描述的事物一致；από 后面引出比较的另一方。",
  "تُستعمل صيغة المقارنة أو πιο مع الصفة. تطابق الصفة الشيء الموصوف، وتأتي بعد από الجهة الأخرى في المقارنة.",
  "La comparación usa una forma comparativa o πιο + adjetivo. El adjetivo concuerda con lo descrito; από introduce el segundo término de la comparación.",
  "A comparação usa uma forma comparativa ou πιο + adjetivo. O adjetivo concorda com o que se descreve; από introduz o segundo termo da comparação."),
 "past":loc(
  "Аорист представляет прошлое действие как целое. Нужно выбрать основу прошедшего и окончание по лицу и числу, сохранив ударение. Прошедшее от είμαι имеет особые формы и относится к παρατατικός.",
  "The aorist presents a past event as a whole. Choose the past stem and the ending for the subject, keeping the accent. The past of είμαι has special imperfect forms.",
  "不定过去时把过去事件作为整体表达。要选择过去时词干和与主语人称、数相应的词尾，并保留重音。είμαι 的过去式属于特殊的未完成过去时形式。",
  "يعرض الأوريست حدثًا ماضيًا بوصفه كلًا. اختر جذر الماضي والنهاية المناسبة لشخص الفاعل وعدده مع الحفاظ على النبر. للفعل είμαι صيغ ماضٍ خاصة من نوع παρατατικός.",
  "El aoristo presenta un acontecimiento pasado como un todo. Elige la raíz y la terminación según el sujeto, conservando el acento. El pasado de είμαι tiene formas especiales de imperfecto.",
  "O aoristo apresenta um acontecimento passado como um todo. Escolhe o radical e a terminação de acordo com o sujeito, mantendo o acento. O passado de είμαι tem formas especiais de imperfeito."),
 "future":loc(
  "Простой будущий строится с θα и формой совершенного вида, согласованной с субъектом. Основа может отличаться от настоящего времени; окончания указывают лицо и число.",
  "The simple future uses θα and a perfective form agreeing with the subject. Its stem may differ from the present stem; the ending marks person and number.",
  "简单将来时由 θα 和与主语一致的完成体形式构成。词干可能与现在时不同，词尾表示人称和数。",
  "يتكوّن المستقبل البسيط من θα وصيغة تامة توافق الفاعل. قد يختلف الجذر عن جذر المضارع، وتدل النهاية على الشخص والعدد.",
  "El futuro simple se forma con θα y una forma perfectiva que concuerda con el sujeto. La raíz puede diferir del presente; la terminación indica persona y número.",
  "O futuro simples forma-se com θα e uma forma perfectiva que concorda com o sujeito. O radical pode diferir do presente; a terminação indica pessoa e número."),
 "subjunctive":loc(
  "В этих заданиях после να нужна форма совершенного вида. Её лицо и число зависят от того, кто выполняет второе действие. Безличное πρέπει само по себе этого человека не определяет: учитывай контекст.",
  "These tasks use a perfective form after να. Its person and number depend on who performs the second action. Impersonal πρέπει does not identify that person by itself; use the context.",
  "这些练习在 να 后使用完成体形式。人称和数取决于谁执行第二个动作。无人称的 πρέπει 本身不能确定执行者，需要看语境。",
  "تتطلب هذه التمارين صيغة تامة بعد να. يتحدد الشخص والعدد بحسب من يقوم بالفعل الثاني. لا تحدّد πρέπει غير الشخصية ذلك الشخص وحدها؛ انتبه للسياق.",
  "Estas tareas usan una forma perfectiva después de να. La persona y el número dependen de quién realiza la segunda acción. El impersonal πρέπει no lo identifica por sí solo: usa el contexto.",
  "Estas tarefas usam uma forma perfectiva depois de να. A pessoa e o número dependem de quem realiza a segunda ação. O impessoal πρέπει não identifica essa pessoa por si só: considera o contexto."),
}

# Explicit grammatical features, rather than a guessed explanation from text.
FEATURES={
 'msn':loc('мужской род, единственное число, именительный падеж','masculine singular nominative','阳性单数主格','مذكر مفرد في حالة الرفع','masculino singular nominativo','masculino singular nominativo'),
 'fsn':loc('женский род, единственное число, именительный падеж','feminine singular nominative','阴性单数主格','مؤنث مفرد في حالة الرفع','femenino singular nominativo','feminino singular nominativo'),
 'nsn':loc('средний род, единственное число, именительный падеж','neuter singular nominative','中性单数主格','محايد مفرد في حالة الرفع','neutro singular nominativo','neutro singular nominativo'),
 'mpn':loc('мужской род, множественное число, именительный падеж','masculine plural nominative','阳性复数主格','مذكر جمع في حالة الرفع','masculino plural nominativo','masculino plural nominativo'),
 'fpn':loc('женский род, множественное число, именительный падеж','feminine plural nominative','阴性复数主格','مؤنث جمع في حالة الرفع','femenino plural nominativo','feminino plural nominativo'),
 'npn':loc('средний род, множественное число, именительный падеж','neuter plural nominative','中性复数主格','محايد جمع في حالة الرفع','neutro plural nominativo','neutro plural nominativo'),
 'fsa':loc('женский род, единственное число, винительный падеж','feminine singular accusative','阴性单数宾格','مؤنث مفرد في حالة النصب','femenino singular acusativo','feminino singular acusativo'),
 'msa':loc('мужской род, единственное число, винительный падеж','masculine singular accusative','阳性单数宾格','مذكر مفرد في حالة النصب','masculino singular acusativo','masculino singular acusativo'),
}
AGREEMENT=dict(zip(range(11,21),('msn','fsn','nsn','mpn','fpn','npn','fsa','msa','fsa','fpn')))
COMPARISON=dict(zip(range(21,31),('nsn','fsn','msn','nsn','nsn','fsn','msn','npn','fsn','nsn')))
BASES=dict(zip(range(21,57),(
 'μεγάλος','ψηλός','μικρός','γρήγορος','μικρός','ακριβός','μεγάλος','φτηνός','μεγάλος','αργός',
 'πάω','βλέπω','μένω','αγοράζω','έρχομαι','είμαι','τρώω','ξυπνάω','γράφω','πίνω',
 'έρχομαι','μένω','αγοράζω','βλέπω','μιλάω','γράφω','τρώω','πίνω',
 'μαθαίνω','έρχομαι','φεύγω','πίνω','μένω','μιλάω','διαβάζω','βλέπω')))
SUBJECTS=dict(zip(range(31,57),('εγώ','εμείς','εγώ','η Μαρία','οι φίλοι','εγώ','εμείς','ο Νίκος','η Άννα','εγώ','εγώ','εμείς','η Μαρία','αυτοί','εγώ','εσύ','εμείς','εσείς','εγώ','εσύ','εμείς','εγώ','εμείς','εγώ','εσείς','εσύ')))
RELATION=loc('Здесь','Here','这里','هنا','Aquí','Aqui')
SUBJECT_CUE=loc(
 'В этом задании действие выполняет «{subject}».',
 'In this task, the person performing the action is “{subject}”.',
 '本题中，执行动作的人是“{subject}”。',
 'في هذا التمرين، من يقوم بالفعل هو «{subject}».',
 'En esta tarea, quien realiza la acción es «{subject}».',
 'Nesta tarefa, quem realiza a ação é «{subject}».')
MODEL_NOTE=loc(
 'В этом исходном упражнении подразумевается субъект «{subject}». Для другого субъекта понадобится другая форма; само πρέπει не задаёт лицо.',
 'This existing exercise assumes the subject “{subject}”. A different subject needs a different form; πρέπει itself does not specify a person.',
 '这道原有练习假定主语为“{subject}”。换成其他主语要用其他形式，πρέπει 本身不限定人称。',
 'يفترض هذا التمرين الأصلي الفاعل «{subject}». يحتاج الفاعل المختلف إلى صيغة أخرى؛ ولا تحدّد πρέπει الشخص بنفسها.',
 'Este ejercicio existente supone el sujeto «{subject}». Otro sujeto requiere otra forma; πρέπει no determina la persona.',
 'Este exercício existente pressupõe o sujeito «{subject}». Outro sujeito exige outra forma; πρέπει não determina a pessoa.')

# Existing RU/EN sentence glosses remain authoritative. Four formerly missing
# complete translations are authored here in the same fixed card order.
_TRANSLATIONS = '''
好朋友在这里。|الصديق الجيد هنا.|El buen amigo está aquí.|O bom amigo está aqui.
好学生在读书。|الطالبة الجيدة تقرأ.|La buena alumna lee.|A boa aluna lê.
小房子在那里。|البيت الصغير هناك.|La casa pequeña está allí.|A casa pequena está ali.
好朋友们来了。|الأصدقاء الجيدون يأتون.|Los buenos amigos vienen.|Os bons amigos vêm.
好朋友们在交谈。|الصديقات الجيدات يتحدثن.|Las buenas amigas hablan.|As boas amigas falam.
小孩子们在玩。|الأطفال الصغار يلعبون.|Los niños pequeños juegan.|As crianças pequenas brincam.
我有一个大包。|لديّ حقيبة كبيرة.|Tengo una bolsa grande.|Tenho uma mala grande.
我看见那位好老师。|أرى المعلّم الجيد.|Veo al buen profesor.|Vejo o bom professor.
我们和那位年纪小的女性朋友交谈。|نتحدث مع الصديقة الصغيرة.|Hablamos con la amiga pequeña.|Falamos com a amiga pequena.
大门都开着。|الأبواب الكبيرة مفتوحة.|Las puertas grandes están abiertas.|As portas grandes estão abertas.
这所房子比那所大。|هذا البيت أكبر من ذلك البيت.|Esta casa es más grande que aquella.|Esta casa é maior do que aquela.
安娜比玛丽亚高。|آنا أطول من ماريا.|Anna es más alta que María.|A Anna é mais alta do que a Maria.
尼科斯比彼得年轻。|نيكوس أصغر سنًا من بيتروس.|Nikos es más joven que Petros.|O Nikos é mais novo do que o Petros.
这辆车比另一辆快。|هذه السيارة أسرع من الأخرى.|Este coche es más rápido que el otro.|Este carro é mais rápido do que o outro.
房间比厨房小。|الغرفة أصغر من المطبخ.|La habitación es más pequeña que la cocina.|O quarto é mais pequeno do que a cozinha.
这个包比那个贵。|هذه الحقيبة أغلى من تلك.|Esta bolsa es más cara que aquella.|Esta mala é mais cara do que aquela.
我的哥哥比我年长。|أخي أكبر مني سنًا.|Mi hermano es mayor que yo.|O meu irmão é mais velho do que eu.
这双鞋比那双便宜。|هذا الحذاء أرخص من ذلك.|Estos zapatos son más baratos que aquellos.|Estes sapatos são mais baratos do que aqueles.
城市比村庄大。|المدينة أكبر من القرية.|La ciudad es más grande que el pueblo.|A cidade é maior do que a aldeia.
公共汽车比自行车慢。|الحافلة أبطأ من الدراجة.|El autobús es más lento que la bicicleta.|O autocarro é mais lento do que a bicicleta.
昨天我去了博物馆。|ذهبت أمس إلى المتحف.|Ayer fui al museo.|Ontem fui ao museu.
昨天我们看了一部电影。|شاهدنا فيلمًا أمس.|Ayer vimos una película.|Ontem vimos um filme.
星期六我待在家里。|بقيت في البيت يوم السبت.|El sábado me quedé en casa.|No sábado fiquei em casa.
前天玛丽亚买了一本书。|اشترت ماريا كتابًا أول أمس.|Anteayer María compró un libro.|Anteontem a Maria comprou um livro.
昨天我的朋友们来到了雅典。|جاء أصدقائي إلى أثينا أمس.|Ayer mis amigos llegaron a Atenas.|Ontem os meus amigos vieram a Atenas.
去年我在塞浦路斯。|كنت في قبرص العام الماضي.|El año pasado estuve en Chipre.|No ano passado estive em Chipre.
昨晚我们在小餐馆吃了饭。|أكلنا في الحانة اليونانية مساء أمس.|Anoche comimos en la taberna.|Ontem à noite comemos na taberna.
星期天尼科斯很早就醒了。|استيقظ نيكوس مبكرًا يوم الأحد.|El domingo Nikos se despertó temprano.|No domingo o Nikos acordou cedo.
昨天安娜写了一封信。|كتبت آنا رسالة أمس.|Ayer Anna escribió una carta.|Ontem a Anna escreveu uma carta.
昨天早上我喝了咖啡。|شربت القهوة صباح أمس.|Ayer por la mañana tomé café.|Ontem de manhã bebi café.
我明天会来。|سآتي غدًا.|Vendré mañana.|Virei amanhã.
我们会待在家里。|سنبقى في البيت.|Nos quedaremos en casa.|Ficaremos em casa.
玛丽亚会买一本书。|ستشتري ماريا كتابًا.|María comprará un libro.|A Maria comprará um livro.
他们会看一部电影。|سيشاهدون فيلمًا.|Verán una película.|Eles vão ver um filme.
我会说希腊语。|سأتحدث اليونانية.|Hablaré griego.|Vou falar grego.
你会写那封信。|ستكتب الرسالة.|Escribirás la carta.|Vais escrever a carta.
我们会一起吃饭。|سنأكل معًا.|Comeremos juntos.|Vamos comer juntos.
你们会喝咖啡。|ستشربون القهوة.|Tomaréis café.|Vão beber café.
我想学会希腊语。|أريد أن أتعلّم اليونانية.|Quiero aprender griego.|Quero aprender grego.
你能来这里吗？|هل يمكنك أن تأتي إلى هنا؟|¿Puedes venir aquí?|Podes vir aqui?
我们现在必须离开。|يجب أن نغادر الآن.|Tenemos que irnos ahora.|Temos de sair agora.
我想喝水。|أريد أن أشرب الماء.|Quiero beber agua.|Quero beber água.
我们更愿意待在家里。|نفضّل أن نبقى في البيت.|Preferimos quedarnos en casa.|Preferimos ficar em casa.
我必须和医生谈谈。|يجب أن أتحدث مع الطبيب.|Tengo que hablar con el médico.|Tenho de falar com o médico.
你们能读这本书吗？|هل يمكنكم قراءة الكتاب؟|¿Podéis leer el libro?|Podem ler o livro?
你想看一部电影吗？|هل تريد أن تشاهد فيلمًا؟|¿Quieres ver una película?|Queres ver um filme?
'''.strip().splitlines()
assert len(_TRANSLATIONS)==46 and all(len(row.split('|'))==4 for row in _TRANSLATIONS)
TRANSLATIONS={f'g2261021_{i:03d}':dict(zip(LANGS[2:],row.split('|'))) for i,row in enumerate(_TRANSLATIONS,11)}

def _number(card):
    if card.get('kind')!='grammar' or card.get('group') not in RULES:return None
    try:number=int(card['id'].removeprefix('g2261021_'))
    except ValueError:return None
    return number if card['id']==f'g2261021_{number:03d}' and 11<=number<=56 else None

def guide(card,lang):
    number=_number(card)
    if number is None:return None
    rule=RULES[card['group']][lang]
    if number in (51,54):
        rule+=' '+SUBJECT_CUE[lang].format(subject=SUBJECTS[number])
    return rule

def title(card,lang):
    return TITLES[card['group']][lang] if _number(card) is not None else None

def translation(card,lang):
    return TRANSLATIONS.get(card.get('id'),{}).get(lang)

def explanation(card,lang):
    number=_number(card)
    if number is None:return None
    detail=RELATION[lang]+': '
    if number in AGREEMENT:
        detail+=FEATURES[AGREEMENT[number]][lang]+' → «'+card['correct']+'».'
    elif number in COMPARISON:
        detail+=BASES[number]+' → '+card['correct']+'; '+FEATURES[COMPARISON[number]][lang]+'.'
    else:
        detail+=SUBJECTS[number]+'; '+BASES[number]+' → '+card['correct']+'.'
    if number in (51,54):
        detail+=' '+MODEL_NOTE[lang].format(subject=SUBJECTS[number])
    return RULES[card['group']][lang]+' '+detail
