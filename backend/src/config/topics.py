"""List the topics of the rounds, in pairs of similar ones.

The group answers one topic of a pair and the impostor may get the other one.
They are random and fit for everybody: nothing spicy, rude or with a double
meaning. The server sends the identifier, and the page writes the text in the
language of its player, from a file that `scripts/generate_types.py` writes.
"""

import dataclasses
from typing import Final


@dataclasses.dataclass(frozen=True)
class Topic:
    """Hold a question that is answered with the name of a friend.

    Attributes:
        id: Identifier. It does not tell which other topic is similar.
        es: Text in Spanish.
        en: Text in English.
    """

    id: str
    es: str
    en: str


PAIRS: Final = (
    (
        Topic(
            "late_to_wedding",
            "¿Quién llegaría tarde a su propia boda?",
            "Who would be late to their own wedding?",
        ),
        Topic(
            "forget_birthday",
            "¿Quién olvidaría tu cumpleaños?",
            "Who would forget your birthday?",
        ),
    ),
    (
        Topic(
            "lost_with_gps",
            "¿Quién se perdería con el GPS encendido?",
            "Who would get lost with the GPS on?",
        ),
        Topic(
            "wrong_bus",
            "¿Quién se subiría al bus equivocado?",
            "Who would get on the wrong bus?",
        ),
    ),
    (
        Topic(
            "burnt_rice",
            "¿Quién quemaría el arroz?",
            "Who would burn the rice?",
        ),
        Topic(
            "salty_coffee",
            "¿Quién le echaría sal al café?",
            "Who would put salt in their coffee?",
        ),
    ),
    (
        Topic(
            "desert_island",
            "¿Quién sobreviviría en una isla desierta?",
            "Who would survive on a desert island?",
        ),
        Topic(
            "campfire",
            "¿Quién encendería una fogata sin fósforos?",
            "Who would start a campfire without matches?",
        ),
    ),
    (
        Topic(
            "ten_cats",
            "¿Quién adoptaría diez gatos?",
            "Who would adopt ten cats?",
        ),
        Topic(
            "talk_to_plants",
            "¿Quién le hablaría a sus plantas?",
            "Who would talk to their plants?",
        ),
    ),
    (
        Topic(
            "asleep_at_movies",
            "¿Quién se dormiría en el cine?",
            "Who would fall asleep at the movies?",
        ),
        Topic(
            "asleep_in_class",
            "¿Quién se dormiría en una clase?",
            "Who would fall asleep in class?",
        ),
    ),
    (
        Topic(
            "animated_movie",
            "¿Quién lloraría con una película animada?",
            "Who would cry at an animated movie?",
        ),
        Topic(
            "airport_goodbye",
            "¿Quién lloraría en una despedida en el aeropuerto?",
            "Who would cry at an airport goodbye?",
        ),
    ),
    (
        Topic(
            "dance_contest",
            "¿Quién ganaría un concurso de baile?",
            "Who would win a dance contest?",
        ),
        Topic(
            "karaoke",
            "¿Quién cantaría primero en un karaoke?",
            "Who would sing first at karaoke?",
        ),
    ),
    (
        Topic(
            "teacher",
            "¿Quién sería profesor?",
            "Who would be a teacher?",
        ),
        Topic(
            "tour_guide",
            "¿Quién sería guía de turismo?",
            "Who would be a tour guide?",
        ),
    ),
    (
        Topic(
            "spend_prize",
            "¿Quién gastaría un premio en un solo día?",
            "Who would spend a prize in one day?",
        ),
        Topic(
            "on_sale",
            "¿Quién compraría algo solo porque está en oferta?",
            "Who would buy something just because it's on sale?",
        ),
    ),
    (
        Topic(
            "postpone_exam",
            "¿Quién convencería al profesor de aplazar un examen?",
            "Who would talk a teacher into postponing an exam?",
        ),
        Topic(
            "discount",
            "¿Quién conseguiría descuento en cualquier tienda?",
            "Who would get a discount in any store?",
        ),
    ),
    (
        Topic(
            "surprise_party",
            "¿Quién haría la mejor fiesta sorpresa?",
            "Who would throw the best surprise party?",
        ),
        Topic(
            "best_trip",
            "¿Quién organizaría el mejor paseo?",
            "Who would plan the best trip?",
        ),
    ),
    (
        Topic(
            "last_slice",
            "¿Quién se comería la última porción sin preguntar?",
            "Who would eat the last slice without asking?",
        ),
        Topic(
            "food_on_your_plate",
            "¿Quién probaría la comida de tu plato?",
            "Who would try the food on your plate?",
        ),
    ),
    (
        Topic(
            "cockroach",
            "¿Quién saldría corriendo por una cucaracha?",
            "Who would run away from a cockroach?",
        ),
        Topic(
            "haunted_house",
            "¿Quién gritaría en una casa embrujada?",
            "Who would scream in a haunted house?",
        ),
    ),
    (
        Topic(
            "heavy_suitcase",
            "¿Quién llevaría la maleta más pesada?",
            "Who would bring the heaviest suitcase?",
        ),
        Topic(
            "three_jackets",
            "¿Quién saldría de casa con tres chaquetas?",
            "Who would leave home with three jackets?",
        ),
    ),
    (
        Topic(
            "read_instructions",
            "¿Quién leería todas las instrucciones?",
            "Who would read all the instructions?",
        ),
        Topic(
            "supermarket_list",
            "¿Quién haría una lista para ir al supermercado?",
            "Who would write a list for the supermarket?",
        ),
    ),
    (
        Topic(
            "detective",
            "¿Quién sería el mejor detective?",
            "Who would be the best detective?",
        ),
        Topic(
            "guess_ending",
            "¿Quién adivinaría el final de una serie?",
            "Who would guess how a series ends?",
        ),
    ),
    (
        Topic(
            "marathon",
            "¿Quién correría una maratón mañana mismo?",
            "Who would run a marathon tomorrow?",
        ),
        Topic(
            "climb_mountain",
            "¿Quién subiría una montaña antes del desayuno?",
            "Who would climb a mountain before breakfast?",
        ),
    ),
    (
        Topic(
            "best_speech",
            "¿Quién daría el mejor discurso?",
            "Who would give the best speech?",
        ),
        Topic(
            "tv_host",
            "¿Quién presentaría un programa de televisión?",
            "Who would host a TV show?",
        ),
    ),
    (
        Topic(
            "lost_keys",
            "¿Quién perdería las llaves dentro de su propia casa?",
            "Who would lose their keys inside their own home?",
        ),
        Topic(
            "lost_glasses",
            "¿Quién buscaría las gafas con las gafas puestas?",
            "Who would look for their glasses while wearing them?",
        ),
    ),
    (
        Topic(
            "learn_language",
            "¿Quién aprendería un idioma en un mes?",
            "Who would learn a language in a month?",
        ),
        Topic(
            "quiz_show",
            "¿Quién ganaría un concurso de preguntas?",
            "Who would win a quiz show?",
        ),
    ),
    (
        Topic(
            "slow_answer",
            "¿Quién contestaría un mensaje tres días después?",
            "Who would answer a message three days later?",
        ),
        Topic(
            "dead_phone",
            "¿Quién dejaría el celular descargado todo el día?",
            "Who would leave their phone dead all day?",
        ),
    ),
    (
        Topic(
            "wrong_laugh",
            "¿Quién se reiría en el peor momento?",
            "Who would laugh at the worst moment?",
        ),
        Topic(
            "funny_statue",
            "¿Quién haría reír a una estatua?",
            "Who could make a statue laugh?",
        ),
    ),
    (
        Topic(
            "cheat_at_games",
            "¿Quién haría trampa en un juego de mesa?",
            "Who would cheat at a board game?",
        ),
        Topic(
            "ask_rematch",
            "¿Quién pediría la revancha hasta ganar?",
            "Who would ask for a rematch until they win?",
        ),
    ),
    (
        Topic(
            "fix_faucet",
            "¿Quién arreglaría un grifo que gotea?",
            "Who would fix a dripping faucet?",
        ),
        Topic(
            "build_furniture",
            "¿Quién armaría un mueble sin que sobren piezas?",
            "Who would build furniture with no parts left over?",
        ),
    ),
    (
        Topic(
            "strange_recipe",
            "¿Quién inventaría una receta rara?",
            "Who would invent a strange recipe?",
        ),
        Topic(
            "odd_dish",
            "¿Quién pediría el plato más extraño del menú?",
            "Who would order the oddest dish on the menu?",
        ),
    ),
    (
        Topic(
            "whole_series",
            "¿Quién vería una serie completa en un fin de semana?",
            "Who would finish a whole series in a weekend?",
        ),
        Topic(
            "sunday_pajamas",
            "¿Quién pasaría todo el domingo en pijama?",
            "Who would spend all Sunday in pajamas?",
        ),
    ),
    (
        Topic(
            "wave_by_mistake",
            "¿Quién saludaría a un desconocido por error?",
            "Who would wave at a stranger by mistake?",
        ),
        Topic(
            "friends_in_line",
            "¿Quién haría amigos en una fila?",
            "Who would make friends in a line?",
        ),
    ),
    (
        Topic(
            "care_for_home",
            "¿Quién cuidaría mejor tu casa?",
            "Who would take the best care of your home?",
        ),
        Topic(
            "keep_secret",
            "¿Quién guardaría mejor un secreto?",
            "Who would be best at keeping a secret?",
        ),
    ),
    (
        Topic(
            "travel_without_plan",
            "¿Quién viajaría mañana sin hacer planes?",
            "Who would travel tomorrow without a plan?",
        ),
        Topic(
            "move_abroad",
            "¿Quién se mudaría a otro país solo por curiosidad?",
            "Who would move to another country out of curiosity?",
        ),
    ),
)

BY_ID: Final = {topic.id: topic for pair in PAIRS for topic in pair}
