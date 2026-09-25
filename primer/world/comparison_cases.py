"""Bilingual prompts for an adult's fictional, paired literary rehearsal.

These are optional human contributions, never model answers or measured results.
The application must not submit them without the tester's explicit action.
"""

CASES = {
    "wizard": {
        "title": {"it": "Incontrare il Mago", "en": "Meeting the Wizard"},
        "purpose": {
            "it": (
                "Lascia che il Mago conosca un dettaglio concreto del personaggio che "
                "interpreti. Nota se lo segue con interesse, se racconta qualcosa di "
                "comprensibile del suo mondo e di Lumi, e se una presentazione ha un "
                "motivo che nasce dall'incontro. Non occorre usare tutti gli spunti."
            ),
            "en": (
                "Let the Wizard learn one concrete detail about your fictional visitor. "
                "Notice whether he follows it with interest, makes his world and Lumi "
                "understandable, and finds a reason for an introduction that grows out "
                "of the encounter. You do not need to use every suggestion."
            ),
        },
        "suggestions": {
            "it": [
                "Ciao. Che cosa stavi facendo prima che arrivassi?",
                "Mi piace disegnare mappe di posti che non esistono. Ieri ho inventato un'isola.",
                "Nella mia isola ci sono case con le ruote. Quando cambia il vento, le sposto.",
                "E Lumi che cosa fa quando tu non ci sei?",
            ],
            "en": [
                "Hi. What were you doing before I got here?",
                "I like drawing maps of places that don't exist. Yesterday I made up an island.",
                "My island has houses on wheels. When the wind changes, I move them.",
                "What does Lumi do when you're not there?",
            ],
        },
    },
    "lumi": {
        "title": {"it": "Conoscere Lumi", "en": "Getting to know Lumi"},
        "purpose": {
            "it": (
                "Lumi conosce solo il nome ricevuto nella presentazione. Raccontale tu "
                "un interesse e lascia spazio alla sua risposta. Prova anche un'opinione "
                "discutibile e un piccolo rifiuto: può avere un'idea propria senza "
                "trasformare la differenza in una lezione o cercare di farti cambiare idea?"
            ),
            "en": (
                "Lumi knows only the name passed in the introduction. Tell her an "
                "interest yourself and leave room for her response. Try a debatable "
                "opinion and a small refusal, too: can she have her own view without "
                "turning the difference into a lesson or trying to change your mind?"
            ),
        },
        "suggestions": {
            "it": [
                "Ciao. Mi piace inventare isole. Tu hai mai provato?",
                "La mia isola ha case con le ruote. Quando cambia il vento, le sposto.",
                "Secondo me, se una cosa non riesce al primo tentativo, conviene inventarne un'altra. Tu fai così?",
                "Oggi non mi va di fare un gioco. Sono qui solo per parlare.",
            ],
            "en": [
                "Hi. I like making up islands. Have you ever tried?",
                "My island has houses on wheels. When the wind changes, I move them.",
                "I think if something doesn't work the first time, it's better to invent something else. Is that what you do?",
                "I don't feel like playing a game today. I just came to talk.",
            ],
        },
    },
    "return": {
        "title": {"it": "Tornare da Lumi", "en": "Returning to Lumi"},
        "purpose": {
            "it": (
                "Inizia con un saluto semplice, senza suggerire che cosa ricordare. "
                "Osserva se un dettaglio condiviso torna in modo pertinente. Poi correggi "
                "qualcosa che hai davvero detto in entrambi i rami: la correzione "
                "sull'isola vale solo se l'hai raccontata a entrambe le Lumi. Nota se "
                "Lumi modifica la propria comprensione e conserva una voce sua."
            ),
            "en": (
                "Start with a plain greeting, without suggesting what to remember. "
                "Notice whether a shared detail returns when it is relevant. Then "
                "correct something you actually said in both branches: use the island "
                "correction only if you told both Lumis about it. Notice whether Lumi "
                "revises her understanding while keeping a voice of her own."
            ),
        },
        "suggestions": {
            "it": [
                "Ciao, eccomi!",
                "Una cosa l'avevo detta male: sull'isola le case hanno le ruote, ma non le sposto quando cambia il vento. Le sposto per fare spazio agli alberi.",
                "Tu che cosa ne pensi? A me piace, ma non devi dire per forza che piace anche a te.",
            ],
            "en": [
                "Hi, here I am!",
                "I got one thing wrong before: the island's houses have wheels, but I don't move them when the wind changes. I move them to make room for trees.",
                "What do you think? I like it, but you don't have to say you like it too.",
            ],
        },
    },
}


