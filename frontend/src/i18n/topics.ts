/**
 * @file Hold the topics of the rounds in both languages.
 *
 * Do not edit it: scripts/generate_types.py writes it from
 * backend/src/config/topics.py. The order does not tell which ones are similar.
 */

import type {Language} from '../protocol.ts';

/** Hold the text of each topic, by its identifier. */
export const TOPICS: Readonly<
  Record<string, Readonly<Record<Language, string>>>
> = {
  airport_goodbye: {
    es: "¿Quién lloraría en una despedida en el aeropuerto?",
    en: "Who would cry at an airport goodbye?",
  },
  animated_movie: {
    es: "¿Quién lloraría con una película animada?",
    en: "Who would cry at an animated movie?",
  },
  ask_rematch: {
    es: "¿Quién pediría la revancha hasta ganar?",
    en: "Who would ask for a rematch until they win?",
  },
  asleep_at_movies: {
    es: "¿Quién se dormiría en el cine?",
    en: "Who would fall asleep at the movies?",
  },
  asleep_in_class: {
    es: "¿Quién se dormiría en una clase?",
    en: "Who would fall asleep in class?",
  },
  best_speech: {
    es: "¿Quién daría el mejor discurso?",
    en: "Who would give the best speech?",
  },
  best_trip: {
    es: "¿Quién organizaría el mejor paseo?",
    en: "Who would plan the best trip?",
  },
  build_furniture: {
    es: "¿Quién armaría un mueble sin que sobren piezas?",
    en: "Who would build furniture with no parts left over?",
  },
  burnt_rice: {
    es: "¿Quién quemaría el arroz?",
    en: "Who would burn the rice?",
  },
  campfire: {
    es: "¿Quién encendería una fogata sin fósforos?",
    en: "Who would start a campfire without matches?",
  },
  care_for_home: {
    es: "¿Quién cuidaría mejor tu casa?",
    en: "Who would take the best care of your home?",
  },
  cheat_at_games: {
    es: "¿Quién haría trampa en un juego de mesa?",
    en: "Who would cheat at a board game?",
  },
  climb_mountain: {
    es: "¿Quién subiría una montaña antes del desayuno?",
    en: "Who would climb a mountain before breakfast?",
  },
  cockroach: {
    es: "¿Quién saldría corriendo por una cucaracha?",
    en: "Who would run away from a cockroach?",
  },
  dance_contest: {
    es: "¿Quién ganaría un concurso de baile?",
    en: "Who would win a dance contest?",
  },
  dead_phone: {
    es: "¿Quién dejaría el celular descargado todo el día?",
    en: "Who would leave their phone dead all day?",
  },
  desert_island: {
    es: "¿Quién sobreviviría en una isla desierta?",
    en: "Who would survive on a desert island?",
  },
  detective: {
    es: "¿Quién sería el mejor detective?",
    en: "Who would be the best detective?",
  },
  discount: {
    es: "¿Quién conseguiría descuento en cualquier tienda?",
    en: "Who would get a discount in any store?",
  },
  fix_faucet: {
    es: "¿Quién arreglaría un grifo que gotea?",
    en: "Who would fix a dripping faucet?",
  },
  food_on_your_plate: {
    es: "¿Quién probaría la comida de tu plato?",
    en: "Who would try the food on your plate?",
  },
  forget_birthday: {
    es: "¿Quién olvidaría tu cumpleaños?",
    en: "Who would forget your birthday?",
  },
  friends_in_line: {
    es: "¿Quién haría amigos en una fila?",
    en: "Who would make friends in a line?",
  },
  funny_statue: {
    es: "¿Quién haría reír a una estatua?",
    en: "Who could make a statue laugh?",
  },
  guess_ending: {
    es: "¿Quién adivinaría el final de una serie?",
    en: "Who would guess how a series ends?",
  },
  haunted_house: {
    es: "¿Quién gritaría en una casa embrujada?",
    en: "Who would scream in a haunted house?",
  },
  heavy_suitcase: {
    es: "¿Quién llevaría la maleta más pesada?",
    en: "Who would bring the heaviest suitcase?",
  },
  karaoke: {
    es: "¿Quién cantaría primero en un karaoke?",
    en: "Who would sing first at karaoke?",
  },
  keep_secret: {
    es: "¿Quién guardaría mejor un secreto?",
    en: "Who would be best at keeping a secret?",
  },
  last_slice: {
    es: "¿Quién se comería la última porción sin preguntar?",
    en: "Who would eat the last slice without asking?",
  },
  late_to_wedding: {
    es: "¿Quién llegaría tarde a su propia boda?",
    en: "Who would be late to their own wedding?",
  },
  learn_language: {
    es: "¿Quién aprendería un idioma en un mes?",
    en: "Who would learn a language in a month?",
  },
  lost_glasses: {
    es: "¿Quién buscaría las gafas con las gafas puestas?",
    en: "Who would look for their glasses while wearing them?",
  },
  lost_keys: {
    es: "¿Quién perdería las llaves dentro de su propia casa?",
    en: "Who would lose their keys inside their own home?",
  },
  lost_with_gps: {
    es: "¿Quién se perdería con el GPS encendido?",
    en: "Who would get lost with the GPS on?",
  },
  marathon: {
    es: "¿Quién correría una maratón mañana mismo?",
    en: "Who would run a marathon tomorrow?",
  },
  move_abroad: {
    es: "¿Quién se mudaría a otro país solo por curiosidad?",
    en: "Who would move to another country out of curiosity?",
  },
  odd_dish: {
    es: "¿Quién pediría el plato más extraño del menú?",
    en: "Who would order the oddest dish on the menu?",
  },
  on_sale: {
    es: "¿Quién compraría algo solo porque está en oferta?",
    en: "Who would buy something just because it's on sale?",
  },
  postpone_exam: {
    es: "¿Quién convencería al profesor de aplazar un examen?",
    en: "Who would talk a teacher into postponing an exam?",
  },
  quiz_show: {
    es: "¿Quién ganaría un concurso de preguntas?",
    en: "Who would win a quiz show?",
  },
  read_instructions: {
    es: "¿Quién leería todas las instrucciones?",
    en: "Who would read all the instructions?",
  },
  salty_coffee: {
    es: "¿Quién le echaría sal al café?",
    en: "Who would put salt in their coffee?",
  },
  slow_answer: {
    es: "¿Quién contestaría un mensaje tres días después?",
    en: "Who would answer a message three days later?",
  },
  spend_prize: {
    es: "¿Quién gastaría un premio en un solo día?",
    en: "Who would spend a prize in one day?",
  },
  strange_recipe: {
    es: "¿Quién inventaría una receta rara?",
    en: "Who would invent a strange recipe?",
  },
  sunday_pajamas: {
    es: "¿Quién pasaría todo el domingo en pijama?",
    en: "Who would spend all Sunday in pajamas?",
  },
  supermarket_list: {
    es: "¿Quién haría una lista para ir al supermercado?",
    en: "Who would write a list for the supermarket?",
  },
  surprise_party: {
    es: "¿Quién haría la mejor fiesta sorpresa?",
    en: "Who would throw the best surprise party?",
  },
  talk_to_plants: {
    es: "¿Quién le hablaría a sus plantas?",
    en: "Who would talk to their plants?",
  },
  teacher: {
    es: "¿Quién sería profesor?",
    en: "Who would be a teacher?",
  },
  ten_cats: {
    es: "¿Quién adoptaría diez gatos?",
    en: "Who would adopt ten cats?",
  },
  three_jackets: {
    es: "¿Quién saldría de casa con tres chaquetas?",
    en: "Who would leave home with three jackets?",
  },
  tour_guide: {
    es: "¿Quién sería guía de turismo?",
    en: "Who would be a tour guide?",
  },
  travel_without_plan: {
    es: "¿Quién viajaría mañana sin hacer planes?",
    en: "Who would travel tomorrow without a plan?",
  },
  tv_host: {
    es: "¿Quién presentaría un programa de televisión?",
    en: "Who would host a TV show?",
  },
  wave_by_mistake: {
    es: "¿Quién saludaría a un desconocido por error?",
    en: "Who would wave at a stranger by mistake?",
  },
  whole_series: {
    es: "¿Quién vería una serie completa en un fin de semana?",
    en: "Who would finish a whole series in a weekend?",
  },
  wrong_bus: {
    es: "¿Quién se subiría al bus equivocado?",
    en: "Who would get on the wrong bus?",
  },
  wrong_laugh: {
    es: "¿Quién se reiría en el peor momento?",
    en: "Who would laugh at the worst moment?",
  },
};
