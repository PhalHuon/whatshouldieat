"""Rule-based estimates of cuisine, total time, effort and weather for a recipe."""
import re

CUISINE_WORDS = {
    "african": "moroccan|ethiopian|nigerian|egyptian|south african|west african|tagine|jollof|harissa|berbere|injera|peri[- ]peri|piri[- ]piri|bobotie|egusi|fufu|ras[- ]el[- ]hanout|mafe|algerian|tunisian|kenyan|ghanaian|senegalese|doro wat|chakalaka",
    "asian": "chinese|japanese|korean|thai|vietnamese|indian|filipino|indonesian|malaysian|cambodian|khmer|lebanese|persian|israeli|asian|stir[- ]fry|kimchi|gochujang|miso|sushi|teriyaki|ramen|udon|soba|pad thai|pho|curry|tikka|masala|paneer|biryani|naan|dumplings? with soy|wontons?|hoisin|fish sauce|lemongrass|garam masala|hummus|falafel|tabbouleh|shawarma|satay|soy sauce|sesame oil|kimchee|wasabi|pakora[es]?|khao|maja blanca|basboosa|turkish|syrian|iranian|pakistani|sri lankan|burmese|szechuan|sichuan|cantonese|mongolian|oriental|tandoori|chutney|adobo|lumpia|bibimbap|bulgogi|pot ?stickers|egg rolls?|spring rolls?|baklava|kebabs?|kabobs?",
    "european": "italian|french|greek|spanish|german|british|english|irish|polish|russian|swedish|portuguese|hungarian|mediterranean|risotto|gnocchi|lasagn[ae]|carbonara|bolognese|pesto|bruschetta|tiramisu|paella|gazpacho|ratatouille|quiche|crepes?|goulash|pierogi|strudel|schnitzel|moussaka|bouillabaisse|coq au vin|shepherd'?s pie|pasta|spaghetti|fettuccine|linguine|penne|linguini|puttanesca|marsala|caprese|tapenade|ravioli|fettucini|tortellini|prosciutto|bruschette|parmigiana|piccata|cacciatore|alfredo|napoletana|panini|bouillabaisse|nicoise|provencale|dijonnaise|fondue|sm[oø]rrebr[oø]d|norwegian|norway's|danish|dutch|austrian|belgian|swiss steak|scottish|scones?|biscotti|gelato|panna cotta|souffl[eé]",
    "americas": "american|mexican|cajun|creole|southern|tex[- ]mex|brazilian|peruvian|argentin\\w+|cuban|jamaican|caribbean|canadian|tacos?|burritos?|enchiladas?|quesadillas?|tamales?|salsa|guacamole|tortillas?|chimichurri|ceviche|empanadas?|gumbo|jambalaya|poutine|burgers?|bbq|barbecue|meatloaf|cornbread|buffalo|sloppy joes?|mac(aroni)? (and|&|'?n'?) cheese|brownies?|chocolate chip cookies?|southwest(ern)?|dominican|belize|colombian|chilean|puerto rican|new orleans|posole|pozole|tostadas?|tostados?|nachos|fajitas?|chipotle|cheeseburgers?|hush ?puppies|key lime|pumpkin pie|pecan pie|clam chowder|coleslaw|grits|philly|texas|kentucky|memphis|jersey",
    "oceanic": "australian|new zealand|hawaiian|polynesian|fijian|samoan|lamingtons?|anzac|pavlova|poke|vegemite",
}
CUISINE_RE = {c: re.compile(rf"\b({w})\b") for c, w in CUISINE_WORDS.items()}

COLD_WEATHER = re.compile(r"\b(soups?|stews?|chowder|chili|curry|casseroles?|braised?|pot roast|roast|ramen|pho|gumbo|pot pie|hot chocolate|cider|lasagn[ae]|risotto|dumplings)\b")
WARM_WEATHER = re.compile(r"\b(salads?|smoothies?|popsicles?|sorbet|ice cream|gazpacho|ceviche|lemonade|iced|frozen|chilled|grilled|sangria|slaw)\b")

NUM = r"\d+\s+\d/\d|\d/\d|\d+(?:\.\d+)?"
TIME_RE = re.compile(rf"({NUM})(?:\s*(?:-|–|to|or)\s*({NUM}))?[\s-]*(hours?|hrs?|minutes?|mins?)\b")
NOT_COOKING = re.compile(r"\b(up to|ahead|keeps?|stored?|leftovers)\b")
HEAT = re.compile(r"\b(bake|roast|simmer|boil|fry|cook|grill|saute|sauté|broil|steam)")


def cuisine(title, ingredients):
    # the title is the strongest clue; ingredients only count when the title says nothing
    """
    Turns a title and ingredient names into one cuisine.
    "Beef Tacos" -> "americas"
    """
    for text in (title.lower(), " | ".join(ingredients).lower()):
        hits = {c: len(set(m.group() for m in r.finditer(text))) for c, r in CUISINE_RE.items()}
        hits = {c: n for c, n in hits.items() if n}
        if hits:
            best = [c for c, n in hits.items() if n == max(hits.values())]
            return best[0] if len(best) == 1 else "fusion"
    return "global"


def _number(text):
    """
    Turns a written number into a float.
    "1 1/2" -> 1.5
    """
    return sum(int(a) / int(b) if b else float(a)
               for a, b in (p.partition("/")[::2] for p in text.split()) if b != "0")


def total_minutes(instructions, n_ingredients):
    """
    Turns instructions and an ingredient count into estimated minutes.
    "Bake for 1 hour.", 5 ingredients -> 75
    """
    text = instructions.lower().replace("½", " 1/2").replace("¼", " 1/4").replace("¾", " 3/4")
    cooking = 0
    # some source instructions hold the whole text twice, so count each sentence once
    for sentence in {s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", text)}:
        if NOT_COOKING.search(sentence):
            continue
        for low, high, unit in TIME_RE.findall(sentence):
            cooking += _number(high or low) * (60 if unit.startswith("h") else 1)
        if "overnight" in sentence:
            cooking += 8 * 60
    if not cooking and HEAT.search(text):
        cooking = 15  # heated, but no time written
    prep = 5 + 2 * n_ingredients
    return int(5 * round((prep + cooking) / 5))


def effort(minutes, n_ingredients):
    """
    Turns minutes and an ingredient count into a difficulty.
    30 minutes, 6 ingredients -> "easy"
    """
    if minutes <= 40 and n_ingredients <= 10:
        return "easy"
    if minutes <= 90 and n_ingredients <= 15:
        return "medium"
    return "hard"


def weather(title):
    """
    Turns a title into the weather it suits.
    "Tomato Soup" -> "cold"
    """
    title = title.lower()
    if WARM_WEATHER.search(title):
        return "warm"
    return "cold" if COLD_WEATHER.search(title) else "any"


def label(title, instructions, ingredients):
    """
    Turns one recipe into all four labels.
    title, instructions, ingredients -> {"cuisine", "total_minutes", "effort", "weather"}
    """
    minutes = total_minutes(instructions, len(ingredients))
    return {
        "cuisine": cuisine(title, ingredients),
        "total_minutes": minutes,
        "effort": effort(minutes, len(ingredients)),
        "weather": weather(title),
    }
