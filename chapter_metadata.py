"""Chapter navigation metadata for the printed twenty-unit course.

Greek titles identify the corresponding table-of-contents entries. Localized
names and summaries are independently authored navigation text, not copied
exercises. The page ranges are printed-page references (PDF pages add two).
Chapter 10 explicitly labels the owner-requested early Gamma practice as extra;
the textbook introduces -amai / Gamma2 and noun genitives in chapter 11.

These labels describe learning scope; they do not grant exercise eligibility.
Keep prerequisite filtering separate from this presentation-only metadata.
"""

CHAPTER_METADATA = {
    1: {
        "title": "Γεια σας",
        "names": {
            "ru": "Знакомство",
            "en": "Introductions",
            "zh": "初次见面",
            "ar": "التعارف",
            "es": "Presentaciones",
            "pt": "Apresentações"
        },
        "topics": {
            "ru": "Приветствия, знакомство и происхождение; είμαι, личные местоимения, числа 1–10, чтение и ударение.",
            "en": "Greetings, introductions and origins; είμαι, personal pronouns, numbers 1–10, reading and stress.",
            "zh": "问候、自我介绍与籍贯；είμαι、人称代词、数字1–10、读音与重音。",
            "ar": "التحيات والتعارف وبلد الأصل؛ είμαι والضمائر الشخصية والأعداد 1–10 والقراءة والنبر.",
            "es": "Saludos, presentaciones y origen; είμαι, pronombres personales, números 1–10, lectura y acentuación.",
            "pt": "Saudações, apresentações e origem; είμαι, pronomes pessoais, números 1–10, leitura e acentuação."
        },
        "pages": [
            14,
            23
        ]
    },
    2: {
        "title": "Πού μένεις;",
        "names": {
            "ru": "Адрес и контакты",
            "en": "Addresses and contacts",
            "zh": "地址与联系方式",
            "ar": "العنوان والتواصل",
            "es": "Direcciones y contacto",
            "pt": "Morada e contactos"
        },
        "topics": {
            "ru": "Адрес, телефон и личные данные; μένω/έχω/κάνω, род существительных, σε и притяжательные μου/σου/του/της.",
            "en": "Addresses, phone numbers and personal details; μένω/έχω/κάνω, noun gender, σε and possessive μου/σου/του/της.",
            "zh": "地址、电话与个人信息；μένω/έχω/κάνω、名词的性、σε及表示所属的μου/σου/του/της。",
            "ar": "العنوان والهاتف والبيانات الشخصية؛ μένω/έχω/κάνω وجنس الأسماء وσε وضمائر الملكية μου/σου/του/της.",
            "es": "Dirección, teléfono y datos personales; μένω/έχω/κάνω, género de los sustantivos, σε y posesivos μου/σου/του/της.",
            "pt": "Morada, telefone e dados pessoais; μένω/έχω/κάνω, género dos nomes, σε e possessivos μου/σου/του/της."
        },
        "pages": [
            24,
            37
        ]
    },
    3: {
        "title": "Τι δουλειά κάνεις;",
        "names": {
            "ru": "Семья и профессии",
            "en": "Family and professions",
            "zh": "家庭与职业",
            "ar": "العائلة والمهن",
            "es": "Familia y profesiones",
            "pt": "Família e profissões"
        },
        "topics": {
            "ru": "Семья, отношения и профессии; семейное положение, ποιος/ποια и представление других людей.",
            "en": "Family, relationships and professions; marital status, ποιος/ποια and introducing other people.",
            "zh": "家庭、人物关系与职业；婚姻状况、ποιος/ποια及介绍他人。",
            "ar": "العائلة والعلاقات والمهن؛ الحالة الاجتماعية وποιος/ποια والتعريف بالآخرين.",
            "es": "Familia, relaciones y profesiones; estado civil, ποιος/ποια y presentación de otras personas.",
            "pt": "Família, relações e profissões; estado civil, ποιος/ποια e apresentação de outras pessoas."
        },
        "pages": [
            38,
            47
        ]
    },
    4: {
        "title": "Μιλάς ελληνικά;",
        "names": {
            "ru": "Языки и национальности",
            "en": "Languages and nationalities",
            "zh": "语言与国籍",
            "ar": "اللغات والجنسيات",
            "es": "Idiomas y nacionalidades",
            "pt": "Línguas e nacionalidades"
        },
        "topics": {
            "ru": "Языки и национальности; глаголы типа μιλάω, именительный и винительный, τον/την/το, числа 100–1000.",
            "en": "Languages and nationalities; verbs like μιλάω, nominative and accusative, τον/την/το, numbers 100–1000.",
            "zh": "语言与国籍；μιλάω类动词、主格与宾格、τον/την/το及数字100–1000。",
            "ar": "اللغات والجنسيات؛ أفعال مثل μιλάω وحالتا الرفع والنصب وτον/την/το والأعداد 100–1000.",
            "es": "Idiomas y nacionalidades; verbos como μιλάω, nominativo y acusativo, τον/την/το y números 100–1000.",
            "pt": "Línguas e nacionalidades; verbos como μιλάω, nominativo e acusativo, τον/την/το e números 100–1000."
        },
        "pages": [
            48,
            58
        ]
    },
    5: {
        "title": "Πάμε πάλι!",
        "names": {
            "ru": "Повторение: знакомство",
            "en": "Review: introductions",
            "zh": "复习：介绍与交往",
            "ar": "مراجعة: التعارف",
            "es": "Repaso: presentaciones",
            "pt": "Revisão: apresentações"
        },
        "topics": {
            "ru": "Повторение глав 1–4: знакомство, контакты, семья, профессии, языки и основные формы слов.",
            "en": "Review of chapters 1–4: introductions, contacts, family, professions, languages and basic word forms.",
            "zh": "复习第1–4章：自我介绍、联系方式、家庭、职业、语言及基本词形。",
            "ar": "مراجعة الفصول 1–4: التعارف وبيانات التواصل والعائلة والمهن واللغات وصيغ الكلمات الأساسية.",
            "es": "Repaso de los capítulos 1–4: presentaciones, contacto, familia, profesiones, idiomas y formas básicas.",
            "pt": "Revisão dos capítulos 1–4: apresentações, contactos, família, profissões, línguas e formas básicas."
        },
        "pages": [
            59,
            65
        ]
    },
    6: {
        "title": "Πού πάτε;",
        "names": {
            "ru": "Транспорт и время",
            "en": "Transport and time",
            "zh": "交通与时间",
            "ar": "المواصلات والوقت",
            "es": "Transporte y hora",
            "pt": "Transportes e horas"
        },
        "topics": {
            "ru": "Передвижение, транспорт, время и ориентирование; πάω, глаголы Β1/Β2 и предлоги.",
            "en": "Getting around, transport, telling the time and directions; πάω, Β1/Β2 verbs and prepositions.",
            "zh": "出行、交通、报时与问路；πάω、Β1/Β2类动词及介词。",
            "ar": "التنقل والمواصلات والوقت والاتجاهات؛ πάω وأفعال Β1/Β2 وحروف الجر.",
            "es": "Desplazamientos, transporte, la hora y orientación; πάω, verbos Β1/Β2 y preposiciones.",
            "pt": "Deslocações, transportes, horas e orientação; πάω, verbos Β1/Β2 e preposições."
        },
        "pages": [
            66,
            79
        ]
    },
    7: {
        "title": "Ποτέ την Κυριακή",
        "names": {
            "ru": "Распорядок и погода",
            "en": "Routines and weather",
            "zh": "日常生活与天气",
            "ar": "الروتين والطقس",
            "es": "Rutinas y tiempo",
            "pt": "Rotinas e tempo"
        },
        "topics": {
            "ru": "Распорядок дня, погода, дни, месяцы и сезоны; τρώω/λέω/ακούω, выражения времени и частоты.",
            "en": "Daily routines, weather, days, months and seasons; τρώω/λέω/ακούω, time and frequency expressions.",
            "zh": "日常安排、天气、星期、月份与季节；τρώω/λέω/ακούω及时间、频率表达。",
            "ar": "الروتين اليومي والطقس والأيام والأشهر والفصول؛ τρώω/λέω/ακούω وتعبيرات الوقت والتكرار.",
            "es": "Rutinas, tiempo atmosférico, días, meses y estaciones; τρώω/λέω/ακούω y expresiones de tiempo y frecuencia.",
            "pt": "Rotinas, tempo meteorológico, dias, meses e estações; τρώω/λέω/ακούω e expressões de tempo e frequência."
        },
        "pages": [
            80,
            93
        ]
    },
    8: {
        "title": "Πόσο κάνουν όλα;",
        "names": {
            "ru": "Повседневные покупки",
            "en": "Everyday shopping",
            "zh": "日常购物",
            "ar": "التسوق اليومي",
            "es": "Compras cotidianas",
            "pt": "Compras do dia a dia"
        },
        "topics": {
            "ru": "Покупки, цены и количество; определённые и неопределённые артикли, множественное число, числительные и πόσος.",
            "en": "Shopping, prices and quantities; definite and indefinite articles, noun plurals, numerals and πόσος.",
            "zh": "购物、价格与数量；定冠词与不定冠词、名词复数、数词及πόσος。",
            "ar": "التسوق والأسعار والكميات؛ أدوات التعريف والتنكير وجمع الأسماء والأعداد وπόσος.",
            "es": "Compras, precios y cantidades; artículos definidos e indefinidos, plurales, numerales y πόσος.",
            "pt": "Compras, preços e quantidades; artigos definidos e indefinidos, plurais, numerais e πόσος."
        },
        "pages": [
            94,
            107
        ]
    },
    9: {
        "title": "Πάμε για ψώνια;",
        "names": {
            "ru": "Одежда и цвета",
            "en": "Clothes and colours",
            "zh": "服装与颜色",
            "ar": "الملابس والألوان",
            "es": "Ropa y colores",
            "pt": "Roupa e cores"
        },
        "topics": {
            "ru": "Одежда, цвета и покупки; согласование прилагательных, αυτός/εκείνος, глаголы -ομαι (Γ1), μου αρέσει/πάει/κάνει.",
            "en": "Clothes, colours and shopping; adjective agreement, αυτός/εκείνος, -ομαι verbs (Γ1), μου αρέσει/πάει/κάνει.",
            "zh": "服装、颜色与购物；形容词配合、αυτός/εκείνος、-ομαι动词（Γ1）及μου αρέσει/πάει/κάνει。",
            "ar": "الملابس والألوان والتسوق؛ مطابقة الصفات وαυτός/εκείνος وأفعال -ομαι ‏(Γ1) وμου αρέσει/πάει/κάνει.",
            "es": "Ropa, colores y compras; concordancia de adjetivos, αυτός/εκείνος, verbos en -ομαι (Γ1) y μου αρέσει/πάει/κάνει.",
            "pt": "Roupa, cores e compras; concordância dos adjetivos, αυτός/εκείνος, verbos em -ομαι (Γ1) e μου αρέσει/πάει/κάνει."
        },
        "pages": [
            108,
            121
        ]
    },
    10: {
        "title": "Πάμε πάλι!",
        "names": {
            "ru": "Повторение: повседневная жизнь",
            "en": "Review: daily life",
            "zh": "复习：日常生活",
            "ar": "مراجعة: الحياة اليومية",
            "es": "Repaso: vida cotidiana",
            "pt": "Revisão: vida quotidiana"
        },
        "topics": {
            "ru": "Повторение транспорта, распорядка, покупок и согласования; дополнительная практика глаголов Γ1/Γ2.",
            "en": "Review of transport, routines, shopping and agreement; extra Γ1/Γ2 verb practice.",
            "zh": "复习交通、日常安排、购物与词形配合；附加Γ1/Γ2动词练习。",
            "ar": "مراجعة المواصلات والروتين والتسوق والمطابقة؛ تدريبات إضافية على أفعال Γ1/Γ2.",
            "es": "Repaso de transporte, rutinas, compras y concordancia; práctica adicional de verbos Γ1/Γ2.",
            "pt": "Revisão de transportes, rotinas, compras e concordância; prática adicional de verbos Γ1/Γ2."
        },
        "pages": [
            122,
            131
        ]
    },
    11: {
        "title": "Ψάχνω για σπίτι",
        "names": {
            "ru": "Жильё и аренда",
            "en": "Housing and renting",
            "zh": "住房与租房",
            "ar": "السكن والإيجار",
            "es": "Vivienda y alquiler",
            "pt": "Habitação e arrendamento"
        },
        "topics": {
            "ru": "Жильё и аренда; родительный имён и существительных, возраст и даты; -άμαι (Γ2) и сравнение прилагательных.",
            "en": "Housing and renting; the genitive of names and nouns, age and dates; -άμαι verbs (Γ2) and adjective comparison.",
            "zh": "住房与租房；姓名和名词的属格、年龄与日期；-άμαι动词（Γ2）及形容词比较。",
            "ar": "السكن والإيجار؛ حالة الجر للأسماء وأسماء الأشخاص والعمر والتواريخ؛ أفعال -άμαι ‏(Γ2) ومقارنة الصفات.",
            "es": "Vivienda y alquiler; genitivo de nombres propios y sustantivos, edad y fechas; verbos en -άμαι (Γ2) y comparación de adjetivos.",
            "pt": "Habitação e arrendamento; genitivo de nomes próprios e comuns, idade e datas; verbos em -άμαι (Γ2) e comparação de adjetivos."
        },
        "pages": [
            132,
            149
        ]
    },
    12: {
        "title": "Πού ήσουν;",
        "names": {
            "ru": "Поездки и прошедшее",
            "en": "Trips and the past",
            "zh": "旅行与过去时",
            "ar": "الرحلات والماضي",
            "es": "Viajes y pasado",
            "pt": "Viagens e passado"
        },
        "topics": {
            "ru": "Рассказы о поездках и выходных; аорист правильных и некоторых неправильных глаголов, объектные местоимения.",
            "en": "Talking about trips and weekends; the aorist of regular and some irregular verbs, object pronouns.",
            "zh": "讲述旅行与周末经历；规则及部分不规则动词的不定过去时、宾格人称代词。",
            "ar": "الحديث عن الرحلات وعطلة نهاية الأسبوع؛ الماضي البسيط للأفعال المنتظمة وبعض غير المنتظمة وضمائر المفعول به.",
            "es": "Relatos de viajes y fines de semana; aoristo de verbos regulares y algunos irregulares, pronombres de objeto.",
            "pt": "Relatos de viagens e fins de semana; aoristo de verbos regulares e de alguns irregulares, pronomes de complemento."
        },
        "pages": [
            150,
            165
        ]
    },
    13: {
        "title": "Είναι μεγάλη ιστορία",
        "names": {
            "ru": "Истории из жизни",
            "en": "Life stories",
            "zh": "人生故事",
            "ar": "قصص الحياة",
            "es": "Historias de vida",
            "pt": "Histórias de vida"
        },
        "topics": {
            "ru": "Биография, жизненный опыт и пожелания; аорист, έρχομαι/παντρεύομαι/γεννιέμαι и косвенные вопросы.",
            "en": "Life stories, experiences and wishes; more aorist forms, έρχομαι/παντρεύομαι/γεννιέμαι and indirect questions.",
            "zh": "生平、经历与祝愿；更多不定过去时形式、έρχομαι/παντρεύομαι/γεννιέμαι及间接问句。",
            "ar": "قصص الحياة والتجارب والتمنيات؛ المزيد من صيغ الماضي البسيط وέρχομαι/παντρεύομαι/γεννιέμαι والأسئلة غير المباشرة.",
            "es": "Biografías, experiencias y deseos; más formas del aoristo, έρχομαι/παντρεύομαι/γεννιέμαι y preguntas indirectas.",
            "pt": "Biografias, experiências e desejos; mais formas do aoristo, έρχομαι/παντρεύομαι/γεννιέμαι e perguntas indiretas."
        },
        "pages": [
            166,
            183
        ]
    },
    14: {
        "title": "Τι θα κάνουμε;",
        "names": {
            "ru": "Кафе и планы",
            "en": "Eating out and plans",
            "zh": "外出就餐与计划",
            "ar": "الطعام والخطط",
            "es": "Restaurantes y planes",
            "pt": "Refeições fora e planos"
        },
        "topics": {
            "ru": "Кафе, таверна, еда и планы; заказ и счёт, простое будущее правильных и неправильных глаголов.",
            "en": "Cafés, tavernas, food and plans; ordering and paying, the simple future of regular and irregular verbs.",
            "zh": "咖啡馆、餐馆、食物与计划；点餐、结账及规则和不规则动词的简单将来时。",
            "ar": "المقاهي والمطاعم والطعام والخطط؛ الطلب والحساب والمستقبل البسيط للأفعال المنتظمة وغير المنتظمة.",
            "es": "Cafés, tabernas, comida y planes; pedidos y cuenta, futuro simple de verbos regulares e irregulares.",
            "pt": "Cafés, tabernas, comida e planos; pedidos e conta, futuro simples de verbos regulares e irregulares."
        },
        "pages": [
            184,
            199
        ]
    },
    15: {
        "title": "Πάμε πάλι!",
        "names": {
            "ru": "Повторение: прошлое и планы",
            "en": "Review: past and future",
            "zh": "复习：过去与未来",
            "ar": "مراجعة: الماضي والمستقبل",
            "es": "Repaso: pasado y futuro",
            "pt": "Revisão: passado e futuro"
        },
        "topics": {
            "ru": "Повторение жилья, поездок, биографии и планов; родительный, прошедшее, будущее и местоимения.",
            "en": "Review of housing, trips, life stories and plans; genitive, past, future and pronouns.",
            "zh": "复习住房、旅行、生平与计划；属格、过去时、将来时及代词。",
            "ar": "مراجعة السكن والرحلات وقصص الحياة والخطط؛ حالة الجر والماضي والمستقبل والضمائر.",
            "es": "Repaso de vivienda, viajes, biografías y planes; genitivo, pasado, futuro y pronombres.",
            "pt": "Revisão de habitação, viagens, biografias e planos; genitivo, passado, futuro e pronomes."
        },
        "pages": [
            200,
            211
        ]
    },
    16: {
        "title": "Πάμε βόλτα;",
        "names": {
            "ru": "Досуг и отпуск",
            "en": "Leisure and holidays",
            "zh": "休闲与度假",
            "ar": "الترفيه والعطلات",
            "es": "Ocio y vacaciones",
            "pt": "Lazer e férias"
        },
        "topics": {
            "ru": "Досуг, приглашения и отпуск; предложения, согласие и отказ, бронирование и конструкции с να.",
            "en": "Leisure, invitations and holidays; suggestions, agreement and refusal, reservations and constructions with να.",
            "zh": "休闲、邀请与度假；提议、同意、拒绝、预订及να结构。",
            "ar": "الترفيه والدعوات والعطلات؛ الاقتراحات والموافقة والرفض والحجوزات والتراكيب مع να.",
            "es": "Ocio, invitaciones y vacaciones; propuestas, aceptación, rechazo, reservas y construcciones con να.",
            "pt": "Lazer, convites e férias; propostas, aceitação, recusa, reservas e construções com να."
        },
        "pages": [
            212,
            231
        ]
    },
    17: {
        "title": "Βρήκες δουλειά;",
        "names": {
            "ru": "Поиск работы",
            "en": "Looking for work",
            "zh": "求职",
            "ar": "البحث عن عمل",
            "es": "Búsqueda de empleo",
            "pt": "Procura de emprego"
        },
        "topics": {
            "ru": "Поиск работы, объявления и резюме; команды, просьбы и инструкции, повелительное наклонение и местоимения.",
            "en": "Job searches, advertisements and CVs; commands, requests and instructions, the imperative and pronouns.",
            "zh": "求职、招聘广告与简历；命令、请求、指示、命令式及代词。",
            "ar": "البحث عن عمل والإعلانات والسيرة الذاتية؛ الأوامر والطلبات والتعليمات وصيغة الأمر والضمائر.",
            "es": "Búsqueda de empleo, anuncios y currículum; órdenes, peticiones, instrucciones, imperativo y pronombres.",
            "pt": "Procura de emprego, anúncios e currículo; ordens, pedidos, instruções, imperativo e pronomes."
        },
        "pages": [
            232,
            245
        ]
    },
    18: {
        "title": "Δεν αισθάνομαι καλά",
        "names": {
            "ru": "У врача",
            "en": "At the doctor",
            "zh": "看医生",
            "ar": "عند الطبيب",
            "es": "En el médico",
            "pt": "No médico"
        },
        "topics": {
            "ru": "Части тела, симптомы и лечение; πολύς/πολλή/πολύ, сравнение наречий и условные предложения с αν.",
            "en": "Body parts, symptoms and treatment; πολύς/πολλή/πολύ, adverb comparison and conditional sentences with αν.",
            "zh": "身体部位、症状与治疗；πολύς/πολλή/πολύ、副词比较及αν条件句。",
            "ar": "أجزاء الجسم والأعراض والعلاج؛ πολύς/πολλή/πολύ ومقارنة الظروف والجمل الشرطية مع αν.",
            "es": "Partes del cuerpo, síntomas y tratamiento; πολύς/πολλή/πολύ, comparación de adverbios y condicionales con αν.",
            "pt": "Partes do corpo, sintomas e tratamento; πολύς/πολλή/πολύ, comparação de advérbios e condicionais com αν."
        },
        "pages": [
            246,
            261
        ]
    },
    19: {
        "title": "Περιμένετε στην ουρά, παρακαλώ!",
        "names": {
            "ru": "Общественные службы",
            "en": "Public services",
            "zh": "公共服务",
            "ar": "الخدمات العامة",
            "es": "Servicios públicos",
            "pt": "Serviços públicos"
        },
        "topics": {
            "ru": "Банк, почта, полиция и муниципалитет; прошедшее, будущее и να, существительные -ση/-ξη/-ψη и придаточные с ότι/πως.",
            "en": "Banks, post offices, police and municipal services; past, future and να, nouns in -ση/-ξη/-ψη and clauses with ότι/πως.",
            "zh": "银行、邮局、警察局与市政服务；过去时、将来时、να、-ση/-ξη/-ψη名词及ότι/πως从句。",
            "ar": "البنك والبريد والشرطة والبلدية؛ الماضي والمستقبل وνα والأسماء المنتهية بـ-ση/-ξη/-ψη والجمل التابعة مع ότι/πως.",
            "es": "Banco, correos, policía y ayuntamiento; pasado, futuro y να, sustantivos en -ση/-ξη/-ψη y subordinadas con ότι/πως.",
            "pt": "Banco, correios, polícia e serviços municipais; passado, futuro e να, nomes em -ση/-ξη/-ψη e subordinadas com ότι/πως."
        },
        "pages": [
            262,
            277
        ]
    },
    20: {
        "title": "Πάμε πάλι!",
        "names": {
            "ru": "Итоговое повторение",
            "en": "Final review",
            "zh": "综合复习",
            "ar": "المراجعة النهائية",
            "es": "Repaso final",
            "pt": "Revisão final"
        },
        "topics": {
            "ru": "Повторение досуга, работы, здоровья и услуг; конструкции с να, команды, условия и местоимения.",
            "en": "Review of leisure, work, health and services; constructions with να, commands, conditions and pronouns.",
            "zh": "复习休闲、工作、健康与服务；να结构、命令、条件句及代词。",
            "ar": "مراجعة الترفيه والعمل والصحة والخدمات؛ تراكيب να والأوامر والشروط والضمائر.",
            "es": "Repaso de ocio, trabajo, salud y servicios; construcciones con να, órdenes, condiciones y pronombres.",
            "pt": "Revisão de lazer, trabalho, saúde e serviços; construções com να, ordens, condições e pronomes."
        },
        "pages": [
            278,
            289
        ]
    },
}
