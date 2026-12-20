"""Reviewed English and Spanish anchors. A change is a prompt to check its context."""

ORIGIN = "https://coping.tools"
SUPPORT = "practical-support"
PREFIX = {"en": "/", "es": "/es/"}
SITUATIONS = {
    "body-wont-settle": "body-wont-settle",
    "mind-wont-stop": "thoughts-and-worries",
    "too-much-at-once": "overload",
    "feel-low-or-shut-down": "low-mood-and-withdrawal",
    "something-has-happened": "distressing-events",
}

# Each row pairs the guide title, safety wording, evidence limitation and the
# corresponding choice or safety message in the supporter version.
ANCHORS = {
    "en": {
        "body-wont-settle": (
            "My body won’t settle", "Skip any movement that hurts.",
            "have not been tested directly", "permission before touching",
        ),
        "mind-wont-stop": (
            "My mind won’t stop", "Do not postpone anything that needs urgent attention or concerns your safety.",
            "are not a treatment programme", "Let the person decide whether",
        ),
        "too-much-at-once": (
            "There’s too much at once", "Unless something needs urgent attention",
            "has not been tested directly", "ask before acting on their behalf",
        ),
        "feel-low-or-shut-down": (
            "I feel low or shut down", "seek urgent medical help",
            "not a treatment plan", "warrants prompt clinical assessment",
        ),
        "something-has-happened": (
            "Something has happened", "without explaining what happened",
            "no clear evidence that these steps prevent", "Let the person decide what they want to say",
        ),
    },
    "es": {
        "body-wont-settle": (
            "Mi cuerpo no se calma", "evita los que te duelan",
            "no se han evaluado directamente", "Pide permiso antes de tocar",
        ),
        "mind-wont-stop": (
            "Mi mente no para", "No aplaces nada que requiera atención urgente o afecte a tu seguridad.",
            "no son un programa de tratamiento", "Deja que la persona decida si quiere",
        ),
        "too-much-at-once": (
            "Hay demasiadas cosas a la vez", "Salvo que algo requiera atención urgente",
            "No se ha evaluado directamente", "pregunta antes de actuar en su nombre",
        ),
        "feel-low-or-shut-down": (
            "Me siento sin ánimo o desconectado", "busca ayuda médica urgente",
            "no constituye un plan de tratamiento", "requiere una pronta valoración clínica",
        ),
        "something-has-happened": (
            "Ha pasado algo", "sin explicar lo que ha pasado",
            "No hay evidencia clara de que estos pasos prevengan", "Deja que la persona decida qué quiere contar",
        ),
    },
}

EMERGENCY = {
    "en": "If there’s immediate danger, a medical emergency or you can’t keep yourself or someone else safe, call local emergency services.",
    "es": "Si hay peligro inmediato, una urgencia médica o no puedes mantenerte a salvo o proteger a otra persona, llama a los servicios de emergencia de tu zona.",
}
HOME_EMERGENCY = {
    "en": "If there’s immediate danger, a medical emergency, or you can’t keep yourself or someone else safe, contact local emergency services.",
    "es": "Si hay peligro inmediato, una urgencia médica o no puedes mantenerte a salvo o proteger a otra persona, contacta con los servicios de emergencia de tu zona.",
}

# Equivalent translated editions, only for comparisons across languages.
SOURCE_ALIASES = {
    "https://medlineplus.gov/spanish/ency/article/003205.htm": "https://medlineplus.gov/ency/article/003205.htm",
    "https://www.cdc.gov/stroke/es/signs-symptoms/signos-y-sintomas-de-accidente-cerebrovascular.html": "https://www.cdc.gov/stroke/signs-symptoms/index.html",
    "https://www.who.int/es/publications/b/53604": "https://www.who.int/publications/i/item/9789240003927",
    "https://tdr.who.int/home/our-work/global-engagement/9789240003927": "https://www.who.int/publications/i/item/9789240003927",
    "https://www.who.int/es/publications/i/item/9789241548205": "https://www.who.int/publications/i/item/9789241548205",
}

# The first paragraph at the specified stage must precede the activity.
CAUTIONS = {
    "body-wont-settle": (1, {
        "en": "Get medical advice for new, severe or unusual physical symptoms. If it could be an emergency, call local emergency services.",
        "es": "Si los síntomas físicos son nuevos, intensos o inusuales, consulta con un profesional de la salud. Si puede ser una urgencia, llama a los servicios de emergencia de tu zona.",
    }),
    "feel-low-or-shut-down": (0, {
        "en": "If you suddenly have trouble speaking or feel weak on one side, call local emergency services now. If moving, eating or drinking suddenly gets much harder, seek urgent medical help.",
        "es": "Si de repente te cuesta hablar o pierdes fuerza en un lado, llama ya a emergencias. Ante una dificultad repentina para moverte, comer o beber, busca ayuda médica urgente.",
    }),
    "something-has-happened": (0, {
        "en": "If you’re in immediate danger, get to safety if you can and call local emergency services.",
        "es": "Si estás en peligro inmediato, ponte a salvo si puedes y llama a los servicios de emergencia de tu zona.",
    }),
}

# These instructions must remain in the relevant care handout as well as the page.
SUPPORT_EMERGENCIES = {
    "thoughts-and-worries": {
        "en": "If someone suddenly becomes confused, call local emergency services immediately.",
        "es": "Si la persona muestra confusión repentina, llama de inmediato a emergencias.",
    },
    "low-mood-and-withdrawal": {
        "en": "Call local emergency services immediately if the person suddenly has trouble speaking or weakness on one side, is unresponsive or shows other signs of a medical emergency.",
        "es": "Llama de inmediato a emergencias si de repente le cuesta hablar o pierde fuerza en un lado del cuerpo, si no responde o si hay otros signos de urgencia médica.",
    },
}
