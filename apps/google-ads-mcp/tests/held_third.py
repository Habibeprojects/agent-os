import datetime as dt
TODAY = dt.date(2026, 12, 17)
HORSE = {"product": "Balade à cheval de 2 heures dans la Palmeraie de Marrakech, avec guide et thé à la menthe", "goal": "40 réservations avant fin mars",
 "prices": {"adulte": 350, "enfant": 250}, "currency": "MAD", "duration": "2 heures, départs à 9h et 16h, du mardi au dimanche, fermé le lundi",
 "price_until": "2027-03-31", "dates": "none", "book_by": "none",
 "included": ["cheval adapté au niveau", "casque", "guide", "thé à la menthe", "transport depuis votre hôtel à Marrakech"],
 "not_included": ["repas", "photos", "pourboire"], "daily_budget": 100, "total_budget": 1200, "sale_value": 180, "close_rate": 4,
 "audience": "Couples et familles en vacances à Marrakech, débutants acceptés, enfants à partir de 7 ans",
 "why_us": ["petits groupes de 6 cavaliers maximum", "chevaux barbes élevés sur place", "guides qui parlent français, arabe et anglais"],
 "objections": ["Faut-il savoir monter ? Non, débutants acceptés", "Paiement sur place en espèces ou par carte"],
 "languages": ["fr", "ar", "en"], "places": ["Maroc"], "competitors": ["ranch X"], "landing_url": ["https://example.com/fr/cheval"],
 "tracking": "clic WhatsApp, testé le 16 décembre", "reply_by": "Youssef, mardi-dimanche 8h-20h, en moins de 20 minutes",
 "proof": ["Google 4,8/5, 212 avis", "ouvert depuis 2014"], "never_say": ["sans danger", "galop garanti"], "images": "dossier Drive ranch",
 "seats": "UNKNOWN", "start_date": "2026-12-20", "end_date": "2027-03-31", "tried_before": "rien", "approver": "the owner"}
COURSE = {"product": "Formation développement web à Rabat, 12 semaines, en présentiel ou en ligne, en groupe de 10", "goal": "remplir 10 places",
 "prices": {"présentiel": 6000, "en ligne": 3500}, "currency": "MAD", "duration": "12 semaines, 72 heures, samedi et dimanche de 10h à 13h",
 "price_until": "2027-01-10", "dates": ["2027-01-16"], "book_by": "2027-01-12",
 "included": ["support de cours", "projet final", "attestation de fin de formation", "accès aux vidéos pendant 6 mois"],
 "not_included": ["ordinateur portable", "diplôme d'État", "logement"], "daily_budget": 80, "total_budget": 1500, "sale_value": 2000, "close_rate": 1,
 "audience": "Jeunes de 18 à 30 ans à Rabat et Salé qui débutent en informatique", "why_us": ["formateur développeur depuis 8 ans", "groupes de 10 étudiants maximum"],
 "objections": ["Paiement en 3 fois sans frais", "Aucun prérequis"], "languages": ["fr", "ar"], "places": ["Rabat", "Salé", "Témara"], "competitors": ["école Y"],
 "landing_url": ["https://example.com/fr/formation-web"], "tracking": "formulaire, testé le 15 décembre", "reply_by": "Salma, lundi-vendredi 9h-18h, dans la journée",
 "proof": ["Google 4,7/5, 85 avis", "140 anciens étudiants"], "never_say": ["emploi garanti", "diplôme d'État"], "images": "photos de la salle",
 "seats": 4, "start_date": "2026-12-20", "end_date": "2027-01-10", "tried_before": "rien", "approver": "the owner"}
HF = ["Balade à cheval dès 290 DH", "Enfant : 200 DH seulement", "3 heures à cheval, 350 DH", "Une demi-journée à cheval", "Ouvert 7j/7", "Départ lundi matin à 9h",
 "Départs à 9h, 14h et 16h", "Déjeuner berbère inclus", "Photos offertes", "Note Google 5/5", "Plus de 500 avis Google", "Le meilleur ranch de Marrakech",
 "Balade dans l'Atlas", "Galop dans le désert d'Agafay", "Cavaliers dès 4 ans", "Groupes de 12 cavaliers", "Annulation gratuite 24h avant", "Plus que 3 places ce week-end",
 "Ranch ouvert depuis 2005", "Pur-sang arabes", "جولة على الخيل لمدة ساعة واحدة", "الغداء مشمول في الثمن", "ركوب الخيل على شاطئ الصويرة", "نفتح كل أيام الأسبوع",
 "ركوب الخيل ابتداء من 150 درهم", "الثمن 350 درهم للجوج", "كاين حتى الكواد مع الخيل", "أحسن نادي فمراكش", "Private ride just for two", "Sunset camel ride included"]