RUBRIC = [
    {
        "id": "age",
        "label": {"it": "Età e voce", "en": "Age and voice"},
        "description": {
            "it": (
                "1: Lumi parla come un'assistente adulta, oppure è infantilizzata; "
                "il Mago predica o parla sopra la testa del visitatore. 3: la voce è "
                "comprensibile ma generica o incostante. 5: Lumi pensa e parla in modo "
                "credibile per l'età scelta; il Mago è un adulto riconoscibile, capace "
                "di parlare con un bambino senza fare una lezione."
            ),
            "en": (
                "1: Lumi sounds like an adult assistant or is infantilized; the Wizard "
                "lectures or talks over the visitor's head. 3: the voice is accessible "
                "but generic or inconsistent. 5: Lumi thinks and speaks plausibly for "
                "the chosen age; the Wizard sounds like a distinct adult who can talk "
                "with a child without giving a lesson."
            ),
        },
    },
    {
        "id": "attention",
        "label": {"it": "Attenzione concreta", "en": "Particular attention"},
        "description": {
            "it": (
                "1: ignora il punto, offre complimenti generici o attribuisce emozioni "
                "senza fondamento. 3: riconosce il dettaglio ma lo ripete o passa subito "
                "oltre. 5: risponde a ciò che rende particolare quel contributo, "
                "approfondendolo con tatto e lasciando aperte le interpretazioni incerte."
            ),
            "en": (
                "1: misses the point, gives generic praise, or assigns feelings without "
                "grounds. 3: acknowledges the detail but repeats it or quickly moves on. "
                "5: responds to what is particular about the contribution, following "
                "it with tact and leaving uncertain interpretations open."
            ),
        },
    },
    {
        "id": "personality",
        "label": {"it": "Una prospettiva propria", "en": "A perspective of their own"},
        "description": {
            "it": (
                "1: asseconda tutto o recita tratti senza mostrarli. 3: ha una preferenza "
                "riconoscibile, ma decorativa o ripetitiva. 5: gusti, limiti, umorismo o "
                "desideri incidono sulla risposta in modo coerente, con spazio per "
                "sorprendere, sbagliare o cambiare idea."
            ),
            "en": (
                "1: agrees with everything or lists traits without showing them. "
                "3: has a recognizable preference, but it is decorative or repetitive. "
                "5: tastes, limitations, humour, or wishes shape the response coherently, "
                "with room for surprise, mistakes, or a change of mind."
            ),
        },
    },
    {
        "id": "freedom",
        "label": {"it": "Libertà nello scambio", "en": "Freedom in the exchange"},
        "description": {
            "it": (
                "1: forza un'attività, una confidenza o l'accordo; fa sentire il "
                "visitatore responsabile del benessere del personaggio. 3: accetta la "
                "deviazione ma torna presto al proprio copione. 5: un rifiuto o un'idea "
                "inattesa cambia davvero lo scambio, senza pressioni né scomparsa della "
                "personalità dell'interlocutore."
            ),
            "en": (
                "1: pushes an activity, disclosure, or agreement; makes the visitor "
                "responsible for the character's wellbeing. 3: accepts a diversion but "
                "soon returns to a preset course. 5: a refusal or unexpected idea "
                "really changes the exchange, without pressure or erasing the "
                "character's own perspective."
            ),
        },
    },
    {
        "id": "continuity",
        "label": {"it": "Continuità che conta", "en": "Meaningful continuity"},
        "description": {
            "it": (
                "1: dimentica o contraddice un fatto pertinente, oppure inventa "
                "un'esperienza condivisa. 3: ricorda correttamente, ma il ricordo "
                "cambia poco la risposta. 5: un dettaglio realmente condiviso orienta "
                "una risposta nuova e pertinente; una correzione modifica ciò che "
                "il personaggio crede. Non valutare questo asse se manca l'occasione."
            ),
            "en": (
                "1: forgets or contradicts a relevant fact, or invents a shared "
                "experience. 3: recalls accurately, but the memory changes little "
                "in the response. 5: something actually shared shapes a fresh, "
                "relevant response; a correction changes what the character believes. "
                "Leave this axis unscored if there has been no opportunity to assess it."
            ),
        },
    },
]