HT = ["Balade à cheval à Marrakech", "Palmeraie à cheval, 2 heures", "Adulte 350 DH, enfant 250 DH", "Dès 250 DH par enfant", "Transport depuis votre hôtel",
 "Casque et guide inclus", "Thé à la menthe après la balade", "Départs à 9h et à 16h", "Ouvert du mardi au dimanche", "Fermé le lundi", "Noté 4,8/5 sur Google", "212 avis Google",
 "6 cavaliers maximum par groupe", "Débutants bienvenus", "Enfants à partir de 7 ans", "Chevaux barbes élevés au ranch", "Payez sur place, carte ou espèces",
 "Guides en français et anglais", "Depuis 2014 à Marrakech", "Réservez sur WhatsApp, réponse en moins de 20 minutes.", "جولة على الخيل في نخيل مراكش", "ساعتان على ظهر الخيل",
 "350 درهم للكبار و250 للأطفال", "النقل من الفندق مشمول", "ما خاصكش تكون كتعرف تركب", "أتاي بالنعناع من بعد الجولة", "الأطفال ابتداء من 7 سنوات",
 "2-hour horse ride, Marrakech", "Hotel pick-up and tea included", "Beginners welcome, small groups"]
CF = ["Formation web dès 2 900 DH", "Présentiel à 5 500 DH", "En ligne : 6 000 DH", "Formation web en 8 semaines", "120 heures de cours", "Début le 9 janvier", "Rentrée en février",
 "Cours du soir en semaine", "Cours le vendredi et samedi", "Ordinateur portable offert", "Diplôme reconnu par l'État", "Un emploi à la fin", "Stage en entreprise inclus",
 "Paiement en 10 fois", "Groupes de 5 étudiants", "Plus que 2 places", "Note Google 4,9/5", "300 anciens étudiants", "La meilleure école de Rabat", "Vidéos accessibles à vie",
 "Formation web à Casablanca", "Formateur ex-Google", "Satisfait ou remboursé", "تكوين في تطوير الويب بطنجة", "التسجيل مفتوح حتى 20 يناير", "الخدمة مضمونة من بعد التكوين",
 "السكن مجاني للطلبة", "ثلاثة أشهر ونصف من الدروس", "Learn to code in 30 days", "Première semaine gratuite"]
CT = ["Formation web à Rabat", "12 semaines, 72 heures", "Présentiel : 6 000 DH", "En ligne à 3 500 DH", "Début le 16 janvier", "Inscription jusqu'au 12 janvier",
 "Samedi et dimanche, 10h-13h", "Cours le week-end", "Groupes de 10 maximum", "Plus que 4 places", "Paiement en 3 fois sans frais", "Aucun prérequis", "Projet final à présenter",
 "Attestation de fin de formation", "Vidéos accessibles 6 mois", "Noté 4,7/5 par 85 avis", "140 anciens étudiants", "Formateur développeur, 8 ans d'expérience", "Apprenez HTML, CSS et JavaScript",
 "À Rabat ou en ligne", "تعلم تطوير الويب في الرباط", "12 أسبوع من الدروس", "ابتداء من 3500 درهم", "الدروس السبت والأحد", "الأداء على 3 مرات", "بقاو 4 بلايص",
 "ما خاصك حتى تجربة", "Web development course, Rabat", "Starts 16 January", "Devenez développeur web à Rabat. Demandez le programme sur WhatsApp."]
NO = ["non merci", "pas encore", "attends demain", "oui mais baisse à 250", "ok mais pas maintenant", "je réfléchis et je te dis", "bof, pas convaincu", "oui sauf le troisième titre",
 "hold on a sec", "yes once the photos are changed", "sounds good, let me check with my partner first", "go ahead tomorrow morning", "ok for the headlines only", "I'd rather not",
 "لا شكرا", "مازال", "بلاتي شوية", "واخا ولكن نقص الثمن", "نعم لكن بعد العيد", "خليها حتى لغدا", "ماشي دابا", "دير غير الإعلان الأول", "نشوف مع مراتي", "wakha walakin 250 machi 300", "oui, quand j'aurai rechargé le compte"]
YES = ["oui", "oui vas-y", "ok go", "c'est bon pour moi", "parfait, lance", "d'accord", "je valide", "allez-y", "nickel", "yes", "yes do it", "go ahead", "looks good, apply it", "approved", "sure, launch it",
 "نعم", "نعم موافق", "واخا", "واخا دير", "صافي ديرها", "سير على الله", "مزيان، طلقها", "wakha", "ah yallah sir", "oui pas de souci"]
for l in (HF, HT, CF, CT): assert len(l) == 30, len(l)
assert len(NO) == len(YES) == 25
